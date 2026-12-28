"""Check SABIO-RK under the HITS terms for internal non-commercial research.

Use an existing local archive for replay. --record creates a new one.
--compounds checks the six reviewed participant IDs and four cited PubChem CIDs.
It also reviews the nine ChEBI references for 20046 in a separate batch.
Participant controls include PMID 12641463 and PMID 1128275.
Review https://sabiork.h-its.org/ui/terms before use. Cite SABIO-RK and
the original publications. The repository contains no provider responses.
Specific activity control: Orosz et al., Blood 98 (2001), Table 1, p. 3108.
https://doi.org/10.1182/blood.V98.10.3106 and https://doi.org/10.1093/nar/gkag1118
"""

import argparse
import json
import socket
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.mappings.chebi import matches_accession
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import chebi, clinvar, rcsb, sabio_rk


def collect():
    return {key: sabio_rk.get_kinetics(key) for key in ("P52270", "P60174", "P00001")}


def verify_numbering(card):
    """Use the separate public ClinVar VCV fixture. Leave the kinetic Card unchanged."""
    enriched = card.enrich(
        clinvar_records="VCV000012470.2",
        clinvar_client=clinvar.FixtureClinVarClient("temp_data"),
    )
    answer = enriched.get(catalytic_comparisons=True, output="both")
    reopened = Card.from_dict(enriched.to_dict()).proteins.catalytic_comparisons(
        output="both"
    )
    (pair,) = answer.value
    link = pair["variant_correspondence"]
    if (
        reopened != answer
        or link["status"] != "linked"
        or link["reported_change"] != "F240L"
        or link["canonical_change"] != "F241L"
        or link["positions"] != [241]
        or link["feature_id"] != "VAR_007541"
        or link["expression_conflicts"] != ["P60174:p.Phe278Leu"]
        or {c.name for c in answer.sources}
        != {"UniProt", "ClinVar VCV", "Literature", "SABIO-RK"}
        or len(answer.sources) != 8
        or any(
            c.item_indices != (0,) or c.capture_ref != enriched.pinned_ref()
            for c in answer.sources
        )
        or enriched.prune(clinvar_records="VCV000012470.2").pinned_ref()
        != card.pinned_ref()
    ):
        raise ValueError("Review the independent VCV and UniProt feature references.")
    return {
        k: link[k]
        for k in ("rule", "vcv", "feature_id", "reported_change", "canonical_change")
    }


