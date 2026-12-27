"""Check SABIO-RK under the HITS terms for internal non-commercial research.

Use an existing local archive for replay. --record creates a new one.
Review https://sabiork.h-its.org/ui/terms before use. Cite SABIO-RK and
the original publications. The repository contains no provider responses.
Specific activity control: Orosz et al., Blood 98 (2001), Table 1, p. 3108.
https://doi.org/10.1182/blood.V98.10.3106 and https://doi.org/10.1093/nar/gkag1118
"""

import argparse
import json
import socket
from pathlib import Path
from unittest.mock import patch

import sabueso as sab
from sabueso.core.card import Card
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import clinvar, rcsb, sabio_rk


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


def verify(archive):
    with archive.replaying():
        results = collect()
        card = sab.get_card(
            "P52270",
            sabio_rk=True,
            terms="non_commercial",
            resolver=EntityResolver(FixtureUniProtClient()),
        )
        human = sab.get_card(
            "P60174",
            sabio_rk=True,
            terms="non_commercial",
            resolver=EntityResolver(FixtureUniProtClient()),
        )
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
    return results, verify_specific_activity(human)


def qualify(path, record):
    if (record and path.exists()) or (not record and not path.is_file()):
        raise ValueError("Supply a new file to record or an existing file for replay.")
    archive = sab.RetrievalArchive(path)
    if record:
        with archive.recording():
            original = collect()
    with patch.object(
        socket.socket,
        "connect",
        side_effect=AssertionError("Unexpected network access"),
    ):
        results, comparison = verify(archive)
    if record and any(
        original[k]["response_hash"] != v["response_hash"] for k, v in results.items()
    ):
        raise ValueError("The live and replayed pages differ.")
    summary = {
        k: {"entries": len(v["entries"]), "page_sha256": v["page_sha256"]}
        for k, v in results.items()
    }
    summary["P60174"]["specific_activity_comparison"] = comparison
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    print(json.dumps(qualify(args.path, args.record), indent=2, sort_keys=True))
