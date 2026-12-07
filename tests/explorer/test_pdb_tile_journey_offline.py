"""Receive an original PDB Tile through two distinct molecular occurrences."""

import json
from pathlib import Path

import pytest

import sabueso
from sabueso.core.deck_exploration_storage import _application
from sabueso.core.errors import StorageError
from sabueso.explorer._deck_session import _DeckSession
from sabueso.tools.db import _http, rcsb, uniprot

DATA = Path("temp_data")


@pytest.fixture
def journey(tmp_path, monkeypatch):
    def no_network(*args, **kwargs):
        raise AssertionError("The captured PDB journey must work offline.")

    monkeypatch.setattr(_http, "_urlopen", no_network)

    class ObservedPDB(rcsb.FixtureRCSBClient):
        def __init__(self):
            super().__init__(DATA)
            self.calls = []

        def fetch_structure(self, accession):
            self.calls.append(("entry", accession))
            return super().fetch_structure(accession)

        def fetch_entry_header(self, accession):
            self.calls.append(("header", accession))
            return super().fetch_entry_header(accession)

    class HumanProteins(uniprot.FixtureUniProtClient):
        def fetch_entry(self, accession):
            if accession == "P01903":
                return uniprot.FixtureUniProtClient(
                    DATA / "rcsb_1klg/uniprot"
                ).fetch_entry(accession)
            return super().fetch_entry(accession)

    pdb = ObservedPDB()
    direct = sabueso.get_tile("1KLG", rcsb_client=pdb)
    captured = rcsb.explore_entry("1KLG", scope="deposited", client=pdb)
    deck = sabueso.get_deck(captured, uniprot_client=HumanProteins(DATA))
    return _DeckSession(deck, tmp_path), direct, pdb


def act(session, name, **fields):
    return session.dispatch({"name": name, "revision": session.revision, **fields})


def active_card(panel):
    return panel["deck_context"]["current_card"]["card_ref"]


@pytest.mark.parametrize("save_at", ["original_card", "second_card"])
def test_1klg_preserves_associations_and_exact_return_after_reopen(
    journey, tmp_path, save_at
):
    session, direct, pdb = journey
    assert pdb.calls == [("entry", "1KLG"), ("header", "1KLG")] * 2
    before = list(pdb.calls)
    alpha, _, peptide, _ = session.current.items()
    assert alpha.kind == peptide.kind == "protein"
    assert alpha.context["entity_occurrence"]["entity_id"] == "1"
    assert peptide.context["entity_occurrence"]["entity_id"] == "3"

    original = act(session, "open", item_ref=alpha.member_ref)
    alpha_pin, peptide_pin = alpha.context["card_ref"], peptide.context["card_ref"]
    assert active_card(original) == alpha_pin
    entry = act(session, "pdb_entry")
    assert entry["result_ref"] == direct.pinned_ref()
    assert json.loads(entry["text"])["inventory_status"] == "partial"

    scope = {row["subject_ref"]: row for row in direct.relationships()}
    assert scope["uniprot:P01903"]["qualifiers"]["ranges"] == [[29, 205]]
    assert scope["uniprot:P01903"]["qualifiers"]["chains"] == ["A"]
    assert scope["uniprot:P60174"]["qualifiers"]["ranges"] == [[23, 37]]
    assert scope["uniprot:P60174"]["qualifiers"]["chains"] == ["C"]
    sources = act(session, "pdb_source")
    assert {
        statement["id"] for statement in json.loads(sources["text"])["assertions"]
    } == {statement["id"] for statement in direct.source_assertions}
    assert act(session, "back")["result_ref"] == direct.pinned_ref()
    assert active_card(act(session, "open", item_ref=peptide.member_ref)) == peptide_pin
    if save_at == "original_card":
        assert act(session, "back")["result_ref"] == direct.pinned_ref()
        assert active_card(act(session, "back")) == alpha_pin
    individual = act(session, "save")["saved_file"]

    saved = act(session, "save_deck_journey")
    assert saved["saved_file"] != individual
    assert saved["saved_file"] == session.saved[0].name
    reopened = _DeckSession.from_saved(session.saved[0], tmp_path, session.saved[1])
    if save_at == "second_card":
        assert active_card(reopened.panel()) == peptide_pin
        assert reopened.panel()["deck_context"]["entry_position"] == 2
        assert act(reopened, "back")["result_ref"] == direct.pinned_ref()
        act(reopened, "back")
    assert active_card(reopened.panel()) == alpha_pin
    assert reopened.panel()["deck_context"]["entry_position"] == 0
    assert act(reopened, "deck")["view_ref"] == session.current.view_ref
    assert pdb.calls == before


def test_reader_refuses_a_foreign_card_in_a_saved_pdb_journey(journey):
    session, _, _ = journey
    alpha = session.current.items()[0]
    act(session, "open", item_ref=alpha.member_ref)
    state = session._application_state(card_journey=True)
    state["card_journey"]["member"] = "DM_foreign"
    with pytest.raises(StorageError, match="Foreign Card occurrence"):
        _application(state, {session.current.view_ref: session.current})
