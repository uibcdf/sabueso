"""Connect reaction occurrences to independent observations of the same tested form."""

from collections import defaultdict
from copy import deepcopy
from dataclasses import replace

from sabueso.mappings.bindingdb import map_affinities

from . import reaction_participants
from .effect_properties import _citations_for, _coverage, _state
from .entities import _subject_ref
from .errors import ConnectorError
from .ligand_effects import _supported_site, _verified_chembl
from .ligand_report import _annotation_ref, _identity_links, _original
from .ligand_site_scope import equal

RULE = "reaction_ligand_links@1"
KEY = "reaction_ligand_links"


def _site_record(site):
    if site["kind"] == "annotation":
        return _annotation_ref(site["record"])
    if site["kind"] == "engagement":
        return site["record"]["molecule_ref"]
    ligand = site["ligand"] or {}
    if code := ligand.get("comp_id"):
        return "pdb.ligand:" + code
    return ligand.get("record")


def _provider_site(card, site):
    from sabueso.mappings import q_biolip, road

    provider = road if site["source"] == "ROAD" else q_biolip
    subject = _subject_ref(card)
    for key in site["source_assertion_ids"]:
        fact = _original(card, key, provider.FIELD)
        if (
            not fact
            or fact["subject_ref"] != subject
            or fact["source"]["name"] != provider.SOURCE
        ):
            return False
        accession = subject.split(":")[1]
        raw = fact["asserted_value"]
        try:
            if provider is road:
                original = road.site_value(raw, accession)
            else:
                rows = q_biolip.project([raw], q_biolip.query_for(accession))
                if len(rows) != 1 or rows[0]["accessions"] != [accession]:
                    return False
                original = dict(rows[0], row_index=fact["source_metadata"]["row_index"])
        except (ConnectorError, KeyError, TypeError, ValueError):
            return False
        if (
            not equal(original, fact["normalized_value"])
            or original["ligand"] != site["ligand"]
        ):
            return False
    return True


def _engagement(card, site):
    from .curation import curated_id

    item = site["record"]
    for key in site["source_assertion_ids"]:
        fact = card.source_assertion_store.get(key) or {}
        data = fact.get("asserted_value") or {}
        locator = ((fact.get("source_metadata") or {}).get("curation") or {}).get(
            "locator"
        )
        if (
            fact.get("field_path") != "relationships.engages"
            or fact.get("subject_ref") != _subject_ref(card)
            or key
            != curated_id(
                item["publication"],
                "relationships.engages",
                data,
                locator,
                _subject_ref(card),
            )
            or _site_record(site)
            != "inchikey:" + str((data.get("molecule") or {}).get("inchikey"))
            or data.get("residues") != item["positions"]
            or any(
                data.get(k) != item[k]
                for k in ("mechanism", "covalent_residue", "method")
            )
        ):
            return False
    return True


def _verified_site(card, site):
    if not _supported_site(card, site):
        return False
    if site["kind"] == "provider_site":
        return _provider_site(card, site)
    if site["kind"] == "engagement":
        return _engagement(card, site)
    if site["kind"] != "annotation":
        return True
    fact = _original(
        card, site["source_assertion_ids"][0], "features_positional.binding_site"
    )
    return bool(
        fact
        and fact["source"]["name"] == "UniProt"
        and fact["subject_ref"] == _subject_ref(card)
        and _annotation_ref(fact["asserted_value"]) == _site_record(site)
    )


def _verified_measurement(card, row):
    """Check the activity and the exact tested form, including measurements without actions."""
    rel = card.relationship_store.get(row["relationship_id"])
    subject = _subject_ref(card)
    if (
        row["target_assignment"] != "D"
        or not rel
        or rel["subject_ref"] != subject
        or rel["object_ref"] != row["molecule_ref"]
        or rel["predicate"] != "has_bioactivity"
    ):
        return False
    facts = [
        fact
        for key in rel["source_assertion_ids"]
        if (fact := _original(card, key, "relationships.has_bioactivity"))
    ]
    if len(facts) != 1:
        return False
    fact = facts[0]
    if row["source"] == "ChEMBL":
        return (
            any(
                r.get("target") == fact["source"]["record_id"]
                and r["source"] == "ChEMBL"
                and r["status"] == "added"
                for r in card.quality.get("enrichments", ())
            )
            and _verified_chembl(card, row, fact["id"]) is not None
        )
    native = fact["asserted_value"]
    if (
        row["source"] != "BindingDB"
        or fact["source"]["name"] != "BindingDB"
        or fact["subject_ref"] != subject
        or subject != "uniprot:" + fact["source"]["record_id"]
        or native.get("object_ref") != row["molecule_ref"]
        or not isinstance(native.get("record"), dict)
    ):
        return False
    mapped = map_affinities(
        {"record": [native["record"]]},
        fact["source"]["record_id"],
        fact["retrieved_at"],
    )
    expected = mapped["relationships"]
    # The molecular anchor may have been supplied independently by UniChem.
    return bool(
        expected
        and expected[0]["id"] == rel["id"]
        and all(
            equal(value, rel["qualifiers"].get(key))
            for key, value in expected[0]["qualifiers"].items()
            if key != "molecule_ref"
        )
    )


