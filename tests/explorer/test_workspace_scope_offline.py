"""Verified local scope navigation and fallback through the normal service."""

import asyncio
import hashlib
import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from dataclasses import replace
from pathlib import Path

import pytest

from sabueso.core.card import Card
from sabueso.core.card_exploration_storage import operation_key
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.explorer._deck_session import _DeckSession
from sabueso.explorer._service import _Service
from sabueso.explorer._session import _Session
from sabueso.explorer._sketcher import _DrawingProfile, _Sketcher
from sabueso.explorer._workspace import read_workspace, save_workspace
from sabueso.explorer._workspace_scope import WorkspaceScope


def act(reading, name, **options):
    return reading.dispatch({"revision": reading.revision, "name": name, **options})


def semantic(panel):
    return {
        key: value
        for key, value in panel.items()
        if key not in ("revision", "can_save", "can_pin_reference")
    }


def original_deck(directory):
    card = Card(meta={"card_id": "sabueso:protein:test:one", "entity_type": "protein"})
    reading = _DeckSession(Deck([card, card]), directory)
    original = directory / "original.json.gz"
    save_workspace(_Service(directory, reading), original)
    return original


def current_generation(cache, raw):
    key = cache._key(hashlib.sha256(raw).hexdigest())
    receipt = cache.generations.receipt(key)
    return cache.generations.generation(receipt), receipt


def test_unretained_ligand_instances_report_original_absence_in_scope(
    tmp_path, monkeypatch
):
    original = original_deck(tmp_path)
    raw = original.read_bytes()
    service = _Service(tmp_path)
    service.scope_cache = WorkspaceScope(tmp_path)
    full = service.load_reading(raw)
    expected = service.session
    scope = service.load_reading(raw)
    scoped = service.session
    member = full["items"][1]["ref"]
    overview = act(scoped, "open", item_ref=member)
    act(expected, "open", item_ref=member)
    topic = next(t for t in overview["topics"] if t["name"] == "ligand_instances")
    assert topic["availability"] == "not_saved"

    def forbidden():
        pytest.fail("The verified absence should not reopen the original.")

    monkeypatch.setattr(scoped, "_complete", forbidden)
    missing = act(scoped, "topic", topic="ligand_instances")
    assert missing["outcome"]["status"] == "not_saved"
    assert semantic(missing) == semantic(
        act(expected, "topic", topic="ligand_instances")
    )
    assert semantic(act(scoped, "back")) == semantic(overview)
    assert semantic(act(scoped, "back")) == semantic(scope)
    assert scoped.original is raw


@pytest.mark.parametrize(
    "mode", ["member", "saved-trail", "missing-block", "no-handoff"]
)
def test_scoped_drawing_source_replays_at_the_exact_occurrence(
    tmp_path, monkeypatch, mode
):
    card = Card(
        meta={
            "card_id": "sabueso:small_molecule:test:one",
            "entity_type": "small_molecule",
        }
    )
    source = {"chem_comp": {"id": "BTS"}, "descriptors": []}
    assertion = make_source_assertion(
        "relationships.same_as",
        source,
        "PDB CCD",
        "BTS",
        "2026-11-24",
        subject_ref="pdb.ligand:BTS",
    )
    card.source_assertion_store.add(assertion)
    sketcher = object.__new__(_Sketcher)
    sketcher.drawings = {
        card.pinned_ref(): _DrawingProfile(
            component_id="BTS",
            assertion_id=assertion["id"],
            source_sha256="synthetic",
            original={
                "chem_comp": source["chem_comp"],
                "rcsb_chem_comp_descriptor": source["descriptors"],
            },
            document={},
        )
    }
    session = _DeckSession(Deck([card, card]), tmp_path)
    service = _Service(tmp_path, session)
    service.sketcher = sketcher
    member = session.panel()["items"][1]["ref"]
    if mode != "member":
        act(session, "open", item_ref=member)
        act(session, "topic", topic="properties")
        act(session, "overview")
    parent = tmp_path / "drawing-workspace.json.gz"
    save_workspace(service, parent)
    raw = parent.read_bytes()
    service.scope_cache = WorkspaceScope(
        tmp_path, drawing_location=None if mode == "no-handoff" else sketcher.location
    )
    service.load_reading(raw)
    overview = service.load_reading(raw)
    if mode == "member":
        overview = act(service.session, "open", item_ref=member)
    scoped = service.session
    assert scoped.original == raw
    if mode == "missing-block":
        block = scoped.reading.points[-1]["drawing_source"]
        generation = scoped.lease.path
        with closing(sqlite3.connect(generation / "scope.sqlite")) as db, db:
            assert (
                db.execute("DELETE FROM blocks WHERE ref = ?", (block,)).rowcount == 1
            )

    async def open_source():
        loop = asyncio.get_running_loop()

        def schedule(executor, action):
            async def run():
                return action()

            return loop.create_task(run())

        monkeypatch.setattr(loop, "run_in_executor", schedule)
        return await service.indexed_action(
            {"name": "drawing_source", "revision": overview["revision"]}
        )

    with monkeypatch.context() as patch:
        verify = type(scoped)._complete
        complete_calls = []

        def complete(self, **kwargs):
            complete_calls.append(kwargs.get("repair", False))
            return verify(self, **kwargs)

        patch.setattr(type(scoped), "_complete", complete)
        assert (
            service.response(overview)["panel"]["drawing"]["deck_occurrence"] == member
        )
        assert not complete_calls
        opened = asyncio.run(open_source())["panel"]
        assert (
            complete_calls
            == {
                "member": [],
                "saved-trail": [],
                "missing-block": [True],
                "no-handoff": [False],
            }[mode]
        )
        assert assertion["id"] in opened["text"]
        assert opened["deck_context"]["member_ref"] == member
        with pytest.raises(ArgumentError):
            asyncio.run(open_source())

    if mode in ("member", "saved-trail"):
        full = service.session._complete()
        assert semantic(full.panel()) == semantic(service.session.panel())
        assert semantic(act(full, "back")) == semantic(overview)
    if mode == "missing-block":
        repaired = service.scope_cache.lookup(raw)
        assert repaired is not None and repaired.lease.path != generation
    assert semantic(act(service.session, "back")) == semantic(overview)
    assert parent.read_bytes() == raw


