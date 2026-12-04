"""Historical crossings receive the exact flags attainable at write time."""

from itertools import permutations, product

import pytest
from test_ligand_explanation_offline import ANCHOR, relationship, synthetic

import sabueso
from sabueso.core import ligands
from sabueso.core._molecule_activity_history_v1 import ligands as historical_ligands
from sabueso.core.card_molecule_activity_history_v1 import _replayable_structure_flags
from sabueso.core.errors import StorageError


def test_legacy_flag_replay_matches_complete_orders():
    contributors = {
        "S1": {"A": True, "B": False},
        "S2": {"A": False, "B": True, "C": None},
        "S3": {"A": None, "C": True},
    }
    possible = {
        tuple(
            next(flags[record] for record in reversed(order) if record in flags)
            for flags in contributors.values()
        )
        for order in permutations("ABC")
    }
    for flags in product((True, False, None), repeat=len(contributors)):
        assert _replayable_structure_flags(
            contributors, dict(zip(contributors, flags, strict=True))
        ) == (flags in possible)
    assert not _replayable_structure_flags({"S1": {"A": False}}, {"S1": 0})
    assert not _replayable_structure_flags({"S1": {"A": None}}, {})


def test_saved_crossing_reopens_with_a_different_alias_order(tmp_path, monkeypatch):
    protein, molecule, _ = synthetic()
    (structure,) = protein.relationships("has_structure")
    del protein.relationship_store.store[structure["id"]]
    for assertion in structure["source_assertion_ids"]:
        del protein.source_assertion_store.store[assertion]
    for ref, first in (("pdb:1SUX", True), ("pdb:1HTI", False)):
        relationship(
            protein,
            "has_structure",
            ref,
            {
                "ligands": [
                    {"comp_id": "BTS", "subject_of_investigation": first},
                    {"comp_id": "SO4", "subject_of_investigation": not first},
                ]
            },
            "RCSB PDB",
            record=ref,
        )
    relationship(
        molecule,
        "same_as",
        ANCHOR,
        {},
        "PDB CCD",
        subject="pdb.ligand:SO4",
        record="SO4",
    )

    def open_crossing():
        view = molecule.explore(related_cards=[protein]).answer("measured_targets")
        links = view.items()[0].related().items()
        (crossing,) = (
            item.open()
            for item in links
            if item._entry.value["role"] == "native_ligand_crossing"
        )
        return crossing

    def flags(view):
        return view.native_payload["items"][0]["crossing_inputs"]["structure_flags"]

    def order(patch, backward):
        class OrderedRecords(set):
            def __iter__(self):
                return iter(sorted(super().__iter__(), reverse=backward))

        def ordered(original):
            return lambda card: OrderedRecords(original(card))

        for module in (ligands, historical_ligands):
            patch.setattr(module, "_records", ordered(module._records))

    saved = tmp_path / "crossing.json.gz"
    with monkeypatch.context() as writer:
        order(writer, False)
        crossing = open_crossing()
        assert flags(crossing) == {"pdb:1HTI": True, "pdb:1SUX": False}
        crossing.save(saved, compression="gzip")
    original_bytes = saved.read_bytes()

    with monkeypatch.context() as receiver:
        order(receiver, True)
        assert flags(open_crossing()) == {"pdb:1HTI": False, "pdb:1SUX": True}
        retained = sabueso.read_exploration(saved)
        assert retained.view_ref == crossing.view_ref
        assert retained.result_ref == crossing.result_ref
        assert retained.native_payload == crossing.native_payload
        assert retained.back().view_ref == crossing.back().view_ref
        reopened = tmp_path / "retained.json.gz"
        retained.save(reopened, compression="gzip")
        assert (
            sabueso.read_exploration(reopened).native_payload == crossing.native_payload
        )
    assert saved.read_bytes() == original_bytes

    def impossible_flags(original):
        def changed(card):
            declarations = original(card)
            declarations["pdb.ligand:SO4"]["pdb:1HTI"] = False
            return declarations

        return changed

    impossible = tmp_path / "impossible.json.gz"
    with monkeypatch.context() as writer:
        order(writer, False)
        for module in (ligands, historical_ligands):
            writer.setattr(
                module,
                "_structure_ligands",
                impossible_flags(module._structure_ligands),
            )
        crossing = open_crossing()
        assert flags(crossing) == {"pdb:1HTI": False, "pdb:1SUX": False}
        crossing.save(impossible, compression="gzip")
    with pytest.raises(StorageError, match="original component order"):
        sabueso.read_exploration(impossible)
