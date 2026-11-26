"""A launcher can only observe a complete descriptor; caller paths stay owned."""

import asyncio
import json
import os
import signal
import stat
from pathlib import Path
from threading import Event
from types import SimpleNamespace

import pytest

from sabueso.core.card import Card
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.explorer import _service
from sabueso.explorer._service import (
    _publish_bootstrap,
    _read_original_file,
    _remove_bootstrap,
)


def test_bootstrap_is_complete_and_private_at_first_visibility(tmp_path, monkeypatch):
    path = tmp_path / "bootstrap.json"
    configuration = {"url": "http://127.0.0.1:12345/#token=synthetic"}
    link = os.link
    observations = []

    def receive(source, destination):
        assert not path.exists()
        observations.append(json.loads(Path(source).read_text()))
        link(source, destination)

    monkeypatch.setattr(os, "link", receive)
    owned = _publish_bootstrap(path, configuration)
    assert observations == [configuration]
    assert json.loads(path.read_text()) == configuration
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert list(tmp_path.iterdir()) == [path]
    _remove_bootstrap(path, owned)
    assert not path.exists()


def test_bootstrap_collision_and_failure_never_remove_caller_file(tmp_path):
    path = tmp_path / "caller.json"
    path.write_text("caller-owned")
    with pytest.raises(FileExistsError):
        _publish_bootstrap(path, {"url": "synthetic"})
    _remove_bootstrap(path, None)
    assert path.read_text() == "caller-owned"
    assert list(tmp_path.iterdir()) == [path]


def test_bootstrap_cleanup_leaves_replacement_and_symlink_untouched(tmp_path):
    path = tmp_path / "bootstrap.json"
    owned = _publish_bootstrap(path, {"url": "synthetic"})
    original = tmp_path / "original.json"
    path.rename(original)  # Keep the inode allocated while replacing its path.
    path.write_text("replacement")
    _remove_bootstrap(path, owned)
    assert path.read_text() == "replacement"
    path.unlink()
    path.symlink_to(original)
    _remove_bootstrap(path, owned)
    assert path.is_symlink()
    assert original.exists()


def test_local_startup_reading_has_an_inclusive_limit(tmp_path, monkeypatch):
    limit = 1024 * 1024
    monkeypatch.setitem(_service.FILE_OPEN_LIMITS, "reading", limit)
    path = tmp_path / "original.json"
    data = b"x" * limit
    path.write_bytes(data)
    assert _read_original_file(path) == data
    path.write_bytes(data + b"x")
    with pytest.raises(ArgumentError, match="1 MiB opening limit"):
        _read_original_file(path)
    with pytest.raises(StorageError, match="Cannot open the original reading"):
        _read_original_file(tmp_path / "missing.json")


@pytest.mark.parametrize("valid", [True, False])
def test_startup_publishes_the_window_before_original_verification(
    tmp_path, monkeypatch, valid
):
    pytest.importorskip("aiohttp")
    bootstrap = tmp_path / "bootstrap.json"
    path = tmp_path / "original.json"
    view = Card().explore().overview()
    if valid:
        view.save(path)
    else:
        path.write_text("{")
    original = path.read_bytes()
    ready, release = Event(), Event()
    prepare = _service._Service._prepare_reading

    def delayed(owner, selected, *, progress):
        assert selected == path
        progress("verifying")
        ready.set()
        assert release.wait(8)
        return prepare(owner, selected, progress=progress)

    monkeypatch.setattr(_service._Service, "_prepare_reading", delayed)

    async def run():
        from aiohttp import ClientSession, CookieJar

        loop = asyncio.get_running_loop()
        handlers = {}
        monkeypatch.setattr(loop, "add_signal_handler", handlers.__setitem__)
        task = asyncio.create_task(
            _service._run(
                SimpleNamespace(
                    bootstrap=bootstrap,
                    output_directory=tmp_path,
                    card=None,
                    deck=None,
                    reading=path,
                )
            )
        )

        async def wait_for(test):
            for _ in range(200):
                if test():
                    return
                await asyncio.sleep(0.01)
            pytest.fail("The expected startup control did not become available.")

        try:
            await wait_for(lambda: bootstrap.exists() and ready.is_set())
            origin, token = json.loads(bootstrap.read_bytes())["url"].split("/#token=")
            headers = {"Origin": origin}
            async with ClientSession(cookie_jar=CookieJar(unsafe=True)) as client:

                async def get(name):
                    async with client.get(f"{origin}/api/{name}") as response:
                        assert response.status == 200
                        return await response.json()

                async with client.post(
                    origin + "/auth", json={"token": token}, headers=headers
                ) as response:
                    assert response.status == 200
                pending = await get("panel")
                assert pending["panel"] is None
                job = pending["reading_open"]
                assert job["state"] == "working" and job["phase"] == "verifying"
                release.set()
                for _ in range(200):
                    if (await get("reading-open"))["reading_open"][
                        "state"
                    ] == "finished":
                        break
                    await asyncio.sleep(0.01)
                else:
                    pytest.fail("The original reading never finished.")
                async with client.post(
                    origin + "/api/reading-open-finish",
                    json={"ref": job["ref"]},
                    headers=headers,
                ) as response:
                    opened = await response.json()
                    if valid:
                        assert response.status == 200
                        assert opened["panel"]["view_ref"] == view.view_ref
                    else:
                        assert response.status == 400
                        assert (
                            "Cannot read this original saved reading" in opened["error"]
                        )
                        assert (await get("panel"))["panel"] is None
                assert (await get("reading-open"))["reading_open"] is None
        finally:
            release.set()
            if signal.SIGTERM in handlers:
                handlers[signal.SIGTERM]()
            else:
                task.cancel()
            await task

    asyncio.run(run())
    assert path.read_bytes() == original
    assert not bootstrap.exists()
