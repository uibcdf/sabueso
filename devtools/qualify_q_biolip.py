"""Recheck original paired Q-BioLiP responses and a ROAD comparison offline."""

import argparse
import json
import socket
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import sabueso as sab
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import q_biolip, rcsb

# Counts include the provider's non-interactions in the first column only.
COUNTS = {
    "1AAY": (4, 4),
    "1B5C": (0, 0),
    "1BRS": (3, 0),
    "1HHO": (10, 10),
    "1SUX": (8, 8),
    "1TCD": (1, 0),
    "4KQR": (19, 19),
    "5ZFX": (3, 2),
    "P52270": (32, 27),
    "P60174": (109, 99),
}


def check(actual, expected, scope):
    if actual != expected:
        raise ValueError(f"Recheck {scope}. Expected {expected}, received {actual}.")


def qualify(directory, road):
    client = q_biolip.FixtureQBioLiPClient(directory)
    results = {key: q_biolip.get_sites(key, client=client) for key in COUNTS}
    counts = {k: (len(v["record"]), len(v["sites"])) for k, v in results.items()}
    check(counts, COUNTS, "provider coverage")

    def instances(key, label):
        return [s for s in results[key]["sites"] if s["ligand"]["label"] == label]

    check(instances("1AAY", "DNA")[0]["ligand"]["comp_id"], None, "polymer")
    check(
        sorted(s["ligand"]["chain"] for s in instances("1HHO", "HEM")),
        ["A1", "A2", "B1", "B2"],
        "heme copies",
    )
    check(
        [s["ligand"]["pdb_locator"] for s in instances("4KQR", "VPP")],
        ["4kqr_1_VPP_601_A", "4kqr_2_VPP_601_B"],
        "VPP assemblies",
    )
    vpp = instances("4KQR", "VPP")[1]
    check(vpp["affinity_sources"], ["Binding MOAD", "PDBbind-CN"], "VPP references")
    check(
        [
            (vpp[key][0]["chain"], vpp[key][0]["number"])
            for key in ("provider_residues", "pdb_residues")
        ],
        [("B", 279), ("A", 294)],
        "separate residue axes",
    )
    check(
        [s["assembly_id"] for s in instances("5ZFX", "MG")],
        ["1", "1"],
        "assembly without ligand",
    )

    def protein(key, **options):
        return sab.get_card(
            key,
            resolver=EntityResolver(FixtureUniProtClient()),
            q_biolip=True,
            q_biolip_client=client,
            **options,
        )

    human = protein("P60174")
    selected = human.get(q_biolip_sites=True, output="both")
    check(
        (
            selected.status,
            len(selected.value),
            len(human.quality["enrichments"][-1]["missing"]),
        ),
        ("partial", 88, 11),
        "multi-accession scope",
    )
    with sab.RetrievalArchive(road).replaying():
        card = protein("P52270", road=True)
    answer = card.get(q_biolip_sites=True, output="both")
    check((answer.status, len(answer.sources)), ("known", 27), "protein support")
    check(answer.value, results["P52270"]["sites"], "single accession sites")
    repeated = sab.get(
        "1TCD",
        q_biolip_sites=True,
        selection=[0, 1],
        rcsb_client=rcsb.FixtureRCSBClient(Path("temp_data/rcsb_structural_context")),
        uniprot_client=FixtureUniProtClient(),
        q_biolip_client=client,
    )
    if repeated != [answer.value, answer.value]:
        raise ValueError("Check protein copies in the direct query.")
    relevant = sorted(s["ligand"]["pdb_locator"] for s in answer.value if s["relevant"])
    check(
        relevant,
        [
            "1ci1_1_HEX_261_B",
            "1ci1_1_HEX_262_B",
            "1ci1_1_HEX_263_B",
            "1sux_1_BTS_401_B",
        ],
        "provider flags",
    )
    report = card.ligand_report()
    (bts,) = [item for item in report["items"] if "pdb.ligand:BTS" in item["records"]]
    (binding,) = bts["road_sites"]
    (site,) = bts["q_biolip_sites"]
    check(binding["site_id"], "1SUX_B401BTS", "ROAD instance")
    check(
        site["record_id"], instances("1SUX", "BTS")[0]["record_id"], "entry and protein"
    )
    for key in ("comp_id", "chain", "number", "insertion_code"):
        check(site["ligand"][key], binding["ligand"][key], key)
    residues = [(r["chain"], r["number"]) for r in site["pdb_residues"]]
    check(residues, [("A", 71), ("B", 102)], "BS06")
    return {
        "rows_and_interactions": counts,
        "P52270_instances": Counter(s["ligand"]["label"] for s in answer.value),
        "relevant": relevant,
        "BTS": [binding["site_id"], site["record_id"], site["site_id"], residues],
        "P60174_unassigned": sorted(human.quality["enrichments"][-1]["missing"]),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--road", type=Path)
    args = parser.parse_args()
    with patch.object(
        socket.socket,
        "connect",
        side_effect=AssertionError("Unexpected network access"),
    ):
        result = qualify(
            args.directory,
            args.road or args.directory.parent / "road-1sux-2026-12-14" / "road.sqlite",
        )
    print(json.dumps(result, indent=2, sort_keys=True))
