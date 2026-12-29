"""Query-local compound tables with independent source and PubChem checks."""

from dataclasses import replace

from sabueso.mappings import openadmet, partition_distribution, sampl7
from sabueso.mappings._compound_table import reading

from .compound_recognition import (
    _pubchem_field,
    normalized_smiles,
    pubchem_representation,
)
from .errors import ConnectorError, NotArchivedError, OfflineError, RecordNotFoundError
from .quantities import quantity_node
from .source_assertion_store import generate_source_assertion_id

CLIENTS = {
    partition_distribution: "partition_client",
    sampl7: "sampl7_client",
    openadmet: "openadmet_client",
}
TABLES = {}
for _table, _columns in (
    (partition_distribution, partition_distribution.ENDPOINTS),
    (sampl7, sampl7.READERS),
    (openadmet, openadmet.READERS),
):
    for _key in _columns:
        TABLES.setdefault(_key, []).append(_table)


def missing_reason(key):
    if len(TABLES[key]) > 1:
        return f"{key}_not_configured"
    return CLIENTS[TABLES[key][0]].removesuffix("_client") + "_not_configured"


def _prefix(table, key):
    return "partition" if table is partition_distribution else table.READERS[key].family


def _letters(text):
    """Coarse search index only. The pinned ExpansionRx rows preserve these
    letters across the isomeric round trip, ignoring H counts and case.
    Always compare the full normalized graph before any identity lookup.
    """
    return "".join(sorted(c for c in text.upper() if c.isalpha() and c != "H"))


def _representation(card, cid):
    key, anchors = _pubchem_field(card, "inchikey", cid)
    if not key or card.id != f"sabueso:small_molecule:inchikey:{key}":
        return None
    graph = pubchem_representation(card)
    if not graph or graph["cid"] != cid:
        return None
    graph["identity_assertion_ids"].extend(anchors)
    for ref in graph["identity_assertion_ids"] + graph["source_assertion_ids"]:
        fact = card.source_assertion_store.get(ref)
        if ref != fact.get("id") or ref != generate_source_assertion_id(
            "PubChem", cid, fact["field_path"], fact["asserted_value"]
        ):
            return None
    return graph


