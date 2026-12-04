"""Original workspace composition preserves native meaning and exact UI context."""

import json
import socket
import subprocess
import sys
from pathlib import Path

import pytest

import sabueso
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import StorageError
from sabueso.core.snapshot import canonical_json, digest
from sabueso.explorer._deck_session import _DeckSession
from sabueso.explorer._service import _Service
from sabueso.explorer._session import _Session
from sabueso.explorer._workspace import read_workspace, save_workspace
from sabueso.resolver import EntityResolver, FixtureRCSBClient, FixtureUniProtClient

DATA = Path(__file__).resolve().parents[2] / "temp_data"


@pytest.fixture(autouse=True)
def no_sources(monkeypatch):
    from sabueso.tools.db import _http

    monkeypatch.setattr(
        _http,
        "_urlopen",
        lambda *a, **k: pytest.fail("Original workspace cannot query live sources"),
    )
    monkeypatch.setattr(
        socket.socket,
        "connect",
        lambda *a, **k: pytest.fail(
            "Original workspace cannot open network connections"
        ),
    )


def act(session, name, **args):
    return session.dispatch({"name": name, "revision": session.revision, **args})


def fixture_service(tmp_path):
    native = EntityResolver(
        FixtureUniProtClient(DATA), rcsb_client=FixtureRCSBClient(DATA)
    )
    return _Service(
        tmp_path,
        resolver=lambda query, **options: sabueso.resolve(
            query, **options, resolver=native
        ),
    )


def query(service, kind, text):
    return service.resolve(
        {
            "kind": kind,
            "query": text,
            "revision": service.session.revision if service.session else "",
            "resolution_revision": service.resolution.revision
            if service.resolution
            else "",
        }
    )


def synthetic_session(tmp_path):
    card = Card()
    card.unknown_stored["original"] = {
        "values": list(range(90)),
        "text": "α🧬" * 5000,
        "false": False,
        "null": None,
        "float": 33.0,
        "integer": 9007199254740993,
    }
    return _Session.from_card(card, tmp_path)


def semantic(panel):
    return {
        k: v for k, v in panel.items() if k not in ("revision", "mode", "saved_file")
    }


def test_native_card_navigation_map_never_changes_original_bytes(tmp_path):
    from sabueso.core.card_exploration_storage import save_exploration

    s = synthetic_session(tmp_path)
    root = s.current
    s.dispatch({"name": "topic", "topic": "content", "revision": s.revision})
    first, second = tmp_path / "first.json", tmp_path / "second.json"
    save_exploration(s.current, first)
    refs = {}
    save_exploration(s.current, second, _navigation_refs=refs)
    assert first.read_bytes() == second.read_bytes()
    assert id(root) in refs and id(s.current) in refs


@pytest.mark.parametrize("compression", ["none", "gzip", "zstd"])
def test_original_card_pages_and_history_restore_independently(
    tmp_path, monkeypatch, compression
):
    service = _Service(tmp_path, synthetic_session(tmp_path))
    s = service.session
    initial = s.panel()
    items = act(s, "topic", topic="content")
    act(
        s,
        "open",
        item_ref=next(i for i in items["items"] if i["label"] == "original")["ref"],
    )
    act(
        s,
        "open",
        item_ref=next(i for i in s.panel()["items"] if i["label"] == "values")["ref"],
    )
    page = act(s, "page", offset=40)
    act(s, "open", item_ref=page["items"][0]["ref"])
    prior = s.current.native_payload
    path = tmp_path / "workspace"
    receipt = save_workspace(service, path, compression=compression)
    raw = path.read_bytes()

    def forbidden(*a, **k):
        pytest.fail(
            "Original reopening cannot construct current Cards or rerun queries"
        )

    monkeypatch.setattr(Card, "__init__", forbidden)
    monkeypatch.setattr(Deck, "__init__", forbidden)
    monkeypatch.setattr(sabueso, "resolve", forbidden)
    restored, resolution, history = read_workspace(
        path, tmp_path, receipt["bundle_digest"]
    )
    assert (
        restored.current.native_payload == prior and restored.explorer.mode == "saved"
    )
    assert resolution is None and history == []
    assert act(restored, "back")["offset"] == 40
    assert act(restored, "back")["view_ref"] == s.history[-2][0].view_ref
    assert act(restored, "back_to", history_index=0)["view_ref"] == initial["view_ref"]

    from sabueso.core import exploration_transport as transport

    read = transport.read
    reads = []

    def record_read(stream, **limits):
        reads.append(limits)
        return read(stream, **limits)

    monkeypatch.setattr(transport, "read", record_read)
    opened = service.load_reading(raw)
    assert service.session.current.native_payload == prior
    assert opened["mode"] == "saved"
    assert act(service.session, "back")["offset"] == 40
    assert reads == [
        {
            "encoded_limit": transport.BYTE_LIMIT,
            "decoded_limit": transport.BYTE_LIMIT,
            "window_limit": transport.WINDOW_LIMIT,
        }
    ]
    assert path.read_bytes() == raw


