"""Two original protein axes with an optional, caller-declared comparison."""

import socket
from pathlib import Path

import pytest

import sabueso as sab
from examples.user_journeys.tim_comparison import comparison_inputs
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.tools.db import chembl, pdb_ccd, rcsb, unichem

DATA = Path("temp_data")


@pytest.fixture(autouse=True, scope="module")
def offline():
    with pytest.MonkeyPatch.context() as m:
        m.setattr(socket.socket, "connect", lambda *_: pytest.fail("network"))
        yield


@pytest.fixture(scope="module")
def inputs(offline):
    query = sab.KnowledgeQuery(
        "P52270",
        "P60174",
        aspects=["ligand_sites", "bioactivities", "sequence_features"],
        constraints={"bioactivity_sources": ["ChEMBL", "BindingDB"]},
    )
    tc, human = comparison_inputs(DATA)
    ligands = sab.ligand_deck(
        tc,
        ligand_refs=["pdb.ligand:BTS", "chembl:CHEMBL1161789", "bindingdb:50597989"],
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        ccd_client=pdb_ccd.FixtureCCDClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
    )
    tile = sab.get_tile(
        "1TCD", rcsb_client=rcsb.FixtureRCSBClient(DATA / "rcsb_structural_context")
    )
    return query, tc, human, ligands, tile


def test_pin_every_role_under_one_name_and_reopen_original_citations(inputs, tmp_path):
    query, tc, human, ligands, tile = inputs
    flags = dict(
        reported_sites=True,
        ligand_profiles=True,
        site_mutations=True,
        enzyme_activity=True,
        oligomeric_state=True,
    )
    reading = query.capture(
        tc, human, ligand_deck=ligands, related_tiles=(tile, tile), **flags
    )
    pair = reading.comparison
    assert pair["position_pairs"] is None
    assert pair["card_diff"]["residue_map"]["basis"] == "not_supplied"
    assert [r["items"] for r in pair["properties"]["reported_sites"].values()] == [
        21,
        14,
    ]
    assert all(
        r["states"] == ["homodimer"]
        for r in pair["properties"]["oligomeric_state"].values()
    )
    assert pair["ligands"]["profiles"] and pair["ligands"]["unresolved"]["subject"]
    saved = reading.answers
    for role in ("subject", "comparator"):
        indices = [i for item in pair["ligands"]["profiles"] for i in item[role]]
        indices.extend(pair["ligands"]["unresolved"][role])
        assert sorted(indices) == list(
            range(len(saved[role]["ligand_profiles"]["value"]))
        )
    store = sab.KnowledgeStore(tmp_path / "reading.sqlite")
    pin = reading.save(store, "tim")
    assert reading.save(store, "tim") == pin
    single = sab.KnowledgeQuery("P52270", aspects=["identity"]).capture(
        tc, canonical_sequence=True
    )
    assert single.save(store, "tim") != pin
    assert store.load_reading("tim").comparison is None
    again = sab.KnowledgeStore(tmp_path / "reading.sqlite").load_reading(pin)
    assert again.packet.to_dict() == reading.packet.to_dict()
    assert (
        again.packet.attribution is None
        and again.attribution == reading.packet.attribution
    )
    assert again.acquisitions == reading.acquisitions
    assert again.answers == saved and again.comparison == pair
    assert again.ligand_deck.snapshot_id() == ligands.snapshot_id()
    assert [item.pinned_ref() for item in again.tiles] == [tile.pinned_ref()] * 2
    assert store.load_tile(tile.pinned_ref()).pinned_ref() == tile.pinned_ref()
    assert again.proteins["subject"].pinned_ref() == tc.pinned_ref()
    answer = saved["subject"]["reported_sites"]
    claim = answer["value"][0]["source_assertion_ids"][0]
    assert again.packet.item("subject", claim, store)["id"] == claim
    saved["subject"]["reported_sites"]["value"].clear()
    assert again.answers["subject"]["reported_sites"]["value"]


def test_paired_positions_only_follow_a_declared_map(inputs):
    query, tc, human, ligands, tile = inputs
    # Deliberately arbitrary control. Preserve the correspondence without inferring it.
    pairing = query.capture(
        tc, human, reported_sites=True, residue_map={96: 95}
    ).comparison
    assert not pairing["card_diff"]["residue_map"][
        "scientific_correspondence_validated"
    ]
    (row,) = pairing["position_pairs"]
    assert row["subject"]["position"] == 96 and row["subject"]["observations"]
    assert row["comparator"]["position"] == 95
    with pytest.raises(ArgumentError):
        query.capture(tc, human, residue_map={1: 2, 2: 2})
    with pytest.raises(ArgumentError):
        query.capture(tc, human, residue_map={999: 1})
    with pytest.raises(ValueError):
        query.capture(human, tc)
    with pytest.raises(ValueError):
        query.capture(tc)
    with pytest.raises(ArgumentError):
        query.capture(tc, human, related_tiles=[tc])
    with pytest.raises(ArgumentError):
        query.capture(tc, human, canonical_sequenc=True)


def test_one_form_survives_inside_a_broader_packet(tmp_path, inputs):
    _, tc, _, deck, _ = inputs
    (ligand,) = deck.cards
    question = sab.KnowledgeQuery("P52270", aspects=["bioactivities"])
    capture = question.capture(tc, ligand=ligand, ligand_measurements=True)
    store = sab.KnowledgeStore(tmp_path / "paired.sqlite")
    again = store.load_reading(capture.save(store, "pair"))
    assert again.ligand_ref == ligand.id.removeprefix("sabueso:small_molecule:")
    assert again.ligand_deck.cards[0].pinned_ref() == ligand.pinned_ref()
    assert len(again.answers["subject"]["ligand_measurements"]["value"]) == 2
    assert again.packet.snapshot_id() == sab.compose_packet(question, tc).snapshot_id()
    with pytest.raises(ArgumentError):
        question.capture(tc, ligand=ligand)


def test_plain_deck_is_not_a_reading(tmp_path):
    store = sab.KnowledgeStore(tmp_path / "s.sqlite")
    with pytest.raises(StorageError):
        store.load_reading(store.save_deck(Deck([]), "plain"))
