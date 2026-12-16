"""UniProt reaction scope and references from offline captures."""

import json
import socket
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ConnectorError
from sabueso.mappings.uniprot import map_protein
from sabueso.resolver import FixtureUniProtClient

FIELD = "annotations.catalytic_activity"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("Reaction lookup attempted a network connection")

    monkeypatch.setattr(socket.socket, "connect", deny)


def test_tctim_retains_both_chemical_references_without_assigning_sides(tmp_path):
    card = sab.create_protein_card_from_file("temp_data/P52270.json", "fixture")
    before = card.pinned_ref()
    result = card.get(catalytic_activity=True, output="both")
    (reaction,) = result.value
    assert reaction["rhea_id"] == "RHEA:18585"
    assert reaction["cross_references"] == [
        {"database": "Rhea", "id": "RHEA:18585"},
        {"database": "ChEBI", "id": "CHEBI:57642"},
        {"database": "ChEBI", "id": "CHEBI:59776"},
    ]
    assert "physiological_reactions" not in reaction
    assert result.value == card.proteins.catalytic_activity()
    assert [result.value] == Deck([card]).proteins.catalytic_activity()
    assert [result.value] == sab.get(
        "P52270", catalytic_activity=True, uniprot_client=FixtureUniProtClient()
    )
    (citation,) = result.sources
    assert citation.item_indices == (0,)
    (statement,) = card.functional_effects()["catalytic_activity"]
    assert statement == dict(reaction, source_assertion_ids=[citation.assertion_id])
    path = str(tmp_path / "reaction.json")
    card.to_json(path)
    assert (
        Card.from_json(path, expected_ref=before).get(
            catalytic_activity=True, output="both"
        )
        == result
    )


def test_direction_citations_remain_on_their_own_reaction():
    card = sab.create_protein_card_from_file("temp_data/P52789.json", "fixture")
    answer = card.proteins.catalytic_activity(output="both")
    reaction = answer.value[0]
    assert reaction["rhea_id"] == "RHEA:22740"
    (direction,) = reaction["physiological_reactions"]
    assert direction["direction"] == "left-to-right"
    assert direction["cross_reference"] == {"database": "Rhea", "id": "RHEA:22741"}
    assert [e["id"] for e in direction["eco"]] == ["23185017", "29298880"]
    (citation,) = [s for s in answer.sources if s.item_indices == (0,)]
    fact = card.source_assertion_store.get(citation.assertion_id)
    assert [e["id"] for e in fact["source_metadata"]["eco"]] == [
        "23185017",
        "26985301",
        "29298880",
    ]
    assert fact["normalized_value"] == reaction
    raw = json.loads(Path("temp_data/P52789.json").read_text(encoding="utf-8"))
    assert fact["asserted_value"] == next(
        c for c in raw["comments"] if c["commentType"] == "CATALYTIC ACTIVITY"
    )


def test_human_tim_keeps_both_directions_without_retrofitting_a_published_card():
    card = sab.create_protein_card_from_file("temp_data/P60174.json", "fixture")
    first, second = card.proteins.catalytic_activity()
    left, right = first["physiological_reactions"]
    assert [d["cross_reference"]["id"] for d in (left, right)] == [
        "RHEA:18586",
        "RHEA:18587",
    ]
    assert left["eco"][0]["id"] == "18562316" and "id" not in right["eco"][0]
    assert second["rhea_id"] == "RHEA:17937"
    old = Card.from_json("temp_data/frozen_cards/schema_0.3.14__P60174.json")
    pin = old.pinned_ref()
    rows = old.proteins.catalytic_activity()
    assert [r["rhea_id"] for r in rows] == ["RHEA:18585", "RHEA:17937"]
    assert all(
        "cross_references" not in r and "physiological_reactions" not in r for r in rows
    )
    assert old.pinned_ref() == pin


def projected(**reaction_fields):
    comment = dict(
        commentType="CATALYTIC ACTIVITY",
        molecule="Isoform 1",
        reaction=dict(name="synthetic", **reaction_fields),
    )
    data = map_protein(dict(primaryAccession="P52270", comments=[comment]), "fixture")
    (row,) = data["fields"][FIELD]
    return row


def test_component_order_repetition_and_multiple_reaction_ids():
    component = {"database": "Rhea", "id": "RHEA-COMP:9863"}
    reaction = {"database": "Rhea", "id": "RHEA:17989"}
    refs = [component, reaction, reaction, {"database": "other", "id": "RHEA:1"}]
    value = projected(reactionCrossReferences=refs)
    assert value["rhea_id"] == reaction["id"] and value["molecule"] == "Isoform 1"
    assert value["cross_references"] == refs
    refs.append(dict(reaction, id="RHEA:2"))
    assert projected(reactionCrossReferences=refs)["rhea_id"] is None
    assert projected(reactionCrossReferences=[component])["rhea_id"] is None
    assert "cross_references" not in projected()
    assert projected(reactionCrossReferences=[])["cross_references"] == []


@pytest.mark.parametrize(
    "change",
    [
        {"reaction": {"reactionCrossReferences": "RHEA:1"}},
        {"reaction": {"reactionCrossReferences": [{"database": "Rhea"}]}},
        {"physiologicalReactions": {}},
        {
            "physiologicalReactions": [
                {"directionType": "left-to-right", "reactionCrossReference": {}}
            ]
        },
        {
            "physiologicalReactions": [
                {"directionType": "left-to-right", "evidences": ["unexpected"]}
            ]
        },
    ],
)
def test_malformed_structured_references_are_not_empty_results(change):
    comment = {
        "commentType": "CATALYTIC ACTIVITY",
        "reaction": {"name": "synthetic"},
        **change,
    }
    with pytest.raises(ConnectorError):
        map_protein(dict(primaryAccession="P52270", comments=[comment]), "fixture")
