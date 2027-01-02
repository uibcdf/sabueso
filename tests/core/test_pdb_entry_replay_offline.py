"""Reopen original PDB entries across producer changes without relaxing source checks."""

from pathlib import Path

import pytest

import sabueso as sab
from devtools.verify_shared_data import shared_data_root
from examples.researcher_review.start import load_inputs
from sabueso.core.errors import ArgumentError
from sabueso.core.tile import Tile
from sabueso.tools.db import pdb_ccd, rcsb, uniprot

DATA = Path("temp_data")
MODELS = DATA / "rcsb_structural_context"
KIT = shared_data_root() / "validation/python-review-2026-12-30"
GROUPS = [92, 164, 341, 413]


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr("socket.socket.connect", lambda *_: pytest.fail("network"))


def check_locations(deck, model, system):
    query = deck.query(molecular_system=system, coordinate_source=model)
    rows = query.proteins.at_positions("active")
    assert rows.group_indices() == GROUPS, rows.explain()
    assert [
        r["group_index"] for r in query.proteins.site_table(site="active").placements()
    ] == GROUPS
    assert [r["reference_position"] for r in query.proteins.at_groups(GROUPS)] == [
        96,
        168,
        96,
        168,
    ]
    root = deck.explore().overview()
    visit = root.items()[0].open()
    tile = visit.pdb_entry()
    assert visit.back() is root
    assert tile.pinned_ref() == deck.tile().pinned_ref()
    report = deck.cards[0].compare_constructs(
        tile, molecular_system=system, coordinate_source=model
    )
    assert report["status"] == report["coordinates"]["status"] == "verified"
    assert (
        report["entry_ref"]
        == report["construct_differences"]["entry_ref"]
        == tile.pinned_ref()
    )
    assert all(r["coordinate"]["tile_ref"] == tile.pinned_ref() for r in rows)


@pytest.mark.skipif(
    not KIT.is_dir(), reason="Shared independent review kit unavailable"
)
def test_retained_python_review_kit():
    pytest.importorskip("molsysmt")
    _, _, _, deck, model, system = load_inputs(KIT)
    pin = deck.snapshot_id()
    check_locations(deck, model, system)
    assert deck.snapshot_id() == pin


def test_producer_change_on_an_original_deck(monkeypatch, tmp_path):
    msm = pytest.importorskip("molsysmt")
    model = MODELS / "coordinates/1tcd.bcif.gz"
    deck = sab.get_deck(
        "1TCD",
        rcsb_client=rcsb.FixtureRCSBClient(MODELS),
        uniprot_client=uniprot.FixtureUniProtClient(DATA),
    )
    pin = deck.snapshot_id()
    store = sab.KnowledgeStore(tmp_path / "saved.sqlite")
    ref = store.save_deck(deck, "tc")
    monkeypatch.setattr(sab, "__version__", "0.17.0+999.gabc1234")
    saved = store.load_deck(ref)
    check_locations(saved, model, msm.convert(str(model)))
    assert saved.snapshot_id() == pin


def test_ligand_instance_survives_a_producer_change(monkeypatch):
    pytest.importorskip("rdkit")
    msm = pytest.importorskip("molsysmt")
    model = MODELS / "coordinates/1sux.bcif.gz"
    card = sab.get_card(
        "pdb.ligand:BTS", ccd_client=pdb_ccd.FixtureCCDClient(DATA), unichem=False
    )
    tile = sab.get_tile("1SUX", rcsb_client=rcsb.FixtureRCSBClient(MODELS))
    monkeypatch.setattr(sab, "__version__", "0.17.0+999.gabc1234")
    query = sab.query(
        cards=[card],
        tiles=[Tile.from_dict(tile.to_dict())],
        molecular_system=msm.convert(str(model)),
        coordinate_source=model,
        selection=[9],
    )
    (answer,) = query.get(inchikey=True, output="both")
    assert answer.value == "XBNHRNFODJOFRU-UHFFFAOYSA-N"
    assert answer.binding["deposited_component"]["tile_ref"] == tile.pinned_ref()


@pytest.mark.parametrize("change", ["rule", "producer", "content", "application"])
def test_resealed_tile_with_inconsistent_derivation_is_rejected(change):
    card = sab.create_protein_card("P52270", data_dir=DATA)
    tile = sab.get_tile("1TCD", rcsb_client=rcsb.FixtureRCSBClient(MODELS))
    document = tile.to_dict()
    document.pop("pin")
    rel = next(row for row in document["relationships"] if "derivation" in row)
    if change == "rule":
        rel["derivation"]["rule"] = "unknown@2"
    elif change == "producer":
        rel["derivation"]["sabueso_version"] = ""
        rel["derivation_applications"][0]["derivation"]["sabueso_version"] = ""
    elif change == "content":
        rel["qualifiers"]["chains"] = ["X"]
    else:
        rel["derivation_applications"][0]["derivation"]["sabueso_version"] = "0.16.0"
    altered = Tile(document)
    with pytest.raises(ArgumentError, match="reconstructed source records"):
        card.compare_constructs(altered)
    if change == "content":
        msm = pytest.importorskip("molsysmt")
        model = MODELS / "coordinates/1tcd.bcif.gz"
        query = sab.query(
            cards=[card],
            tiles=[altered],
            molecular_system=msm.convert(str(model)),
            coordinate_source=model,
        )
        first = query.proteins.annotated_binding_sites(output="both")[0]
        placement = first.value[0]["placements"][0]
        assert placement["reason"] == "entry_reconstruction_mismatch"
        assert placement["group_index"] is None