class TableReadings:
    """Share the release and independent public structure checks within one query."""

    def __init__(self, client, table, *, base=None):
        self.client = client
        self.table = table
        self._base = base
        self._graphs = {}
        self._strings = {}
        self._buckets = {}
        self._record = None
        self._failure = None
        self._index = {}
        self._lookups = {}

    def _load(self):
        from sabueso.tools.db import (
            openadmet as expansion,
        )
        from sabueso.tools.db import (
            partition_distribution as partition,
        )
        from sabueso.tools.db import (
            sampl7 as challenge,
        )

        reader = {
            partition_distribution: partition,
            sampl7: challenge,
            openadmet: expansion,
        }[self.table]

        if self._failure:
            kind, message = self._failure
            raise kind(message)
        if self._record is None:
            try:
                if self._base is None:
                    record = reader.get_records(client=self.client)
                else:
                    # Use a distinct graph index for the experimental pKa SMILES.
                    record = challenge._with_pka(self._base._load(), self.client)
            except (ConnectorError, RecordNotFoundError) as exc:
                kind = (
                    type(exc)
                    if isinstance(exc, (NotArchivedError, OfflineError))
                    else ConnectorError
                )
                self._failure = kind, str(exc)
                raise
            for number, row in enumerate(record["record"], 1):
                text = (
                    sampl7.lookup_smiles(record["links"][number - 1])
                    if self.table is sampl7
                    else row["SMILES"]
                )
                self._strings[number] = text
                self._buckets.setdefault(self._bucket(text), []).append(number)
            self._record = record
        return self._record

    def _bucket(self, text):
        return _letters(text) if self.table is openadmet else None

    def _candidates(self, normalized):
        if normalized not in self._index:
            matches, unchecked = [], []
            for number in self._buckets.get(self._bucket(normalized), ()):
                text = self._strings[number]
                if text not in self._graphs:
                    self._graphs[text] = normalized_smiles(text)
                if self._graphs[text] is None:
                    unchecked.append(number)
                elif self._graphs[text] == normalized:
                    matches.append(number)
            self._index[normalized] = matches, unchecked
        return self._index[normalized]

    def _match(self, text):
        from sabueso.tools.db.pubchem import get_structure_match

        if text not in self._lookups:
            client = getattr(self.client, "pubchem_client", None)
            if client is None:
                return {"smiles": text, "status": "not_queried"}
            try:
                result = get_structure_match(text, client=client)
            except (ConnectorError, RecordNotFoundError, OSError, ValueError) as exc:
                status = (
                    "not_queried"
                    if isinstance(exc, (NotArchivedError, OfflineError))
                    else "unavailable"
                )
                check = {"smiles": text, "status": status, "reason": str(exc)}
            else:
                check = {
                    k: result[k] for k in ("query", "retrieved_at", "record", "source")
                }
                check["status"] = (
                    "unavailable" if result["record"]["fault"] else "received"
                )
            self._lookups[text] = check
        return self._lookups[text]

    def select(self, graph, key, bounds):
        table = self.table
        prefix = _prefix(table, key)
        record = self._load()
        rows = record["record"]
        numbers, unchecked = self._candidates(graph["normalized_smiles"])
        scope = {
            "source": table.SOURCE,
            "release": table.RELEASE,
            "dataset_doi": table.DOI,
            "release_sha256": table.SHA256,
            "retrieved_at": record["retrieved_at"],
            "status": "partial" if unchecked else "complete",
            "cid": graph["cid"],
            "unchecked_rows": unchecked,
            "candidate_rows": numbers,
        }
        # Equal graphs only choose which public source strings to ask PubChem about.
        checks = [
            self._match(text)
            for text in dict.fromkeys(self._strings[i] for i in numbers)
        ]
        identity = {
            "rule": f"{prefix}_pubchem_identity@1",
            "card": graph,
            "checks": checks,
        }
        if bounds:
            scope["selection"] = {
                "rule": "distribution_ph@1",
                "ph_bounds": [quantity_node(x, "dimensionless") for x in bounds],
                "total_rows": len(numbers),
            }
        originals = [{"row": i, "original": rows[i - 1]} for i in numbers]
        if "release_files" in record:
            scope["release_files"] = record["release_files"]
        if "pka_retrieved_at" in record:
            scope["pka_retrieved_at"] = record["pka_retrieved_at"]
        if table is sampl7:
            for item in originals:
                item["link"] = record["links"][item["row"] - 1]
        for check in checks:
            if check["status"] != "received" or check["record"]["cids"] != [
                graph["cid"]
            ]:
                scope["unassigned"] = originals
                if check["status"] != "received":
                    scope["status"] = check["status"]
                    return [], scope, identity, f"{prefix}_identity_unchecked"
                cids = check["record"]["cids"]
                scope["status"] = (
                    "ambiguous"
                    if len(cids) > 1
                    else "conflicting"
                    if cids
                    else "unavailable"
                )
                return [], scope, identity, f"{prefix}_identity_unconfirmed"

        scope["source_rows"] = originals
        if table is not partition_distribution:
            return self._column(record, numbers, scope, identity, key)
        facts = []
        for number in numbers:
            if bounds:
                ph = rows[number - 1]["pH"].strip()
                if not ph:
                    scope["status"] = "partial"
                    scope.setdefault("unknown_ph_rows", []).append(number)
                    continue
                if not bounds[0] <= float(ph) <= bounds[1]:
                    continue
            for endpoint in table.ENDPOINTS[key]:
                facts.append(table.map_reading(record, number, endpoint))
        if bounds:
            scope["selection"]["selected_rows"] = len(facts)
            scope["selection"]["missing_ph_rows"] = len(
                scope.get("unknown_ph_rows", [])
            )
        reason = None
        if not facts and scope["status"] == "complete":
            reason = (
                "no_matching_conditions" if numbers else "partition_no_matching_graph"
            )
        return facts, scope, identity, reason

    def _column(self, record, numbers, scope, identity, key):
        column = self.table.READERS[key]
        facts, missing = [], []
        for number in numbers:
            fact = column.assertion(record, number)
            if fact is None:
                missing.append(number)
            else:
                facts.append(fact)
        reason = None
        if missing:
            scope["missing_value_rows"] = missing
            if facts:
                scope["status"] = "partial"
            else:
                reason = f"{column.family}_not_stated"
        elif not numbers and scope["status"] == "complete":
            reason = f"{column.family}_no_matching_graph"
        return facts, scope, identity, reason


def shared_readings(*, partition_client, sampl7_client, openadmet_client):
    clients = dict(
        partition_client=partition_client,
        sampl7_client=sampl7_client,
        openadmet_client=openadmet_client,
    )
    readers = {
        table: TableReadings(clients[option], table)
        for table, option in CLIENTS.items()
        if clients[option] is not None
    }
    result = {}
    for key, tables in TABLES.items():
        enabled = []
        for table in tables:
            if table not in readers:
                continue
            reader = readers[table]
            if table is sampl7 and key == "pka":
                reader = TableReadings(sampl7_client, table, base=reader)
            enabled.append(reader)
        result[key] = enabled or None
    return result