@pytest.mark.parametrize("route", ["complete", "recent", "background"])
def test_original_query_decisions_choices_and_reading_return_are_inert(
    tmp_path, monkeypatch, route
):
    from sabueso.explorer import _workspace

    service = fixture_service(tmp_path)
    pdb = query(service, "pdb", "1TCD")
    protein = query(service, "uniprot", "P52270")
    sources = act(service.session, "topic", topic="sources")
    act(service.session, "open", item_ref=sources["items"][0]["ref"])
    current = service.session.current.native_payload
    path = tmp_path / "query.json.gz"
    if route == "recent":
        service.workspace(
            {
                "revision": service.session.revision,
                "resolution_revision": service.resolution.revision,
            }
        )
        assert service._recent_workspace is not None
    elif route == "background":
        from sabueso.explorer._workspace_save import _BackgroundSave, _SaveCapture

        capture = _SaveCapture.detach(service)
        assert act(service.session, "back")["view_ref"] == sources["view_ref"]
        _BackgroundSave(service.workspace_state()["state_ref"]).write(
            capture, path, None
        )
    else:
        save_workspace(service, path)
    monkeypatch.setattr(
        Card, "__init__", lambda *a, **k: pytest.fail("No current construction")
    )
    if route == "recent":
        restored = service
        monkeypatch.setattr(
            _workspace,
            "_restore",
            lambda *a, **k: pytest.fail("Expected the privately verified reading"),
        )
        panel = restored.workspace(
            {
                "revision": restored.session.revision,
                "resolution_revision": restored.resolution.revision,
            },
            reopen=True,
        )["panel"]
        assert restored._recent_workspace is None
    else:
        restored = _Service(tmp_path)
        panel = restored.load_reading(path.read_bytes())
    assert (
        restored.session.current.native_payload == current and panel["mode"] == "saved"
    )
    assert (
        restored.resolution.panel()["original_text"]
        == protein["resolution"]["original_text"]
    )
    assert restored.resolution.panel()["mode"] == "saved"
    previous = restored.return_query(
        {
            "revision": restored.session.revision,
            "resolution_revision": restored.resolution.revision,
        }
    )
    assert previous["resolution"]["original_text"] == pdb["resolution"]["original_text"]
    assert previous["resolution"]["choices"] == pdb["resolution"]["choices"]
    assert previous["panel"] is None


