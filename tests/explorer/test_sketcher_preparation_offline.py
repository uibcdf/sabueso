"""Bounded worker supervision and authenticated preparation admission."""

import asyncio
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

import pytest

from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError
from sabueso.explorer import _sketcher
from sabueso.explorer import _sketcher_preparation as jobs
from sabueso.explorer._deck_session import _DeckSession
from sabueso.explorer._service import _Service
from sabueso.explorer._sketcher import _PGA_DRAWING, _Sketcher
from sabueso.tools.card.small_molecule import single_molecule_card
from sabueso.tools.db.pdb_ccd import FixtureCCDClient


def _before_formula_mass(card):
    # Project the archived field set without changing the original CCD declaration.
    earlier = Card.from_dict(card.to_dict())
    mass = earlier.sections["properties"]["physchem"].pop("molecular_weight")
    (support,) = mass["source_assertion_ids"]
    fact = earlier.source_assertion_store.store.pop(support)
    assert fact["field_path"] == "properties.physchem.molecular_weight"
    assert fact["source_metadata"]["record_path"] == ["chem_comp", "formula_weight"]
    return earlier


def test_public_bts_mass_revision_keeps_original_drawing_input():
    data = Path(__file__).resolve().parents[2] / "temp_data"
    ccd = FixtureCCDClient(data)
    card = single_molecule_card(ccd=ccd.components(["BTS"]))
    assert card.pinned_ref() == _sketcher._CCD_MASS_CARD
    earlier = _before_formula_mass(card)
    earlier.meta["schema_version"] = "0.3.14"
    assert (
        earlier.pinned_ref().split("@sha256:")[1]
        == "e15b3e19d1caa2b95021c712b0881f1574db12d46d4c296edc91962c05b7ae05"
    )
    assert earlier.relationships("same_as") == card.relationships("same_as")


def test_public_pga_preparation_reuses_the_exact_retained_declaration(
    monkeypatch, tmp_path
):
    data = Path(__file__).resolve().parents[2] / "temp_data"
    ccd = FixtureCCDClient(data)
    card = single_molecule_card(ccd=ccd.components(["PGA"]))
    previous = _before_formula_mass(card)
    historical_payload = previous.to_dict()
    historical_payload["meta"]["schema_version"] = "0.3.14"
    historical = Card.from_dict(historical_payload)
    revised = Card.from_dict(card.to_dict())
    revised.meta["label"] = "A distinct capture of the same molecule"

    profile = json.loads(_PGA_DRAWING.read_text(encoding="utf-8"))
    assert historical.pinned_ref() == profile["card_ref"]
    assert profile["compatible_card_refs"] == [previous.pinned_ref(), card.pinned_ref()]
    assert historical.relationships("same_as") == card.relationships("same_as")
    assert revised.pinned_ref() != card.pinned_ref()
    assert (
        profile["source_sha256"]
        == hashlib.sha256((data / "pdb_ccd" / "PGA.json").read_bytes()).hexdigest()
    )
    bundle = tmp_path / "illustrative-bts.zip"
    with ZipFile(bundle, "w") as archive:
        archive.writestr(
            "binding.json",
            json.dumps(
                {
                    "consumerContext": {
                        "sourceAssertionId": "unused",
                        "card": "unused",
                    },
                    "sourceSha256": "unused",
                }
            ),
        )
        archive.writestr("document.json", "{}")
        archive.writestr("source.json", "{}")
    monkeypatch.setattr(
        _sketcher, "_ARCHIVE_SHA256", hashlib.sha256(bundle.read_bytes()).hexdigest()
    )
    sketcher = _Sketcher(bundle)
    cards = [card, revised, historical, card, previous]
    reading = _DeckSession(Deck(cards), tmp_path)
    refs = [item["ref"] for item in reading.panel()["items"]]

    def act(name, **options):
        return reading.dispatch({"name": name, "revision": reading.revision, **options})

    for index in (0, 2, 3, 4):
        panel = act("open", item_ref=refs[index])
        drawing = sketcher.describe(reading, panel)
        assert drawing["deck_occurrence"] == refs[index]
        assert drawing["card_ref"] == cards[index].pinned_ref()
        assert drawing["source_assertion_id"] == profile["assertion_id"]
        request, expected = sketcher.preparation_request(reading, panel)
        assert expected == profile["document"]
        assert request["original"] == expected["original"]
        assert request["context"] == expected["context"]
        act("deck")

    changed = act("open", item_ref=refs[1])
    assert sketcher.describe(reading, changed) is None
    with pytest.raises(ArgumentError, match="supported retained ligand"):
        sketcher.preparation_request(reading, changed)