@pytest.mark.parametrize(
    "mode", ["member-unretained", "trail-unretained", "trail-retained", "damaged"]
)
def test_scoped_properties_keep_the_original_result_and_back(
    tmp_path, monkeypatch, mode
):
    card = Card(
        meta={
            "card_id": "sabueso:small_molecule:test:one",
            "entity_type": "small_molecule",
        }
    )
    field = "properties.physchem.molecular_weight"
    assertion = make_source_assertion(field, "123.5", "fixture", "1", "fixture")
    card.source_assertion_store.add(assertion)
    card.set(field, 123.5, [assertion["id"]])
    reading = _DeckSession(Deck([card, card]), tmp_path)
    member = reading.panel()["items"][1]["ref"]
    retained = mode in ("trail-retained", "damaged")
    if mode != "member-unretained":
        act(reading, "open", item_ref=member)
        act(reading, "topic", topic="properties" if retained else "content")
        act(reading, "overview")
    path = tmp_path / "properties.json.gz"
    save_workspace(_Service(tmp_path, reading), path)
    raw = path.read_bytes()
    service = _Service(tmp_path)
    service.scope_cache = WorkspaceScope(tmp_path)
    service.load_reading(raw)
    full = service.session
    service.load_reading(raw)
    scoped = service.session
    if mode == "member-unretained":
        act(full, "open", item_ref=member)
        act(scoped, "open", item_ref=member)
    origin = full.panel()
    assert semantic(scoped.panel()) == semantic(origin)

    if mode == "damaged":
        block = scoped.reading.points[-1]["properties"]
        generation = scoped.lease.path
        with closing(sqlite3.connect(generation / "scope.sqlite")) as db, db:
            assert (
                db.execute("DELETE FROM blocks WHERE ref = ?", (block,)).rowcount == 1
            )

    original = act(full, "topic", topic="properties")
    calls = []
    complete = scoped._complete

    def verify(**kwargs):
        calls.append(kwargs.get("repair", False))
        return complete(**kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(scoped, "_complete", verify)
        properties = act(scoped, "topic", topic="properties")
    assert calls == ([True] if mode == "damaged" else [])
    assert semantic(properties) == semantic(original)
    assert properties["deck_context"]["member_ref"] == member
    if retained:
        assert [
            (cell["quantity"]["record"]["values"], cell["quantity"]["unit"])
            for item in properties["items"]
            for cell in item["preview"]["cells"]
            if cell["quantity"] is not None
        ] == [(123.5, "dalton")]
        detail = {"item_ref": properties["items"][0]["ref"]}
        assert semantic(act(scoped, "open", **detail)) == semantic(
            act(full, "open", **detail)
        )
        assert semantic(act(scoped, "back")) == semantic(original)
    else:
        assert properties["outcome"]["status"] == "not_saved"
    if mode == "damaged":
        restored = service.scope_cache.lookup(raw)
        assert restored is not None and restored.lease.path != generation
    assert semantic(act(scoped, "back")) == semantic(origin)
    assert path.read_bytes() == raw


def bts_activity_links(tmp_path, monkeypatch):
    import socket

    import sabueso
    from sabueso.resolver import EntityResolver, FixtureUniProtClient
    from sabueso.tools.card.small_molecule import build_molecule_cards
    from sabueso.tools.db import _http
    from sabueso.tools.db.chembl import FixtureChEMBLClient
    from sabueso.tools.db.pdb_ccd import FixtureCCDClient

    def forbidden(*args, **kwargs):
        pytest.fail("Prepared reading must use the verified public fixture")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(_http, "_urlopen", forbidden)

    class SingleActivityFixture(FixtureChEMBLClient):
        def bioactivities(self, target, **options):
            # A partial control using the unchanged public activity and assay.
            response = super().bioactivities(target, **options)
            activity = next(
                row for row in response["activities"] if row["activity_id"] == 24815542
            )
            return {**response, "activities": [activity], "truncated": True}

    fixtures = Path(__file__).resolve().parents[2] / "temp_data"
    chembl = SingleActivityFixture(fixtures)
    target = sabueso.resolve(
        "P52270",
        profile="identity@1",
        resolver=EntityResolver(FixtureUniProtClient(fixtures)),
        chembl={},
        chembl_client=chembl,
    )[0]
    molecules, unanchored = build_molecule_cards(
        chembl=chembl.molecules(["CHEMBL1161789"]),
        ccd=FixtureCCDClient(fixtures).components(["BTS"]),
    )
    assert not unanchored and len(molecules) == 1
    ligand = next(iter(molecules.values()))
    seed = _DeckSession(Deck([ligand, target, ligand]), tmp_path)
    first, _, repeated = seed.panel()["items"]
    assert first["ref"] != repeated["ref"]
    act(seed, "open", item_ref=repeated["ref"])
    targets = act(seed, "topic", topic="activity_context")
    groups = act(seed, "open", item_ref=targets["items"][0]["ref"])
    records = act(seed, "open", item_ref=groups["items"][0]["ref"])
    request = {"item_ref": records["items"][0]["ref"]}
    links = act(seed, "related", **request)
    return seed, repeated, request, links


def test_prepared_activity_context_and_assay_keep_exact_deck_occurrence(
    tmp_path, monkeypatch
):
    from sabueso.core.snapshot import canonical_json
    from sabueso.explorer import _workspace
    from sabueso.explorer._workspace_save import _BackgroundSave, _SaveCapture

    seed, repeated, request, links = bts_activity_links(tmp_path, monkeypatch)

    def forbidden(*args, **kwargs):
        pytest.fail("Prepared reading must keep the admitted scope")

    assay_ref = next(
        row["ref"]
        for row in links["items"]
        if row.get("open_label") == "Open original assay"
    )
    act(seed, "open", item_ref=assay_ref)
    act(seed, "back")
    act(seed, "back")
    path = tmp_path / "activity.json.gz"
    save_workspace(_Service(tmp_path, seed), path)
    raw = path.read_bytes()

    service = _Service(tmp_path)
    service.scope_cache = WorkspaceScope(tmp_path)
    service.load_reading(raw)
    complete = service.session
    service.load_reading(raw)
    scoped = service.session
    original = complete.panel()
    assert semantic(scoped.panel()) == semantic(original)
    expected_links = act(complete, "related", **request)
    expected_assay = act(complete, "open", item_ref=assay_ref)
    assert "CHEMBL5138431" in expected_assay["text"]
    expected_context = expected_assay["deck_context"]
    assert expected_context["member_ref"] == repeated["ref"]
    assert expected_context["entry_position"] == 2

    with monkeypatch.context() as patch:
        patch.setattr(scoped, "_complete", forbidden)
        assert semantic(act(scoped, "related", **request)) == semantic(expected_links)
        assert semantic(act(scoped, "open", item_ref=assay_ref)) == semantic(
            expected_assay
        )
        assay_position = scoped.fork()
        assert semantic(act(scoped, "back")) == semantic(expected_links)
        assert semantic(act(scoped, "back")) == semantic(original)

    save_owner = _Service(tmp_path, assay_position)
    save_owner.scope_cache = service.scope_cache
    assert save_owner.workspace_state()["can_save"]
    saved_path = tmp_path / "activity-assay.json.gz"
    capture = _SaveCapture.detach(save_owner)
    original_receiving = _workspace._admit_components
    admissions = []

    def admit(bundle, *args, **kwargs):
        admissions.append(bundle["bundle_digest"])
        return original_receiving(bundle, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(_workspace, "_admit_components", admit)
        patch.setattr(_workspace, "_compose_workspace", forbidden)
        receipt = _BackgroundSave(save_owner.workspace_state()["state_ref"]).write(
            capture, saved_path, save_owner.scope_cache
        )
    saved_raw = saved_path.read_bytes()
    before, after = _workspace._decode(raw), _workspace._decode(saved_raw)
    assert admissions == [before["bundle_digest"]]
    assert all(
        canonical_json(before[key]) == canonical_json(after[key])
        for key in ("cards", "decks")
    )
    assert before["current"] != after["current"]
    reopened, resolution, history = read_workspace(
        saved_path, tmp_path, receipt["bundle_digest"]
    )
    assert resolution is None and not history
    assert semantic(reopened.panel()) == semantic(expected_assay)
    assert (
        reopened.card_session.current.native_payload
        == complete.card_session.current.native_payload
    )
    assert semantic(act(reopened, "back")) == semantic(expected_links)
    assert semantic(act(reopened, "back")) == semantic(original)

    restart = _Service(tmp_path)
    restart.scope_cache = WorkspaceScope(tmp_path)
    assert semantic(restart.load_reading(saved_raw)) == semantic(expected_assay)
    reopened_prepared = restart.session
    assert reopened_prepared.original is saved_raw
    with monkeypatch.context() as patch:
        patch.setattr(reopened_prepared, "_complete", forbidden)
        assert semantic(act(reopened_prepared, "back")) == semantic(expected_links)
        assert semantic(act(reopened_prepared, "back")) == semantic(original)
        assert semantic(act(reopened_prepared, "related", **request)) == semantic(
            expected_links
        )
        assert semantic(act(reopened_prepared, "open", item_ref=assay_ref)) == semantic(
            expected_assay
        )
        assert semantic(act(reopened_prepared, "back")) == semantic(expected_links)
        assert semantic(act(reopened_prepared, "back")) == semantic(original)
    assert saved_path.read_bytes() == saved_raw

    rejected_path = tmp_path / "refused-assay.json.gz"
    wrong_position = replace(
        capture, session=replace(capture.session, identity=scoped._identity())
    )
    with pytest.raises(StorageError, match="scoped return point"):
        _BackgroundSave(save_owner.workspace_state()["state_ref"]).write(
            wrong_position, rejected_path, None
        )
    assert not rejected_path.exists()

    act(scoped, "related", **request)
    address = scoped.reading.points[scoped.reading.position]["activity_items"]["open"][
        assay_ref
    ]
    damaged = scoped.lease.path
    with closing(sqlite3.connect(damaged / "scope.sqlite")) as db, db:
        assert db.execute("DELETE FROM blocks WHERE ref = ?", (address,)).rowcount == 1
    assert semantic(act(scoped, "open", item_ref=assay_ref)) == semantic(expected_assay)
    assert scoped.original is None
    assert semantic(act(scoped, "back")) == semantic(expected_links)
    assert semantic(act(scoped, "back")) == semantic(original)
    repaired = service.scope_cache.lookup(raw)
    assert repaired is not None and repaired.lease.path != damaged
    assert path.read_bytes() == raw


def test_saved_publication_opens_exact_assay_and_returns_to_article(
    tmp_path, monkeypatch
):
    seed, repeated, _, links = bts_activity_links(tmp_path, monkeypatch)
    assay_ref = next(
        row["ref"]
        for row in links["items"]
        if row.get("activity_destination") == "assay_context"
    )
    publication_ref = next(
        row["ref"]
        for row in links["items"]
        if row.get("activity_destination") == "publication_context"
    )
    earlier_assay = act(seed, "open", item_ref=assay_ref)
    act(seed, "back")
    article = act(seed, "open", item_ref=publication_ref)
    assert {"label": "PubMed ID", "text": "35189560"} in article["activity_source"][
        "fields"
    ]
    assert article["publication_assays"] == [
        {
            "ref": assay_ref,
            "label": "Assay · ChEMBL · CHEMBL5138431",
            "state": "available",
        }
    ]
    with pytest.raises(ArgumentError, match="Choose an available assay"):
        act(seed, "publication_assay", item_ref=publication_ref)
    assert seed.revision == article["revision"]
    path = tmp_path / "article.json.gz"
    save_workspace(_Service(tmp_path, seed), path)
    raw = path.read_bytes()

    service = _Service(tmp_path)
    service.scope_cache = WorkspaceScope(tmp_path)
    service.load_reading(raw)
    complete = service.session
    article = complete.panel()
    expected = act(complete, "publication_assay", item_ref=assay_ref)
    assert expected["view_ref"] == earlier_assay["view_ref"]
    assert expected["deck_context"]["member_ref"] == repeated["ref"]
    assert {"label": "Assay ID", "text": "CHEMBL5138431"} in expected[
        "activity_source"
    ]["fields"]
    with pytest.raises(ArgumentError, match="Deck reading changed"):
        complete.dispatch(
            {
                "name": "publication_assay",
                "item_ref": assay_ref,
                "revision": article["revision"],
            }
        )
    assert semantic(act(complete, "back")) == semantic(article)
    opened = tmp_path / "assay-from-article.json.gz"
    act(complete, "publication_assay", item_ref=assay_ref)
    receipt = save_workspace(_Service(tmp_path, complete), opened)
    reopened, _, _ = read_workspace(opened, tmp_path, receipt["bundle_digest"])
    assert semantic(reopened.panel()) == semantic(expected)
    assert semantic(act(reopened, "back")) == semantic(article)

    service.load_reading(raw)
    scoped = service.session

    def no_full_read(*args, **kwargs):
        pytest.fail("The prepared assay action should use the verified continuation")

    monkeypatch.setattr(scoped, "_complete", no_full_read)
    assert semantic(act(scoped, "publication_assay", item_ref=assay_ref)) == semantic(
        expected
    )
    assert semantic(act(scoped, "back")) == semantic(article)
    deck = act(scoped, "deck")
    assert [row["ref"] for row in deck["items"]][2] == repeated["ref"]
    assert path.read_bytes() == raw


def test_saved_publication_reports_when_assay_detail_is_outside_the_archive(
    tmp_path, monkeypatch
):
    seed, _, _, links = bts_activity_links(tmp_path, monkeypatch)
    publication_ref = next(
        row["ref"]
        for row in links["items"]
        if row.get("activity_destination") == "publication_context"
    )
    publication = act(seed, "open", item_ref=publication_ref)
    path = tmp_path / "article-without-assay-detail.json.gz"
    receipt = save_workspace(_Service(tmp_path, seed), path)
    reopened, _, _ = read_workspace(path, tmp_path, receipt["bundle_digest"])
    options = reopened.panel()["publication_assays"]
    assert len(options) == 1
    assert options[0]["state"] == "not_saved"
    assert reopened.panel()["view_ref"] == publication["view_ref"]
    assert {"label": "PubMed ID", "text": "35189560"} in reopened.panel()[
        "activity_source"
    ]["fields"]
    with pytest.raises(ArgumentError, match="Choose an available assay"):
        act(reopened, "publication_assay", item_ref=options[0]["ref"])
    assert reopened.panel()["view_ref"] == publication["view_ref"]


def test_publication_assay_molecule_journey_reopens_at_the_exact_original_occurrence(
    tmp_path, monkeypatch
):
    seed, member, _, links = bts_activity_links(tmp_path, monkeypatch)
    publication_ref = next(
        row["ref"]
        for row in links["items"]
        if row.get("activity_destination") == "publication_context"
    )
    article = act(seed, "open", item_ref=publication_ref)
    revision = seed.revision
    with pytest.raises(ArgumentError, match="does not hold a retained molecule"):
        act(seed, "assay_molecule")
    assert seed.revision == revision
    assay = act(
        seed, "publication_assay", item_ref=article["publication_assays"][0]["ref"]
    )
    assert assay.get("can_open_assay_molecule") is True
    assert "CHEMBL5138431" in assay["text"]
    molecule = act(seed, "assay_molecule")
    assert molecule["title"] == "Card overview"
    assert molecule["deck_context"]["member_ref"] == member["ref"]
    assert molecule["deck_context"]["entry_position"] == 2
    assert (
        molecule["deck_context"]["current_card"]["card_ref"]
        == article["deck_context"]["current_card"]["card_ref"]
    )
    path = tmp_path / "activity-molecule-journey.json.gz"
    receipt = save_workspace(_Service(tmp_path, seed), path)
    reopened, _, _ = read_workspace(path, tmp_path, receipt["bundle_digest"])
    assert reopened.panel()["view_ref"] == molecule["view_ref"]
    assert reopened.panel()["deck_context"]["member_ref"] == member["ref"]
    assert act(reopened, "back")["view_ref"] == assay["view_ref"]
    assert act(reopened, "back")["view_ref"] == article["view_ref"]
    restored = act(reopened, "back")
    assert restored["view_ref"] == links["view_ref"]
    assert "24815542" in restored["title"]
    assert restored["deck_context"]["member_ref"] == member["ref"]

    # Start again from the saved publication via the prepared reader. The
    # retained activity, member and original Back locations are the same.
    path = tmp_path / "activity-publication-journey.json.gz"
    act(seed, "back")
    act(seed, "back")
    save_workspace(_Service(tmp_path, seed), path)
    service = _Service(tmp_path)
    service.scope_cache = WorkspaceScope(tmp_path)
    raw = path.read_bytes()
    service.load_reading(raw)
    assert service.load_reading(raw)["view_ref"] == article["view_ref"]
    reader = service.session
    opened = act(
        reader, "publication_assay", item_ref=article["publication_assays"][0]["ref"]
    )
    assert opened["view_ref"] == assay["view_ref"]
    assert act(reader, "assay_molecule")["view_ref"] == molecule["view_ref"]
    for point in (assay, article, links):
        returned = act(reader, "back")
        assert returned["view_ref"] == point["view_ref"]
        assert returned["deck_context"]["member_ref"] == member["ref"]


def test_publication_keeps_multiple_assay_links_selectable(tmp_path, monkeypatch):
    from sabueso.core.card_access import _Entry

    seed, _, _, links = bts_activity_links(tmp_path, monkeypatch)
    publication_ref = next(
        row["ref"]
        for row in links["items"]
        if row.get("activity_destination") == "publication_context"
    )
    act(seed, "open", item_ref=publication_ref)
    card = seed.card_session
    article = card.current
    parent = article.back()
    source = next(
        entry.value
        for entry in parent._selected
        if entry.value["role"] == "assay_context"
    )
    # Supply a second exact link as a synthetic multiplicity control. The public
    # BTS capture and its first actual assay remain unchanged.
    access = parent.explorer.access
    location = access._object_location([{"assay": {"id": "CHEMBL2"}}])
    link = {**source, "candidates": [{**source["candidates"][0], "location": location}]}
    extra = _Entry(access._object_location(link), "synthetic-assay", link)
    entries = (*parent._selected, extra)
    parent = replace(
        parent,
        _selected=entries,
        _selection=replace(parent._selection, _entries=entries),
    )
    card.current = replace(article, _origin=parent)

    options = seed.panel()["publication_assays"]
    assert [item["label"] for item in options] == [
        "Assay · ChEMBL · CHEMBL5138431",
        "Assay · ChEMBL · CHEMBL2",
    ]
    assert len({item["ref"] for item in options}) == 2
    for option, expected in zip(options, ("CHEMBL5138431", "CHEMBL2"), strict=True):
        destination = act(seed, "publication_assay", item_ref=option["ref"])
        assert {"label": "Assay ID", "text": expected} in destination[
            "activity_source"
        ]["fields"]
        assert act(seed, "back")["publication_assays"] == options

    no_assays = tuple(
        entry for entry in entries if entry.value["role"] != "assay_context"
    )
    parent = replace(
        parent,
        _selected=no_assays,
        _selection=replace(parent._selection, _entries=no_assays),
    )
    card.current = replace(article, _origin=parent)
    assert seed.panel()["publication_assays"] == []
    with pytest.raises(ArgumentError, match="Choose an available assay"):
        act(seed, "publication_assay", item_ref=options[0]["ref"])


def test_scoped_file_open_and_mid_trail_fallback(tmp_path, monkeypatch):
    from sabueso.explorer import _workspace_scope

    original = original_deck(tmp_path)
    raw = original.read_bytes()
    initial = _Service(tmp_path)
    initial.scope_cache = WorkspaceScope(tmp_path)
    initial.load_reading(raw)
    assert not initial._indexed

    expected = read_workspace(original, tmp_path)[0]
    scoped = _Service(tmp_path)
    scoped.scope_cache = WorkspaceScope(tmp_path)
    restore = _workspace_scope._restore_reading
    calls = []

    def full(*args, **kwargs):
        calls.append(True)
        return restore(*args, **kwargs)

    monkeypatch.setattr(_workspace_scope, "_restore_reading", full)
    start = scoped.load_reading(raw)
    refs = [row["ref"] for row in start["items"]]
    assert scoped._indexed and len(set(refs)) == 2
    for i, ref in enumerate(refs):
        reading = scoped.session
        assert semantic(act(reading, "open", item_ref=ref)) == semantic(
            act(expected, "open", item_ref=ref)
        )
        assert reading.panel()["deck_context"]["entry_position"] == i
        assert semantic(act(reading, "topic", topic="sources")) == semantic(
            act(expected, "topic", topic="sources")
        )
        assert semantic(act(reading, "back")) == semantic(act(expected, "back"))
        assert semantic(act(reading, "back")) == semantic(act(expected, "back"))
    assert not calls
    act(scoped.session, "open", item_ref=refs[1])
    act(expected, "open", item_ref=refs[1])
    assert semantic(act(scoped.session, "topic", topic="quality")) == semantic(
        act(expected, "topic", topic="quality")
    )
    assert semantic(act(scoped.session, "back")) == semantic(act(expected, "back"))
    assert semantic(act(scoped.session, "back")) == semantic(start)
    assert calls == [True]


def test_scoped_open_recovers_missing_block_and_rejects_changed_bytes(tmp_path):
    original = original_deck(tmp_path)
    raw = original.read_bytes()
    service = _Service(tmp_path)
    scope = service.scope_cache = WorkspaceScope(tmp_path)
    service.load_reading(raw)
    entry, receipt = current_generation(scope, raw)
    with closing(sqlite3.connect(entry / "scope.sqlite")) as db, db:
        db.execute("DELETE FROM blocks WHERE ref != ?", (receipt["manifest"],))
    root = service.load_reading(raw)
    ref = root["items"][1]["ref"]
    assert service._indexed
    assert (
        act(service.session, "open", item_ref=ref)["deck_context"]["entry_position"]
        == 1
    )
    assert semantic(act(service.session, "back")) == semantic(root)
    fresh = scope.lookup(raw)
    assert fresh is not None and fresh.lease.path != entry
    assert (
        semantic(act(fresh, "open", item_ref=ref))["deck_context"]["entry_position"]
        == 1
    )
    assert scope.lookup(raw + b"x") is None
    assert scope.lookup(raw, "sha256:" + "0" * 64) is None
    scope.revision = "new-verifier"
    assert scope.lookup(raw) is None


def test_bad_manifest_is_replaced_after_complete_admission(tmp_path):
    source = original_deck(tmp_path)
    raw = source.read_bytes()
    service = _Service(tmp_path)
    scope = service.scope_cache = WorkspaceScope(tmp_path)
    first = service.load_reading(raw)
    old, receipt = current_generation(scope, raw)
    with closing(sqlite3.connect(old / "scope.sqlite")) as db, db:
        db.execute("DELETE FROM blocks WHERE ref = ?", (receipt["manifest"],))
    assert scope.lookup(raw) is None
    assert semantic(service.load_reading(raw)) == semantic(first)
    assert not service._indexed
    new = scope.lookup(raw)
    assert new is not None and new.lease.path != old and not old.exists()
    assert semantic(new.panel()) == semantic(first)
    assert source.read_bytes() == raw


def test_active_generation_is_protected_across_processes(tmp_path):
    source = original_deck(tmp_path)
    raw = source.read_bytes()
    service = _Service(tmp_path)
    scope = service.scope_cache = WorkspaceScope(tmp_path)
    service.load_reading(raw)
    opened = scope.lookup(raw)
    assert opened is not None
    old = opened.lease.path
    fork = opened.fork()
    del opened
    budget = sum(path.stat().st_size for path in old.iterdir())
    legacy = scope.generations.root / "legacy"
    legacy.mkdir()
    (legacy / "scope.sqlite").write_bytes(b"older layout")
    code = """
import sys
from pathlib import Path
from sabueso.explorer import _workspace_scope
from sabueso.explorer._service import _Service
source, revision, budget = sys.argv[1:]
source = Path(source)
service = _Service(source.parent)
scope = service.scope_cache = _workspace_scope.WorkspaceScope(source.parent)
scope.revision = revision
_workspace_scope.LOCAL_BYTES = int(budget)
data = source.read_bytes()
service.load_reading(data)
print(int(scope.lookup(data) is not None))
"""
    revision = "1" * 64

    def prepare():
        return subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                "-c",
                code,
                str(source),
                revision,
                str(budget),
            ],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=True,
            timeout=25,
        ).stdout.strip()

    assert prepare() == "0"
    assert old.is_dir()
    ref = fork.panel()["items"][1]["ref"]
    assert act(fork, "open", item_ref=ref)["deck_context"]["entry_position"] == 1
    del fork
    assert prepare() == "1"
    assert not old.exists()
    assert (legacy / "scope.sqlite").read_bytes() == b"older layout"
    assert source.read_bytes() == raw


