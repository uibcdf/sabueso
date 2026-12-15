"""Check SABIO-RK under the HITS terms for internal non-commercial research.

Use an existing local archive for replay. --record creates a new one.
Review https://sabiork.h-its.org/ui/terms before use. Cite SABIO-RK and
the original publications. The repository contains no provider responses.
"""

import argparse
import json
import socket
from pathlib import Path
from unittest.mock import patch

import sabueso as sab
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import rcsb, sabio_rk


def collect():
    return {key: sabio_rk.get_kinetics(key) for key in ("P52270", "P60174", "P00001")}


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
        for role in roles:
            experiment = experiments[role["entry_id"]]
            (index,) = role["parameter_indices"]
            parameter = experiment["parameters"][index]
            if (
                parameter["type"] != "Ki"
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
    return results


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
        results = verify(archive)
    if record and any(
        original[k]["response_hash"] != v["response_hash"] for k, v in results.items()
    ):
        raise ValueError("The live and replayed pages differ.")
    return {
        k: {"entries": len(v["entries"]), "page_sha256": v["page_sha256"]}
        for k, v in results.items()
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    print(json.dumps(qualify(args.path, args.record), indent=2, sort_keys=True))
