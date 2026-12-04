"""Exact retained link queries acquire a fresh record without rewriting originals."""

import asyncio
import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path

import pytest

import sabueso
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.core.relationship_store import make_relationship
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.explorer._deck_session import _DeckSession
from sabueso.explorer._record_queries import current_item_query, reference_query
from sabueso.explorer._service import _Service
from sabueso.explorer._session import _Session
from sabueso.explorer._workspace import read_workspace, save_workspace
from sabueso.resolver import EntityResolver, FixtureRCSBClient, FixtureUniProtClient
from sabueso.tools.db.mondo import FixtureMONDOClient
from sabueso.tools.db.pdb_ccd import FixtureCCDClient
from sabueso.tools.db.pubchem import FixturePubChemClient

DATA = Path(__file__).resolve().parents[2] / "temp_data"


def synthetic_card(reference):
    card = Card(
        meta={"card_id": "sabueso:protein:uniprot:P52270", "entity_type": "protein"}
    )
    assertion = make_source_assertion(
        "relationships.associated_with",
        reference,
        "Synthetic",
        "record-query-admission-control",
        "2026-11-13",
        subject_ref="uniprot:P52270",
    )
    card.source_assertion_store.add(assertion)
    card.relationship_store.add(
        make_relationship(
            "uniprot:P52270",
            "associated_with",
            reference,
            source_assertion_ids=[assertion["id"]],
        )
    )
    return card


def act(service, name, **extra):
    return service.session.dispatch(
        {"revision": service.session.revision, "name": name, **extra}
    )


def links(service):
    act(service, "topic", topic="content")
    act(
        service,
        "open",
        item_ref=next(
            row["ref"]
            for row in service.panel()["items"]
            if row["label"] == "Relationships"
        ),
    )
    act(service, "related", item_ref=service.panel()["items"][0]["ref"])
    reading = (
        service.session.card_session
        if isinstance(service.session, _DeckSession)
        else service.session
    )
    return next(
        item.item_ref
        for item in reading.current.items()
        if item.cells["role"].value == "object"
    )


def body(service, item):
    return {
        "revision": service.session.revision,
        "resolution_revision": service.resolution.revision
        if service.resolution
        else "",
        "item_ref": item,
    }


@pytest.fixture
def resolver(monkeypatch):
    from sabueso.tools.db import _http

    monkeypatch.setattr(
        _http,
        "_urlopen",
        lambda *a, **k: pytest.fail("Record queries must use frozen public clients"),
    )
    native = EntityResolver(
        FixtureUniProtClient(DATA), rcsb_client=FixtureRCSBClient(DATA)
    )
    calls = []

    def resolve(query, **options):
        calls.append((query, options.copy()))
        if query.startswith("pdb.ligand:"):
            options["ccd_client"] = FixtureCCDClient(DATA)
        elif query.startswith("pubchem:"):
            options["pubchem_client"] = FixturePubChemClient(DATA)
        elif options.get("entity_type") == "disease":
            options["mondo_client"] = FixtureMONDOClient(DATA)
        else:
            options["resolver"] = native
        return sabueso.resolve(query, **options)

    resolve.calls = calls
    return resolve


async def ready(service):
    async def wait():
        while service.queries.descriptor()["state"] == "running":
            await asyncio.sleep(0.01)

    await asyncio.wait_for(wait(), 10)
    assert service.queries.descriptor()["state"] == "ready"


