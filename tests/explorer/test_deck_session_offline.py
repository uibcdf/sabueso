"""Deck/Card application return context, repeated occurrences and original inputs."""

import socket

import pytest

from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.explorer._deck_session import _DeckSession
from sabueso.explorer._service import _Service
from sabueso.explorer._workspace import read_workspace, save_workspace


@pytest.fixture(autouse=True)
def no_source_acquisition(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Ordinary Deck reading must not acquire sources")

    monkeypatch.setattr(socket.socket, "connect", forbidden)


def make_deck(count=3):
    a = Card(meta={"card_id": "sabueso:protein:test:z", "entity_type": "protein"})
    a.unknown_stored["synthetic"] = "original"
    b = Card(meta={"card_id": "sabueso:disease:test:a", "entity_type": "disease"})
    return Deck(
        ([a, b, a] * count)[:count],
        meta={
            "membership": {a.id: {"basis": "synthetic_control"}},
            "extension": {"unknown": None},
        },
    )


def act(session, name, **args):
    return session.dispatch({"name": name, "revision": session.revision, **args})


def test_order_filter_member_source_and_exact_deck_return(tmp_path):
    session = _DeckSession(make_deck(), tmp_path)
    first = session.panel()
    assert first["workspace"] == "deck" and first["count"] == 3
    assert first["items"][0]["ref"] != first["items"][2]["ref"]
    ordered = act(session, "sort", column="label", descending=False)
    selected = act(session, "search", text="protein")
    member = selected["items"][1]
    inside = act(session, "open", item_ref=member["ref"])
    assert inside["profile"] == "protein"
    assert inside["deck_context"]["member_ref"] == member["ref"]
    act(session, "topic", topic="content")
    assert act(session, "back")["profile"] == "protein"
    restored = act(session, "back")
    assert restored["view_ref"] == selected["view_ref"]
    assert [x["ref"] for x in restored["items"]] == [
        x["ref"] for x in selected["items"]
    ]
    assert act(session, "back")["view_ref"] == ordered["view_ref"]
    assert act(session, "back")["view_ref"] == first["view_ref"]


def test_member_card_save_reopen_and_explicit_outer_return(tmp_path):
    s = _DeckSession(make_deck(), tmp_path)
    member = s.panel()["items"][0]
    act(s, "open", item_ref=member["ref"])
    act(s, "topic", topic="content")
    original = s.card_session.current
    act(s, "save")
    reopened = act(s, "reopen")
    assert reopened["mode"] == "saved"
    assert s.card_session.current.native_payload == original.native_payload
    assert reopened["deck_context"]["member_ref"] == member["ref"]
    assert act(s, "deck")["workspace"] == "deck"


def test_paging_and_metadata_return_do_not_change_selection(tmp_path):
    s = _DeckSession(make_deck(83), tmp_path)
    first = s.panel()
    assert len(first["items"]) == 40
    second = act(s, "deck_next")
    assert second["offset"] == 40
    metadata = act(s, "metadata")
    assert metadata["items"] == [] and "synthetic_control" in metadata["text"]
    assert act(s, "back")["offset"] == 40
    act(s, "open", item_ref=second["items"][0]["ref"])
    assert act(s, "deck")["offset"] == 40
    assert act(s, "deck_previous")["items"] == first["items"]


@pytest.mark.parametrize(
    "action",
    [
        {"name": []},
        {"name": "reopen"},
        {"name": "open", "item_ref": []},
        {"name": "open", "item_ref": "foreign"},
        {"name": "deck_next"},
        {"name": "deck_previous"},
        {"name": "back"},
    ],
)
def test_refused_deck_action_retains_context(tmp_path, action):
    s = _DeckSession(make_deck(), tmp_path)
    before = s.panel()
    with pytest.raises(ArgumentError):
        s.dispatch({"revision": s.revision, **action})
    assert s.panel() == before


def _comparison_deck(*, include_controls=True):
    def protein(name, fields):
        card = Card(
            meta={"card_id": f"sabueso:protein:test:{name}", "entity_type": "protein"}
        )
        for path, value in fields.items():
            source = make_source_assertion(
                path, value, "Fixture", name, "original time"
            )
            card.source_assertion_store.add(source)
            card.set(path, value, [source["id"]])
        return card

    right = protein(
        "right",
        {
            "annotations.taxon_id": 0,
            "annotations.accessibility": [
                {"compartment": "surface", "exposure": "one"}
            ],
        },
    )
    left = protein(
        "left",
        {
            "annotations.taxon_id": False,
            "annotations.organism": "first capture only",
            "annotations.accessibility": [
                {"compartment": "surface", "exposure": "one"},
                {"compartment": "surface", "exposure": "two"},
            ],
        },
    )
    if not include_controls:
        return Deck([right, left])
    disease = Card(meta={"card_id": "sabueso:disease:test:a", "entity_type": "disease"})
    return Deck([right, disease, left, left])


def test_deck_comparison_retains_typed_values_and_original_sources(tmp_path):
    session = _DeckSession(_comparison_deck(), tmp_path)
    selected = act(session, "search", text="protein")
    right, _, repeated_left = selected["items"]
    assert selected["can_compare"] and repeated_left["comparison_candidate"]
    panel = act(
        session,
        "compare_cards",
        first_ref=repeated_left["ref"],
        second_ref=right["ref"],
    )
    assert panel["knowledge_comparison"] == {
        "first": repeated_left["label"],
        "second": right["label"],
        "rule": "card_knowledge_diff@2",
    }
    assert panel["deck_context"]["entry_position"] == 3
    rows = {item["label"]: item for item in panel["items"]}
    assert [
        cell["text"] for cell in rows["annotations.taxon_id"]["preview"]["cells"]
    ] == ["False", "0", "differs"]
    assert rows["annotations.organism"]["preview"]["cells"][1]["state"] == "not_stated"
    assert (
        "Ambiguous identity candidates"
        in rows["annotations.accessibility"]["preview"]["cells"][2]["text"]
    )

    comparison = session.card_session.current
    machine = comparison.explorer.access.select(
        "comparative_context",
        options={"mode": "knowledge", "other_ref": right["label"]},
    )
    assert machine._scientific is comparison._selection._scientific
    links = act(session, "related", item_ref=rows["annotations.taxon_id"]["ref"])
    first_source = next(
        item
        for item in links["items"]
        if item.get("display_label", "").startswith("First capture")
    )
    second_source = next(
        item
        for item in links["items"]
        if item.get("display_label", "").startswith("Second capture")
    )
    act(session, "open", item_ref=first_source["ref"])
    assert session.card_session.current.native_payload["asserted_value"] is False
    assert act(session, "back")["view_ref"] == links["view_ref"]
    act(session, "open", item_ref=second_source["ref"])
    original = session.card_session.current.native_payload
    assert type(original["asserted_value"]) is int and original["asserted_value"] == 0

    workspace = tmp_path / "comparison.json.gz"
    receipt = save_workspace(_Service(tmp_path, session), workspace)
    restored, _, _ = read_workspace(workspace, tmp_path, receipt["bundle_digest"])
    assert restored.panel()["knowledge_comparison"] == panel["knowledge_comparison"]
    assert restored.card_session.current.native_payload == original
    assert act(restored, "back")["view_ref"] == links["view_ref"]
    assert act(restored, "back")["view_ref"] == panel["view_ref"]
    returned = act(restored, "deck")
    assert returned["view_ref"] == selected["view_ref"]
    assert returned["items"] == [
        {key: value for key, value in item.items() if key != "comparison_candidate"}
        for item in selected["items"]
    ]


def test_deck_comparison_refuses_duplicates_and_foreign_selection(tmp_path):
    session = _DeckSession(_comparison_deck(), tmp_path)
    right, disease, left, repeated_left = session.panel()["items"]
    assert not disease.get("comparison_candidate")
    original = session.panel()
    for member in (disease, repeated_left):
        with pytest.raises(ArgumentError, match="distinct captured protein Cards"):
            act(
                session,
                "compare_cards",
                first_ref=left["ref"],
                second_ref=member["ref"],
            )
        assert session.panel() == original

    act(session, "compare_cards", first_ref=left["ref"], second_ref=right["ref"])
    session.current = session.current.select([left["ref"]])
    with pytest.raises(StorageError, match="different Deck capture"):
        save_workspace(_Service(tmp_path, session), tmp_path / "foreign-scope.json.gz")
    assert not (tmp_path / "foreign-scope.json.gz").exists()


def test_two_card_comparison_refuses_the_wrong_entry_occurrence(tmp_path):
    session = _DeckSession(_comparison_deck(include_controls=False), tmp_path)
    first, second = session.panel()["items"]
    act(session, "compare_cards", first_ref=first["ref"], second_ref=second["ref"])
    session.entry_position = 1
    workspace = tmp_path / "wrong-occurrence.json.gz"
    with pytest.raises(StorageError, match="different Deck capture"):
        save_workspace(_Service(tmp_path, session), workspace)
    assert not workspace.exists()