def test_interrupted_publication_leaves_complete_reading_available(
    tmp_path, monkeypatch
):
    from sabueso.explorer import _workspace_scope

    source = original_deck(tmp_path)
    raw = source.read_bytes()
    service = _Service(tmp_path)
    scope = service.scope_cache = WorkspaceScope(tmp_path)
    with monkeypatch.context() as interrupted:

        def fail(*args):
            raise OSError("Interrupted just before publishing the receipt")

        interrupted.setattr(_workspace_scope.os, "replace", fail)
        first = service.load_reading(raw)
        assert scope.lookup(raw) is None and not service._indexed
    abandoned = scope.directory / ".staging"
    abandoned.mkdir(mode=0o700)
    (abandoned / "generation").mkdir(mode=0o700)
    (abandoned / "generation" / "scope.sqlite-journal").write_bytes(b"interrupted")
    assert semantic(service.load_reading(raw)) == semantic(first)
    restored = scope.lookup(raw)
    assert restored is not None
    assert not abandoned.exists()
    assert list(scope.directory.glob("*/scope.sqlite")) == [
        restored.lease.path / "scope.sqlite"
    ]
    assert source.read_bytes() == raw


def test_cached_lookup_remains_available_during_preparation(tmp_path):
    source = original_deck(tmp_path)
    raw = source.read_bytes()
    service = _Service(tmp_path)
    scope = service.scope_cache = WorkspaceScope(tmp_path)
    service.load_reading(raw)
    other = _Service(tmp_path)
    other.scope_cache = WorkspaceScope(tmp_path)
    with scope.generations.writer():
        assert semantic(other.load_reading(raw)) == semantic(service.panel())
        assert other._indexed
        other.scope_cache.revision = "2" * 64
        assert semantic(other.load_reading(raw)) == semantic(service.panel())
        assert other.scope_cache.lookup(raw) is None
    other.load_reading(raw)
    assert other.scope_cache.lookup(raw) is not None