@pytest.mark.parametrize(
    "reference,kind,canonical,nature",
    [
        ("uniprot:P52270", "uniprot", "uniprot:P52270", "protein"),
        ("sabueso:protein:uniprot:P52270", "uniprot", "uniprot:P52270", "protein"),
        ("pdb.ligand:BTS", "pdb_ligand", "pdb.ligand:BTS", "small_molecule"),
        ("pubchem:3717450", "pubchem", "pubchem:3717450", "small_molecule"),
        ("mondo:MONDO:0001444", "disease", "mondo:MONDO:0001444", "disease"),
        ("pdb:1TCD", "pdb", "pdb:1TCD", None),
    ],
)
def test_fresh_record_query_keeps_original_relationship_and_exact_return(
    tmp_path, resolver, reference, kind, canonical, nature
):
    async def run():
        original = synthetic_card(reference)
        service = _Service(
            tmp_path, _Session.from_card(original, tmp_path), resolver=resolver
        )
        item = links(service)
        previous = service.panel()
        assert current_item_query(service.session, item)["reference"] == reference
        assert (
            next(row for row in previous["items"] if row["ref"] == item)[
                "query_record"
            ]["kind"]
            == kind
        )
        before = original.to_dict()
        try:
            job = service.queries.start(body(service, item), link=True)
            await ready(service)
            result = service.queries.open(
                {
                    "job_ref": job["ref"],
                    "revision": service.session.revision,
                    "resolution_revision": "",
                }
            )
            assert (
                resolver.calls[0][0] == canonical
                and resolver.calls[0][1]["profile"] == "identity@1"
            )
            assert result["resolution"]["kind"] == kind
            if nature:
                assert result["panel"]["profile"] == nature
            else:
                assert result["resolution"]["has_card"] is False
            assert original.to_dict() == before
            restored = service.return_query(
                {
                    "revision": service.session.revision,
                    "resolution_revision": service.resolution.revision,
                }
            )
            assert restored["panel"]["view_ref"] == previous["view_ref"]
            assert (
                restored["panel"]["items"] == previous["items"]
                and len(resolver.calls) == 1
            )
        finally:
            await service.queries.close()

    asyncio.run(run())


@pytest.mark.parametrize(
    "reference",
    [
        None,
        True,
        {},
        "P52270",
        "Triosephosphate isomerase",
        "https://example.org/uniprot:P52270",
        "chembl:CHEMBL123",
        "smiles:CCO",
        "uniprot:P52270@sha256:abc",
        "uniprot:P52270#SA_1",
        "sabueso:protein:uniprot:P52270@sha256:abc",
        "pubchem:0",
        "pdb.ligand:../../x",
        "mondo:MONDO:1",
        " uniprot:P52270",
        "sabueso:protein:pubchem:3717450",
        "sabueso:disease:uniprot:P52270",
        "sabueso:small_molecule:uniprot:P52270",
    ],
)
def test_names_ambiguous_namespaces_versions_urls_and_foreign_grammars_are_not_routes(
    reference,
):
    assert reference_query(reference) is None


def test_lookalike_extension_and_invisible_item_cannot_start_a_query(
    tmp_path, resolver
):
    async def run():
        card = Card()
        card.unknown_stored["fake"] = {"role": "object", "target_ref": "uniprot:P52270"}
        service = _Service(
            tmp_path, _Session.from_card(card, tmp_path), resolver=resolver
        )
        try:
            with pytest.raises(ArgumentError):
                service.queries.start(body(service, "invented"), link=True)
            assert all(row["query_record"] is None for row in service.panel()["items"])
            assert resolver.calls == [] and service.queries.job is None
        finally:
            await service.queries.close()

    asyncio.run(run())


def test_stale_or_rebound_link_is_refused_before_sources(tmp_path, resolver):
    async def run():
        service = _Service(
            tmp_path,
            _Session.from_card(synthetic_card("pdb.ligand:BTS"), tmp_path),
            resolver=resolver,
        )
        item = links(service)
        previous = body(service, item)
        act(service, "back")
        try:
            with pytest.raises(ArgumentError):
                service.queries.start(previous, link=True)
            with pytest.raises(ArgumentError):
                service.queries.start(body(service, item), link=True)
            with pytest.raises(ArgumentError):
                service.queries.start(
                    {**body(service, item), "target_ref": "uniprot:P60174"}, link=True
                )
            assert resolver.calls == [] and service.queries.job is None
        finally:
            await service.queries.close()

    asyncio.run(run())


