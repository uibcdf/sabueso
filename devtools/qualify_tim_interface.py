"""Read the retained 1TCD assembly, interface and independent entry recurrence locally."""

import json
import socket
from pathlib import Path
from unittest.mock import patch

import sabueso as sab
from sabueso.tools.db import eppic, pdbe_pisa, rcsb

from .qualify_protcid import qualify
from .verify_shared_data import shared_data_root


def review(data, sources):
    """Keep the two ProtCID candidates beside the mapped interface, without equating IDs."""
    date = "2026-12-14"
    client = eppic.FixtureEPPICClient(
        sources / "eppic-1tcd-2026-12-14", retrieved_at=date
    )
    sequences = eppic.FixtureEPPICClient(
        sources / "eppic-sequences-1tcd-2026-12-14", retrieved_at=date
    )
    entry = sab.get_tile(
        "1TCD", rcsb_client=rcsb.FixtureRCSBClient(data / "rcsb_structural_context")
    )
    tile = entry.assembly(
        "1", pisa=True, pisa_client=pdbe_pisa.FixturePDBePISAClient(data / "pdbe_pisa")
    ).interface(1)
    result = tile.review_interface(
        eppic.get_annotations("1TCD", client=client),
        eppic.get_interface_residues("1TCD", 1, client=client),
        eppic.get_sequences("1TCD", client=sequences),
        pdb_entry=entry,
        protein_card=sab.create_protein_card("P52270", data_dir=data),
    )
    report = result["comparison"]
    if report["pisa"]["pdb_id"] != "1TCD" or report["eppic"]["pdb_id"] != "1TCD":
        raise ValueError("Different entry identifiers")
    clusters = qualify(sources / "protcid-tim-2026-12-31/tim.txt.gz")
    rows = clusters["1TCD"]
    if [len(c["matched"]) for c in report["chains"]] != [248, 249] or len(rows) != 2:
        raise ValueError("Unexpected TIM coverage")
    recurrence = {
        "rule": clusters["rule"],
        "sha256": clusters["sha256"],
        "scope": "entry_only",
        "pdb_id": "1TCD",
        "interface_status": "operator_mapping_unverified",
        "observations": [
            dict(r, summary=clusters["clusters"][r["cluster"]]) for r in rows
        ],
    }
    return result, recurrence


if __name__ == "__main__":
    with patch.object(
        socket.socket, "connect", side_effect=AssertionError("unexpected network")
    ):
        reading, recurrence = review(Path("temp_data"), shared_data_root() / "sources")
    print(
        json.dumps(
            {
                "interface_ref": reading["interface_ref"],
                "matched_per_chain": {
                    row["chain_id"]: len(row["matched"])
                    for row in reading["comparison"]["chains"]
                },
                "overlaps": reading["overlaps"],
                "recurrence": recurrence,
            },
            indent=2,
        )
    )