def _pka_reporting(values):
    """Index literal repetitions for display without assigning measurement identity."""
    groups = {}
    missing = []
    for index, row in enumerate(values):
        key = (row["reported_value"], row["type"], row["reference_codes"])
        group = groups.setdefault(
            key,
            {
                "reported_value": row["reported_value"],
                "type": row["type"],
                "reference_codes": row["reference_codes"],
                "rows": [],
                "item_indices": [],
            },
        )
        group["rows"].append(row["row"])
        group["item_indices"].append(index)
        if not row["reference_codes"]:
            missing.append(row["row"])
    return {
        "rule": "partition_pka_reporting@1",
        "groups": list(groups.values()),
        "missing_reference_rows": missing,
    }


def read(card, pin, *, key, cite, client=None, conditions=None):
    from .molecular_properties import PropertyAnswer, _pubchem_cid

    cid, reason = _pubchem_cid(card, pin)
    if client is None and reason in (None, "pubchem_cid_not_recorded"):
        return PropertyAnswer(status="not_queried", reason=missing_reason(key))
    if reason:
        return PropertyAnswer(
            status="conflicting"
            if reason == "pubchem_cid_conflicting"
            else "unavailable",
            reason=reason,
        )
    graph = _representation(card, cid)
    if not graph:
        prefix = _prefix(client[0].table, key)
        return PropertyAnswer(
            status="unavailable", reason=f"{prefix}_card_identity_missing"
        )
    answers = [_read_table(reader, graph, key, cite, conditions) for reader in client]
    return answers[0] if len(answers) == 1 else _combined(answers)


def _read_table(client, graph, key, cite, conditions):
    from .molecular_properties import PropertyAnswer, _citations

    table = client.table
    prefix = _prefix(table, key)
    try:
        facts, scope, identity, reason = client.select(graph, key, conditions)
    except (ConnectorError, RecordNotFoundError) as exc:
        paused = isinstance(exc, (NotArchivedError, OfflineError))
        status = "not_queried" if paused else "unavailable"
        return PropertyAnswer(
            status=status,
            reason=f"{prefix}_release_not_queried"
            if paused
            else f"{prefix}_release_unavailable",
            coverage=[{"source": table.SOURCE, "status": status, "reason": str(exc)}],
        )
    column = None if table is partition_distribution else table.READERS[key]
    values, store, support = [], {}, {}
    protocols, protocol_indices = {}, {}
    for i, fact in enumerate(facts):
        protocol = column.protocol(fact) if column and column.protocol else None
        if protocol:
            ref = protocol["id"]
            protocols[ref] = protocol
            protocol_indices.setdefault(ref, []).append(i)
        values.append(reading(fact, protocol))
        store[fact["id"]] = fact
        support[fact["id"]] = [i]
    if len(protocols) == 1:
        scope["protocol_assertion"] = next(iter(protocols.values()))
    elif protocols:
        scope["protocol_assertions"] = list(protocols.values())
    sources = []
    if cite:
        sources = _citations(store, support, f"doi:{table.DOI}@sha256:{table.SHA256}")
        for ref, protocol in protocols.items():
            sources.extend(
                _citations(
                    protocols, {ref: protocol_indices[ref]}, protocol["subject_ref"]
                )
            )
    if table is partition_distribution and key == "pka" and values:
        scope["reporting"] = _pka_reporting(values)
    status = scope["status"]
    if status == "complete":
        status = "known" if values else "not_stated"
    return PropertyAnswer(
        values if values or status == "not_stated" else None,
        sources,
        status,
        binding={f"{prefix}_identity": identity},
        coverage=[scope],
        reason=reason,
    )


def _combined(answers):
    """Keep every requested source in order, including failures and empty searches."""
    from .molecular_properties import PropertyAnswer

    values, sources, coverage, binding = [], [], [], {}
    for answer in answers:
        offset = len(values)
        values.extend(answer.value or [])
        binding.update(answer.binding or {})
        for citation in answer.sources:
            indices = tuple(offset + i for i in citation.item_indices)
            sources.append(replace(citation, item_indices=indices))
        for scope in answer.coverage:
            coverage.append(
                {
                    **scope,
                    "item_indices": list(range(offset, len(values))),
                    "lookup_reason": answer.reason,
                }
            )
    gaps = {a.status for a in answers} - {"known", "not_stated"}
    if not gaps:
        status = "known" if values else "not_stated"
    elif values or "partial" in gaps:
        status = "partial"
    else:
        status = next(
            s
            for s in ("conflicting", "ambiguous", "unavailable", "not_queried")
            if s in gaps
        )
    return PropertyAnswer(
        values if values or status == "not_stated" else None,
        sources,
        status,
        binding=binding,
        coverage=coverage,
        reason="pka_incomplete_sources" if gaps else None,
    )
