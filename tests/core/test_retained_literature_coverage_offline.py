"""Receive current protein bibliography and coverage with the saved reader."""

from copy import deepcopy
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.card_access import _handle
from sabueso.core.card_exploration_literature import verify_objects
from sabueso.core.errors import StorageError
from sabueso.resolver import EntityResolver, FixtureUniProtClient


def forbidden(*args, **kwargs):
    pytest.fail("Reopening must use only the retained inputs")


@pytest.fixture
def protein(monkeypatch):
    monkeypatch.setattr("socket.socket.connect", forbidden)
    resolver = EntityResolver(FixtureUniProtClient(Path("temp_data")))
    return lambda accession: sab.get_card(accession, resolver=resolver)


@pytest.mark.parametrize("accession, focused", [("P52270", False), ("P60174", True)])
def test_current_protein_literature_round_trip(
    protein, accession, focused, monkeypatch, tmp_path
):
    card = protein(accession)
    expected = card.knowledge_state()
    options = None
    if focused:
        first = card.literature()["publications"][0]
        options = {"publication_ref": first["publication_ref"]}
    view = card.explore().view("literature", options=options)
    path = tmp_path / "publications.json"
    for method in ("knowledge_state", "literature", "explain_literature"):
        monkeypatch.setattr(Card, method, forbidden)
    view.save(path)
    saved = sab.read_exploration(path)
    assert saved.result_ref == view.result_ref
    assert saved.native_payload == view.native_payload
    assert saved.coverage["rows"] == expected["rows"]
    assert saved.coverage["rule"] == expected["rule"]


@pytest.mark.parametrize(
    "omitted", [{"SIGNOR"}, {"SIGNOR", "Rhea"}, {"SIGNOR", "Rhea", "ClinVar VCV"}]
)
def test_earlier_protein_catalogues_keep_their_original_rows(
    omitted, protein, monkeypatch, tmp_path
):
    card = protein("P52270")
    # Simulate complete intermediate catalogues with the same Card.
    state = card.knowledge_state()
    state["rows"] = [r for r in state["rows"] if r["source"] not in omitted]
    monkeypatch.setattr(Card, "knowledge_state", lambda self: deepcopy(state))
    view = card.explore().view("literature")
    monkeypatch.setattr(Card, "knowledge_state", forbidden)
    path = tmp_path / "earlier.json"
    view.save(path)
    saved = sab.read_exploration(path)
    assert saved.result_ref == view.result_ref
    assert saved.coverage["rows"] == state["rows"]


def test_resealed_incomplete_literature_catalogue_is_refused(protein):
    explorer = protein("P52270").explore()
    view = explorer.view("literature")
    access = explorer.access
    focal = access._focal_key
    wire = deepcopy(access._objects[view.result_ref])
    rows = wire["coverage"]["rows"]
    rows.remove(next(row for row in rows if row["source"] == "ROAD"))
    # Even a consistent new reference must be checked against the whole catalogue.
    ref = _handle(
        "XR_",
        {
            "format": "literature_exploration_result@1",
            "adapter": wire["context"]["adapter"],
            "focal": focal,
            "options": wire["context"]["options"],
            "overview": wire["overview"],
            "native": wire["native_payload"],
            "explanations": wire["explanations"],
            "coverage": wire["coverage"],
            "unavailable": None,
        },
    )
    bundle = {"objects": {ref: wire}, "scientific_results": {ref: {"focal": focal}}}
    with pytest.raises(StorageError, match="Literature result identity differs"):
        verify_objects(bundle, {focal: access})
