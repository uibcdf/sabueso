"""Group verified ligand observations without transferring evidence between experiments."""

from collections import defaultdict
from dataclasses import replace

from sabueso.mappings.sabio_compounds import participant_ref

from . import binding_sites, deposited_measurements, ligand_effects
from .effect_properties import (
    _citations_for,
    _coverage,
    _site_support,
    _state,
    read_effect,
)
from .ligand_observations import (
    _identity_index,
    _site,
    _verified_measurement,
    _verified_site,
)
from .ligand_report import ENDPOINT_GROUPS
from .molecular_properties import PropertyAnswer

KEY = "ligand_profiles"
RULE = "protein_ligand_profiles@1"
PARTICIPANT_RULE = "protein_ligand_profiles@2"
KINETICS = "kinetic_participants"
ASSAYS = "ligand_measurements"
SITES = "binding_sites"
ROLES = "ligand_effects"
DEPOSITS = "deposited_ligand_measurements"
CLAIMS = "site_effects"
FIELDS = (SITES, ASSAYS, ROLES, DEPOSITS, CLAIMS)


def _kinetics(records, report, gaps):
    """One occurrence per native participant, including those without constants."""
    gaps["unidentified_participants"] = 0
    for entry in report["enzyme_kinetics"]:
        if entry["record_status"] != "verified":
            continue
        for index, item in enumerate(entry["reaction"]["participants"]):
            if item["role"] == "Catalyst":
                continue
            ref = participant_ref(item)
            if not ref:
                gaps["unidentified_participants"] += 1
                continue
            context = ligand_effects.participant_context(entry, index)
            records[ref][KINETICS].append(
                dict(
                    **context,
                    **item,
                    source="SABIO-RK",
                    ligand_ref=ref,
                    entry_id=entry["entry_id"],
                    participant_index=index,
                    measurement_status="linked"
                    if context["measurements"]
                    else "no_linked_constant",
                    source_assertion_ids=entry["source_assertion_ids"],
                )
            )


def _observations(card, report, sites, gaps):
    """Index each observation once, against its own native record."""
    records = defaultdict(lambda: defaultdict(list))
    verified = set()
    for site in binding_sites.reported_sites(card, report, sites):
        if site["site"] != "binding":
            continue
        ref = site["site_ligand_ref"]
        if site["support_status"] != "supported" or (
            site["kind"] == "annotation" and ref and not _verified_site(card, site)
        ):
            gaps["unverified_sites"] += 1
        elif not ref:
            gaps["unidentified_sites"] += 1
        else:
            records[ref][SITES].append(_site(site, ref, "source_record"))

    for group in report["items"]:
        for measurement in group["measurements"]:
            if measurement["source"] not in {"ChEMBL", "BindingDB"}:
                continue
            key = measurement["relationship_id"]
            if not _verified_measurement(card, measurement):
                gaps["unverified_relationship_ids"].append(key)
                continue
            verified.add(key)
            records[measurement["molecule_ref"]][ASSAYS].append(measurement)

    # Never inherit the broader glossary's grouping or its list of sites.
    for effect in ligand_effects.read(card, report, []):
        if effect["source"] == "ChEMBL":
            if (
                effect["relationship_id"] not in verified
                or effect["measurement_status"] != "linked"
            ):
                continue
            ref = effect["molecule_ref"]
        elif effect["compound_id"]:
            namespace = {"BRENDA": "brenda", "SABIO-RK": "sabio_rk"}[effect["source"]]
            ref = f"{namespace}.compound:{effect['compound_id']}"
        else:
            gaps["unidentified_roles"] += 1
            continue
        record = {
            k: v
            for k, v in effect.items()
            if k
            not in {
                "identity",
                "site_scope",
                "site_status",
                "binding_sites",
                "ligand_ref",
            }
        }
        records[ref][ROLES].append(dict(record, ligand_ref=ref))

    return records


def _deposited(records, deposits, claims, gaps):
    """Remember which original indices are safe to credit to a profile."""
    accepted = {DEPOSITS: {}, CLAIMS: {}}
    for index, row in enumerate(deposits.value or ()):
        if row["contact_status"] == "unverified_component":
            gaps["unverified_components"].append(
                (row["structure_ref"], row["source_index"])
            )
        else:
            records[row["ligand_ref"]][DEPOSITS].append(row)
            accepted[DEPOSITS][index] = row["ligand_ref"]
    for index, row in enumerate(claims.value or ()):
        if row["effects"]:
            records[row["ligand_ref"]][CLAIMS].append(row)
            accepted[CLAIMS][index] = row["ligand_ref"]
        elif "claim" in row:
            gaps["unresolved_claims"] += 1
    return accepted