@pytest.mark.parametrize(
    "scenario",
    ["one_use", "changed", "repacked", "expired", "large", "logical", "previous"],
)
def test_recent_workspace_reopen_uses_only_the_verified_published_file(
    tmp_path, monkeypatch, scenario
):
    import gzip
    from dataclasses import replace

    from sabueso.explorer import _workspace

    service = _Service(tmp_path, synthetic_session(tmp_path))

    def action(**options):
        return service.workspace(
            {"revision": service.session.revision, "resolution_revision": ""},
            **options,
        )

    if scenario == "large":
        monkeypatch.setattr(_workspace, "_RECENT_DECODED_LIMIT", 1)
    elif scenario == "logical":
        monkeypatch.setattr(_workspace, "_RECENT_LOGICAL_LIMIT", 1)

    saved = action()
    target = tmp_path / saved["workspace_saved_file"]
    if scenario == "previous":
        action()
    elif scenario == "expired":
        service._recent_workspace = replace(service._recent_workspace, expires=0)
    elif scenario == "changed":
        raw = bytearray(target.read_bytes())
        raw[-1] ^= 1
        target.write_bytes(raw)
    elif scenario == "repacked":
        target.write_bytes(
            gzip.compress(gzip.decompress(target.read_bytes()), mtime=123)
        )

    revisions = {"revision": service.session.revision, "resolution_revision": ""}
    restore = _workspace._restore
    opened = []

    def count(*args, **kwargs):
        opened.append(1)
        return restore(*args, **kwargs)

    monkeypatch.setattr(_workspace, "_restore", count)
    if scenario == "one_use":
        changed = act(service.session, "topic", topic="content")
        assert changed["view_ref"] != saved["panel"]["view_ref"]
    if scenario == "changed":
        before = service.session
        with pytest.raises(StorageError):
            action(reopen=True)
        assert service.session is before and service._recent_workspace is None
    elif scenario == "previous":
        recent = service._recent_workspace
        result = service.workspace(
            {**revisions, "saved_file": target.name}, reopen=True
        )
        assert result["panel"]["mode"] == "saved"
        assert len(opened) == 1 and service._recent_workspace is recent
    else:
        result = action(reopen=True)
        assert result["panel"]["mode"] == "saved"
        assert service._recent_workspace is None
        if scenario == "one_use":
            assert not opened
            assert result["panel"]["view_ref"] == saved["panel"]["view_ref"]
            action(reopen=True)
        assert len(opened) == 1


def test_deck_entry_card_trail_and_outer_page_survive(tmp_path, monkeypatch):
    card = Card(meta={"card_id": "sabueso:protein:test:one", "entity_type": "protein"})
    card.unknown_stored["original"] = {"value": 33.0, "unit": "nanometer"}
    service = _Service(
        tmp_path,
        _DeckSession(Deck([card] * 83, {"extension": "Original workspace"}), tmp_path),
    )
    page = act(service.session, "deck_next")
    act(service.session, "open", item_ref=page["items"][2]["ref"])
    act(service.session, "topic", topic="content")
    item = next(
        i for i in service.session.card_session.current.items() if i.label == "original"
    )
    act(service.session, "open", item_ref=item.item_ref)
    expected = service.session.card_session.current.native_payload
    path = tmp_path / "deck-workspace.json.gz"
    save_workspace(service, path)
    monkeypatch.setattr(
        Card, "__init__", lambda *a, **k: pytest.fail("No current construction")
    )
    restored, _, _ = read_workspace(path, tmp_path)
    assert restored.card_session.current.native_payload == expected
    assert restored.entry_position == 42
    assert act(restored, "deck")["items"] == page["items"]
    assert restored.panel()["offset"] == 40
    assert act(restored, "deck_previous")["offset"] == 0


def test_retained_deck_sources_reuse_the_verified_member(tmp_path):
    from sabueso.explorer._workspace import FORMAT, RETAINED_SOURCES_FORMAT
    from sabueso.explorer._workspace_index import build_index, open_index

    card = Card(meta={"card_id": "sabueso:protein:test:one", "entity_type": "protein"})
    service = _Service(tmp_path, _DeckSession(Deck([card] * 43), tmp_path))
    seed = tmp_path / "seed.json"
    save_workspace(service, seed, compression="none")
    original = json.loads(seed.read_bytes())
    assert original["format"] == FORMAT
    service.load_reading(seed.read_bytes())
    page = act(service.session, "deck_next")
    overview = act(service.session, "open", item_ref=page["items"][2]["ref"])
    sources = act(service.session, "topic", topic="sources")
    path = tmp_path / "retained.json"
    save_workspace(service, path, compression="none")
    bundle = json.loads(path.read_bytes())
    assert bundle["format"] == RETAINED_SOURCES_FORMAT and bundle["cards"] == {}
    deck = next(iter(bundle["decks"].values()))
    assert deck["cards"] == next(iter(original["decks"].values()))["cards"]

    index = tmp_path / "derived.sqlite"
    build_index(path, index)
    for reading in (
        read_workspace(path, tmp_path)[0],
        open_index(path, index, tmp_path),
    ):
        assert semantic(reading.panel()) == semantic(sources)
        assert semantic(act(reading, "back")) == semantic(overview)
        assert semantic(act(reading, "back")) == semantic(page)

    current = bundle["current"]["session"]
    retained = current["card"]
    for key, value in (
        ("entry_position", 41),
        ("sources", {**retained["sources"], "offset": True}),
        ("overview", {**retained["overview"], "view_ref": "foreign"}),
    ):
        previous = current[key] if key == "entry_position" else retained[key]
        target = current if key == "entry_position" else retained
        target[key] = value
        bundle["bundle_digest"] = digest(
            canonical_json({k: v for k, v in bundle.items() if k != "bundle_digest"})
        )
        with pytest.raises(StorageError):
            service.load_reading(canonical_json(bundle).encode())
        assert semantic(service.panel()) == semantic(sources)
        target[key] = previous