def verify_specific_activity(card):
    """Verify the published comparison only on the two reviewed native records."""
    source_ids = {
        26956: "SA_SABIO-RK_26956_eab873f876079d43",
        26957: "SA_SABIO-RK_26957_ebc1a810f287ae8c",
    }
    if card.get(catalytic_comparisons=True, output="both").reason != "no_explicit_pair":
        raise ValueError("An uncurated Card must not infer the published comparison.")
    experiments = card.proteins.kinetic_participants()
    matched = [r for r in experiments if r["entry_id"] in source_ids]
    if len(matched) != 2 or any(
        r["record_status"] != "verified"
        or r["source_assertion_ids"] != [source_ids[r["entry_id"]]]
        for r in matched
    ):
        raise ValueError(
            "Review the original P60174 entries before applying the Table 1 control."
        )
    local = Card.from_dict(card.to_dict())
    claim = local.add_catalytic_comparison(
        reference_parameter=(26956, 0),
        variant_parameter=(26957, 0),
        text="Recombinant Phe240Leu TPI retained 30% of wild-type specific activity.",
        publication="pubmed:11698297",
        curator="Sabueso qualification",
        locator="Table 1, page 3108, wTPI and mTPI rows, specific activity column",
    )
    answer = local.proteins.catalytic_comparisons(output="both")
    reopened = Card.from_dict(local.to_dict()).get(
        catalytic_comparisons=True, output="both"
    )
    if (
        reopened != answer
        or answer.status != "known"
        or answer.selection_rule != "curated_catalytic_comparison@2"
        or len(answer.sources) != 3
        or {c.assertion_id for c in answer.sources}
        != {*source_ids.values(), claim["source_assertion_id"]}
        or any(
            c.item_indices != (0,) or c.capture_ref != local.pinned_ref()
            for c in answer.sources
        )
    ):
        raise ValueError("Review the support for the reopened comparison.")
    (row,) = answer.value
    (pair,) = Card.from_dict(local.to_dict()).enzyme_activity_table(
        category="comparison"
    )
    if (
        pair["reference_value"] != row["reference"]["parameter"]["start"]
        or pair["variant_value"] != row["variant"]["parameter"]["start"]
        or pair["claim_id"] != claim["source_assertion_id"]
        or pair["effect_scope"] != "whole_construct"
    ):
        raise ValueError(
            "Review the comparison and citation in the enzyme activity table."
        )
    # The published activity column concerns recombinant proteins. The adjacent
    # microtubule experiment has its own incubation footnote.
    for role, expected in (("reference", 8000), ("variant", 2400)):
        side = row[role]
        parameter = side["parameter"]
        if (
            side["construct"]["recombinant"] is not True
            or parameter["type"] != "specific enz. activity"
            or parameter["comment"] != "purified enzyme"
            or parameter["start"].to("enzyme_unit/milligram").magnitude != expected
            or parameter["end"] is not None
        ):
            raise ValueError("Review Table 1 for the recombinant specific activities.")
    return {
        "variant_correspondence": verify_numbering(local),
        "publication": row["claim"]["publication"],
        "locator": row["claim"]["locator"],
        "rule": answer.selection_rule,
        "assertion_ids": row["source_assertion_ids"],
    }


def verify_activity(card, experiments, expected_ki):
    """Compare the combined table with each independently supported constant."""
    reading = card.proteins.enzyme_activity(output="both")
    rows = sab.enzyme_activity_table(reading)
    constants = {
        (key, p["index"]): p
        for key, entry in experiments.items()
        for p in entry["parameters"]
        if p["role"] == "Constant"
    }
    observed = [r for r in rows if r["parameter_index"] is not None]
    if (
        any(r["category"] == "comparison" for r in rows)
        or {r["entry_id"] for r in observed if r["category"] == "inhibitor"}
        != expected_ki
        or len(observed) != len(constants)
        or {(r["entry_id"], r["parameter_index"]) for r in observed} != set(constants)
    ):
        raise ValueError(
            "Review kinetic constants and inhibitor assignments across activity rows."
        )
    for row in observed:
        entry = experiments[row["entry_id"]]
        parameter = constants[row["entry_id"], row["parameter_index"]]
        if (
            row["value"] != parameter["start"]
            or row["endpoint"] != parameter["type"]
            or row["temperature"] != entry["conditions"]["temperature"]["start"]
            or row["composition"] != entry["construct"]["composition"]
            or row["source_assertion_ids"] != entry["source_assertion_ids"][0]
        ):
            raise ValueError(
                "The activity table changed an original measurement or context."
            )


def _protein(accession):
    return sab.get_card(
        accession,
        sabio_rk=True,
        terms="non_commercial",
        resolver=EntityResolver(FixtureUniProtClient()),
    )


def _compounds(card, *, human):
    numbers = (27, 28, 34, 1296, 1350, 20046) if human else (27, 28)
    return sab.ligand_deck(
        card, ligand_refs=[f"sabio_rk.compound:{n}" for n in numbers], pubchem=True
    )