def _groups(card, deck, records, fields):
    """One group per unique source-backed anchor, otherwise one per source record."""
    links, anchors = _identity_index(card, deck)
    groups = defaultdict(list)
    for ref in sorted(records):
        if ref.startswith("inchikey:"):
            anchors[ref].add(ref)
        key = next(iter(anchors[ref])) if len(anchors[ref]) == 1 else ref
        groups[key].append(ref)
    for key, refs in sorted(groups.items()):
        keys = sorted(set().union(*(anchors[r] for r in refs)))
        identity = {
            "status": "conflicting"
            if len(keys) > 1
            else "anchored"
            if keys
            else "source_record",
            "anchors": keys,
            "support": [
                {"record": r, "deck_links": links[r]} for r in refs if links.get(r)
            ],
        }
        yield dict(
            ligand_ref=key,
            records=refs,
            identity=identity,
            **{
                field: [v for ref in refs for v in records[ref][field]]
                for field in fields
            },
        )


def _names(card, row):
    names = [(s["ligand"] or {}).get("name") for s in row[SITES]]
    names.extend(e.get("name") for e in row[ROLES])
    names.extend(e.get("name") for e in row.get(KINETICS, ()))
    for item in row[ASSAYS]:
        rel = card.relationship_store.get(item["relationship_id"])
        names.append(rel["qualifiers"].get("molecule_name"))
    return sorted({name for name in names if name})


def _missing(states):
    for state in ("conflicting", "partial", "unavailable", "unverified"):
        if state in states:
            return state
    if not states.intersection({"known", "not_stated"}):
        return "not_queried"
    return "not_stated"


def _status(row, field, missing, comparable):
    """An empty section only describes the supported and comparable scope."""
    if row[field]:
        return "reported"
    if missing != "not_stated" or comparable is None:
        return missing
    if row["identity"]["status"] == "conflicting":
        return "conflicting_identity"
    if row["identity"]["status"] != "anchored" or not comparable:
        return "unresolved_identity"
    return "not_linked"


def _claims_status(row, claims, gaps):
    if row[CLAIMS]:
        return "curated"
    # A missing bridge in one passage cannot change an unrelated ligand.
    if gaps["unresolved_claims"] and any(
        "claim" in item and set(row["records"]).intersection(item["claim"]["about"])
        for item in claims.value
    ):
        return "unresolved"
    if any(s["kind"] == "instance" for s in row[SITES]):
        return "not_curated"
    if claims.status in {"not_queried", "unavailable", "conflicting"}:
        return claims.status
    return "no_linked_instance"


def _summarize(card, rows, records, report, deposits, claims, gaps):
    states = {
        SITES: {c["state"] for c in _coverage(report, SITES)},
        ASSAYS: {
            c["state"]
            for c in _coverage(report, ASSAYS)
            if c["source"] in {"ChEMBL", "BindingDB"}
        },
        ROLES: {c["state"] for c in _coverage(report, "inhibitors")},
        DEPOSITS: {deposits.status},
    }
    if gaps["unverified_sites"]:
        states[SITES].add("unverified")
    if "unidentified_participants" in gaps:
        states[KINETICS] = {report["status"]["enzyme_kinetics"]}
        if gaps["unidentified_participants"]:
            states[KINETICS].add("partial")
    if gaps["unverified_relationship_ids"]:
        states[ASSAYS].add("unverified")
    if ligand_effects.has_unsupported_action(report):
        states[ROLES].add("unverified")
    states[ROLES].update(report["status"].values())
    anchors = {
        r
        for row in rows
        if row["identity"]["status"] == "anchored"
        for r in row["records"]
    }
    # Check the other side of each comparison once for the whole inventory.
    scope = {}
    for field, values in states.items():
        refs = {r for r in records if records[r][field]}
        comparable = refs <= anchors if refs else None
        if not refs and (
            (field == SITES and gaps["unidentified_sites"])
            or (field == ROLES and gaps["unidentified_roles"])
        ):
            comparable = False
        scope[field] = (_missing(values), comparable)
    for row in rows:
        row["names"] = _names(card, row)
        row["link_scope"] = "ligand_only"
        row["binding_affinities"] = [
            m for m in row[ASSAYS] if m["type"] in ENDPOINT_GROUPS["affinity"]
        ]
        status = {k: _status(row, k, *context) for k, context in scope.items()}
        status["binding_affinities"] = (
            "reported"
            if row["binding_affinities"]
            else scope[ASSAYS][0]
            if row[ASSAYS]
            else status[ASSAYS]
        )
        status[CLAIMS] = _claims_status(row, claims, gaps)
        row["status"] = status