@pytest.mark.parametrize("in_deck", [False, True])
@pytest.mark.parametrize("reader", ["complete", "prepared", "moved", "capacity"])
def test_saved_original_link_queries_preserve_whole_workspace_and_deck_return(
    tmp_path, resolver, monkeypatch, in_deck, reader
):
    from sabueso.explorer import _workspace
    from sabueso.explorer._workspace_save import _BackgroundSave, _SaveCapture
    from sabueso.explorer._workspace_scope import WorkspaceScope

    async def run():
        card = synthetic_card("pdb.ligand:BTS")
        session = (
            _DeckSession(Deck([card, card]), tmp_path)
            if in_deck
            else _Session.from_card(card, tmp_path)
        )
        service = _Service(tmp_path, session, resolver=resolver)
        entry = service.panel()
        if in_deck:
            selected = act(service, "search", text="P52270")
            act(service, "open", item_ref=selected["items"][1]["ref"])
            entry = selected
        links(service)
        before = tmp_path / "before.json.gz"
        save_workspace(service, before, compression="gzip")
        original_bytes = before.read_bytes()
        if reader != "complete":
            service.scope_cache = WorkspaceScope(tmp_path)
        with monkeypatch.context() as no_cards:
            no_cards.setattr(
                Card,
                "__init__",
                lambda *a, **k: pytest.fail(
                    "Original reading cannot reconstruct a Card"
                ),
            )
            service.load_reading(original_bytes)
            if service.scope_cache is not None:
                service.load_reading(original_bytes)
                assert service._indexed
        previous = service.panel()
        restored_item = next(
            row["ref"]
            for row in service.panel()["items"]
            if (row.get("query_record") or {}).get("reference") == "pdb.ligand:BTS"
        )
        try:
            job = service.queries.start(body(service, restored_item), link=True)
            await ready(service)
            if reader == "moved":
                previous = act(service, "back")
            opened = service.queries.open(
                {
                    "job_ref": job["ref"],
                    "revision": service.session.revision,
                    "resolution_revision": "",
                }
            )
            after = tmp_path / "after.json.gz"
            if reader == "complete":
                save_workspace(service, after, compression="gzip")
            else:
                capture = _SaveCapture.detach(service)
                admission = _workspace._admit_components
                calls = []

                def admit(bundle, *args, **kwargs):
                    calls.append(bundle["bundle_digest"])
                    return admission(bundle, *args, **kwargs)

                with monkeypatch.context() as save_check:
                    save_check.setattr(_workspace, "_admit_components", admit)
                    if reader == "capacity":
                        save_check.setattr(_workspace, "_RECENT_DECODED_LIMIT", 1)
                    receipt = _BackgroundSave(service._workspace_revision).write(
                        capture, after, service.scope_cache
                    )
                if reader == "prepared":
                    original = _workspace._decode(original_bytes)
                    saved = _workspace._decode(after.read_bytes())
                    assert calls == [receipt["bundle_digest"]]
                    assert saved["history"] == [original["current"]]
                    for kind in ("cards", "decks"):
                        assert all(
                            saved[kind][key] == value
                            for key, value in original[kind].items()
                        )

                    source, resolution = capture.resolution_history[0]
                    invalid = replace(
                        capture,
                        resolution_history=(
                            (replace(source, identity="wrong"), resolution),
                        ),
                    )
                    refused = tmp_path / "refused.json.gz"
                    with pytest.raises(StorageError, match="scoped return point"):
                        _BackgroundSave(service._workspace_revision).write(
                            invalid, refused, service.scope_cache
                        )
                    assert not refused.exists()
                else:
                    assert len(calls) == 2
            saved_bytes = after.read_bytes()
            with monkeypatch.context() as no_cards:
                no_cards.setattr(
                    Card, "__init__", lambda *a, **k: pytest.fail("No new Card")
                )
                restored = _Service(tmp_path, resolver=resolver)
                restored.load_reading(saved_bytes)
            assert not restored._indexed
            assert (
                restored.resolution.panel()["original_text"]
                == opened["resolution"]["original_text"]
            )
            restored.return_query(
                {
                    "revision": restored.session.revision,
                    "resolution_revision": restored.resolution.revision,
                }
            )
            assert restored.panel()["view_ref"] == previous["view_ref"]
            assert restored.panel()["items"] == previous["items"]
            if in_deck:
                assert restored.panel()["deck_context"]["entry_position"] == 1
                returned = act(restored, "deck")
                assert (
                    returned["view_ref"] == entry["view_ref"]
                    and returned["items"] == entry["items"]
                )
            assert (
                before.read_bytes() == original_bytes
                and after.read_bytes() == saved_bytes
            )
            assert len(resolver.calls) == 1
        finally:
            await service.queries.close()

    asyncio.run(run())


