"""The first Python and notebook reading must work on the retained objects alone."""

import re
import socket
from html import escape
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.tools.card.small_molecule import single_molecule_card
from sabueso.tools.db import chembl, mondo, rcsb, refseq, uniprot

DATA = Path("temp_data")
PDB = DATA / "rcsb_structural_context"


def forbidden(*args, **kwargs):
    pytest.fail("Preview attempted acquisition or full object serialization.")


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(socket.socket, "connect", forbidden)


@pytest.fixture
def deck():
    return sab.get_deck(
        "1TCD",
        rcsb_client=rcsb.FixtureRCSBClient(PDB),
        uniprot_client=uniprot.FixtureUniProtClient(DATA),
    )


def check(subject, *expected):
    text = repr(subject)
    assert text == str(subject)
    html = subject._repr_html_()
    for phrase in expected:
        assert phrase in text
        assert escape(phrase) in html
    assert "Preview unavailable" not in text
    return text


def test_deposited_reading_survives_storage_and_subset(deck, tmp_path):
    card = deck.cards[0]
    tile = deck.tile()
    store = sab.KnowledgeStore(tmp_path / "preview.sqlite")
    pin = store.save_deck(deck, "original")
    original = [deck.snapshot_id(), card.pinned_ref(), tile.pinned_ref()]
    check(
        deck,
        "PDB 1TCD",
        "2 Cards",
        "[0] Protein",
        "2 deposited chains",
        "water",
        "deck.tile()",
    )
    text = check(
        card,
        "UniProt P52270",
        "Triosephosphate isomerase",
        "Trypanosoma cruzi",
        "Canonical sequence",
        "251 aa",
        "binding site (2) · active site (2)",
        "PDBe-KB · not queried",
        "card.get(canonical_sequence=True)",
        "card.list_properties()",
    )
    assert card.get(canonical_sequence=True) not in text
    check(tile, "PDB entry", "1TCD", "X-RAY DIFFRACTION", "tile.get(resolution=True)")
    assert [deck.snapshot_id(), card.pinned_ref(), tile.pinned_ref()] == original
    reopened = store.load_deck(pin)
    for left, right in (
        (deck, reopened),
        (card, reopened.cards[0]),
        (tile, reopened.tile()),
    ):
        assert repr(left) == repr(right)
        assert left._repr_html_() == right._repr_html_()
    water = reopened.filter(lambda member: member.id == reopened.cards[1].id)
    assert "deposited chain" not in check(
        water, "1 Card", "[0] Molecular entity", "water"
    )


def test_type_catalogue_and_reading_do_not_expand_or_pin(deck, monkeypatch):
    card, tile = deck.cards[0], deck.tile()
    for owner, method in (
        (Card, "to_dict"),
        (Card, "knowledge_state"),
        (Card, "plan_enrichment"),
        (Card, "enrich"),
        (Card, "explore"),
        (Deck, "tile"),
        (Deck, "snapshot_id"),
        (type(tile), "get"),
        (type(tile), "pinned_ref"),
    ):
        monkeypatch.setattr(owner, method, forbidden)
    check(deck, "2 Cards")
    for item in (card, tile, deck.cards[1]):
        html = item._repr_html_()
        assert "<details " in html and "<details open" not in html
        assert "Values depend" in html
        assert re.findall("<li[^>]*><code>(.*?)</code><br>", html) == sorted(
            item.list_properties()
        )
        assert "https://" not in html


def test_protein_scope_uses_existing_states_and_shows_conflicts(deck):
    card = deck.cards[0]
    card.quality["enrichments"] = [
        {"source": "ChEMBL", "status": "partial", "count": 1},
        {"source": "BindingDB", "status": "error"},
        {"source": "PubChem BioAssay", "status": "not_found"},
        {"source": "PDBe-KB", "data": "interfaces", "status": "added", "count": 4},
    ]
    card.quality["conflicts"] = [{"field": "sequence.primary"}]
    text = check(card, "Conflicts", "card.knowledge_state()", "PDBe-KB · not queried")
    assert "251 aa" not in text
    for row in card.knowledge_state()["rows"]:
        if row["area"] == "relationships.has_bioactivity":
            assert row["source"] + " · " + row["state"].replace("_", " ") in text


def test_distinct_protein_references_and_compound():
    supplied = sab.get_protein_card_from_fasta(
        b">demo.2\nMASK\n",
        record_id="demo.2",
        source_ref="example:1",
        taxon_id=1,
        source_release="1",
    )
    text = check(
        supplied, "Supplied FASTA", "demo.2", "4 aa", "card.get(supplied_sequence=True)"
    )
    assert "canonical" not in text.lower()
    assert "UniProt" not in text
    exact = sab.get_card(
        "XP_628120.1", refseq_client=refseq.FixtureRefSeqClient(DATA / "refseq_context")
    )
    assert "UniProt" not in check(exact, "RefSeq XP_628120.1", "250 aa")
    compound = single_molecule_card(
        chembl=chembl.FixtureChEMBLClient(DATA).molecules(["CHEMBL110"])
    )
    check(
        compound, "Small molecule", "BENZNIDAZOLE", compound.get(molecular_formula=True)
    )
    disease = sab.get_tile("MONDO:0014221", mondo_client=mondo.FixtureMONDOClient(DATA))
    check(disease, "Disease", "MONDO:0014221", disease.get(name=True))


def test_native_molecules_are_separate_from_deposited_chains():
    msm = pytest.importorskip("molsysmt")
    model = msm.convert(str(PDB / "coordinates/1tcd.bcif.gz"))
    native = sab.get_deck(model)
    text = check(native, "Molecular system", "2 molecules", "Local entity")
    assert "1TCD" not in text and "deck.tile()" not in text
    assert "P52270" not in text and "deposited" not in text


def test_long_untrusted_labels_empty_and_repeated_members():
    value = "<img src=x> & 'name'\n\x1b" + "A" * 400
    path = "names.canonical_name"
    original = make_source_assertion(path, value, "ChEMBL", "test", "fixture")
    card = Card(
        meta={"entity_type": "small_molecule"},
        source_assertion_store=[original],
        sections={
            "names": {
                "canonical_name": {
                    "value": value,
                    "source_assertion_ids": [original["id"]],
                }
            }
        },
    )
    many = Deck([card] * 39)
    for subject in (card, many):
        text = check(subject, "<img src=x> & 'name'", "…")
        assert "<img" not in subject._repr_html_()
        assert "\x1b" not in text and "A" * 160 not in text
    assert repr(many).count("<img") == 5
    assert "More Cards" in repr(many) and "34" in repr(many)
    assert "deck.cards[0]" not in check(Deck(), "0 Cards")
    assert "Browse properties" not in Card()._repr_html_()
    assert card.get(path + ".value") == value
