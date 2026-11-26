"""Original saved bytes receive through the same verifier as Python reading."""

import asyncio
from threading import Event

import pytest

from sabueso.core.card import Card
from sabueso.core.errors import StorageError
from sabueso.core.exploration_transport import BYTE_LIMIT
from sabueso.explorer import _service
from sabueso.explorer._service import _Service
from sabueso.explorer._session import _Session


@pytest.mark.parametrize("compression", ["none", "gzip", "zstd"])
def test_original_upload_is_inert_and_keeps_exact_literal_types(
    tmp_path, monkeypatch, compression
):
    pytest.importorskip("aiohttp")
    card = Card(meta={"entity_type": "small_molecule"})
    original = {
        "float": 1.0,
        "large": 9007199254740993,
        "quantity": {"value": 0.5, "unit": "nanometer"},
        "unknown": None,
        "flag": False,
    }
    card.unknown_stored["synthetic"] = original
    explorer = card.explore()
    view = next(
        item for item in explorer.view("content").items() if item.label == "synthetic"
    ).open()
    path = tmp_path / "original"
    view.save(path, compression=compression)
    raw = path.read_bytes()

    def forbidden(*unused, **also_unused):
        raise AssertionError("Opening an original must not construct or acquire a Card")

    monkeypatch.setattr(Card, "from_dict", forbidden)
    service = _Service(tmp_path)
    panel = service.load_reading(raw)
    assert panel["mode"] == "saved" and panel["result_ref"] == view.result_ref
    assert service.session.current.native_payload == original
    assert type(service.session.current.native_payload["float"]) is float
    assert path.read_bytes() == raw
    before = service.session
    with pytest.raises(StorageError):
        service.load_reading(b"not an original saved reading")
    assert service.session is before


def test_actual_file_body_upload_and_stale_refusal(tmp_path):
    pytest.importorskip("aiohttp")
    view = Card().explore().overview()
    path = tmp_path / "original.json.gz"
    view.save(path, compression="gzip")

    async def run():
        from aiohttp import CookieJar
        from aiohttp.test_utils import TestClient, TestServer

        service = _Service(tmp_path)
        async with TestClient(
            TestServer(service.application()), cookie_jar=CookieJar(unsafe=True)
        ) as client:
            service.origin = str(client.make_url("/")).rstrip("/")
            headers = {"Origin": service.origin, "X-Sabueso-Revision": ""}
            await client.post("/auth", json={"token": service.token}, headers=headers)
            response = await client.get("/api/panel")
            assert (await response.json())["file_open_limits"] == {
                "card": 16 * 1024**2,
                "deck": 16 * 1024**2,
                "reading": BYTE_LIMIT,
            }
            response = await client.post(
                "/api/reading", data=path.read_bytes(), headers=headers
            )
            assert response.status == 200
            panel = (await response.json())["panel"]
            assert panel["mode"] == "saved" and panel["result_ref"] == view.result_ref
            response = await client.post(
                "/api/reading", data=path.read_bytes(), headers=headers
            )
            assert response.status == 400
            headers["X-Sabueso-Revision"] = panel["revision"]
            invalid = await client.post("/api/reading", data=b"{", headers=headers)
            assert invalid.status == 400
            response = await client.get("/api/panel")
            assert (await response.json())["panel"] == panel

    asyncio.run(run())