def test_prepared_query_reopens_with_an_independent_original_return(
    tmp_path, resolver, monkeypatch
):
    from sabueso.explorer import _workspace
    from sabueso.explorer._workspace_index import _Index
    from sabueso.explorer._workspace_save import _BackgroundSave, _SaveCapture
    from sabueso.explorer._workspace_scope import WorkspaceScope

    card = synthetic_card("pdb.ligand:BTS")
    origin = _Service(
        tmp_path, _DeckSession(Deck([card, card]), tmp_path), resolver=resolver
    )
    selected = act(origin, "search", text="P52270")
    act(origin, "open", item_ref=selected["items"][1]["ref"])
    links(origin)
    original_link_ref = origin.panel()["view_ref"]
    acquired = origin.resolve(
        {
            "kind": "pdb_ligand",
            "query": "pdb.ligand:BTS",
            "revision": origin.session.revision,
            "resolution_revision": "",
        }
    )
    path = tmp_path / "saved-query.json.gz"
    receipt = save_workspace(origin, path)
    original = path.read_bytes()

    cold = _Service(tmp_path, resolver=resolver)
    cache = cold.scope_cache = WorkspaceScope(tmp_path)
    cold.load_reading(original)
    assert not cold._indexed
    original_reading = cold.resolution_history[0][0].fork()
    original_link = original_reading.panel()
    original_deck = original_reading.dispatch(
        {"name": "deck", "revision": original_reading.revision}
    )
    assert original_link["view_ref"] == original_link_ref
    assert original_deck["view_ref"] == selected["view_ref"]
    warm = _Service(tmp_path, resolver=resolver)
    warm.scope_cache = cache
    warm.load_reading(original)
    assert warm._indexed
    assert warm.panel()["view_ref"] == acquired["panel"]["view_ref"]
    assert (
        warm.resolution.panel()["original_text"]
        == acquired["resolution"]["original_text"]
    )
    assert warm.resolution.panel()["mode"] == "saved"
    cached, report, history = read_workspace(
        path, tmp_path, receipt["bundle_digest"], _scope_cache=cache
    )
    assert cached.read_only and history[0][0].read_only
    assert report.panel()["original_text"] == warm.resolution.panel()["original_text"]

    admission, calls = _workspace._admit_components, []

    def admit(bundle, *args, **kwargs):
        calls.append(bundle["bundle_digest"])
        return admission(bundle, *args, **kwargs)

    copied = tmp_path / "copied-query.json.gz"
    with monkeypatch.context() as writer:
        writer.setattr(_workspace, "_admit_components", admit)
        _BackgroundSave(warm._workspace_revision).write(
            _SaveCapture.detach(warm), copied, cache
        )
    assert calls == [receipt["bundle_digest"]]
    assert copied.read_bytes() == original

    active = warm.session
    returned = warm.return_query(
        {
            "revision": warm.session.revision,
            "resolution_revision": warm.resolution.revision,
        }
    )
    panel = returned["panel"]
    assert panel["indexed"] and panel["view_ref"] == original_link["view_ref"]
    assert panel["items"] == original_link["items"]
    assert panel["deck_context"]["entry_position"] == 1
    assert returned["resolution"] is None and not returned["can_return_query"]
    with monkeypatch.context() as missing_scope:
        missing_scope.setattr(cache, "lookup", lambda *a, **k: None)
        assert (
            active.reference_copy().panel()["view_ref"] == acquired["panel"]["view_ref"]
        )
        assert warm.session.reference_copy().panel()["view_ref"] == panel["view_ref"]

    return_path = tmp_path / "saved-return.json.gz"
    _BackgroundSave(warm._workspace_revision).write(
        _SaveCapture.detach(warm), return_path, cache
    )
    saved_return, no_report, no_history = read_workspace(return_path, tmp_path)
    assert no_report is None and not no_history
    assert saved_return.panel()["view_ref"] == original_link["view_ref"]
    assert saved_return.panel()["deck_context"]["entry_position"] == 1
    returned_deck = act(warm, "deck")
    assert returned_deck["view_ref"] == original_deck["view_ref"]
    assert returned_deck["items"] == original_deck["items"]

    generation = active.lease.path
    record = cache.generations.receipt(active.proof[0])
    db = generation / "scope.sqlite"
    report_ref = _Index(db).fetch(record["manifest"])["current"]["report"]
    with closing(sqlite3.connect(db)) as connection, connection:
        assert (
            connection.execute(
                "DELETE FROM blocks WHERE ref = ?", (report_ref,)
            ).rowcount
            == 1
        )
    warm.load_reading(original)
    assert not warm._indexed
    assert (
        warm.resolution.panel()["original_text"]
        == acquired["resolution"]["original_text"]
    )
    warm.load_reading(original)
    assert warm._indexed and warm.session.lease.path != generation
    assert path.read_bytes() == original and len(resolver.calls) == 1