def _identity_index(card, deck):
    """Require original same_as support at both ends of a cross-record link."""
    links = _identity_links(deck, include_bindingdb=True)
    anchors = defaultdict(set)
    for record, facts in links.items():
        anchors[record].update(f["anchor"] for f in facts)
    # The protein glossary can veto a conflicting bridge. A bare glossary
    # alias cannot replace a missing molecular source assertion.
    for key, info in card.entity_identities.items():
        if key.startswith("inchikey:"):
            for record in info["records"]:
                if record in links:
                    anchors[record].add(key)
    return links, anchors


def _observations(report, sites):
    records = defaultdict(lambda: {"binding_sites": [], "ligand_measurements": []})
    for site in sites:
        record = _site_record(site)
        if record:
            records[record]["binding_sites"].append(site)
    for group in report["items"]:
        for row in group["measurements"]:
            if row["source"] in {"ChEMBL", "BindingDB"}:
                records[row["molecule_ref"]]["ligand_measurements"].append(row)
    return records


def _site(site, record, basis):
    # The site reader may also carry parent-group or other ligand context.
    # Keep the original site, without attaching an assay to its residues.
    return dict(
        {
            k: v
            for k, v in site.items()
            if k
            not in {
                "identity",
                "ligand_records",
                "ligand_measurements",
                "measurement_scope",
            }
        },
        ligand_ref=record,
        link_basis=basis,
    )


def _status(rows, problems, kind, coverage):
    if "conflicting_identity" in problems.values():
        return "partial" if rows else "conflicting_identity"
    if "unverified_" + kind in problems.values():
        return "partial" if rows else "unverified"
    if rows:
        return "linked"
    states = {
        r["state"]
        for r in coverage
        if (r["area"] == "relationships.has_bioactivity") == (kind == "measurement")
    }
    for status in ("conflicting", "partial", "unavailable"):
        if status in states:
            return status
    return "not_linked" if states & {"known", "not_stated"} else "not_queried"


def _match(card, ref, observations, links, anchors, coverage):
    linked = {"binding_sites": [], "ligand_measurements": []}
    support = []
    problems = {}
    if ref:
        for record in sorted({ref, *observations}):
            if record != ref and not anchors[ref].intersection(anchors[record]):
                continue
            if links.get(record):
                support.append(
                    {
                        "record": record,
                        "deck_links": links[record],
                        "anchors": sorted(anchors[record]),
                    }
                )
            if len(anchors[ref]) > 1 or len(anchors[record]) > 1:
                problems[record] = "conflicting_identity"
                continue
            if record not in observations:
                continue
            basis = "same_chebi_record" if record == ref else "same_standard_inchikey"
            for site in observations[record]["binding_sites"]:
                if _verified_site(card, site):
                    linked["binding_sites"].append(_site(site, record, basis))
                else:
                    problems[record] = "unverified_site"
            for row in observations[record]["ligand_measurements"]:
                if _verified_measurement(card, row):
                    linked["ligand_measurements"].append(dict(row, link_basis=basis))
                else:
                    problems[record] = "unverified_measurement"
    status = (
        "no_molecule_ref"
        if not ref
        else "conflicting"
        if "conflicting_identity" in problems.values()
        else "partial"
        if problems
        else "linked"
        if any(linked.values())
        else "not_linked"
    )
    return dict(
        **linked,
        link_rule=RULE,
        identity={"status": status, "support": support, "problems": problems},
        site_status=_status(linked["binding_sites"], problems, "site", coverage)
        if ref
        else "no_molecule_ref",
        measurement_status=_status(
            linked["ligand_measurements"], problems, "measurement", coverage
        )
        if ref
        else "no_molecule_ref",
        link_scope="ligand_only" if any(linked.values()) else None,
    )


def read(card, pin, readings, *, cite):
    """Preserve participant order, directional contexts and unmatched occurrences."""
    parts = reaction_participants.read(card, pin, cite=False)
    if not parts.value:
        return replace(parts, selection_rule=RULE)
    report = readings.report(card, pin, KEY)
    observations = _observations(report, readings.sites(card, pin, report))
    related = [
        r
        for r in _coverage(report, KEY)
        if r["area"] != "relationships.has_bioactivity"
        or r["source"] in {"ChEMBL", "BindingDB"}
    ]
    links, anchors = _identity_index(card, readings.deck)
    for record in observations:
        if record.startswith("inchikey:"):
            anchors[record].add(record)
    matched = {}
    rows = []
    for part in parts.value:
        ref = part["molecule_ref"]
        if ref not in matched:
            matched[ref] = _match(card, ref, observations, links, anchors, related)
        rows.append(dict(part, **deepcopy(matched[ref])))
    coverage = parts.coverage + related
    status = _state(card, report, KEY, rows, coverage)
    states = {r["identity"]["status"] for r in rows}
    if "conflicting" in states:
        status = "conflicting"
    elif status == "known" and ("partial" in states or parts.status == "partial"):
        status = "partial"
    return replace(
        parts,
        value=rows,
        coverage=coverage,
        status=status,
        selection_rule=RULE,
        sources=_citations_for(card, pin, readings.deck, KEY, rows, report)
        if cite
        else [],
    )
