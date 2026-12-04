"""Reference isolation, exact Deck occurrences and temporary persistence."""

import socket

import pytest

from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.explorer._deck_session import _DeckSession
from sabueso.explorer._service import _Service
from sabueso.explorer._session import _Session
from sabueso.explorer._workspace import save_workspace
from sabueso.explorer._workspace_scope import WorkspaceScope


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Reference navigation must use retained knowledge")

    monkeypatch.setattr(socket.socket, "connect", forbidden)


def pin(service, primary=None, reference=None):
    return service.reference_action(
        {
            "name": "pin",
            "revision": service.session.revision if primary is None else primary,
            "reference_revision": (
                service.reference.revision if service.reference else ""
            )
            if reference is None
            else reference,
        }
    )


def act(service, name, *, pane="primary", **kwargs):
    session, dispatch = (
        (service.reference, service.reference_action)
        if pane == "reference"
        else (service.session, service.action)
    )
    return dispatch({"name": name, "revision": session.revision, **kwargs})


def test_reference_keeps_exact_source_and_repeated_deck_occurrence(tmp_path):
    card = Card(
        meta={"card_id": "sabueso:protein:test:repeated", "entity_type": "protein"}
    )
    service = _Service(tmp_path, _DeckSession(Deck([card, card]), tmp_path))
    outer = service.panel()
    first_member, second_member = (item["ref"] for item in outer["items"])
    first = act(service, "open", item_ref=first_member)
    copied = pin(service)
    assert copied["revision"] != first["revision"]
    assert copied["view_ref"] == first["view_ref"]
    assert copied["deck_context"]["member_ref"] == first_member
    assert service.reference.explorer._captures is service.session.explorer._captures
    assert (
        service.reference.card_session.explorer
        is not service.session.card_session.explorer
    )

    act(service, "deck")
    second = act(service, "open", item_ref=second_member)
    assert service.reference.panel() == copied
    sources = act(service, "topic", pane="reference", topic="sources")
    assert sources["view_ref"] != copied["view_ref"]
    back = act(service, "back", pane="reference")
    assert back["view_ref"] == first["view_ref"]
    assert back["deck_context"]["member_ref"] == first_member
    assert act(service, "deck", pane="reference")["view_ref"] == outer["view_ref"]
    assert service.panel() == second


def test_scoped_reference_is_independent_and_falls_back_when_cache_is_missing(
    tmp_path, monkeypatch
):
    card = Card(
        meta={"card_id": "sabueso:protein:test:repeated", "entity_type": "protein"}
    )
    service = _Service(tmp_path, _DeckSession(Deck([card, card]), tmp_path))
    path = tmp_path / "original.json.gz"
    save_workspace(service, path)
    raw = path.read_bytes()
    cache = service.scope_cache = WorkspaceScope(tmp_path)
    service.load_reading(raw)
    deck = service.load_reading(raw)
    member = deck["items"][1]["ref"]
    overview = act(service, "open", item_ref=member)
    primary = service.session
    assert primary.original == raw
    before = service.workspace_state()
    native = primary.reading.card_session.explorer._session
    views = set(native["views"])

    with monkeypatch.context() as patch:
        patch.setattr(
            type(primary),
            "_complete",
            lambda self: pytest.fail(
                "A warm reference should use independently restored scope"
            ),
        )
        assert service.response(overview)["panel"]["can_pin_reference"]
        copied = pin(service)
        assert copied["view_ref"] == overview["view_ref"]
        assert copied["deck_context"]["member_ref"] == member
        assert service.reference.lease is not primary.lease
        assert service.reference.reading.card_session.explorer._session is not native
        sources = act(service, "topic", pane="reference", topic="sources")
        assert sources["view_ref"] != copied["view_ref"]
        assert act(service, "back", pane="reference")["view_ref"] == copied["view_ref"]
        assert act(service, "deck", pane="reference")["view_ref"] == deck["view_ref"]

    monkeypatch.setattr(cache, "lookup", lambda *args, **kwargs: None)
    complete = pin(service)
    assert complete["view_ref"] == overview["view_ref"]
    assert complete["deck_context"]["member_ref"] == member
    assert isinstance(service.reference, _DeckSession)
    assert service.session is primary and service.workspace_state() == before
    assert set(native["views"]) == views
    assert service.panel()["view_ref"] == overview["view_ref"]
    assert path.read_bytes() == raw


def test_reference_source_visit_is_absent_from_primary_saved_capture(tmp_path):
    card = Card(meta={"entity_type": "protein"})
    service = _Service(tmp_path, _Session.from_card(card, tmp_path))
    primary = service.panel()
    native = service.session.explorer._session
    pin(service)
    primary_views = set(native["views"])
    opened = act(service, "topic", pane="reference", topic="sources")
    assert opened["view_ref"] != primary["view_ref"]
    assert set(native["views"]) == primary_views
    assert (
        service.reference.explorer.access._captures
        is service.session.explorer.access._captures
    )

    import gzip
    import json

    service.workspace({"revision": primary["revision"], "resolution_revision": ""})
    with gzip.open(service.workspace_saved[0], "rt", encoding="utf-8") as stream:
        saved = json.load(stream)
    assert opened["view_ref"] not in json.dumps(saved)


def test_stale_reference_actions_and_refused_changes_preserve_both_panes(tmp_path):
    card = Card()
    card.unknown_stored["example"] = "retained"
    service = _Service(tmp_path, _Session.from_card(card, tmp_path))
    primary = service.panel()
    original = pin(service)
    with pytest.raises(ArgumentError):
        pin(service, primary="stale")
    with pytest.raises(ArgumentError):
        pin(service, reference="stale")
    with pytest.raises(ArgumentError):
        service.reference_action({"name": "back", "revision": primary["revision"]})
    with pytest.raises(ArgumentError):
        act(service, "open", pane="reference", item_ref="foreign")
    with pytest.raises(ArgumentError):
        act(service, "save", pane="reference")
    with pytest.raises(ArgumentError):
        service.load_card({})
    with pytest.raises(StorageError):
        service.load_reading(b"invalid")
    assert service.reference.panel() == original
    assert service.panel() == primary
    replacement = pin(service)
    assert replacement["revision"] != original["revision"]
    with pytest.raises(ArgumentError):
        service.reference_action({"name": "close", "revision": original["revision"]})
    assert act(service, "close", pane="reference") is None
    with pytest.raises(ArgumentError):
        service.reference_action({"name": "back", "revision": replacement["revision"]})
    assert service.panel() == primary
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("deck", [False, True], ids=["card", "deck"])
def test_reference_is_temporary_in_saved_workspaces(tmp_path, deck):
    card = Card()
    card.unknown_stored["example"] = {"unitless": 33.0}
    session = (
        _DeckSession(Deck([card, card]), tmp_path)
        if deck
        else _Session.from_card(card, tmp_path)
    )
    service = _Service(tmp_path, session)
    args = {"revision": session.revision, "resolution_revision": ""}
    saved = service.workspace(args)
    path = service.workspace_saved[0]
    original = path.read_bytes()
    pin(service)
    act(
        service,
        "metadata" if deck else "topic",
        pane="reference",
        **({} if deck else {"topic": "sources"}),
    )
    assert service.workspace_state() == saved["workspace_state"]
    assert service.panel() == saved["panel"]
    assert path.read_bytes() == original

    service.workspace(args, reopen=True)
    assert service.reference is None
    assert service.panel()["view_ref"] == saved["panel"]["view_ref"]
    reread = pin(service)
    assert reread["mode"] == "saved"
    assert reread["view_ref"] == saved["panel"]["view_ref"]
    assert path.read_bytes() == original
