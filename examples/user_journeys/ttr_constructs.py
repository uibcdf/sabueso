"""Compare the three tafamidis V50M assays with both deposited 3TCT chains."""

import socket
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from unittest.mock import patch

import sabueso as sab
from devtools.verify_shared_data import shared_data_root
from sabueso.tools.db.rcsb import OnlineRCSBClient

from .ttr_variants import LIGAND, capture

ENTRY = shared_data_root() / "sources/ttr-3tct-2027-01-02/entry.sqlite"
DIGEST = "34bfad159dff6a28f67ab2fbcae4656c04aaa7db2a488d9eddf679fdbfacede9"


def replay(directory):
    path = Path(directory)
    copy = Path(copyfile(ENTRY, path / "entry.sqlite"))
    if sha256(copy.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Unexpected 3TCT archive.")
    with sab.RetrievalArchive(copy).replaying():
        tile = sab.get_tile("3TCT")
    reading = capture(path, related_tiles=[tile])
    with sab.RetrievalArchive(path / "source.sqlite").replaying():
        graph, _ = OnlineRCSBClient().fetch_structures(["3TCT"])["3TCT"]
    assert graph == tile.source_entry().sources[0]["record"]
    assert tile.revision == [1, 2, "2023-09-13"]
    return reading


def inspect(reading):
    rows = reading.assay_constructs(ligand_ref=LIGAND, endpoint="Kd")
    assert len(rows) == 30
    assert rows.explain()["construct_statuses"] == {
        "different_residue": 3,
        "unverified_assay": 27,
    }
    report = rows.explain()["inputs"][0]["construct_report"]
    assert report["coordinates"]["status"] == "not_queried"
    assert report["entry_ref"] == reading.tiles[0].pinned_ref()
    for row in rows:
        assert row["ligand_instances"] == ("C", "D")
        assert row["link_scope"] == "ligand_only"
        if row["variant_status"] != "sequence_match":
            continue
        print(
            row["assay"],
            row["assay_variant"],
            row["normalized"],
            row["deposited_residues"],
        )
        for chain, instance in zip(row["deposited_chains"], ("C", "D"), strict=True):
            original = report["chains"][chain["chain_index"]]
            assert original["segments"] == [
                {"construct": [1, 127], "reference": [21, 147]}
            ]
            assert chain["observed"] and chain["differences"] == [
                {
                    "reference_position": 50,
                    "construct_position": 30,
                    "assay_residue": "M",
                    "deposited_residue": "V",
                }
            ]
            (link,) = chain["deposited_sites"]
            assert link["asym_id"] == instance
            site = row["binding_sites"][link["site_index"]]
            positions = [
                site["residues"][i]["position"] for i in link["contact_indices"]
            ]
            assert positions == [33, 35, 37, 74, 126, 128, 130, 137, 139]
            citation = next(
                c
                for c in row["profile_sources"]
                if c.assertion_id == link["source_assertion_id"]
            )
            assert reading.source_assertion(citation)["source"]["record_id"] == "3TCT"
            print(chain["label_asym_id"], instance, positions)


if __name__ == "__main__":
    with (
        TemporaryDirectory() as directory,
        patch.object(socket.socket, "connect", side_effect=AssertionError("network")),
    ):
        inspect(replay(directory))
