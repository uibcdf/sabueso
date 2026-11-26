"""Complete-workspace status is independent of native reading/layout saves."""

import asyncio
import hashlib
from threading import Event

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


@pytest.mark.parametrize(
    "outcome", ["publish", "cancel", "late_cancel", "write_failure"]
)
def test_background_save_binds_the_original_position(tmp_path, monkeypatch, outcome):
    pytest.importorskip("aiohttp")
    from aiohttp import CookieJar
    from aiohttp.test_utils import TestClient, TestServer

    from sabueso.explorer import _workspace
    from sabueso.explorer._workspace_save import _BackgroundSave

    owner = service(tmp_path)
    workspace(owner)
    old_path, old_digest = owner.workspace_saved
    old_contents = old_path.read_bytes()
    original = action(owner, "topic", topic="content")
    checkpoint = owner.workspace_state()
    started, release = Event(), Event()
    before_publish = _BackgroundSave._before_publish
    attempted = []

    def pause(job):
        attempted.append(job.ref)
        if outcome == "late_cancel":
            before_publish(job)
        started.set()
        assert release.wait(10), "The save test did not release its owned writer."
        if outcome != "late_cancel":
            before_publish(job)

    monkeypatch.setattr(_BackgroundSave, "_before_publish", pause)
    if outcome == "write_failure":
        link = _workspace.os.link

        def fail(source, destination, *args, **kwargs):
            if str(destination).startswith(str(tmp_path / "workspace-")):
                raise OSError("Synthetic publication failure")
            return link(source, destination, *args, **kwargs)

        monkeypatch.setattr(_workspace.os, "link", fail)

    async def run():
        async with TestClient(
            TestServer(owner.application()), cookie_jar=CookieJar(unsafe=True)
        ) as client:
            owner.origin = str(client.make_url("/")).rstrip("/")
            headers = {"Origin": owner.origin}
            assert (
                await client.post("/auth", json={"token": owner.token}, headers=headers)
            ).status == 200

            async def post(route, body, status=200):
                response = await asyncio.wait_for(
                    client.post(f"/api/{route}", json=body, headers=headers), 5
                )
                payload = await response.json()
                assert response.status == status, payload
                return payload

            async def get(route):
                response = await asyncio.wait_for(client.get(f"/api/{route}"), 5)
                return await response.json()

            requested = {
                "revision": checkpoint["reading_revision"],
                "resolution_revision": "",
                "state_ref": checkpoint["state_ref"],
            }
            stale = await post(
                "workspace-save-background", {**requested, "state_ref": "stale"}, 400
            )
            assert "workspace changed" in stale["error"]
            task = asyncio.create_task(
                post(
                    "workspace-save-background",
                    requested,
                    400 if outcome == "write_failure" else 200,
                )
            )
            try:
                assert await asyncio.to_thread(started.wait, 5)
                assert not task.done()
                progress = await get("workspace-save-progress")
                assert progress["phase"] == "writing"
                assert progress["cancel_ref"] == (
                    None if outcome == "late_cancel" else attempted[0]
                )
                repeated = await post("workspace-save-background", requested, 400)
                assert "current workspace save" in repeated["error"]
                changed = await post(
                    "action", {"name": "back", "revision": original["revision"]}
                )
                assert changed["panel"]["view_ref"] != original["view_ref"]
                assert changed["workspace_state"]["status"] == "unsaved"
                if outcome == "cancel":
                    assert await post(
                        "workspace-save-cancel", {"ref": progress["cancel_ref"]}
                    ) == {"cancellation_requested": True}
                    assert await get("workspace-save-progress") == {
                        "phase": "cancelling",
                        "cancel_ref": None,
                    }
                if outcome == "late_cancel":
                    assert await post(
                        "workspace-save-cancel", {"ref": attempted[0]}
                    ) == {"cancellation_requested": False}
            finally:
                release.set()
                saved = await task

            assert await get("workspace-save-progress") == {"phase": None}
            assert (await get("panel"))["panel"] == changed["panel"]
            assert (await get("workspace-state"))["workspace_state"] == changed[
                "workspace_state"
            ]
            assert old_path.read_bytes() == old_contents
            assert not list(tmp_path.glob(".sabueso-workspace-*"))
            if outcome in {"publish", "late_cancel"}:
                assert saved["saved_workspace_revision"] == checkpoint["state_ref"]
                published = tmp_path / saved["workspace_saved_file"]
                assert published != old_path and published.is_file()
                reopened = await post(
                    "workspace-reopen",
                    {
                        "revision": changed["panel"]["revision"],
                        "resolution_revision": "",
                    },
                )
                assert reopened["panel"]["view_ref"] == original["view_ref"]
                assert reopened["workspace_state"]["status"] == "saved"
            else:
                assert owner.workspace_saved == (old_path, old_digest)
                assert list(tmp_path.glob("workspace-*")) == [old_path]
                if outcome == "cancel":
                    assert saved == {"cancelled": True}
                else:
                    assert "Synthetic publication failure" in saved["error"]

    asyncio.run(run())