@pytest.mark.parametrize(
    "change", ["format", "component", "navigation", "page", "extra", "digest"]
)
def test_workspace_substitutions_are_refused_before_replacing_reading(tmp_path, change):
    service = _Service(tmp_path, synthetic_session(tmp_path))
    path = tmp_path / "plain.json"
    save_workspace(service, path, compression="none")
    bundle = json.loads(path.read_bytes())
    if change == "format":
        bundle["format"] = "sabueso.explorer_workspace@999"
    elif change == "component":
        bundle["current"]["session"]["current"]["component"] = "foreign"
    elif change == "navigation":
        bundle["current"]["session"]["current"]["navigation_ref"] = "missing"
    elif change == "page":
        bundle["current"]["session"]["current"]["offset"] = True
    elif change == "extra":
        bundle["model"] = {"identity": "invented"}
    else:
        bundle["bundle_digest"] = "sha256:" + "0" * 64
    if change != "digest":
        bundle["bundle_digest"] = digest(
            canonical_json({k: v for k, v in bundle.items() if k != "bundle_digest"})
        )
    before = service.panel()
    with pytest.raises(StorageError):
        service.load_reading(canonical_json(bundle).encode())
    assert service.panel() == before


def test_workspace_binding_matches_canonical_seal_and_component_sizes():
    from sabueso.core.deck_exploration_storage import FORMAT as DECK_FORMAT
    from sabueso.core.deck_exploration_storage import _seal as seal_deck
    from sabueso.explorer._workspace import (
        FORMAT,
        _encode_workspace,
        _workspace_binding,
    )

    deck = seal_deck(
        {
            "format": DECK_FORMAT,
            "application": {"description": 'β🙂,"bundle_digest":"only text"'},
            "metadata": {"typed": [True, False, 0, -0.0]},
            "cards": {},
            "capture_ref": "",
            "inputs": [],
            "root_view_ref": "",
            "views": [],
        }
    )
    body = {
        "history": [],
        "format": FORMAT,
        "decks": {"b": {"sequence": ["deux", "β", "🙂"]}, "c": deck},
        "current": {"m": None},
        "cards": {
            "z": {"value": [1, 1.0, -0.0]},
            "a": {"value": [True, False, 0]},
        },
    }
    bundle, original = _encode_workspace(body)
    deck_bindings = {}
    actual, size, components = _workspace_binding(bundle, deck_bindings=deck_bindings)
    assert actual == bundle["bundle_digest"] and size == len(original)
    assert (actual, size, components) == _workspace_binding(bundle)
    assert set(deck_bindings) == {"c"}
    receipt = deck_bindings["c"]
    assert receipt.bundle is deck
    assert receipt.unsealed_digest == deck["bundle_digest"]
    assert receipt.sealed_size == len(canonical_json(deck).encode("utf-8"))
    for group, bindings in components.items():
        assert bindings == {
            key: (digest(canonical_json(value)), len(canonical_json(value).encode()))
            for key, value in body[group].items()
        }