def test_scoped_saves_active_reading_and_keeps_previous_save(tmp_path, monkeypatch):
    source = original_deck(tmp_path)
    raw = source.read_bytes()
    service = _Service(tmp_path)
    service.scope_cache = WorkspaceScope(tmp_path)
    service.load_reading(raw)
    root = service.load_reading(raw)
    scoped = service.session
    assert service._indexed and service.workspace_state()["status"] == "saved"

    def navigate(name, **options):
        return service.action(
            {"name": name, "revision": service.session.revision, **options}
        )

    def workspace(*, reopen=False, **fields):
        return service.workspace(
            {"revision": service.session.revision, "resolution_revision": "", **fields},
            reopen=reopen,
        )

    overview = navigate("open", item_ref=root["items"][1]["ref"])
    assert overview["deck_context"]["entry_position"] == 1
    sources = navigate("topic", topic="sources")
    assert service.workspace_state()["status"] == "unsaved"
    source.write_bytes(b"replaced original path")
    try:
        with monkeypatch.context() as patch:
            patch.setattr(
                scoped,
                "_complete",
                lambda: pytest.fail(
                    "An eligible sources save must use the retained bytes"
                ),
            )
            saved = workspace()
    finally:
        source.write_bytes(raw)
    assert saved["workspace_state"]["status"] == "saved"
    assert saved["workspace_state"]["can_save"] and not saved["panel"]["can_save"]
    assert service.session is scoped and scoped.original == raw
    earlier = service.workspace_saved[0]
    earlier_bytes = earlier.read_bytes()
    full, _, _ = read_workspace(earlier, tmp_path)
    assert semantic(full.panel()) == semantic(sources)
    assert semantic(act(full, "back")) == semantic(overview)
    assert semantic(act(full, "back")) == semantic(root)

    navigate("back")
    assert service.workspace_state()["status"] == "unsaved"
    workspace()
    service._recent_workspace = replace(service._recent_workspace, expires=0)
    assert semantic(workspace(reopen=True)["panel"] | {"indexed": None}) == semantic(
        overview | {"indexed": None}
    )
    assert service._indexed
    restored = workspace(reopen=True, saved_file=earlier.name)["panel"]
    assert semantic(restored | {"indexed": None}) == semantic(
        sources | {"indexed": None}
    )
    with monkeypatch.context() as patch:
        patch.setattr(
            service.session,
            "_complete",
            lambda: pytest.fail(
                "A reopened retained sources save must also reuse the Deck"
            ),
        )
        assert workspace()["workspace_state"]["status"] == "saved"
    assert service.workspace_saved[0].read_bytes() == earlier_bytes
    assert semantic(act(service.session, "back")) == semantic(overview)
    assert semantic(act(service.session, "back")) == semantic(root)
    assert source.read_bytes() == raw and earlier.read_bytes() == earlier_bytes


