"""Complete-workspace status is independent of native reading/layout saves."""

import hashlib

import pytest

from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.explorer._deck_session import _DeckSession
from sabueso.explorer._service import _Service
from sabueso.explorer._session import _Session


def service(tmp_path):
    card = Card()
    card.unknown_stored["synthetic"] = {"value": 33.0, "rows": list(range(90))}
    return _Service(tmp_path, _Session.from_card(card, tmp_path))


def action(owner, name, **extra):
    return owner.action({"name": name, "revision": owner.session.revision, **extra})


def workspace(owner, *, reopen=False, **extra):
    return owner.workspace(
        {
            "revision": owner.session.revision if owner.session else "",
            "resolution_revision": owner.resolution.revision
            if owner.resolution
            else "",
            **extra,
        },
        reopen=reopen,
    )


def test_empty_native_save_full_save_and_later_navigation(tmp_path):
    empty = _Service(tmp_path)
    assert empty.workspace_state()["status"] == "empty"
    owner = service(tmp_path)
    assert owner.workspace_state()["status"] == "unsaved"
    action(owner, "save")
    assert owner.workspace_state()["status"] == "unsaved"
    workspace(owner)
    before = owner.workspace_state()
    assert before["status"] == "saved"
    # Reading-only saving changes its operational nonce, not persisted workspace content.
    action(owner, "save")
    assert owner.workspace_state()["status"] == "saved"
    assert owner.workspace_state()["state_ref"] == before["state_ref"]
    action(owner, "topic", topic="content")
    changed = owner.workspace_state()
    assert (
        changed["status"] == "unsaved" and changed["state_ref"] != before["state_ref"]
    )
    with pytest.raises(ArgumentError):
        owner.action({"name": "back", "revision": "stale"})
    assert owner.workspace_state() == changed


def test_failed_save_does_not_clear_unsaved_state_or_replace_original(
    tmp_path, monkeypatch
):
    owner = service(tmp_path)
    workspace(owner)
    original = owner.workspace_saved
    saved_bytes = original[0].read_bytes()
    action(owner, "topic", topic="content")
    changed = owner.workspace_state()
    current = owner.panel()

    def fail(*args, **kwargs):
        raise StorageError("Synthetic failed publication")

    monkeypatch.setattr("sabueso.explorer._workspace.save_workspace", fail)
    with pytest.raises(StorageError, match="Synthetic failed"):
        workspace(owner)
    assert owner.workspace_state() == changed
    assert owner.workspace_saved == original and original[0].read_bytes() == saved_bytes
    assert owner.panel() == current


def test_original_workspace_load_and_reopen_are_clean_without_changing_bytes(tmp_path):
    owner = service(tmp_path)
    action(owner, "topic", topic="content")
    workspace(owner)
    original = owner.workspace_saved[0]
    before = hashlib.sha256(original.read_bytes()).hexdigest()
    view = owner.panel()["view_ref"]
    action(owner, "overview")
    assert owner.workspace_state()["status"] == "unsaved"
    workspace(owner, reopen=True)
    assert owner.workspace_state()["status"] == "saved"
    assert owner.panel()["view_ref"] == view
    received = _Service(tmp_path / "received")
    received.load_reading(original.read_bytes())
    assert received.workspace_state()["status"] == "saved"
    assert received.workspace_saved is None  # An uploaded file is not an owned output.
    action(received, "back")
    assert received.workspace_state()["status"] == "unsaved"
    assert hashlib.sha256(original.read_bytes()).hexdigest() == before


def test_reopen_keeps_the_original_target_across_a_new_workspace_save(tmp_path):
    owner = service(tmp_path)
    original_view = owner.panel()["view_ref"]
    workspace(owner)
    original = owner.workspace_saved[0]

    changed_view = action(owner, "topic", topic="content")["view_ref"]
    workspace(owner)
    latest = owner.workspace_saved[0]
    assert latest != original and original.is_file()

    reopened = workspace(owner, reopen=True, saved_file=original.name)
    assert reopened["panel"]["view_ref"] == original_view
    assert reopened["workspace_state"]["status"] == "saved"
    assert reopened["workspace_saved_file"] == latest.name
    assert workspace(owner, reopen=True)["panel"]["view_ref"] == changed_view

    workspace(owner)
    before = owner.workspace_state()
    for name in (original.name, str(latest), f"../{latest.name}", None):
        with pytest.raises(ArgumentError, match="no longer available"):
            workspace(owner, reopen=True, saved_file=name)
        assert owner.workspace_state() == before


def test_named_reopen_verifies_the_previous_file_before_replacement(tmp_path):
    owner = service(tmp_path)
    workspace(owner)
    original = owner.workspace_saved[0]
    action(owner, "topic", topic="content")
    workspace(owner)
    latest = owner.workspace_saved
    owner.reference_action(
        {"name": "pin", "revision": owner.session.revision, "reference_revision": ""}
    )
    before = owner.panel(), owner.reference.panel(), owner.workspace_state()

    original.write_bytes(latest[0].read_bytes())
    with pytest.raises(StorageError, match="Workspace digest mismatch"):
        workspace(owner, reopen=True, saved_file=original.name)
    assert (owner.panel(), owner.reference.panel(), owner.workspace_state()) == before
    assert owner.workspace_saved == latest


def test_repeated_deck_occurrence_and_inner_reading_changes_are_unsaved(tmp_path):
    card = Card()
    owner = _Service(tmp_path, _DeckSession(Deck([card, card]), tmp_path))
    workspace(owner)
    refs = [item["ref"] for item in owner.panel()["items"]]
    action(owner, "open", item_ref=refs[1])
    assert owner.panel()["deck_context"]["entry_position"] == 1
    assert owner.workspace_state()["status"] == "unsaved"
    workspace(owner)
    action(owner, "topic", topic="content")
    assert owner.workspace_state()["status"] == "unsaved"
    action(owner, "save")
    assert owner.workspace_state()["status"] == "unsaved"
    workspace(owner, reopen=True)
    assert owner.workspace_state()["status"] == "saved"
    assert owner.panel()["deck_context"]["entry_position"] == 1


def test_output_failure_keeps_the_reading_available(tmp_path):
    owner = service(tmp_path / "output")
    (tmp_path / "output").write_text("Owned synthetic obstruction")
    before = owner.panel()
    with pytest.raises(StorageError, match="Cannot create the workspace output"):
        workspace(owner)
    assert owner.panel() == before
    assert owner.workspace_state()["status"] == "unsaved"
