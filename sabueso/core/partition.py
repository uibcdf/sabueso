"""Query-local experimental octanol/water readings and their identity checks."""

from sabueso.mappings import partition_distribution as table

from .compound_recognition import (
    _pubchem_field,
    normalized_smiles,
    pubchem_representation,
)
from .errors import ConnectorError, NotArchivedError, OfflineError, RecordNotFoundError
from .quantities import quantity_node, to_quantity
from .source_assertion_store import generate_source_assertion_id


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


class PartitionReadings:
    """Share the release and independent public structure checks within one query."""

    def __init__(self, client):
        self.client = client
        self._record = None
        self._failure = None
        self._index = {}
        self._unchecked = []
        self._lookups = {}

    def _load(self):
        from sabueso.tools.db.partition_distribution import get_records

        if self._failure:
            kind, message = self._failure
            raise kind(message)
        if self._record is None:
            try:
                record = get_records(client=self.client)
            except (ConnectorError, RecordNotFoundError) as exc:
                kind = (
                    type(exc)
                    if isinstance(exc, (NotArchivedError, OfflineError))
                    else ConnectorError
                )
                self._failure = kind, str(exc)
                raise
            graphs = {}
            for number, row in enumerate(record["record"], 1):
                text = row["SMILES"]
                if text not in graphs:
                    graphs[text] = normalized_smiles(text)
                if graphs[text] is None:
                    self._unchecked.append(number)
                else:
                    self._index.setdefault(graphs[text], []).append(number)
            self._record = record
        return self._record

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

    def select(self, graph, endpoints, bounds):
        record = self._load()
        rows = record["record"]
        numbers = self._index.get(graph["normalized_smiles"], [])
        scope = {
            "source": table.SOURCE,
            "release": table.RELEASE,
            "dataset_doi": table.DOI,
            "release_sha256": table.SHA256,
            "retrieved_at": record["retrieved_at"],
            "status": "partial" if self._unchecked else "complete",
            "cid": graph["cid"],
            "unchecked_rows": self._unchecked,
            "candidate_rows": numbers,
        }
        # Equal graphs only choose which public source strings to ask PubChem about.
        checks = [
            self._match(text)
            for text in dict.fromkeys(rows[i - 1]["SMILES"] for i in numbers)
        ]
        identity = {
            "rule": "partition_pubchem_identity@1",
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
        for check in checks:
            if check["status"] != "received" or check["record"]["cids"] != [
                graph["cid"]
            ]:
                scope["unassigned"] = originals
                if check["status"] != "received":
                    scope["status"] = check["status"]
                    return [], scope, identity, "partition_identity_unchecked"
                cids = check["record"]["cids"]
                scope["status"] = (
                    "ambiguous"
                    if len(cids) > 1
                    else "conflicting"
                    if cids
                    else "unavailable"
                )
                return [], scope, identity, "partition_identity_unconfirmed"

        scope["source_rows"] = originals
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
            for endpoint in endpoints:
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


def shared_readings(client):
    return PartitionReadings(client) if client is not None else None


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
    from .molecular_properties import PropertyAnswer, _citations, _pubchem_cid

    cid, reason = _pubchem_cid(card, pin)
    if client is None and reason in (None, "pubchem_cid_not_recorded"):
        return PropertyAnswer(status="not_queried", reason="partition_not_configured")
    if reason:
        return PropertyAnswer(
            status="conflicting"
            if reason == "pubchem_cid_conflicting"
            else "unavailable",
            reason=reason,
        )
    graph = _representation(card, cid)
    if not graph:
        return PropertyAnswer(
            status="unavailable", reason="partition_card_identity_missing"
        )
    try:
        facts, scope, identity, reason = client.select(
            graph, table.ENDPOINTS[key], conditions
        )
    except (ConnectorError, RecordNotFoundError) as exc:
        paused = isinstance(exc, (NotArchivedError, OfflineError))
        status = "not_queried" if paused else "unavailable"
        return PropertyAnswer(
            status=status,
            reason="partition_release_not_queried"
            if paused
            else "partition_release_unavailable",
            coverage=[{"source": table.SOURCE, "status": status, "reason": str(exc)}],
        )
    values, store, support = [], {}, {}
    for i, fact in enumerate(facts):
        item = dict(fact["asserted_value"])
        for name in ("value", "ph"):
            if item.get(name) is not None:
                item[name] = to_quantity(item[name])
        values.append(item)
        store[fact["id"]] = fact
        support[fact["id"]] = [i]
    if key == "pka" and values:
        scope["reporting"] = _pka_reporting(values)
    status = scope["status"]
    if status == "complete":
        status = "known" if values else "not_stated"
    return PropertyAnswer(
        values if values or status == "not_stated" else None,
        _citations(store, support, f"doi:{table.DOI}@sha256:{table.SHA256}")
        if cite
        else [],
        status,
        binding={"partition_identity": identity},
        coverage=[scope],
        reason=reason,
    )