def test_renderer_prefix_admits_only_its_pinned_complete_resources(
    tmp_path, monkeypatch
):
    root = tmp_path / "share" / "molsyssketcher"
    (root / "dist").mkdir(parents=True)
    files = {"dist/index.js": b"approved module", "dist/index.d.ts": b"declaration"}
    for name, data in files.items():
        (root / name).write_bytes(data)
    manifest = root / "asset-manifest.json"
    original = json.dumps(
        {
            "files": [
                {"path": name, "sha256": hashlib.sha256(data).hexdigest()}
                for name, data in files.items()
            ]
        }
    ).encode()
    manifest.write_bytes(original)
    monkeypatch.setattr(
        _sketcher, "_RENDERER_MANIFEST_SHA256", hashlib.sha256(original).hexdigest()
    )
    loaded = _sketcher._renderer_modules(tmp_path)
    assert loaded == {"index.js": files["dist/index.js"]}

    entry = root / "dist/index.js"
    entry.write_bytes(b"changed")
    with pytest.raises(ArgumentError, match="resource changed"):
        _sketcher._renderer_modules(tmp_path)
    assert loaded["index.js"] == files["dist/index.js"]
    entry.write_bytes(files["dist/index.js"])

    extra = root / "dist/unlisted.js"
    extra.touch()
    with pytest.raises(ArgumentError, match="unlisted resources"):
        _sketcher._renderer_modules(tmp_path)
    extra.unlink()

    manifest.write_bytes(original + b"\n")
    with pytest.raises(ArgumentError, match="verified experimental.*prefix"):
        _sketcher._renderer_modules(tmp_path)


def _worker(tmp_path, monkeypatch, behavior):
    path = tmp_path / "worker.pyz"
    raw = (
        "import json, sys, time\n"
        "payload = json.load(sys.stdin)\n"
        "expected = {'kind': 'molecular-preparation-result', 'schemaVersion': 1, "
        "'document': payload.get('document')}\n" + behavior + "\n"
    ).encode()
    path.write_bytes(raw)
    monkeypatch.setattr(jobs, "WORKER_SHA256", hashlib.sha256(raw).hexdigest())
    return path


def test_first_drawing_keeps_its_complete_response_bound_to_the_reading(
    tmp_path, monkeypatch
):
    path = _worker(
        tmp_path,
        monkeypatch,
        "expected['document'] = {'id': payload['documentId'], "
        "'original': payload['original'], 'context': payload['context'], "
        "'provider': {'name': 'RDKit'}}\n"
        "expected['exports'] = {'mol': 'native mol', 'smiles': 'literal'}\n"
        "print(json.dumps(expected))",
    )
    request = {"documentId": "new", "original": {"data": "literal"}, "context": {}}

    async def exercise():
        reading = "first"
        owner = jobs._SketcherPreparation(path, lambda: ("workspace", reading))
        try:
            rejected = owner.start(request, jobs._FirstDrawing({"name": "other"}))
            await asyncio.wait_for(owner.task, timeout=4)
            failure = owner.status(rejected["job_ref"])
            assert failure["code"] == "worker_failed" and "result" not in failure

            started = owner.start(request, jobs._FirstDrawing({"name": "RDKit"}))
            assert started["request"] == request and "result" not in started
            ref = started["job_ref"]
            await asyncio.wait_for(owner.task, timeout=4)
            result = owner.status(ref)
            assert result["state"] == "ready" and result["document"] is None
            assert result["result"]["exports"]["mol"] == "native mol"

            reading = "second"
            retired = owner.status(ref)
            assert retired["state"] == "cancelled" and "result" not in retired
        finally:
            await owner.close()

    asyncio.run(exercise())


@pytest.mark.parametrize(
    ("behavior", "state", "code"),
    [
        ("print(json.dumps(expected))", "ready", None),
        (
            "expected['document']['atom'] = 0.0; print(json.dumps(expected))",
            "ready",
            None,
        ),
        (
            "print(json.dumps({'status':'failed','code':'MSS-RDKIT-MALFORMED'})); sys.exit(2)",
            "failed",
            "MSS-RDKIT-MALFORMED",
        ),
        ("time.sleep(60)", "failed", "timeout"),
        ("print('x' * 600000)", "failed", "worker_failed"),
        (
            "expected['document']['atom'] = False; print(json.dumps(expected))",
            "failed",
            "worker_failed",
        ),
        (
            'print(json.dumps(expected).replace(\'"atom": 0\', \'"atom": 1, "atom": 0\'))',
            "failed",
            "worker_failed",
        ),
        (
            "expected['exports'] = {'value': float('nan')}; print(json.dumps(expected))",
            "failed",
            "worker_failed",
        ),
        (
            "expected['exports'] = {'value': 1e100}; print(json.dumps(expected).replace('1e+100', '1e1000'))",
            "failed",
            "worker_failed",
        ),
    ],
)
def test_worker_result_and_refusals(tmp_path, monkeypatch, behavior, state, code):
    path = _worker(tmp_path, monkeypatch, behavior)
    if code == "timeout":
        monkeypatch.setattr(jobs, "DEADLINE_SECONDS", 0.15)
    document = {"atom": 0}

    async def exercise():
        owner = jobs._SketcherPreparation(path, lambda: ("workspace", "current"))
        staged = owner.worker
        path.write_text("changed after admission")
        try:
            started = owner.start({"document": document}, document)
            assert started["state"] == "running"
            await asyncio.wait_for(owner.task, timeout=4)
            result = owner.status(started["job_ref"])
            assert result["state"] == state and result["code"] == code
            assert result["document"] == (document if state == "ready" else None)
        finally:
            await owner.close()
        assert not staged.exists()

    asyncio.run(exercise())