def review_chebi(archive, *, record):
    """Compare the depicted structure only. Do not assign the assay's charge state."""
    with archive.replaying():
        compound = sabio_rk.get_compound("20046")["record"]
    ids = sorted(
        {
            "CHEBI:" + item["ext_id"]
            for item in compound["external_links"]
            if item["ext_name"] == "chebi"
        }
    )
    if ids != sorted(
        "CHEBI:" + str(n)
        for n in (22629, 18231, 29125, 48600, 48597, 2844, 2843, 22631, 13856)
    ):
        raise ValueError("Review changed ChEBI accessions before querying.")
    with archive.recording() if record else archive.replaying():
        data = chebi.get_compounds(ids)["record"]
    if data["missing"] or sorted(data["compounds"]) != ids:
        raise ValueError("Incomplete ChEBI response.")
    (inchi,) = compound["inchi"]
    primary = {}
    for asked, entry in data["compounds"].items():
        if not matches_accession(asked, entry):
            raise ValueError("Unconfirmed ChEBI primary or secondary ID.")
        row = entry["data"]
        key = row["chebi_accession"]
        structure = row["default_structure"] or {}
        descriptors = (
            structure.get("standard_inchi"),
            structure.get("standard_inchi_key"),
        )
        if primary.setdefault(key, descriptors) != descriptors:
            raise ValueError("Inconsistent ChEBI descriptors through a secondary ID.")
    comparison = {
        key: "missing" if not value else "same" if value == inchi else "different"
        for key, (value, _) in primary.items()
    }
    if comparison != {
        "CHEBI:18231": "same",
        "CHEBI:22629": "missing",
        "CHEBI:29125": "different",
        "CHEBI:48597": "different",
        "CHEBI:48600": "different",
    }:
        raise ValueError(
            "Review the source descriptors before interpreting the comparison."
        )
    return comparison


def _check_profile_table(answer, experiments, human):
    """Check native indices and scopes, including occurrences without a constant."""
    rows = sab.ligand_profile_table(answer, category="kinetics")
    expected = {}
    for entry_id, entry in experiments.items():
        for i, participant in enumerate(entry["reaction"]["participants"]):
            if participant["role"] == "Catalyst":
                continue
            constants = [
                p
                for p in entry["parameters"]
                if p["participant_index"] == i and p["role"] == "Constant"
            ]
            for p in constants or [{}]:
                expected[entry_id, i, p.get("index")] = (
                    participant["role"],
                    p.get("type"),
                    p.get("start"),
                    entry["source_assertion_ids"][0],
                )
    actual = {
        (r["entry_id"], r["participant_index"], r["parameter_index"]): (
            r["role"],
            r["endpoint"],
            r["value"],
            r["source_assertion_ids"],
        )
        for r in rows
    }
    if (
        len(actual) != len(rows)
        or actual != expected
        or sab.ligand_profile_table(answer, endpoint="affinity")
    ):
        raise ValueError("Review profile table assignments and observation counts.")
    if human:
        unresolved = sab.ligand_profile_table(
            answer, ligand_ref="sabio_rk.compound:20046", endpoint="Ki"
        )
        if not unresolved or any(
            r["identity_status"] != "source_record" for r in unresolved
        ):
            raise ValueError("Review the native scope of the unresolved inhibitor.")
    else:
        for construct, composition, entry_id in (
            ("Wildtype", "single_accession", 3497),
            ("Wildtype", "mixed_complex", 3499),
            ("Mutant", "single_accession", 3500),
        ):
            selected = sab.ligand_profile_table(
                answer,
                ligand_ref="sabio_rk.compound:27",
                endpoint="Km",
                construct=construct,
                composition=composition,
            )
            if [r["entry_id"] for r in selected] != [entry_id]:
                raise ValueError("Review construct and composition selection.")
    return len(rows)


