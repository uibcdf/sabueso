"""Check the structured variants of human transthyretin on the retained assay sequences."""

import socket
from collections import Counter
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from unittest.mock import patch

import sabueso as sab
from devtools.verify_shared_data import shared_data_root

from .ttr_ligands import LIGAND, focused

ARCHIVE = shared_data_root() / "sources/ttr-ligands-2026-12-29/ttr.sqlite"
DIGEST = "653b3410330ab5b54e60cdf6a36bea47de1a0239d9fb5b14f7f865971340c10a"


def capture(directory, *, related_tiles=()):
    path = Path(directory)
    copy = Path(copyfile(ARCHIVE, path / "source.sqlite"))
    if sha256(copy.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("The source archive differs from the recorded TTR capture.")
    archive = sab.RetrievalArchive(copy)
    with archive.replaying():
        card = sab.get_card(
            "P02766", structures=["3TCT"], ligand_sites=True, chembl={}, bindingdb={}
        )
    deck = focused(card, archive)
    reading = sab.KnowledgeQuery("P02766", aspects=["identity"]).capture(
        card,
        ligand_deck=deck,
        ligand_profiles=True,
        canonical_sequence=True,
        sequence_changes=True,
        related_tiles=related_tiles,
    )
    store = sab.KnowledgeStore(path / "reading.sqlite")
    pin = reading.save(store, "ttr")
    reopened = sab.KnowledgeStore(path / "reading.sqlite").load_reading(pin)
    assert reopened.snapshot_id() == reading.snapshot_id()
    return reopened


def inspect(reading):
    rows = reading.assay_variants(ligand_ref=LIGAND, endpoint="Kd")
    assert rows.explain()["variant_statuses"] == {
        "not_supplied": 15,
        "not_stated": 12,
        "sequence_match": 3,
    }
    labelled = [row for row in rows if row["assay_variant"]]
    assert {r["assay"] for r in labelled} == {
        "CHEMBL4833467",
        "CHEMBL5375281",
        "CHEMBL5549067",
    }
    for row in labelled:
        assert row["assay_variant"] == "V50M" and row["chain_labels"] == ("V30M",)
        assert row["feature_ids"] == ("VAR_007554",)
        (chain,) = row["chains"]
        assert (chain["start"], chain["end"]) == (21, 147)
        assert "V30M" in row["assay_description"]
        print(row["assay"], row["normalized"], row["assay_description"])
        (change,) = row["changes"]
        for citation in row["sources"] + change["sources"] + row["reference_sources"]:
            fact = reading.source_assertion(citation)
            assert fact["id"] == citation.assertion_id
            if citation.assertion_id == row["assay_assertion_id"]:
                assert (
                    fact["asserted_value"]["variant_sequence"]
                    == row["variant_sequence"]
                )
        print(
            row["assay_variant"],
            chain["label"],
            change["value"]["annotation"]["feature_id"],
        )
    assert (
        len(
            reading.assay_variants(
                ligand_ref=LIGAND, endpoint="Kd", assay_description="hexa-histidine"
            )
        )
        == 1
    )

    all_rows = reading.assay_variants()
    counts = Counter(
        (r["assay_variant"], r["chain_labels"], r["feature_ids"])
        for r in all_rows
        if r["status"] == "sequence_match"
    )
    assert counts == {
        ("V50M", ("V30M",), ("VAR_007554",)): 615,
        ("V142I", ("V122I",), ("VAR_007600",)): 25,
    }
    print(len(all_rows), all_rows.explain()["variant_statuses"], counts)


if __name__ == "__main__":
    with (
        TemporaryDirectory() as directory,
        patch.object(socket.socket, "connect", side_effect=AssertionError("network")),
    ):
        inspect(capture(directory))
