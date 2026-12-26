"""Whole-molecule lookup on original molecule indices, with no network access."""

from pathlib import Path
from unittest.mock import Mock

import pytest

import sabueso as sab
from sabueso.core.errors import ArgumentError
from sabueso.tools.db import pdb_ccd, rcsb, uniprot

DATA = Path("temp_data")
ARCHIVE = DATA / "rcsb_structural_context"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected network access")

    monkeypatch.setattr("socket.socket.connect", forbidden)


@pytest.fixture(scope="module")
def system():
    msm = pytest.importorskip("molsysmt")
    return msm.convert(str(ARCHIVE / "coordinates/1sux.bcif.gz"))


@pytest.fixture
def options():
    return dict(
        structure_ref="pdb:1sux",
        rcsb_client=rcsb.FixtureRCSBClient(ARCHIVE),
        resolver=sab.resolver.EntityResolver(uniprot.FixtureUniProtClient(DATA)),
    )


def test_indices_types_and_native_expressions_need_no_inventory(
    system, options, monkeypatch
):
    import numpy as np

    monkeypatch.setattr(
        sab, "get_tile", Mock(side_effect=AssertionError("inventory read"))
    )
    for query in (
        "protein",
        "proteins",
        'group_name == "SER"',
        "msm:chain_index in [0, 1]",
        np.array([1, 0, 1]),
    ):
        assert sab.find_molecules(system, query, **options) == [0, 1]
    assert sab.find_molecules(system, ("proteins", 2, 0)) == [0, 1, 2]
    vector = sab.find_molecules(system, [9, 7, 7, 9], output="both")
    assert vector.value == [7, 9] and len(vector.binding["selectors"]) == 1
    assert sab.find_molecules(system, "waters", output="source") == []
    assert sab.find_molecules(system, "water")[0] == 10
    assert sab.find_molecules(system, None) == []
    assert sab.find_molecules(system, None, output="both").status == "not_requested"


def test_local_component_is_a_whole_molecule(system):
    import molsysmt as msm

    assert sab.find_molecules(system, "BTS") == [9]
    assert sab.find_molecules(system, "name:Sulfate Ion") == list(range(2, 9))
    assert sab.find_molecules(system, "pdb.ligand:BTS", output="source") == []
    # The same code occurs in both a polypeptide and a separate molecule.
    serine = msm.extract(
        system,
        element="group",
        selection=[
            msm.select(system, element="group", selection='group_name == "SER"')[0]
        ],
    )
    pair = msm.merge([msm.extract(system, element="molecule", selection=[0]), serine])
    assert sab.find_molecules(pair, 'group_name == "SER"') == [0, 1]
    assert sab.find_molecules(pair, ["SER", "pdb.ligand:SER"]) == [1]


def test_deposited_description_codes_and_sources_share_one_tile(
    system, options, monkeypatch
):
    reader = Mock(wraps=sab.get_tile)
    monkeypatch.setattr(sab, "get_tile", reader)
    answer = sab.find_molecules(
        system, ["pdb.ligand:bts", "Sulfate Ion", "BTS"], output="both", **options
    )
    reader.assert_called_once_with("pdb:1SUX", rcsb_client=options["rcsb_client"])
    assert answer.value == list(range(2, 10))
    assert answer.status == "found"
    bts, sulfate, other = answer.binding["selectors"]
    assert bts["component_indices"] == other["component_indices"] == {"BTS": [9]}
    assert sulfate["component_indices"] == {"SO4": list(range(2, 9))}
    for row in (bts, sulfate, other):
        assert row["declarations"] and row["source_indices"]
        for index in row["source_indices"]:
            source = answer.sources[index]
            assert source.assertion_id and source.capture_ref == row["tile_ref"]
    assert sab.find_molecules(system, "BTS", output="source", **options) == [
        answer.sources[0]
    ]