@pytest.mark.parametrize("action", ["cancel", "navigate", "close"])
def test_pending_child_reaped_before_worker_slot_releases(
    tmp_path, monkeypatch, action
):
    archive = _worker(tmp_path, monkeypatch, "time.sleep(60)")
    create_process = asyncio.create_subprocess_exec

    async def exercise():
        workspace = "first"
        processes = []
        started = asyncio.Event()

        async def capture(*args, **kwargs):
            process = await create_process(*args, **kwargs)
            processes.append(process)
            started.set()
            return process

        monkeypatch.setattr(asyncio, "create_subprocess_exec", capture)
        owner = jobs._SketcherPreparation(archive, lambda: ("workspace", workspace))
        document = {"atom": 0}
        first = owner.start({"document": document}, document)["job_ref"]
        try:
            await asyncio.wait_for(started.wait(), timeout=4)
            assert processes[0].returncode is None
            if action == "close":
                await owner.close()
            else:
                if action == "navigate":
                    workspace = "second"
                else:
                    assert owner.cancel(first)["cancel_requested"]
                with pytest.raises(ArgumentError, match="still finishing"):
                    owner.start({"document": document}, document)
                if action == "navigate":
                    owner.reading_changed()
                await asyncio.wait_for(owner.task, timeout=4)
            assert owner.status(first)["state"] == "cancelled"
            assert owner.status(first)["document"] is None
            assert processes[0].returncode is not None
        finally:
            await owner.close()

    asyncio.run(exercise())


def test_auth_request_and_completed_job_belong_to_original_revision(
    tmp_path, monkeypatch
):
    pytest.importorskip("aiohttp")
    archive = _worker(tmp_path, monkeypatch, "print(json.dumps(expected))")

    async def exercise():
        from aiohttp import CookieJar
        from aiohttp.test_utils import TestClient, TestServer

        service = _Service(tmp_path)
        panel = service.load_card(Card().to_dict())
        document = {"atom": 0}
        service.sketcher = SimpleNamespace(
            describe=lambda *_: None,
            preparation_request=lambda *_: ({"document": document}, document),
        )
        service.sketcher_preparation = jobs._SketcherPreparation(
            archive, service._preparation_revision
        )
        async with TestClient(
            TestServer(service.application()), cookie_jar=CookieJar(unsafe=True)
        ) as client:
            service.origin = str(client.make_url("/")).rstrip("/")
            origin = {"Origin": service.origin}
            route = "/api/sketcher/prepare"
            body = {"revision": panel["revision"]}
            assert (await client.post(route, json=body, headers=origin)).status == 403
            await client.post("/auth", json={"token": service.token}, headers=origin)
            assert (await client.post(route, json=body)).status == 403
            assert (
                await client.post(
                    route, json={**body, "smiles": "foreign"}, headers=origin
                )
            ).status == 400
            reply = await client.post(route, json=body, headers=origin)
            assert reply.status == 202
            ref = (await reply.json())["job_ref"]
            await asyncio.wait_for(service.sketcher_preparation.task, timeout=4)
            assert (await (await client.get(f"{route}/{ref}")).json())[
                "document"
            ] == document
            await client.post(
                "/api/action", json={**body, "name": "overview"}, headers=origin
            )
            stale = await (await client.get(f"{route}/{ref}")).json()
            assert stale["state"] == "cancelled" and stale["document"] is None
            assert (await client.post(route, json=body, headers=origin)).status == 400

    asyncio.run(exercise())


def test_unavailable_or_changed_archive_preserves_the_optional_surface(tmp_path):
    async def exercise():
        missing = tmp_path / "missing.pyz"
        changed = tmp_path / "changed.pyz"
        changed.write_bytes(b"print('foreign')")
        for path, message in [(missing, "unavailable"), (changed, "verified")]:
            manager = jobs._SketcherPreparation(path, lambda: ("workspace", "reading"))
            assert message in manager.error
            assert manager.worker is None
            with pytest.raises(ArgumentError, match=message):
                manager.start({}, {})
            await manager.close()

    asyncio.run(exercise())