def test_workspace_writer_reuses_the_normalized_component_bytes(monkeypatch):
    from sabueso.explorer import _workspace

    composer = _workspace._Composer()
    native_card = {"rows": {2: (True, -0.0, 1, 1.0), 11: ["β🙂"]}}
    native_deck = {"text": 'β🙂,"bundle_digest":"only text"'}
    card = composer._retain(composer.cards, native_card)
    deck = composer._retain(composer.decks, native_deck)
    assert composer._retain(composer.cards, native_card) == card
    assert composer.physical == sum(map(len, composer.component_bytes.values()))
    assert composer.component_bytes[card] != canonical_json(native_card).encode()
    assert card == digest(canonical_json(composer.cards[card]))
    assert deck == digest(canonical_json(composer.decks[deck]))

    # A saved query can mix newly composed packets and original components.
    old_card = {"other": [False, 0, 0.0]}
    body = {
        "history": [],
        "format": _workspace.FORMAT,
        "decks": composer.decks,
        "current": {"session": None, "resolution": None},
        "cards": {**composer.cards, digest(canonical_json(old_card)): old_card},
    }
    expected = _workspace._encode_workspace(body)

    def check_reuse(value):
        assert all(
            value is not retained
            for retained in (body, composer.cards[card], composer.decks[deck])
        )
        return canonical_json(value)

    monkeypatch.setattr(_workspace, "canonical_json", check_reuse)
    assert (
        _workspace._encode_workspace(body, component_bytes=composer.component_bytes)
        == expected
    )


@pytest.mark.parametrize(
    ("change", "shared", "message"),
    [
        ("envelope", False, "Workspace digest mismatch"),
        ("address", False, "Workspace Deck component changed"),
        ("deck", False, "Deck reading digest mismatch"),
        ("member", False, "Exploration digest differs"),
        ("member", True, "Shared exploration integrity binding differs"),
        ("pool_digest", True, "Shared exploration integrity binding differs"),
        ("record", True, "Shared exploration value digest differs"),
        ("record_and_envelope", True, "Workspace digest mismatch"),
    ],
)
def test_enclosed_deck_rechecks_each_layer_before_replacing_reading(
    tmp_path, monkeypatch, change, shared, message
):
    from sabueso.core import card_exploration_shared_values_v12 as shared_values
    from sabueso.explorer._workspace import _encode_workspace

    if shared:
        pack = shared_values.pack

        def force_shared(bundle, limit, **options):
            return pack(bundle, limit, threshold=0, min_saving=-(10**9), **options)

        monkeypatch.setattr(shared_values, "pack", force_shared)
    card = Card(meta={"card_id": "sabueso:protein:test:one", "entity_type": "protein"})
    service = _Service(tmp_path, _DeckSession(Deck([card, card]), tmp_path))
    path = tmp_path / "deck.json"
    save_workspace(service, path, compression="none")
    bundle = json.loads(path.read_bytes())
    before = service.panel()
    (deck,) = bundle["decks"].values()
    (member,) = deck["cards"].values()
    if shared:
        assert member["format"] == shared_values.FORMAT
    if change in ("member", "pool_digest", "record", "record_and_envelope"):
        if change == "member":
            member["bundle_digest"] = digest("wrong Card")
        elif change == "pool_digest":
            member["digests"]["values"] = digest("wrong pool")
            member["bundle_digest"] = digest(
                canonical_json(
                    {k: v for k, v in member.items() if k != "bundle_digest"}
                )
            )
        else:
            record = next(iter(member["values"].values()))
            record["kind"] = "changed without updating its address"
        deck["bundle_digest"] = digest(
            canonical_json({k: v for k, v in deck.items() if k != "bundle_digest"})
        )
    else:
        deck["metadata"]["typed"] = [True, 1, 1.0, -0.0]
    if change in ("deck", "member", "pool_digest", "record"):
        replacement = digest(canonical_json(deck))
        bundle["decks"] = {replacement: deck}
        bundle["current"]["session"]["component"] = replacement
    if change in ("envelope", "record_and_envelope"):
        payload = canonical_json(bundle).encode("utf-8")
    else:
        _, payload = _encode_workspace(
            {k: v for k, v in bundle.items() if k != "bundle_digest"}
        )
    with pytest.raises(StorageError, match=message):
        service.load_reading(payload)
    assert service.panel() == before