def test_prepared_query_history_keeps_reports_and_readings_independent(
    tmp_path, resolver, monkeypatch
):
    from sabueso.explorer import _workspace
    from sabueso.explorer._workspace_index import _Index
    from sabueso.explorer._workspace_save import _BackgroundSave, _SaveCapture
    from sabueso.explorer._workspace_scope import WorkspaceScope

    def revisions(service):
        return {
            "revision": service.session.revision if service.session else "",
            "resolution_revision": service.resolution.revision
            if service.resolution
            else "",
        }

    origin = _Service(tmp_path, resolver=resolver)
    queries = [
        ("pdb", "pdb:1TCD"),
        ("pdb_ligand", "pdb.ligand:BTS"),
        ("pdb", "pdb:1TCD"),
        ("disease", "mondo:MONDO:0000940"),
    ]
    answers = []
    for kind, query in queries:
        answer = origin.resolve({**revisions(origin), "kind": kind, "query": query})
        if kind == "pdb_ligand":
            answer = origin.response(act(origin, "topic", topic="sources"))
        answers.append(answer)
    assert answers[0]["panel"] is None
    assert answers[1]["panel"]["view_ref"] == answers[2]["panel"]["view_ref"]
    path = tmp_path / "query-chain.json.gz"
    receipt = save_workspace(origin, path)
    original = path.read_bytes()
    cache = WorkspaceScope(tmp_path)

    def receive():
        service = _Service(tmp_path, resolver=resolver)
        service.scope_cache = cache
        service.load_reading(original)
        return service

    complete = receive()
    assert not complete._indexed
    warm = receive()
    assert warm._indexed
    assert (
        warm.resolution.panel()["original_text"]
        == answers[-1]["resolution"]["original_text"]
    )
    first, second, third = warm.resolution_history
    assert first[0] is None
    assert second[0].reading is not third[0].reading
    assert second[0].revision != third[0].revision
    generation = warm.session.lease.path
    record = cache.generations.receipt(warm.session.proof[0])
    database = generation / "scope.sqlite"
    manifest = _Index(database).fetch(record["manifest"])
    assert manifest["history"][0]["reading"] is None
    assert manifest["history"][1]["reading"] == manifest["history"][2]["reading"]

    admit, calls = _workspace._admit_components, []

    def count_admission(bundle, *args, **kwargs):
        calls.append(bundle["bundle_digest"])
        return admit(bundle, *args, **kwargs)

    with monkeypatch.context() as writer:
        writer.setattr(_workspace, "_admit_components", count_admission)
        copy_path = tmp_path / "copied-chain.json.gz"
        _BackgroundSave(warm._workspace_revision).write(
            _SaveCapture.detach(warm), copy_path, cache
        )
        assert (
            calls == [receipt["bundle_digest"]] and copy_path.read_bytes() == original
        )

        for index in (2, 1, 0):
            restored = warm.return_query(revisions(warm))
            expected = complete.return_query(revisions(complete))
            report = restored["resolution"]
            assert (
                report["original_text"] == answers[index]["resolution"]["original_text"]
            )
            assert report["choices"] == expected["resolution"]["choices"]
            assert report["has_card"] == expected["resolution"]["has_card"]
            panel = restored["panel"]
            if index == 0:
                assert panel is None and not restored["can_return_query"]
                continue
            assert (
                panel["indexed"] and panel["view_ref"] == expected["panel"]["view_ref"]
            )
            assert panel["items"] == expected["panel"]["items"]
            if index == 2:
                calls.clear()
                trimmed = tmp_path / "trimmed-chain.json.gz"
                _BackgroundSave(warm._workspace_revision).write(
                    _SaveCapture.detach(warm), trimmed, cache
                )
                before_wire = _workspace._decode(original)
                trimmed_wire = _workspace._decode(trimmed.read_bytes())
                assert calls == [trimmed_wire["bundle_digest"]]
                assert trimmed_wire["current"] == before_wire["history"][2]
                assert trimmed_wire["history"] == before_wire["history"][:2]
                assert len(trimmed_wire["cards"]) == len(before_wire["cards"]) - 1

                calls.clear()
                moved = act(warm, "back")
                assert moved["view_ref"] != panel["view_ref"]
                assert warm.session.original is not None and warm.session.journal
                fallback = tmp_path / "journaled-chain.json.gz"
                _BackgroundSave(warm._workspace_revision).write(
                    _SaveCapture.detach(warm), fallback, cache
                )
                assert len(calls) == 2 and calls[0] == receipt["bundle_digest"]

    _, report, history = read_workspace(trimmed, tmp_path)
    assert report.panel()["original_text"] == answers[2]["resolution"]["original_text"]
    assert [report.panel()["original_text"] for _, report in history] == [
        answer["resolution"]["original_text"] for answer in answers[:2]
    ]
    shifted, fallback_report, _ = read_workspace(fallback, tmp_path)
    assert shifted.panel()["view_ref"] == moved["view_ref"]
    assert fallback_report.panel()["original_text"] == report.panel()["original_text"]

    with closing(sqlite3.connect(database)) as connection, connection:
        assert (
            connection.execute(
                "DELETE FROM blocks WHERE ref = ?", (manifest["history"][1]["report"],)
            ).rowcount
            == 1
        )
    recovered = receive()
    assert not recovered._indexed and len(recovered.resolution_history) == 3
    prepared_again = receive()
    assert prepared_again._indexed and prepared_again.session.lease.path != generation
    assert path.read_bytes() == original and len(resolver.calls) == len(queries)


