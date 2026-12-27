"""Unmodified 4W55 and 1U19 observations on the public compound paths."""

from hashlib import sha256
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError
from sabueso.tools.db import pdb_ccd, rcsb, uniprot

DATA = Path("temp_data/rcsb_ligand_limits")
EPE_KEY = "JKMHFZQWWAIEOD-UHFFFAOYSA-N"
ALTERNATE = "deposited_component_alternate_locations"
LINKED = "deposited_component_external_connection"
MISSING = "deposited_component_missing_heavy_atoms"
# Native molecule index, component, label asym ID, reason and original detail.
LIMITS = {
    "4W55": {1: ("3H0", "B", ALTERNATE, ["A", "B"])},
    "1U19": {
        13: ("RET", "N", LINKED, "covale4"),
        14: ("PLM", "O", LINKED, "covale5"),
        15: ("PLM", "P", LINKED, "covale6"),
        16: ("PLM", "Q", MISSING, ["O1", "O2"]),
        24: ("RET", "Y", LINKED, "covale10"),
        25: ("PLM", "Z", LINKED, "covale11"),
        26: ("PLM", "AA", LINKED, "covale12"),
        28: ("PLM", "CA", MISSING, ["O1", "O2"]),
    },
}


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("The deposited copy check opened the network")

    monkeypatch.setattr("socket.socket.connect", forbidden)


def model(entry):
    return DATA / "coordinates" / (entry.lower() + ".bcif.gz")


def inputs(entry):
    pytest.importorskip("rdkit")
    msm = pytest.importorskip("molsysmt")
    return (
        msm.convert(str(model(entry))),
        rcsb.FixtureRCSBClient(DATA),
        pdb_ccd.FixtureCCDClient(DATA, definitions=["3H0", "PLM"]),
    )


def check_rejection(entry, index, rejection):
    code, label, reason, detail = LIMITS[entry][index]
    assert rejection["file_sha256"] == sha256(model(entry).read_bytes()).hexdigest()
    assert rejection["component_id"] == code and rejection["label_asym_id"] == label
    assert rejection["reason"] == reason
    if reason == LINKED:
        assert rejection["connection_types"] == ["covale"]
        (connection,) = rejection["external_connections"]
        assert connection["id"] == detail
        assert connection["ptnr2_label_asym_id"] == label
        assert connection["ptnr2_label_comp_id"] == code
        assert connection["ptnr1_label_asym_id"] == ("A" if index < 24 else "B")
        assert connection["ptnr1_label_atom_id"] == ("NZ" if code == "RET" else "SG")
    elif reason == ALTERNATE:
        assert rejection["alternate_ids"] == detail
    else:
        assert rejection["atoms"] == detail


@pytest.mark.parametrize("entry", LIMITS)
def test_original_observations_survive_direct_and_saved_getters(entry, tmp_path):
    system, client, ccd = inputs(entry)
    clients = dict(rcsb_client=client, ccd_client=ccd)
    deck = sab.get_deck(
        entry, **clients, uniprot_client=uniprot.FixtureUniProtClient(tmp_path)
    )
    path = tmp_path / "deck.jsonl"
    deck.to_jsonl(path)
    saved = Deck.from_jsonl(path)
    # Include the intact EPE next to the disordered 3H0 and repeat one gap.
    indices = [1, 2, 1] if entry == "4W55" else [*reversed(LIMITS[entry]), 16]
    flags = dict(selection=indices, output="both", inchikey=True)
    local = dict(molecular_system=system, **flags)
    bare = saved.get(molecular_system=system, selection=indices, inchikey=True)
    assert bare == [None] * len(indices)
    for answers in (
        sab.get(entry, **clients, **flags),
        sab.get(**local, coordinate_source=model(entry), **clients),
        deck.get(**local),
        saved.get(**local, coordinate_source=model(entry)),
    ):
        for index, answer in zip(indices, answers, strict=True):
            binding = answer.binding
            assert binding["molecule_index"] == index
            assert binding["chemical_check"] == "insufficient_chemical_state"
            if index == 2:
                assert answer.value == EPE_KEY
                assert binding["deposited_component"]["component_id"] == "EPE"
                continue
            assert answer.value is None and answer.status == "unassigned"
            assert answer.reason == LIMITS[entry][index][2]
            assert binding["recognition_basis"] == "unresolved"
            assert "deposited_component" not in binding
            check_rejection(entry, index, binding["component_rejection"])


def test_value_only_error_explains_plm_instead_of_the_first_unrelated_copy():
    system, client, ccd = inputs("1U19")
    card = sab.get_card("pdb.ligand:PLM", ccd_client=ccd, unichem=False)
    with pytest.raises(ArgumentError, match=LINKED):
        sab.find_molecules(
            system, card, structure_ref="pdb_id:1U19", rcsb_client=client
        )


@pytest.mark.parametrize("entry,code,first", [("4W55", "3H0", 1), ("1U19", "PLM", 14)])
def test_selector_explains_requested_component_in_native_order(
    entry, code, first, tmp_path, monkeypatch
):
    recorda = pytest.importorskip("recorda")
    if not hasattr(recorda, "call"):
        pytest.skip("Recorda per-call API required")
    monkeypatch.setenv("RECORDA_JOURNAL_DIR", str(tmp_path))
    system, client, ccd = inputs(entry)
    card = sab.get_card("pdb.ligand:" + code, ccd_client=ccd, unichem=False)
    answer, view = sab.find_molecules(
        system,
        card,
        structure_ref="pdb_id:" + entry,
        rcsb_client=client,
        output="both",
        return_recorda=True,
    )
    assert answer.value == [] and answer.status == "unresolved"
    (row,) = answer.binding["selectors"]
    assert answer.reason == row["reason"] == LIMITS[entry][first][2]
    assert row["reason_molecule_index"] == first
    if entry == "1U19":
        # RET occurs before PLM. Its gap must stay on the axis.
        assert row["unresolved_indices"][0] == 13
        assert row["gaps"][0]["reason"] == "insufficient_chemical_state"
    expected = [i for i, r in LIMITS[entry].items() if r[0] == code]
    gaps = [g for g in row["gaps"] if "component_rejection" in g]
    assert [g["molecule_index"] for g in gaps] == expected
    reopened = recorda.inspect_operation(view.journal_path, view.operation_id)
    (saved,) = reopened.operations[0]["outputs"]["molecules"]["selectors"]
    assert saved["reason_molecule_index"] == first
    by_index = {g["molecule_index"]: g for g in saved["gaps"]["items"]}
    for i, gap in zip(expected, gaps, strict=True):
        rejection = gap["component_rejection"]
        check_rejection(entry, i, rejection)
        assert rejection["tile_ref"] == row["tile_ref"] == saved["tile_ref"]
        if "external_connections" in rejection:
            assert by_index[i]["connection_ids"] == dict(
                items=[LIMITS[entry][i][3]], count=1
            )
        for key in ("alternate_ids", "atoms", "connection_types"):
            if key in rejection:
                assert by_index[i][key] == dict(
                    items=rejection[key], count=len(rejection[key])
                )