def test_failed_scoped_handoff_preserves_the_current_workspace(tmp_path, monkeypatch):
    source = original_deck(tmp_path)
    raw = source.read_bytes()
    service = _Service(tmp_path)
    service.scope_cache = WorkspaceScope(tmp_path)
    service.load_reading(raw)
    root = service.load_reading(raw)
    scoped = service.session
    opened = service.action(
        {
            "name": "open",
            "revision": scoped.revision,
            "item_ref": root["items"][1]["ref"],
        }
    )
    body = {"revision": scoped.revision, "resolution_revision": ""}
    service.workspace(body)
    previous = service.workspace_saved
    previous_bytes = previous[0].read_bytes()
    service.action({"name": "topic", "topic": "sources", "revision": scoped.revision})
    body["revision"] = scoped.revision
    before = service.workspace_state(), service.panel()
    journal = scoped.journal

    # With a lost action, full replay reaches the wrong point.
    monkeypatch.setattr(scoped, "journal", journal[:-1])
    with pytest.raises(StorageError, match="did not recover the scoped return point"):
        service.workspace(body)
    assert (service.workspace_state(), service.panel()) == before
    assert service.session is scoped and service.workspace_saved == previous
    assert list(tmp_path.glob("workspace-*.json.gz")) == [previous[0]]
    assert previous[0].read_bytes() == previous_bytes and source.read_bytes() == raw

    scoped.journal = journal
    body_for_file, _ = scoped.retained_save_candidate()
    with monkeypatch.context() as patch:
        patch.setattr(
            scoped,
            "retained_save_candidate",
            lambda **_: (body_for_file, "wrong point"),
        )
        with pytest.raises(
            StorageError, match="did not recover the scoped return point"
        ):
            service.workspace(body)
    assert (service.workspace_state(), service.panel()) == before
    assert list(tmp_path.glob("workspace-*.json.gz")) == [previous[0]]
    service.workspace(body)
    assert service.workspace_state()["status"] == "saved"
    assert semantic(act(scoped, "back")) == semantic(opened)


def test_saving_keeps_a_scoped_reading_in_source_query_history(tmp_path):
    source = original_deck(tmp_path)
    raw = source.read_bytes()
    service = _Service(tmp_path)
    service.scope_cache = WorkspaceScope(tmp_path)
    service.load_reading(raw)
    root = service.load_reading(raw)
    original = service.session
    occurrence = act(original, "open", item_ref=root["items"][1]["ref"])
    service.resolution_history.append((original.fork(), None))
    service.session = _Session.from_card(Card(), tmp_path)
    service.workspace({"revision": service.session.revision, "resolution_revision": ""})
    current, resolution, history = read_workspace(service.workspace_saved[0], tmp_path)
    assert resolution is None and len(history) == 1
    assert current.panel()["mode"] == "saved"
    assert current.current.context == {
        **service.session.current.context,
        "mode": "saved",
    }
    assert current.current.rows() == service.session.current.rows()
    assert history[0][1] is None and semantic(history[0][0].panel()) == semantic(
        occurrence
    )
    assert semantic(act(history[0][0], "back")) == semantic(root)
    assert service.resolution_history[0][0].original == raw


@pytest.mark.parametrize(
    "case", ["gzip", "zstd", "foreign_digest", "foreign_position", "navigated"]
)
def test_background_save_reuses_original_only_for_unchanged_scope(
    tmp_path, monkeypatch, case
):
    from sabueso.explorer import _workspace
    from sabueso.explorer._workspace_save import _BackgroundSave, _SaveCapture
    from sabueso.explorer._workspace_scope import _point

    card = Card(meta={"card_id": "sabueso:protein:test:one", "entity_type": "protein"})
    session = _DeckSession(Deck([card, card]), tmp_path)
    deck = session.panel()
    act(session, "open", item_ref=deck["items"][1]["ref"])
    original = tmp_path / "original"
    save_workspace(
        _Service(tmp_path, session),
        original,
        compression="zstd" if case == "zstd" else "gzip",
    )
    raw = original.read_bytes()
    owner = _Service(tmp_path)
    owner.scope_cache = WorkspaceScope(tmp_path)
    owner.load_reading(raw)
    opened = owner.load_reading(raw)
    position = owner.session._identity()
    capture = _SaveCapture.detach(owner)
    job = _BackgroundSave(owner.workspace_state()["state_ref"])
    back = act(owner.session, "back")
    assert back["view_ref"] == deck["view_ref"]

    if case == "navigated":
        capture = _SaveCapture.detach(owner)
        assert capture.session.journal
        reopened_path = tmp_path / "navigated.gz"
        receipt = job.write(capture, reopened_path, owner.scope_cache)
        assert receipt["bundle_digest"] != capture.session.proof[1]
        reopened, _, _ = read_workspace(reopened_path, tmp_path)
        assert semantic(reopened.panel()) == semantic(back)
        assert original.read_bytes() == raw
        return
    if case == "foreign_digest":
        key, _ = capture.session.proof
        capture = replace(
            capture, session=replace(capture.session, proof=(key, "sha256:" + "0" * 64))
        )
    elif case == "foreign_position":
        capture = replace(
            capture,
            session=replace(capture.session, identity=owner.session._identity()),
        )

    def forbidden(*args, **kwargs):
        pytest.fail("An unchanged scope must keep its original portable payload.")

    restore = _workspace._restore
    admissions = []

    def record(*args, **kwargs):
        admissions.append(args[2])
        return restore(*args, **kwargs)

    monkeypatch.setattr(_workspace, "_restore", record)
    monkeypatch.setattr(_workspace, "_compose_workspace", forbidden)
    destination = tmp_path / "background.gz"
    if case in {"gzip", "zstd"}:
        receipt = job.write(capture, destination, owner.scope_cache)
        assert receipt["bundle_digest"] == capture.session.proof[1]
        assert (
            _workspace._decode_payload(destination.read_bytes())[1]
            == _workspace._decode_payload(raw)[1]
        )
        assert len(admissions) == 1
        reopened, resolution, history = read_workspace(destination, tmp_path)
        assert (resolution, history) == (None, [])
        assert semantic(reopened.panel()) == semantic(opened)
        assert _point(reopened) == position
        assert semantic(act(reopened, "back")) == semantic(back)
    else:
        with pytest.raises(
            StorageError, match="Workspace digest mismatch|scoped return point"
        ):
            job.write(capture, destination, owner.scope_cache)
        assert len(admissions) == 1
        assert not destination.exists()
    assert original.read_bytes() == raw
    assert owner.session.panel()["view_ref"] == deck["view_ref"]
    assert not list(tmp_path.glob(".sabueso-workspace-*"))