def test_nonvisible_native_link_and_source_rows_cannot_be_queried(tmp_path, resolver):
    from sabueso.explorer._record_queries import item_query

    card = synthetic_card("pdb.ligand:BTS")
    original = card.relationship_store.to_list()[0]
    references = list(original["source_assertion_ids"])
    for index in range(42):
        assertion = make_source_assertion(
            "relationships.associated_with",
            "pdb.ligand:BTS",
            "Synthetic",
            f"many-source-control-{index}",
            "2026-11-13",
            subject_ref="uniprot:P52270",
        )
        card.source_assertion_store.add(assertion)
        references.append(assertion["id"])
    # Rebuild the single declared relationship with its complete independent basis.
    from sabueso.core.relationship_store import RelationshipStore

    card.relationship_store = RelationshipStore(
        [
            make_relationship(
                "uniprot:P52270",
                "associated_with",
                "pdb.ligand:BTS",
                source_assertion_ids=references,
            )
        ]
    )
    service = _Service(tmp_path, _Session.from_card(card, tmp_path), resolver=resolver)
    ref = links(service)
    with pytest.raises(ArgumentError):
        current_item_query(service.session, ref)
    assert all(row["query_record"] is None for row in service.panel()["items"])
    act(service, "page", offset=40)
    assert current_item_query(service.session, ref)["query"] == "pdb.ligand:BTS"
    source = next(
        item
        for item in service.session.current.items()
        if item.cells["role"].value == "source"
    )
    assert item_query(service.session.current, source) is None
    assert resolver.calls == []


def test_real_http_link_query_requires_capability_origin_exact_context_and_no_target_override(
    tmp_path, resolver
):
    async def run():
        from aiohttp import CookieJar
        from aiohttp.test_utils import TestClient, TestServer

        service = _Service(
            tmp_path,
            _Session.from_card(synthetic_card("pdb.ligand:BTS"), tmp_path),
            resolver=resolver,
        )
        item = links(service)
        async with TestClient(
            TestServer(service.application()), cookie_jar=CookieJar(unsafe=True)
        ) as client:
            service.origin = str(client.make_url("/")).rstrip("/")
            headers = {"Origin": service.origin}
            assert (
                await client.post(
                    "/api/query-link", json=body(service, item), headers=headers
                )
            ).status == 403
            await client.post("/auth", json={"token": service.token}, headers=headers)
            assert (
                await client.post(
                    "/api/query-link",
                    json=body(service, item),
                    headers={"Origin": "https://foreign.invalid"},
                )
            ).status == 403
            assert (
                await client.post(
                    "/api/query-link",
                    json={**body(service, item), "query": "pdb.ligand:PGA"},
                    headers=headers,
                )
            ).status == 400
            assert resolver.calls == []
            response = await client.post(
                "/api/query-link", json=body(service, item), headers=headers
            )
            assert response.status == 200
            await ready(service)
            job = (await response.json())["query_job"]
            response = await client.post(
                "/api/query-open",
                json={
                    "job_ref": job["ref"],
                    "revision": service.session.revision,
                    "resolution_revision": "",
                },
                headers=headers,
            )
            assert (
                response.status == 200
                and (await response.json())["panel"]["profile"] == "small_molecule"
            )
        assert not service.queries.descriptor()["worker_running"]

    asyncio.run(run())
