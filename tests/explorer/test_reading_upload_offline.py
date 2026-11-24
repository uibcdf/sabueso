"""Original saved bytes receive through the same verifier as Python reading."""

import asyncio

import pytest

from sabueso.core.card import Card
from sabueso.core.errors import StorageError
from sabueso.core.exploration_transport import BYTE_LIMIT
from sabueso.explorer import _service
from sabueso.explorer._service import _Service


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
        service.load_deck = lambda _: pytest.fail("Oversized Deck reached its loader")
        service.load_card = lambda _: pytest.fail("Oversized Card reached its loader")

        async with TestClient(
            TestServer(service.application()), cookie_jar=CookieJar(unsafe=True)
        ) as client:
            service.origin = str(client.make_url("/")).rstrip("/")
            headers = {"Origin": service.origin, "X-Sabueso-Revision": ""}
            await client.post("/auth", json={"token": service.token}, headers=headers)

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
            assert accepted == [payload]

    asyncio.run(run())