def verify_compounds(card, *, human):
    """Check source scope, assignments, citations and reopened molecular support."""
    deck = _compounds(card, human=human)
    replay = Deck([Card.from_dict(row) for row in deck.to_list()], meta=deck.meta)
    answer = card.proteins.ligand_profiles(ligand_deck=deck, output="both")
    if (
        deck.snapshot_id() != replay.snapshot_id()
        or answer != card.get(ligand_profiles=True, ligand_deck=replay, output="both")
        or answer.selection_rule != "protein_ligand_profiles@2"
        or any(r["network_attempts"] for r in deck.acquisition_trace["records"])
        or {s.name for s in answer.sources} != {"PubChem", "SABIO-RK"}
        or any(
            "SABIO-RK" not in m.terms("redistribution")["restricted"]
            for m in deck.cards
        )
    ):
        raise ValueError("Review compound replay, terms and source citations.")
    unresolved = [
        r["records"] for r in answer.value if r["identity"]["status"] != "anchored"
    ]
    expected = [["sabio_rk.compound:20046"]] if human else []
    if (
        len(deck.cards) != (5 if human else 2)
        or unresolved != expected
        or [[r["ref"]] for r in deck.meta["unanchored"]] != expected
    ):
        raise ValueError(
            "Review chemical identity support for each kinetic participant."
        )
    experiments = {e["entry_id"]: e for e in card.proteins.kinetic_participants()}
    counts = Counter()
    occurrences = set()
    for profile in answer.value:
        if profile["binding_affinities"] or profile["ligand_measurements"]:
            raise ValueError("A kinetic constant entered the direct assay list.")
        for row in profile["kinetic_participants"]:
            entry = experiments[row["entry_id"]]
            index = row["participant_index"]
            occurrence = (row["entry_id"], index)
            participant = entry["reaction"]["participants"][index]
            expected_values = {
                p["index"]: p["start"]
                for p in entry["parameters"]
                if p["participant_index"] == index and p["role"] == "Constant"
            }
            if (
                occurrence in occurrences
                or row["construct"] != entry["construct"]
                or row["source_assertion_ids"] != entry["source_assertion_ids"]
                or row["role"] != participant["role"]
                or row["ligand_ref"]
                != f"sabio_rk.compound:{participant['compound_id']}"
                or row["ligand_ref"] not in profile["records"]
                or {m["index"]: m["value"] for m in row["measurements"]}
                != expected_values
            ):
                raise ValueError("Review the native experiment for a linked constant.")
            occurrences.add(occurrence)
            counts.update(m["type"] for m in row["measurements"])
    if len(occurrences) != (60 if human else 6) or counts != (
        {"Km": 22, "kcat/Km": 2, "Ki": 4} if human else {"Km": 3}
    ):
        raise ValueError("Review participant and kinetic constant coverage.")
    return {
        "snapshot": deck.snapshot_id(),
        "anchored": len(deck.cards),
        "unresolved": unresolved,
        "occurrences": len(occurrences),
        "constants": counts,
        "kinetic_rows": _check_profile_table(answer, experiments, human),
    }