def test_enclosed_deck_charges_the_exact_workspace_logical_limit(tmp_path, monkeypatch):
    from sabueso.core.errors import ArgumentError
    from sabueso.explorer import _workspace

    card = Card()
    card.unknown_stored["label"] = "α🙂"
    service = _Service(tmp_path, _DeckSession(Deck([card, card]), tmp_path))
    path = tmp_path / "deck.json"
    save_workspace(service, path, compression="none")
    bundle = json.loads(path.read_bytes())
    usage = []
    _workspace._restore_reading(bundle, tmp_path, _logical_usage=usage)
    monkeypatch.setattr(_workspace, "LOGICAL_LIMIT", usage[0])
    revived, _, _ = read_workspace(path, tmp_path)
    assert revived.panel()["count"] == 2
    monkeypatch.setattr(_workspace, "LOGICAL_LIMIT", usage[0] - 1)
    with pytest.raises(ArgumentError, match="max_logical_bytes"):
        read_workspace(path, tmp_path)


@pytest.mark.parametrize("group", ["cards", "decks"])
def test_resealed_workspace_refuses_changed_bytes_at_original_component_address(
    tmp_path, group
):
    reading = (
        synthetic_session(tmp_path)
        if group == "cards"
        else _DeckSession(Deck([Card(), Card()]), tmp_path)
    )
    service = _Service(tmp_path, reading)
    path = tmp_path / "changed.json"
    save_workspace(service, path, compression="none")
    bundle = json.loads(path.read_bytes())
    component = next(iter(bundle[group].values()))
    component["extra"] = True
    bundle["bundle_digest"] = digest(
        canonical_json({k: v for k, v in bundle.items() if k != "bundle_digest"})
    )
    before = service.panel()
    with pytest.raises(StorageError, match="component changed"):
        service.load_reading(canonical_json(bundle).encode())
    assert service.panel() == before


def test_workspace_save_failure_preserves_original_and_leaves_no_partial_file(
    tmp_path, monkeypatch
):
    from sabueso.explorer import _workspace

    service = _Service(tmp_path, synthetic_session(tmp_path))
    path = tmp_path / "caller.json.gz"
    path.write_bytes(b"caller-owned")
    with pytest.raises(StorageError):
        save_workspace(service, path)
    assert path.read_bytes() == b"caller-owned"
    before = service.panel()

    def failed_write(*args, **kwargs):
        raise OSError("Synthetic interrupted encoder")

    monkeypatch.setattr(_workspace.transport, "write", failed_write)
    with pytest.raises(StorageError, match="Synthetic interrupted encoder"):
        save_workspace(service, path, overwrite=True)
    assert path.read_bytes() == b"caller-owned" and service.panel() == before
    assert not list(tmp_path.glob(".sabueso-workspace-*"))


def test_resealed_choice_without_original_source_basis_is_refused(tmp_path):
    service = fixture_service(tmp_path)
    query(service, "pdb", "1TCD")
    path = tmp_path / "query.json"
    save_workspace(service, path, compression="none")
    bundle = json.loads(path.read_bytes())
    bundle["current"]["resolution"]["choices"][0]["value"]["basis"] = {
        "entity_ref": "sabueso:protein:uniprot:P52270",
        "reason": "A matching label is not a source declaration",
    }
    bundle["bundle_digest"] = digest(
        canonical_json({k: v for k, v in bundle.items() if k != "bundle_digest"})
    )
    before = service.response(service.panel())
    with pytest.raises(StorageError, match="source-declared basis"):
        service.load_reading(canonical_json(bundle).encode())
    assert service.response(service.panel()) == before


def test_unavailable_destination_keeps_original_uncertainty_and_back(tmp_path):
    from sabueso.tools.db.mondo import FixtureMONDOClient

    card = sabueso.resolve_disease_card(
        "MONDO:0001444", mondo_client=FixtureMONDOClient(DATA)
    )[0]
    service = _Service(tmp_path, _Session.from_card(card, tmp_path))
    reading = act(service.session, "topic", topic="classification")
    act(service.session, "related", item_ref=reading["items"][0]["ref"])
    links = service.panel()
    target = next(i for i in links["items"] if i["label"].startswith("Object"))
    unknown = act(service.session, "open", item_ref=target["ref"])
    assert service.session.explorer is None
    assert unknown["outcome"]["status"] == "context_not_supplied"
    path = tmp_path / "unknown.json.gz"
    save_workspace(service, path)
    restored, _, _ = read_workspace(path, tmp_path)
    assert restored.explorer is None
    assert restored.panel()["outcome"] == unknown["outcome"]
    assert restored.panel()["view_ref"] == unknown["view_ref"]
    previous = act(restored, "back")
    assert previous["view_ref"] == links["view_ref"]
    assert restored.explorer is not None