@pytest.mark.parametrize(
    "case", ["back", "back_to", "wrong_position", "changed_suffix"]
)
def test_background_card_return_keeps_the_original_native_components(
    tmp_path, monkeypatch, case
):
    from sabueso.core.snapshot import canonical_json
    from sabueso.explorer import _workspace
    from sabueso.explorer._workspace_save import _BackgroundSave, _SaveCapture
    from sabueso.explorer._workspace_scope import _point

    card = Card(meta={"card_id": "sabueso:protein:test:one", "entity_type": "protein"})
    card.unknown_stored["synthetic_record"] = {"number": 7}
    if case == "back_to":
        session = _Session.from_card(card, tmp_path)
    else:
        session = _DeckSession(Deck([card, card]), tmp_path)
        act(session, "open", item_ref=session.panel()["items"][1]["ref"])
    content = act(session, "topic", topic="content")
    entry = next(row for row in content["items"] if row["label"] == "synthetic_record")
    act(session, "open", item_ref=entry["ref"])

    original = tmp_path / "original.json"
    save_workspace(_Service(tmp_path, session), original, compression="none")
    raw = original.read_bytes()
    full, _, _ = read_workspace(original, tmp_path)
    action = (
        {"name": "back_to", "history_index": 0}
        if case == "back_to"
        else {"name": "back"}
    )
    expected = act(full, **action)
    owner = _Service(tmp_path)
    owner.scope_cache = WorkspaceScope(tmp_path)
    owner.load_reading(raw)
    owner.load_reading(raw)
    scoped = act(owner.session, **action)
    assert semantic(scoped) == semantic(expected)
    capture = _SaveCapture.detach(owner)
    assert capture.session.journal == (action,)

    def card_context(bundle):
        state = bundle["current"]["session"]
        return state["card"] if state["kind"] == "deck" else state

    before = _workspace._decode(raw)
    if case == "wrong_position":
        capture = replace(capture, session=replace(capture.session, identity="foreign"))
    elif case == "changed_suffix":
        tampered = _workspace._decode(raw)
        card_context(tampered)["current"]["offset"] = 40
        capture = replace(
            capture,
            session=replace(
                capture.session, original=canonical_json(tampered).encode()
            ),
        )

    admissions = []
    restore = _workspace._restore

    def record(*args, **kwargs):
        admissions.append(args[2])
        return restore(*args, **kwargs)

    def forbidden(*args, **kwargs):
        pytest.fail(
            "A return within the original Card trail must reuse its components."
        )

    monkeypatch.setattr(_workspace, "_restore", record)
    monkeypatch.setattr(_workspace, "_compose_workspace", forbidden)
    job = _BackgroundSave(owner.workspace_state()["state_ref"])
    destination = tmp_path / "rewound.json.gz"
    if case == "changed_suffix":
        with pytest.raises(StorageError, match="Workspace digest mismatch"):
            job.write(capture, destination, owner.scope_cache)
        assert not admissions and not destination.exists()
    elif case == "wrong_position":
        with pytest.raises(StorageError, match="scoped return point"):
            job.write(capture, destination, owner.scope_cache)
        assert len(admissions) == 1 and not destination.exists()
    else:
        receipt = job.write(capture, destination, owner.scope_cache)
        assert (
            len(admissions) == 1 and receipt["bundle_digest"] != before["bundle_digest"]
        )
        after = _workspace._decode(destination.read_bytes())
        assert all(
            canonical_json(before[key]) == canonical_json(after[key])
            for key in ("cards", "decks")
        )
        index = 0 if case == "back_to" else len(card_context(before)["history"]) - 1
        assert card_context(after)["current"] == card_context(before)["history"][index]
        assert card_context(after)["history"] == card_context(before)["history"][:index]
        reopened, _, _ = read_workspace(destination, tmp_path)
        assert semantic(reopened.panel()) == semantic(expected)
        assert _point(reopened) == _point(full)
    assert original.read_bytes() == raw
    assert not list(tmp_path.glob(".sabueso-workspace-*"))


@pytest.mark.parametrize("case", ["items", "text", "page_then_back", "out_of_range"])
def test_background_card_page_save_keeps_native_packets_and_exact_back(
    tmp_path, monkeypatch, case
):
    from sabueso.core.snapshot import canonical_json
    from sabueso.explorer import _workspace
    from sabueso.explorer._session import PAGE_SIZE, TEXT_SIZE
    from sabueso.explorer._workspace_save import _BackgroundSave, _SaveCapture
    from sabueso.explorer._workspace_scope import _point

    card = Card(meta={"card_id": "sabueso:protein:test:page", "entity_type": "protein"})
    if case == "text":
        unicode = "α🧬" * TEXT_SIZE
        card.source_assertion_store.add(
            make_source_assertion(
                "names.canonical_name", unicode, "fixture", "1", "fixture"
            )
        )
        session = _Session.from_card(card, tmp_path)
        sources = act(session, "topic", topic="sources")
        assertion = act(session, "open", item_ref=sources["items"][0]["ref"])
        value = next(
            row for row in assertion["items"] if row["label"] == "asserted_value"
        )
        act(session, "open", item_ref=value["ref"])
        page = {"name": "text_page", "offset": TEXT_SIZE}
        field = "text_offset"
    else:
        for index in range(PAGE_SIZE + 2):
            card.source_assertion_store.add(
                make_source_assertion(
                    "names.canonical_name",
                    f"Source {index}",
                    "fixture",
                    str(index),
                    "fixture",
                )
            )
        session = _DeckSession(Deck([card, card]), tmp_path)
        act(session, "open", item_ref=session.panel()["items"][1]["ref"])
        act(session, "topic", topic="sources")
        page = {"name": "page", "offset": PAGE_SIZE}
        field = "offset"
    journal = (page, {"name": "back"}) if case == "page_then_back" else (page,)

    original = tmp_path / "original.json"
    save_workspace(_Service(tmp_path, session), original, compression="none")
    raw = original.read_bytes()
    full, _, _ = read_workspace(original, tmp_path)
    owner = _Service(tmp_path)
    owner.scope_cache = WorkspaceScope(tmp_path)
    owner.load_reading(raw)
    owner.load_reading(raw)
    assert owner.session.original == raw and owner.workspace_state()["can_save"]
    with pytest.raises(ArgumentError, match="Invalid .*page"):
        act(owner.session, page["name"], offset=False)
    assert owner.session.journal == ()
    for step in journal:
        assert semantic(act(owner.session, **step)) == semantic(act(full, **step))
    if case == "text":
        assert full.panel()["full_text"]["text"] == unicode[TEXT_SIZE : 2 * TEXT_SIZE]
    capture = _SaveCapture.detach(owner)
    assert capture.session.journal == journal
    if case == "out_of_range":
        capture = replace(
            capture,
            session=replace(
                capture.session, journal=({**page, "offset": 3 * PAGE_SIZE},)
            ),
        )

    original_restore = _workspace._restore
    admissions = []

    def record(*args, **kwargs):
        admissions.append(args[2])
        return original_restore(*args, **kwargs)

    def forbidden(*args, **kwargs):
        pytest.fail("A page change within the original Card must reuse its components.")

    monkeypatch.setattr(_workspace, "_restore", record)
    monkeypatch.setattr(_workspace, "_compose_workspace", forbidden)
    job = _BackgroundSave(owner.workspace_state()["state_ref"])
    output = tmp_path / "page.json.gz"
    if case == "out_of_range":
        with pytest.raises(StorageError, match="Invalid original application page"):
            job.write(capture, output, owner.scope_cache)
        assert len(admissions) == 1 and not output.exists()
    else:
        job.write(capture, output, owner.scope_cache)
        assert len(admissions) == 1
        before, after = _workspace._decode(raw), _workspace._decode(output.read_bytes())
        assert all(
            canonical_json(before[key]) == canonical_json(after[key])
            for key in ("cards", "decks")
        )
        old, new = (bundle["current"]["session"] for bundle in (before, after))
        if case != "text":
            assert old["entry_position"] == new["entry_position"] == 1
            old, new = old["card"], new["card"]
        if case == "page_then_back":
            assert (
                new["current"] == old["history"][-1]
                and new["history"] == old["history"][:-1]
            )
        else:
            assert new == {**old, "current": {**old["current"], field: page["offset"]}}
        reopened, _, _ = read_workspace(output, tmp_path)
        assert semantic(reopened.panel()) == semantic(full.panel())
        assert _point(reopened) == _point(full)
        assert semantic(act(reopened, "back")) == semantic(act(full, "back"))
    assert original.read_bytes() == raw
    assert not list(tmp_path.glob(".sabueso-workspace-*"))


