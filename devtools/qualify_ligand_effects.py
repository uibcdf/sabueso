"""Check TcTIM declaration scope, exact storage and reconstruction on public records."""

import argparse
import socket
from collections import Counter
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import sabueso as sab
from sabueso.tools.db.brenda import OnlineBrendaClient


def protein():
    return sab.get_card(
        "P52270",
        chembl={},
        ligand_sites=True,
        brenda=True,
        brenda_client=OnlineBrendaClient(timeout=120),
    )


def ligands(card):
    return sab.ligand_deck(
        card,
        structure_ligands="all",
        ligand_refs=["pdb.ligand:BTS", "chembl:CHEMBL1161789"],
    )


def check(card, deck):
    answer = card.proteins.ligand_effects(ligand_deck=deck, output="both")
    roles = Counter((r["source"], r["role"]) for r in answer.value or [])
    if answer.status != "known" or roles != {
        ("ChEMBL", "inhibitor"): 9,
        ("BRENDA", "inhibitor"): 4,
    }:
        raise ValueError(
            f"Review current ligand coverage and roles: {answer.status} {roles}"
        )
    (row,) = [
        r for r in answer.value if r.get("molecule_ref") == "chembl:CHEMBL1161789"
    ]
    (measurement,) = row["measurements"]
    (site,) = row["binding_sites"]
    if (
        row["activity_id"] != 24815542
        or row["assay"] != "CHEMBL5138431"
        or measurement["type"] != "IC50"
        or measurement["relation"] != "="
        or abs(measurement["value"].to("micromolar").magnitude - 33) > 1e-8
        or row["site_scope"] != "ligand_only"
        or site["source"] != "PDBe-KB"
        or site["positions"] != [71, 75, 102]
    ):
        raise ValueError(
            "Review the original activity, chemical links and ligand site."
        )
    return answer


def qualify(directory, record):
    if record:
        directory.mkdir()
    archive_path = directory / "retrievals.sqlite"
    store_path = directory / "cards.sqlite"
    if not record and not (archive_path.is_file() and store_path.is_file()):
        raise ValueError(
            "Supply an existing capture or use --record with a new directory."
        )
    archive = sab.RetrievalArchive(archive_path)
    store = sab.KnowledgeStore(store_path)
    if record:
        with archive.recording():
            card = protein()
            deck = ligands(card)
        original = check(card, deck)
        store.save(card)
        store.save_deck(deck, "BTS")
    with patch.object(
        socket.socket,
        "connect",
        side_effect=AssertionError("Unexpected network access"),
    ):
        stored = store.load("sabueso:protein:uniprot:P52270")
        selected = store.load_deck("BTS")
        reopened = check(stored, selected)
        if record and reopened != original:
            raise ValueError(
                "The stored Card or ligand citations changed on reopening."
            )
        # The two builds read the ChEMBL status at different times. The first
        # request must use the protein manifest, the second its own response.
        with archive.replaying(of=stored):
            rebuilt = protein()
        with archive.replaying():
            molecules = ligands(rebuilt)
        replay = check(rebuilt, molecules)
        if stored.quality["retrievals"]["records"] != rebuilt.quality["retrievals"][
            "records"
        ] or [c.pinned_ref() for c in selected.cards] != [
            c.pinned_ref() for c in molecules.cards
        ]:
            raise ValueError(
                "The original retrievals or the exact ligand Cards changed."
            )
        # Recording and replay are distinct Card revisions. Check every
        # citation at its actual owner before comparing the two readings.
        original_pin, new_pin = stored.pinned_ref(), rebuilt.pinned_ref()
        citations = [
            replace(s, capture_ref=new_pin) if s.capture_ref == original_pin else s
            for s in reopened.sources
        ]
        if replace(reopened, subject_ref=new_pin, sources=citations) != replay:
            raise ValueError(
                "The reconstructed values, coverage or source bindings differ."
            )
        print(
            f"Verified {len(replay.value)} declarations and {len(citations)} source bindings."
        )
        print(f"Stored {original_pin}\nRebuilt {new_pin}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    qualify(args.directory, args.record)