def test_fresh_headless_workspace_reading_has_no_optional_gui_or_source_work(tmp_path):
    service = _Service(tmp_path, synthetic_session(tmp_path))
    path = tmp_path / "workspace.json.gz"
    save_workspace(service, path)
    code = """
import sys
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.explorer._workspace import read_workspace
def forbidden(*a,**k):raise AssertionError('current construction')
Card.__init__=Deck.__init__=forbidden
session,resolution,history=read_workspace(sys.argv[1],sys.argv[2])
assert session.explorer.mode=='saved'
assert not any(n in sys.modules for n in ('PySide6','aiohttp','molsysviewer','molsysmt'))
print('inert original workspace received')
"""
    result = subprocess.run(
        [sys.executable, "-I", "-c", code, str(path), str(tmp_path)],
        cwd=tmp_path,
        text=True,
        capture_output=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_indexed_deck_reads_only_the_entered_card_and_preserves_occurrences(tmp_path):
    from sabueso.core.errors import ArgumentError
    from sabueso.explorer._workspace_index import build_index, open_index

    card = Card(meta={"card_id": "sabueso:protein:test:one", "entity_type": "protein"})
    source = tmp_path / "original.json.gz"
    service = _Service(tmp_path, _DeckSession(Deck([card, card]), tmp_path))
    save_workspace(service, source)
    original = source.read_bytes()
    index = tmp_path / "derived.sqlite"
    build_index(source, index)
    full = read_workspace(source, tmp_path)[0]
    deferred = open_index(source, index, tmp_path)
    assert semantic(deferred.panel()) == semantic(full.panel())
    assert len(deferred.reader.reads) == 1
    assert not deferred.reader.verifications
    refs = [item["ref"] for item in full.panel()["items"]]
    assert len(set(refs)) == 2
    for position, ref in enumerate(refs):
        panel = act(deferred, "open", item_ref=ref)
        assert panel["deck_context"]["entry_position"] == position
        assert semantic(panel) == semantic(act(full, "open", item_ref=ref))
        assert semantic(act(deferred, "back")) == semantic(act(full, "back"))
    assert len(deferred.reader.verifications) == 1
    with pytest.raises(ArgumentError, match="read-only"):
        act(deferred, "save")
    with pytest.raises(ArgumentError, match="complete reader"):
        save_workspace(_Service(tmp_path, deferred), tmp_path / "refused.json")
    assert source.read_bytes() == original
    source.write_bytes(original + b"x")
    with pytest.raises(StorageError, match="original workspace changed"):
        open_index(source, index, tmp_path)


def test_index_defers_saved_sites_and_contains_a_damaged_section(tmp_path):
    import sqlite3
    from contextlib import closing

    from sabueso.core.card_exploration_shared_values_v12 import pack, unpack
    from sabueso.core.card_exploration_storage import _seal
    from sabueso.explorer._workspace_index import (
        _receipt,
        _store,
        build_index,
        check_index,
        open_index,
    )

    card = Card.from_dict(
        json.loads((DATA / "frozen_cards/schema_0.3.9__P52270.json").read_text())
    )
    explorer = card.explore()
    overview = explorer.overview()
    site = explorer.view("ligand_site_comparisons")
    assert site.outcome["status"] == "ok" and site.items()
    site.items()[0].related()
    source = tmp_path / "sites.json.gz"
    save_workspace(_Service(tmp_path, _Session(overview, tmp_path)), source)
    index = tmp_path / "derived.sqlite"
    build_index(source, index)
    deferred = open_index(source, index, tmp_path)
    full = read_workspace(source, tmp_path)[0]
    assert full.current.view_ref == overview.view_ref
    before = deferred.panel()
    assert before["view_ref"] == full.panel()["view_ref"]
    assert len(deferred.reader.reads) == 1 and not deferred.reader.verifications
    actual = act(deferred, "topic", topic="ligand_site_comparisons")
    assert (
        actual["view_ref"]
        == act(full, "topic", topic="ligand_site_comparisons")["view_ref"]
    )
    assert canonical_json(deferred.session.current.native_payload) == canonical_json(
        full.current.native_payload
    )
    assert len(deferred.reader.verifications) == 1
    assert act(deferred, "back")["view_ref"] == before["view_ref"]

    address = next(iter(deferred.manifest["cards"].values()))
    original_wire = deferred.reader.fetch(address)
    with closing(sqlite3.connect(index)) as connection, connection:
        connection.execute("UPDATE blocks SET body = ? WHERE ref = ?", (b"{}", address))
    second = open_index(source, index, tmp_path)
    preserved = second.panel()
    with pytest.raises(StorageError, match="missing or changed"):
        act(second, "topic", topic="ligand_site_comparisons")
    assert second.panel() == preserved
    assert not second.reader.verifications
    with pytest.raises(StorageError, match="missing or changed"):
        check_index(source, index)

    # Exercise the native predicates with coherent block and envelope hashes.
    # Only the test issuer recreates the receipt after changing archived meaning.
    logical, _ = unpack(original_wire)
    result = logical["objects"][
        full.explorer.view("ligand_site_comparisons").result_ref
    ]
    result["native_payload"]["items"][0]["comparison"]["status"] = (
        "synthetic alteration"
    )
    with closing(sqlite3.connect(index)) as connection, connection:
        changed_address = _store(connection, _seal(pack(logical)))
        manifest = {
            **deferred.manifest,
            "cards": dict.fromkeys(deferred.manifest["cards"], changed_address),
        }
        changed_manifest = _store(connection, manifest)
    receipt = _receipt(index)
    current = json.loads(receipt.read_text())
    receipt.write_text(canonical_json({**current, "manifest": changed_manifest}))
    resealed = open_index(source, index, tmp_path)
    with pytest.raises(StorageError, match="site|field|result|native"):
        act(resealed, "topic", topic="ligand_site_comparisons")
    assert len(resealed.reader.reads) == 2
    assert resealed.panel()["view_ref"] == before["view_ref"]


def test_indexed_late_response_cannot_replace_a_new_reading(tmp_path, monkeypatch):
    import asyncio

    class Reading:
        read_only = True
        revision = "indexed"

        def fork(self):
            return Reading()

        def panel(self):
            return {"revision": self.revision}

        def dispatch(self, request):
            raise AssertionError("The test controls when the worker completes")

    async def exercise(service, replacement):
        worker = asyncio.get_running_loop().create_future()
        monkeypatch.setattr(
            asyncio.get_running_loop(), "run_in_executor", lambda *args: worker
        )
        pending = asyncio.create_task(
            service.indexed_action({"revision": "indexed", "name": "overview"})
        )
        await asyncio.sleep(0)
        assert service.panel() == {"revision": "indexed"}
        service.session = replacement
        service._workspace_changed()
        worker.set_result({"revision": "late"})
        result = await pending
        assert result["indexed_cancelled"]
        assert service.session is replacement
        assert result["panel"]["revision"] == replacement.revision
        assert service._indexed_pending is None

    service = _Service(tmp_path, Reading())
    asyncio.run(exercise(service, synthetic_session(tmp_path)))


def test_index_retains_deck_entry_context_when_active_card_differs(tmp_path):
    from sabueso.explorer._workspace_index import build_index, open_index

    left = Card(meta={"card_id": "sabueso:protein:test:left", "entity_type": "protein"})
    right = Card(
        meta={"card_id": "sabueso:protein:test:right", "entity_type": "protein"}
    )
    session = _DeckSession(Deck([left, right]), tmp_path)
    first, second = session.current.items()
    act(session, "open", item_ref=first.member_ref)
    session.card_session = _Session(second.open().overview(), tmp_path)
    original = tmp_path / "cross-member.json.gz"
    save_workspace(_Service(tmp_path, session), original)
    index = tmp_path / "derived.sqlite"
    build_index(original, index)
    full = read_workspace(original, tmp_path)[0]
    indexed = open_index(original, index, tmp_path)
    assert semantic(full.panel()) == semantic(indexed.panel())
    context = indexed.panel()["deck_context"]
    assert context["entry_position"] == 0
    assert context["card"]["card_ref"] != context["current_card"]["card_ref"]
    assert semantic(act(full, "back")) == semantic(act(indexed, "back"))