@pytest.mark.parametrize("original_digest_matches", [True, False])
@pytest.mark.parametrize("position", ["detail", "return", "paged-return"])
def test_background_source_visit_save_verifies_the_unchanged_deck_once(
    tmp_path, monkeypatch, original_digest_matches, position
):
    from sabueso.core import deck_exploration_storage
    from sabueso.core.snapshot import canonical_json
    from sabueso.explorer import _workspace, _workspace_scope
    from sabueso.explorer._workspace_save import _BackgroundSave, _SaveCapture
    from sabueso.explorer._workspace_scope import _point

    card = Card(
        meta={"card_id": "sabueso:protein:test:source-detail", "entity_type": "protein"}
    )
    offset = 40 if position == "paged-return" else 0
    for number in range(offset + 2):
        card.source_assertion_store.add(
            make_source_assertion(
                "names.canonical_name",
                f"Source {number}",
                "fixture",
                str(number),
                "fixture",
            )
        )
    initial = _DeckSession(Deck([card, card]), tmp_path)
    act(initial, "open", item_ref=initial.panel()["items"][1]["ref"])
    sources = act(initial, "topic", topic="sources")
    if offset:
        sources = act(initial, "page", offset=offset)
    selected = sources["items"][1]["ref"]
    act(initial, "open", item_ref=selected)
    act(initial, "back")
    if offset:
        act(initial, "page", offset=0)
    original = tmp_path / "source-detail.json"
    save_workspace(_Service(tmp_path, initial), original, compression="none")
    raw = original.read_bytes()
    expected, _, _ = read_workspace(original, tmp_path)
    source = act(expected, "page", offset=offset) if offset else expected.panel()
    detail = act(expected, "open", item_ref=selected)
    native_payload = expected.card_session.current.native_payload
    owner = _Service(tmp_path)
    owner.scope_cache = WorkspaceScope(tmp_path)
    owner.load_reading(raw)
    owner.load_reading(raw)
    if offset:
        assert semantic(act(owner.session, "page", offset=offset)) == semantic(source)
    assert semantic(act(owner.session, "open", item_ref=selected)) == semantic(detail)
    if position != "detail":
        assert semantic(act(owner.session, "back")) == semantic(act(expected, "back"))
    assert owner.workspace_state()["can_save"]
    capture = _SaveCapture.detach(owner)
    assert capture.session.source_detail
    if original_digest_matches:
        ordinary = replace(
            capture, session=replace(capture.session, source_detail=False)
        )
        reference = tmp_path / "ordinary.json.gz"
        _BackgroundSave(owner.workspace_state()["state_ref"]).write(
            ordinary, reference, None
        )
    else:
        key, _ = capture.session.proof
        capture = replace(
            capture, session=replace(capture.session, proof=(key, "sha256:" + "0" * 64))
        )

    original_restore = deck_exploration_storage._restore
    original_decode = _workspace_scope._decode
    admitted, decoded = [], []

    def count(bundle, *args, **kwargs):
        admitted.append(bundle["bundle_digest"])
        return original_restore(bundle, *args, **kwargs)

    def count_decode(encoded):
        decoded.append(encoded)
        return original_decode(encoded)

    monkeypatch.setattr(deck_exploration_storage, "_restore", count)
    monkeypatch.setattr(_workspace_scope, "_decode", count_decode)
    output = tmp_path / "out.json.gz"
    job = _BackgroundSave(owner.workspace_state()["state_ref"])
    if original_digest_matches:
        # Leave cache publication out of the count. It has its own exact reader.
        job.write(capture, output, None)
        assert len(admitted) == 1
        assert decoded == [raw]
        before, after = _workspace._decode(raw), _workspace._decode(output.read_bytes())
        assert canonical_json(before["decks"]) == canonical_json(after["decks"])
        assert before["cards"] != after["cards"]
        restored, _, _ = read_workspace(output, tmp_path)
        ordinary, _, _ = read_workspace(reference, tmp_path)
        assert semantic(restored.panel()) == semantic(expected.panel())
        assert _point(restored) == _point(expected)
        assert _point(restored) == _point(ordinary)
        if position != "detail":
            for reader in (restored, ordinary):
                # The visited detail remains in the portable native graph.
                view = reader.card_session.current
                assert any(
                    node._origin is view and node.view_ref == detail["view_ref"]
                    for node in view.explorer._session["original_nodes"].values()
                )
                assert semantic(act(reader, "open", item_ref=selected)) == semantic(
                    detail
                )
        assert restored.card_session.current.native_payload == native_payload

        def resolved_locations(session):
            view = session.card_session.current
            selection = view._selection
            return tuple(
                view.explorer.access._resolve(address)[1]
                for address in (
                    selection._target["location"],
                    selection._context_location,
                )
            )

        assert resolved_locations(restored) == resolved_locations(ordinary)
        assert semantic(act(restored, "back")) == semantic(source)
        assert semantic(act(ordinary, "back")) == semantic(source)
        for _ in range(2):
            assert semantic(act(restored, "back")) == semantic(act(ordinary, "back"))
    else:
        with pytest.raises(StorageError, match="Workspace digest mismatch"):
            job.write(capture, output, None)
        assert not admitted and not output.exists()
    assert original.read_bytes() == raw
    assert not list(tmp_path.glob(".sabueso-workspace-*"))


def test_cancelled_scoped_action_leaves_cached_back_available(tmp_path, monkeypatch):
    original = original_deck(tmp_path)
    service = _Service(tmp_path)
    service.scope_cache = WorkspaceScope(tmp_path)
    raw = original.read_bytes()
    service.load_reading(raw)
    root = service.load_reading(raw)
    act(service.session, "open", item_ref=root["items"][0]["ref"])

    async def exercise():
        loop = asyncio.get_running_loop()
        worker = loop.create_future()
        monkeypatch.setattr(loop, "run_in_executor", lambda *_: worker)
        revision = service.session.revision
        operation = asyncio.create_task(
            service.indexed_action({"revision": revision, "name": "overview"})
        )
        await asyncio.sleep(0)
        service._indexed_pending[1].set()
        returned = await service.indexed_action({"revision": revision, "name": "back"})
        assert returned["panel"]["view_ref"] == root["view_ref"]
        assert not worker.done()
        worker.set_result({"revision": "late"})
        assert (await operation)["indexed_cancelled"]
        assert service.session.panel()["view_ref"] == root["view_ref"]

    asyncio.run(exercise())