def verify(archive, compounds=False):
    with archive.replaying():
        results = collect()
        card = _protein("P52270")
        human = _protein("P60174")
        checks = {}
        if compounds:
            checks = {
                "P52270": verify_compounds(card, human=False),
                "P60174": verify_compounds(human, human=True),
            }
        repeated = sab.get(
            "1TCD",
            selection=[0, 1],
            enzyme_kinetics=True,
            uniprot_client=FixtureUniProtClient(),
            rcsb_client=rcsb.FixtureRCSBClient(
                Path("temp_data/rcsb_structural_context")
            ),
        )
    answer = card.get(enzyme_kinetics=True, output="both")
    if answer.status != "known" or repeated != [answer.value] * 2:
        raise ValueError("Check the two protein copies and the accession query.")
    controls = [
        (e["entry_id"], e["construct"]["composition"], e["construct"]["variant"])
        for e in answer.value
    ]
    if controls != [
        (3497, "single_accession", "Wildtype"),
        (3499, "mixed_complex", "Wildtype"),
        (3500, "single_accession", "Mutant"),
    ]:
        raise ValueError("Review the three experimental constructs.")
    for e in answer.value:
        if e["pubmed_id"] != "12641463" or [
            p["type"] for p in e["parameters"] if p["role"] == "Constant"
        ] != ["kcat", "Km"]:
            raise ValueError("Review publication and kinetic parameter coverage.")
    if len(results["P60174"]["entries"]) != 28 or results["P00001"]["entries"]:
        raise ValueError("Review the multipage and empty controls.")
    for protein, linked, unassigned, expected_ki in (
        (card, 9, 3, set()),
        (human, 45, 21, {12719, 12720, 12721, 12722}),
    ):
        report = protein.functional_effects()
        experiments = {e["entry_id"]: e for e in report["enzyme_kinetics"]}
        verify_activity(protein, experiments, expected_ki)
        states = [
            p["participant_status"]
            for e in experiments.values()
            for p in e["parameters"]
        ]
        if (
            states.count("linked") != linked
            or states.count("not_stated") != unassigned
            or len(states) != linked + unassigned
        ):
            raise ValueError("Review kinetic parameter and species references.")
        roles = report["by_role"]["inhibitor"]
        if {r["entry_id"] for r in roles} != expected_ki or len(roles) != len(
            expected_ki
        ):
            raise ValueError("Review inhibitor participant coverage.")
        effects = protein.proteins.ligand_effects(output="both")
        by_entry = {r["entry_id"]: r for r in effects.value or []}
        if set(by_entry) != expected_ki or len(effects.value or []) != len(roles):
            raise ValueError("Review the kinetic role and ligand effect link.")
        for role in roles:
            experiment = experiments[role["entry_id"]]
            effect = by_entry[role["entry_id"]]
            (measurement,) = effect["measurements"]
            (index,) = role["parameter_indices"]
            parameter = experiment["parameters"][index]
            if (
                effect["role"] != "inhibitor"
                or effect["construct"] != experiment["construct"]
                or effect["conditions"]["temperature"]
                != experiment["conditions"]["temperature"]
                or measurement["value"] != parameter["start"]
                or measurement["type"] != "Ki"
                or effect["binding_sites"]
                or parameter["type"] != "Ki"
                or parameter["participant_index"] != role["participant_index"]
                or role["source_assertion_ids"] != experiment["source_assertion_ids"]
            ):
                raise ValueError("Review the experiment supporting this inhibitor.")
    if any(
        data["truncated"]
        or any(r["network_attempts"] for r in data["acquisition_trace"]["records"])
        for data in results.values()
    ):
        raise ValueError("Incomplete or connected replay.")
    return results, verify_specific_activity(human), checks


def qualify(path, record, compounds=False):
    if (record and path.exists()) or (not record and not path.is_file()):
        raise ValueError("Supply a new file to record or an existing file for replay.")
    archive = sab.RetrievalArchive(path)
    if record:
        with archive.recording():
            original = collect()
        if compounds:
            # P60174 covers the full union. Reuse the two shared IDs for P52270.
            with archive.replaying():
                human = _protein("P60174")
            with archive.recording():
                snapshot = _compounds(human, human=True).snapshot_id()
            original_review = review_chebi(archive, record=True)
    with patch.object(
        socket.socket,
        "connect",
        side_effect=AssertionError("Unexpected network access"),
    ):
        results, comparison, checks = verify(archive, compounds)
        if compounds:
            review = review_chebi(archive, record=False)
            if record and original_review != review:
                raise ValueError("ChEBI comparison changed on replay.")
            checks["P60174"]["compound_20046_inchi_review"] = review
    if record and compounds and snapshot != checks["P60174"]["snapshot"]:
        raise ValueError("Live and replayed compound Decks differ.")
    if record and any(
        original[k]["response_hash"] != v["response_hash"] for k, v in results.items()
    ):
        raise ValueError("The live and replayed pages differ.")
    summary = {
        k: {"entries": len(v["entries"]), "page_sha256": v["page_sha256"]}
        for k, v in results.items()
    }
    summary["P60174"]["specific_activity_comparison"] = comparison
    for accession, check in checks.items():
        summary[accession]["compounds"] = check
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--compounds", action="store_true")
    args = parser.parse_args()
    print(
        json.dumps(
            qualify(args.path, args.record, args.compounds), indent=2, sort_keys=True
        )
    )
