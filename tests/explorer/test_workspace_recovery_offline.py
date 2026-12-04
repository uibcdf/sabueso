"""Private recovery keeps a complete admitted reading across service lifetimes."""

import asyncio
import os
from threading import Event

import pytest

from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.explorer import _workspace_recovery
from sabueso.explorer._deck_session import _DeckSession
from sabueso.explorer._service import _Service
from sabueso.explorer._workspace import read_workspace
from sabueso.explorer._workspace_save import _BackgroundSave, _SaveCapture
from sabueso.explorer._workspace_scope import _point


def _service(directory):
    card = Card(meta={"card_id": "sabueso:protein:test:recovery"})
    card.source_assertion_store.add(
        make_source_assertion(
            "names.canonical_name", "Synthetic", "test", "r1", "fixture"
        )
    )
    owner = _Service(directory, _DeckSession(Deck([card, card]), directory))
    owner.recovery = _workspace_recovery._WorkspaceRecovery(directory)
    owner.recovery.open()
    return owner


def _act(owner, name, **options):
    return owner.action({"name": name, "revision": owner.session.revision, **options})


def _revisions(owner):
    state = owner.workspace_state()
    return {
        "revision": state["reading_revision"],
        "resolution_revision": state["resolution_revision"],
        "state_ref": state["state_ref"],
    }


async def _until(predicate):
    async with asyncio.timeout(20):
        while not predicate():
            await asyncio.sleep(0.01)


@pytest.mark.parametrize("decision", ["recover", "discard", "corrupt"])
def test_workspace_recovery_recovers_or_discards_an_offered_checkpoint(
    tmp_path, monkeypatch, decision
):
    pytest.importorskip("aiohttp")
    from aiohttp import CookieJar
    from aiohttp.test_utils import TestClient, TestServer

    monkeypatch.setattr(_workspace_recovery, "POLL_SECONDS", 0.01)
    monkeypatch.setattr(_workspace_recovery, "IDLE_SECONDS", 0)

    async def run():
        original = _service(tmp_path)
        original.workspace(
            {"revision": original.session.revision, "resolution_revision": ""}
        )
        portable = original.workspace_saved[0]
        portable_bytes = portable.read_bytes()
        root = original.panel()
        card = _act(original, "open", item_ref=root["items"][1]["ref"])
        sources = _act(original, "topic", topic="sources")
        detail = _act(original, "open", item_ref=sources["items"][0]["ref"])
        native = original.session.card_session.current.native_payload
        original.recovery.start(original)
        await _until(lambda: original.recovery.revision == original._workspace_revision)
        await original.recovery.stop()
        original.recovery.release()
        original._save_executor.shutdown()
        assert portable.read_bytes() == portable_bytes
        assert original.workspace_state()["status"] == "unsaved"

        checkpoint = original.recovery.checkpoint
        checkpoint_bytes = checkpoint.read_bytes()
        complete, _, _ = read_workspace(checkpoint, tmp_path)
        point = _point(complete)
        if decision == "corrupt":
            checkpoint.write_bytes(b"invalid saved workspace")
        restarted = _service(tmp_path)
        previous = restarted.panel()
        try:
            async with TestClient(
                TestServer(restarted.application()), cookie_jar=CookieJar(unsafe=True)
            ) as client:
                restarted.origin = str(client.make_url("/")).rstrip("/")
                headers = {"Origin": restarted.origin}
                assert (
                    await client.post(
                        "/auth", json={"token": restarted.token}, headers=headers
                    )
                ).status == 200
                status = await (await client.get("/api/recovery")).json()
                assert status["recovery"]["status"] == "offered"
                assert restarted.panel() == previous
                if decision == "discard":
                    response = await client.post(
                        "/api/recovery-discard", json={}, headers=headers
                    )
                    assert response.status == 200
                    assert restarted.panel() == previous and not checkpoint.exists()
                    return
                request = _revisions(restarted)
                stale = await client.post(
                    "/api/recovery-open",
                    json={**request, "state_ref": "stale"},
                    headers=headers,
                )
                assert stale.status == 400
                response = await client.post(
                    "/api/recovery-open", json=request, headers=headers
                )
                if decision == "corrupt":
                    assert response.status == 400
                    assert restarted.panel() == previous and restarted.recovery.offered
                    assert checkpoint.read_bytes() == b"invalid saved workspace"
                    return
                assert response.status == 200
                recovered = await response.json()
                assert recovered["panel"]["view_ref"] == detail["view_ref"]
                assert recovered["workspace_state"]["status"] == "unsaved"
                assert recovered["workspace_saved_file"] is None
                assert _point(restarted.session) == point
                assert restarted.session.card_session.current.native_payload == native
                assert restarted.panel()["deck_context"]["entry_position"] == 1
                for expected in (sources, card, root):
                    assert _act(restarted, "back")["view_ref"] == expected["view_ref"]
                assert checkpoint.read_bytes() == checkpoint_bytes
                restarted.workspace(
                    {"revision": restarted.session.revision, "resolution_revision": ""}
                )
                assert not checkpoint.exists()
        finally:
            restarted.recovery.release()
            assert portable.read_bytes() == portable_bytes

    asyncio.run(run())


def test_recovery_preserves_previous_checkpoint_when_position_changes(
    tmp_path, monkeypatch
):
    async def run():
        owner = _service(tmp_path)
        store = owner.recovery
        try:
            job = _BackgroundSave(owner._workspace_revision)
            await store._write(owner, job, _SaveCapture.detach(owner))
            original, _, _ = read_workspace(store.checkpoint, tmp_path)
            previous = store.checkpoint.read_bytes()
            assert _point(original) == _point(owner.session)
            _act(owner, "open", item_ref=owner.panel()["items"][1]["ref"])
            job = _BackgroundSave(owner._workspace_revision)
            write = job.write
            staged, release = Event(), Event()

            def pause(*args):
                result = write(*args)
                staged.set()
                assert release.wait(10)
                return result

            monkeypatch.setattr(job, "write", pause)
            task = asyncio.create_task(
                store._write(owner, job, _SaveCapture.detach(owner))
            )
            try:
                await _until(staged.is_set)
                assert store.staged.exists()
                _act(owner, "topic", topic="sources")
            finally:
                release.set()
                await task
            assert store.checkpoint.read_bytes() == previous
            assert not store.staged.exists()
            assert store.descriptor(owner._workspace_revision)["status"] == "earlier"
        finally:
            owner._save_executor.shutdown()
            store.release()

    asyncio.run(run())


def test_recovery_lease_and_directory_ownership(tmp_path):
    first = _workspace_recovery._WorkspaceRecovery(tmp_path)
    first.open()
    rival = _workspace_recovery._WorkspaceRecovery(tmp_path)
    try:
        rival.open()
        assert rival.descriptor("revision")["status"] == "unavailable"
        caller = tmp_path / "caller.json.gz"
        caller.write_bytes(b"caller file")
        if os.name == "posix":
            first.checkpoint.symlink_to(caller)
            first.retire_current()
            assert first.checkpoint.is_symlink()
        assert caller.read_bytes() == b"caller file"
    finally:
        rival.release()
        first.release()
    unowned = _workspace_recovery._WorkspaceRecovery(tmp_path / "unowned")
    unowned.directory.mkdir(parents=True, mode=0o700)
    unowned.checkpoint.write_bytes(b"unowned file")
    unowned.open()
    assert unowned.descriptor("revision")["status"] == "unavailable"
    assert unowned.checkpoint.read_bytes() == b"unowned file"
    unowned.release()