def test_scoped_public_site_and_literal_source_use_native_views(tmp_path):
    data = Path(__file__).resolve().parents[2] / "temp_data"
    card = Card.from_dict(
        json.loads((data / "frozen_cards/schema_0.3.9__P52270.json").read_text())
    )
    explorer = card.explore()
    overview = explorer.overview()
    site = explorer.view("ligand_site_comparisons")
    site.items()[0].related()
    site.items()[0].explain()
    source = tmp_path / "sites.json.gz"
    save_workspace(_Service(tmp_path, _Session(overview, tmp_path)), source)
    raw = source.read_bytes()
    service = _Service(tmp_path)
    service.scope_cache = WorkspaceScope(tmp_path)
    service.load_reading(raw)
    complete = service.session
    service.load_reading(raw)
    cached = service.session
    assert service._indexed
    reader, site_block = cached.reading.explorer._session["_deferred_sites"]
    initial_blocks = [key for key, _, _ in reader.reads]
    assert len(initial_blocks) == 2 and site_block not in initial_blocks

    def compare(name, **options):
        panel = act(cached, name, **options)
        assert semantic(panel) == semantic(act(complete, name, **options))
        assert cached.original is raw
        return panel

    panel = compare("topic", topic="sources")
    compare("open", item_ref=panel["items"][0]["ref"])
    compare("back")
    compare("back")
    assert [key for key, _, _ in reader.reads] == initial_blocks
    panel = compare("topic", topic="ligand_site_comparisons")
    assert panel["outcome"]["status"] == "ok"
    assert [key for key, _, _ in reader.reads] == [*initial_blocks, site_block]
    site_ref = panel["items"][0]["ref"]
    key = operation_key(cached.reading.current.item(site_ref))
    links_block = cached.reading.explorer._session["links"].blocks[key]
    support_block = cached.reading.explorer._session["explanations"].blocks[key]
    assert links_block != support_block
    panel = compare("related", item_ref=site_ref)
    assert [key for key, _, _ in reader.reads] == [
        *initial_blocks,
        site_block,
        links_block,
    ]
    ref = next(
        row["ref"] for row in panel["items"] if row["label"].startswith("Source")
    )
    compare("open", item_ref=ref)
    compare("back")
    compare("back")
    compare("related", item_ref=site_ref)
    compare("back")
    assert [key for key, _, _ in reader.reads] == [
        *initial_blocks,
        site_block,
        links_block,
    ]
    compare("explain", item_ref=site_ref)
    assert [key for key, _, _ in reader.reads] == [
        *initial_blocks,
        site_block,
        links_block,
        support_block,
    ]
    site_panel = compare("back")
    overview_panel = compare("back")

    # An unavailable operation does not make the Card or site unavailable.
    with closing(sqlite3.connect(reader.path)) as db, db:
        db.execute("DELETE FROM blocks WHERE ref = ?", (links_block,))
    restored = service.load_reading(raw)
    assert service._indexed and semantic(restored) == semantic(overview_panel)
    assert semantic(
        act(service.session, "topic", topic="ligand_site_comparisons")
    ) == semantic(site_panel)
    act(complete, "topic", topic="ligand_site_comparisons")
    recovered = act(service.session, "related", item_ref=site_ref)
    assert service.session.original is None
    assert semantic(recovered) == semantic(act(complete, "related", item_ref=site_ref))
    assert semantic(act(service.session, "back")) == semantic(site_panel)
    assert semantic(act(service.session, "back")) == semantic(overview_panel)
    # The older reader still holds the generation it opened before repair.
    repaired = service.scope_cache.lookup(raw)
    assert repaired is not None and repaired.lease.path != reader.path.parent
    assert reader.path.is_file()
    act(repaired, "topic", topic="ligand_site_comparisons")
    assert semantic(act(repaired, "related", item_ref=site_ref)) == semantic(recovered)
    assert repaired.original is raw


def test_cached_active_trail_keeps_exact_order_and_falls_back(tmp_path):
    card = Card(meta={"card_id": "sabueso:protein:test:one", "entity_type": "protein"})
    session = _Session.from_card(card, tmp_path)
    act(session, "topic", topic="content")
    leaf = session.current.items()[0]
    act(session, "open", item_ref=leaf.item_ref)
    original = tmp_path / "active.json.gz"
    save_workspace(_Service(tmp_path, session), original)
    raw = original.read_bytes()
    service = _Service(tmp_path)
    service.scope_cache = WorkspaceScope(tmp_path)
    service.load_reading(raw)
    full = service.session
    start = service.load_reading(raw)
    assert service._indexed and semantic(start) == semantic(full.panel())
    cached = service.session
    assert semantic(act(cached, "back")) == semantic(act(full, "back"))
    assert cached.original is raw
    assert semantic(act(cached, "topic", topic="quality")) == semantic(
        act(full, "topic", topic="quality")
    )
    assert cached.original is None


@pytest.mark.parametrize("deck", [False, True])
def test_retained_trail_sources_keep_exact_pages_evidence_and_return(
    tmp_path, monkeypatch, deck
):
    from sabueso.explorer._workspace_scope import _point

    card = Card(meta={"card_id": "sabueso:protein:test:one", "entity_type": "protein"})
    for index in range(42):
        card.source_assertion_store.add(
            make_source_assertion(
                "names.canonical_name",
                f"Source {index}",
                "fixture",
                str(index),
                "fixture",
            )
        )
    if deck:
        session = _DeckSession(Deck([card, card]), tmp_path)
        member = session.panel()["items"][1]["ref"]
        act(session, "open", item_ref=member)
    else:
        session = _Session.from_card(card, tmp_path)
    act(session, "topic", topic="content")
    path = tmp_path / "prepared-sources.json.gz"
    save_workspace(_Service(tmp_path, session), path)
    service = _Service(tmp_path)
    service.scope_cache = WorkspaceScope(tmp_path)
    raw = path.read_bytes()
    service.load_reading(raw)
    complete = service.session
    complete_service = _Service(tmp_path / "complete", complete)
    service.load_reading(raw)
    scoped = service.session
    original_complete = scoped._complete

    def forbidden(**kwargs):
        pytest.fail("A verified Sources action reopened the portable original")

    def compare(name, **kwargs):
        cached = service.action({"name": name, "revision": scoped.revision, **kwargs})
        original = complete_service.action(
            {"name": name, "revision": complete.revision, **kwargs}
        )
        assert semantic(cached) == semantic(original)
        assert scoped._identity() == _point(complete)
        return cached

    monkeypatch.setattr(scoped, "_complete", forbidden)
    origin = compare("back")
    assert service.workspace_state()["can_save"]
    sources = compare("topic", topic="sources")
    for owner in (service, complete_service):
        status = owner.workspace_state()
        assert status["status"] == "unsaved"
        assert status["save_blocked"] == "current_sources_closure"
        assert not status["can_save"]
        with pytest.raises(StorageError, match="closure was not retained"):
            owner.workspace(
                {"revision": owner.session.revision, "resolution_revision": ""}
            )
        assert owner.workspace_state() == status
    assert not list(tmp_path.glob("workspace-*.json.gz"))
    assert not complete_service.output_directory.exists()

    archived = scoped.fork()
    first = sources["items"][0]["ref"]
    with pytest.raises(StorageError, match="closure was not retained"):
        scoped.complete_for_save()
    later = compare("page", offset=40)
    with pytest.raises(ArgumentError, match="current page"):
        act(scoped, "open", item_ref=first)
    assertion = compare("open", item_ref=later["items"][0]["ref"])
    assert assertion["view_ref"] != sources["view_ref"]
    assert semantic(compare("back")) == semantic(later)
    assert semantic(compare("back_to", history_index=len(origin["trail"]))) == semantic(
        origin
    )
    assert service.workspace_state()["can_save"]
    assert complete_service.workspace_state()["can_save"]
    service.resolution_history.append((archived, None))
    blocked = service.workspace_state()
    assert not blocked["can_save"]
    assert blocked["save_blocked"] == "query_history_sources_closure"
    with pytest.raises(StorageError, match="Return to the previous query"):
        service.workspace({"revision": scoped.revision, "resolution_revision": ""})
    service.resolution_history.clear()
    assert service.workspace_state()["save_blocked"] is None
    compare("topic", topic="sources")
    monkeypatch.setattr(scoped, "_complete", original_complete)
    assert semantic(compare("topic", topic="quality")) != semantic(later)
    assert scoped.original is None
    assert path.read_bytes() == raw
    if deck:
        assert assertion["deck_context"]["member_ref"] == member


def test_packed_block_checks_decoded_limit(tmp_path, monkeypatch):
    from sabueso.explorer import _workspace_index as indexed

    database = tmp_path / "scope.sqlite"
    with closing(sqlite3.connect(database)) as db, db:
        db.execute("CREATE TABLE blocks (ref TEXT PRIMARY KEY, body BLOB NOT NULL)")
        address = indexed._store(db, "x" * 4096, packed=True)
    reader = indexed._Index(database)
    assert reader.fetch(address, packed=True) == "x" * 4096
    monkeypatch.setattr(indexed, "LIMIT", 256)
    with pytest.raises(StorageError, match="Invalid packed index block"):
        reader.fetch(address, packed=True)