def _sources(card, pin, deck, rows, report, deposits, claims, accepted):
    """Remap independent readers' citations, preserving locators and capture pins."""
    base = []
    for row in rows:
        ids = [k for site in row[SITES] for k in _site_support(site)]
        for item in row[ASSAYS] + row[ROLES] + row.get(KINETICS, []):
            ids.extend(item["source_assertion_ids"])
        base.append(
            dict(
                identity=row["identity"], source_assertion_ids=list(dict.fromkeys(ids))
            )
        )
    sources = _citations_for(card, pin, deck, KEY, base, report)
    citations = {(s.capture_ref, s.assertion_id): s for s in sources}
    targets = {ref: i for i, row in enumerate(rows) for ref in row["records"]}
    for field, answer in ((CLAIMS, claims), (DEPOSITS, deposits)):
        indices = {i: targets[ref] for i, ref in accepted[field].items()}
        for citation in answer.sources:
            selected = {indices[j] for j in citation.item_indices if j in indices}
            if not selected and (field == CLAIMS or citation.item_indices):
                continue
            key = (citation.capture_ref, citation.assertion_id)
            if field == DEPOSITS:
                # One assertion can support contacts of several components
                # but relay an endpoint for only one of them.
                key += (field,)
            elif key in citations:
                selected.update(citations[key].item_indices)
            citations[key] = replace(citation, item_indices=tuple(sorted(selected)))
    return list(citations.values())


def read(card, pin, readings, *, cite):
    report = readings.report(card, pin, KEY)
    sites = readings.sites(card, pin, report)
    deposits = deposited_measurements.read(card, pin, cite=cite)
    claims = read_effect(card, pin, CLAIMS, readings=readings, cite=cite)
    gaps = dict(
        unidentified_sites=0,
        unidentified_roles=0,
        unverified_sites=0,
        unverified_relationship_ids=[],
        unverified_components=[],
        unresolved_claims=0,
    )
    records = _observations(card, report, sites, gaps)
    kinetics = report["status"]["enzyme_kinetics"] != "not_queried"
    if kinetics:
        _kinetics(records, report, gaps)
    accepted = _deposited(records, deposits, claims, gaps)
    rows = list(
        _groups(
            card, readings.deck, records, (*FIELDS, KINETICS) if kinetics else FIELDS
        )
    )
    coverage = [
        c
        for c in report["coverage"]
        if c["area"]
        not in {"features_positional.active_site", "features_positional.family_site"}
        and (
            c["area"] != "relationships.has_bioactivity"
            or c["source"] in {"ChEMBL", "BindingDB"}
        )
    ]
    _summarize(card, rows, records, report, deposits, claims, gaps)
    status = _state(card, report, KEY, rows, coverage)
    conflicts = [
        r["ligand_ref"] for r in rows if r["identity"]["status"] == "conflicting"
    ]
    reason = None
    if conflicts or status == "conflicting":
        status = "conflicting"
        if conflicts:
            reason = "conflicting_ligand_identities"
    elif (
        gaps["unverified_sites"]
        or gaps["unverified_relationship_ids"]
        or gaps["unverified_components"]
    ):
        status, reason = (
            ("partial" if rows else "unavailable"),
            "unverified_ligand_observations",
        )
    elif gaps["unresolved_claims"] or any(
        s in {"partial", "unavailable"} for s in (claims.status, deposits.status)
    ):
        status = "partial" if rows else "unavailable"
    elif any("unresolved_identity" in row["status"].values() for row in rows):
        status, reason = "partial", "unresolved_ligand_profiles"
    elif gaps.get("unidentified_participants"):
        status = "partial" if rows else "unavailable"
    elif rows and (gaps["unidentified_sites"] or gaps["unidentified_roles"]):
        status = "partial"
    elif not rows and gaps["unidentified_sites"]:
        reason = "binding_annotations_without_ligand_identity"
    return PropertyAnswer(
        rows if rows or status == "not_stated" else None,
        _sources(card, pin, readings.deck, rows, report, deposits, claims, accepted)
        if cite
        else [],
        status=status,
        reason=reason,
        selection_rule=PARTICIPANT_RULE if kinetics else RULE,
        coverage=coverage + deposits.coverage,
        binding={
            "ligand_deck_snapshot": report["ligand_deck_snapshot"],
            "pdb_entry_scope": readings.pdb_inventory(card, pin) if cite else None,
            "gaps": gaps,
            "conflicting_refs": conflicts,
            "target_selection_rule": report["target_selection"]["rule"],
            "measurement_identity_rule": report["measurement_identity"]["rule"],
        },
    )