def test_card_and_identifier_preserve_verified_copy_evidence(system, options):
    card = sab.get_card("uniprot:P52270", resolver=options["resolver"])
    for selection in (card, "uniprot:p52270", "uniprot_id:P52270"):
        result = sab.find_molecules(system, [9, selection], output="both", **options)
        assert result.value == [0, 1, 9] and result.status == "found"
        row = result.binding["selectors"][1]
        assert row["card_ref"] == card.pinned_ref()
        assert row["match"]["coordinate_sha256"] and row["source_indices"]
    options["structure_ref"] = "pdb:1TCD"
    result = sab.find_molecules(system, card, output="both", **options)
    assert result.status != "found" and result.value == []
    with pytest.raises(ArgumentError):
        sab.find_molecules(system, card, **options)


def test_component_label_does_not_verify_an_incomplete_native_graph(system):
    pytest.importorskip("rdkit")
    card = sab.get_card(
        "pdb.ligand:BTS", ccd_client=pdb_ccd.FixtureCCDClient(DATA), unichem=False
    )
    answer = sab.find_molecules(system, ["pdb.ligand:BTS", card], output="both")
    label, graph = answer.binding["selectors"]
    assert answer.value == [9] and answer.status == "partial"
    assert label["status"] == "found" and label["source_indices"] == []
    assert graph["status"] == "unresolved" and graph["molecule_indices"] == []
    assert graph["unresolved_indices"] == [9]
    assert graph["reason"] == "insufficient_chemical_state"


def test_partial_selection_is_inspectable_but_never_silent(system, options):
    selection = ["proteins", "pdb.ligand:SER"]
    result = sab.find_molecules(system, selection, output="both", **options)
    assert result.status == "partial" and result.value == [0, 1]
    missing = result.binding["selectors"][1]
    assert missing["status"] == "absent" and missing["molecule_indices"] == []
    assert "BTS" in missing["available_components"]
    with pytest.raises(ArgumentError, match="SER.*BTS"):
        sab.find_molecules(system, selection, **options)


@pytest.mark.parametrize(
    "invalid",
    [
        True,
        -1,
        [],
        [0, None],
        [[1]],
        "",
        "msm:",
        "name: ",
        "pdb.ligand:S.O",
        "uniprot:?",
        "uniprot_id:P52270-1",
        "pubchem:0",
        "pubchem:-2519",
    ],
)
def test_invalid_selectors(system, invalid):
    for skip in (True, False):
        with pytest.raises(ArgumentError):
            sab.find_molecules(system, invalid, skip_digestion=skip)


def test_invalid_options_and_unloaded_inputs(system):
    for bad in ({"structure_ref": "wrong"}, {"output": "invalid"}):
        with pytest.raises(ArgumentError):
            sab.find_molecules(system, "all", **bad)
    with pytest.raises(ArgumentError):
        sab.find_molecules("pdb_id:1SUX", "all")


@pytest.mark.parametrize("prefix", ["pdb_id", "pdbid", "pdb"])
def test_structure_query_spellings_preserve_the_reference(system, options, prefix):
    options["structure_ref"] = f"{prefix}:1sux"
    result = sab.find_molecules(
        system, "pdb.ligand:BTS", output="both", skip_digestion=True, **options
    )
    assert result.value == [9] and result.binding["structure_ref"] == "pdb:1SUX"
    assert result.sources[0].record_id == "1SUX"


def test_recorda_keeps_bounded_indices_and_pins(system, options, tmp_path, monkeypatch):
    recorda = pytest.importorskip("recorda")
    if not hasattr(recorda, "call"):
        pytest.skip("Recorda per-call API required")
    monkeypatch.setenv("RECORDA_JOURNAL_DIR", str(tmp_path))
    values, view = sab.find_molecules(
        system, ["BTS", "waters"], return_recorda=True, **options
    )
    reopened = recorda.inspect_operation(view.journal_path, view.operation_id)
    op = reopened.operations[0]
    assert op["name"] == "sabueso.find_molecules"
    summary = op["outputs"]["molecules"]
    assert summary["molecule_indices"] == values[:32]
    assert summary["n_molecules"] == len(values) > 32
    assert (
        summary["sources"]["items"][0]["capture_ref"]
        == summary["selectors"][0]["tile_ref"]
    )