@pytest.mark.parametrize(
    "outcome", ["adopt", "cancel", "navigate", "reference", "superseded"]
)
def test_background_open_preserves_the_reading_until_verified_adoption(
    tmp_path, monkeypatch, outcome
):
    pytest.importorskip("aiohttp")
    incoming = Card(meta={"entity_type": "protein"})
    original = incoming.explore().overview()
    path = tmp_path / "original.json.gz"
    original.save(path, compression="gzip")
    raw = path.read_bytes()
    started, release = Event(), Event()
    prepare = _Service._prepare_reading

    def delayed(owner, data, *, progress=None):
        progress("verifying")
        started.set()
        assert release.wait(5)
        return prepare(owner, data, progress=progress)

    monkeypatch.setattr(_Service, "_prepare_reading", delayed)

    async def run():
        from aiohttp import CookieJar
        from aiohttp.test_utils import TestClient, TestServer

        card = Card(meta={"entity_type": "small_molecule"})
        session = _Session.from_card(card, tmp_path)
        service = _Service(tmp_path, session)
        async with TestClient(
            TestServer(service.application()), cookie_jar=CookieJar(unsafe=True)
        ) as client:
            service.origin = str(client.make_url("/")).rstrip("/")
            headers = {"Origin": service.origin}

            async def post(suffix, body):
                return await asyncio.wait_for(
                    client.post(f"/api/{suffix}", json=body, headers=headers), 3
                )

            async def read(suffix):
                response = await asyncio.wait_for(client.get(f"/api/{suffix}"), 3)
                return await response.json()

            try:
                assert (
                    await client.post(
                        "/auth", json={"token": service.token}, headers=headers
                    )
                ).status == 200
                before = await read("panel")
                revision = before["panel"]["revision"]
                upload = {
                    **headers,
                    "X-Sabueso-Revision": revision,
                    "X-Sabueso-Workspace": before["workspace_state"]["state_ref"],
                }
                response = await client.post(
                    "/api/reading-open", data=raw, headers=upload
                )
                assert response.status == 202
                job = (await response.json())["reading_open"]
                assert await asyncio.to_thread(started.wait, 3)
                pending = (await read("reading-open"))["reading_open"]
                assert pending == {**job, "phase": "verifying"}
                assert (await read("panel"))["panel"] == before["panel"]
                rejected = await client.post(
                    "/api/reading-open", data=raw, headers=upload
                )
                assert rejected.status == 400
                assert (
                    await post("reading-open-finish", {"ref": job["ref"]})
                ).status == 400

                if outcome == "navigate":
                    action = await post(
                        "action",
                        {"name": "topic", "revision": revision, "topic": "content"},
                    )
                    assert action.status == 200
                    assert (await action.json())["panel"]["view_ref"] != before[
                        "panel"
                    ]["view_ref"]
                elif outcome == "reference":
                    reference = await post(
                        "reference",
                        {"name": "pin", "revision": revision, "reference_revision": ""},
                    )
                    assert reference.status == 200
                elif outcome == "cancel":
                    cancel = await post("reading-open-cancel", {"ref": job["ref"]})
                    assert cancel.status == 200
                    assert (await read("reading-open"))["reading_open"][
                        "state"
                    ] == "discarded"

                retained = await read("panel")
                release.set()
                for _ in range(200):
                    active = (await read("reading-open"))["reading_open"]
                    if active is None or active["state"] == "finished":
                        break
                    await asyncio.sleep(0.01)
                else:
                    pytest.fail("The opened reading did not retire or complete")

                if outcome == "superseded":
                    replacement = await client.post(
                        "/api/reading-open", data=raw, headers=upload
                    )
                    assert replacement.status == 202
                    new_job = (await replacement.json())["reading_open"]
                    assert new_job["ref"] != job["ref"]
                    assert (
                        await post("reading-open-finish", {"ref": job["ref"]})
                    ).status == 400
                    await service.reading_open.job.worker
                    job = new_job

                completion = await post("reading-open-finish", {"ref": job["ref"]})
                if outcome in ("adopt", "superseded"):
                    assert completion.status == 200
                    opened = await completion.json()
                    assert opened["panel"]["view_ref"] == original.view_ref
                    assert service.session is not session
                else:
                    assert completion.status == 400
                    if outcome in ("navigate", "reference"):
                        assert (
                            "changed during verification"
                            in (await completion.json())["error"]
                        )
                    assert (await read("panel"))["panel"] == retained["panel"]
                    assert (await read("panel"))["reference"] == retained["reference"]
                    assert service.session is session
                assert (await read("reading-open"))["reading_open"] is None
                assert path.read_bytes() == raw
            finally:
                release.set()

    asyncio.run(run())


@pytest.mark.parametrize("chunked", [False, True])
def test_reading_upload_limit_is_inclusive_and_route_specific(
    tmp_path, monkeypatch, chunked
):
    pytest.importorskip("aiohttp")
    limits = {"card": 512, "deck": 512, "reading": 1024}
    monkeypatch.setattr(_service, "FILE_OPEN_LIMITS", limits)

    async def run():
        from aiohttp import CookieJar
        from aiohttp.test_utils import TestClient, TestServer

        service = _Service(tmp_path)
        accepted = []
        service.load_reading = accepted.append

        def prepare(payload, *, progress):
            accepted.append(payload)
            return None, None, [], False

        service.reading_open.prepare = prepare
        service.load_deck = lambda _: pytest.fail("Oversized Deck reached its loader")
        service.load_card = lambda _: pytest.fail("Oversized Card reached its loader")

        async with TestClient(
            TestServer(service.application()), cookie_jar=CookieJar(unsafe=True)
        ) as client:
            service.origin = str(client.make_url("/")).rstrip("/")
            headers = {"Origin": service.origin, "X-Sabueso-Revision": ""}
            await client.post("/auth", json={"token": service.token}, headers=headers)
            headers["X-Sabueso-Workspace"] = service.workspace_state()["state_ref"]

            async def chunks(payload):
                yield payload[:503]
                yield payload[503:]

            async def upload(kind, payload):
                return await client.post(
                    f"/api/{kind}",
                    data=chunks(payload) if chunked else payload,
                    headers=headers,
                )

            payload = b"x" * limits["reading"]
            assert (await upload("reading", payload)).status == 200
            oversized = await upload("reading", payload + b"x")
            assert (
                oversized.status == 413
                and "opening limit" in (await oversized.json())["error"]
            )
            assert (await upload("deck", payload)).status == 413
            assert (await upload("card", payload)).status == 413
            assert (await upload("reading-open", payload + b"x")).status == 413
            started = await upload("reading-open", payload)
            assert started.status == 202
            job = (await started.json())["reading_open"]
            await service.reading_open.job.worker
            finished = await client.post(
                "/api/reading-open-finish", json={"ref": job["ref"]}, headers=headers
            )
            assert finished.status == 200
            assert accepted == [payload, payload]

    asyncio.run(run())
