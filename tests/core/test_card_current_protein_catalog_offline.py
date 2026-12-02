"""Current complete protein menus preserve earlier catalog and scientific meanings."""

import json
import socket
from copy import deepcopy

import pytest
from test_card_molecule_activity_exploration_offline import pair as pair
from test_card_molecule_activity_exploration_offline import (
    public_originals as public_originals,
)
from test_card_sequence_changes_offline import synthetic

import sabueso
from sabueso.core import card_exploration_storage as storage
from sabueso.core.card import Card
from sabueso.core.errors import ArgumentError, StorageError


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("A captured catalog must not acquire sources")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)


@pytest.mark.parametrize("opening", ["overview", "topics"])
def test_current_protein_menu_saves_without_executing_science(
    opening, tmp_path, monkeypatch
):
    root = getattr(synthetic().explore(), opening)()
    expected = root.rows()
    monkeypatch.setattr(
        Card, "__init__", lambda *a, **k: pytest.fail("Reconstructed a Card")
    )
    path = tmp_path / "menu.json"
    root.save(path)
    saved = sabueso.read_exploration(path)
    assert saved.explorer._session["format"] == "sabueso.card_exploration@35"
    assert saved.rows() == expected
    assert saved.native_payload == root.native_payload
    assert {
        "variants",
        "sequence_changes",
        "comparative_context",
        "associations",
    } <= set(saved.native_payload)
    assert saved.validation["verified_scientific_adapters"] == []
    assert saved.explorer.view("sequence_changes").outcome["status"] == "not_saved"


def test_shared_current_menu_has_an_original_catalog_witness(tmp_path):
    from sabueso.core.card_exploration_shared_values_v12 import pack

    root = synthetic().explore().topics()
    packet = storage._seal(
        pack(storage._prepare(root), threshold=0, min_saving=-(1024**2))
    )
    assert packet["format"] == "sabueso.card_exploration@36"
    path = tmp_path / "shared.json"
    path.write_text(json.dumps(packet), encoding="utf-8")
    saved = sabueso.read_exploration(path)
    assert saved.rows() == root.rows()
    again = tmp_path / "again.json.gz"
    saved.save(again, compression="gzip")
    assert sabueso.read_exploration(again).rows() == root.rows()


def test_shared_original_graph_rechecks_each_root_and_keeps_readers_independent(
    monkeypatch,
):
    from sabueso.core.card_exploration_shared_values_v12 import pack

    explorer = synthetic().explore()
    overview = explorer.overview()
    topics = explorer.topics()
    refs = {}
    logical = storage._prepare(overview, _navigation_refs=refs)

    def packet(wire):
        return storage._seal(pack(wire, threshold=0, min_saving=-(1024**2)))

    alternate = {
        **logical,
        "root_navigation_ref": refs[id(topics)],
        "root_view_ref": topics.view_ref,
    }
    first, second = packet(logical), packet(alternate)
    cached = {}
    before = storage._restore(first, None, _matching_shared_cards=cached)
    baseline = storage._restore(second, None)
    calls = []
    restore = storage._restore_checked

    def count(*args, **kwargs):
        calls.append(args[0]["root_navigation_ref"])
        return restore(*args, **kwargs)

    monkeypatch.setattr(storage, "_restore_checked", count)
    nodes = {}
    after = storage._restore(
        second,
        second["bundle_digest"],
        _matching_shared_cards=cached,
        _navigation_nodes=nodes,
    )
    assert calls == []
    assert nodes[refs[id(topics)]] is after
    assert after.view_ref == baseline.view_ref == topics.view_ref
    assert after.rows() == baseline.rows()
    assert after.validation["physical_bundle_digest"] == second["bundle_digest"]
    assert after.validation["independent_expected_digest"] is True
    assert before.validation["physical_bundle_digest"] == first["bundle_digest"]
    assert before.validation["independent_expected_digest"] is False
    one, two = before.explorer.access, after.explorer.access
    assert one._focal.data == two._focal.data and one._focal.data is not two._focal.data
    assert one._locations is not two._locations and one._objects is not two._objects
    location = one._card_location()
    assert one._location(location) != two._location(location)
    assert after.explorer._session is not before.explorer._session
    assert all(id(v) == key for key, v in after.explorer._session["views"].items())

    forged = packet({**alternate, "root_view_ref": overview.view_ref})
    with pytest.raises(StorageError, match="Saved root view binding differs"):
        storage._restore(forged, None, _matching_shared_cards=cached)
    altered = deepcopy(second)
    altered["values"][altered["root"]["value_ref"]]["items"][0][1] = "substituted"
    with pytest.raises(StorageError, match="Shared exploration value digest differs"):
        storage._restore(storage._seal(altered), None, _matching_shared_cards=cached)
    with pytest.raises(ArgumentError, match="max_logical_bytes"):
        storage._restore(
            second,
            None,
            max_logical_bytes=second["logical_bytes"] - 1,
            _matching_shared_cards=cached,
        )
    altered_producer = {
        **alternate,
        "producer": {**alternate["producer"], "scope": "Independent scope control"},
    }
    storage._restore(packet(altered_producer), None, _matching_shared_cards=cached)
    assert calls == [refs[id(topics)]]

    def refuse_copy(value, *args, **kwargs):
        if value is before:
            raise TypeError("Control for a native graph that cannot be copied")
        return deepcopy(value, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(storage, "deepcopy", refuse_copy)
        independent = storage._restore(second, None, _matching_shared_cards=cached)
    assert independent.rows() == baseline.rows()
    assert calls == [refs[id(topics)]] * 2


def test_workspace_reuses_exact_graph_for_a_distinct_deck_root(tmp_path, monkeypatch):
    from sabueso.core import _shared_exploration_wire as shared_wire
    from sabueso.core import card_exploration_shared_values_v12 as shared
    from sabueso.core import deck_exploration_storage
    from sabueso.core.deck import Deck
    from sabueso.core.snapshot import canonical_json, digest
    from sabueso.explorer import _workspace as workspace
    from sabueso.explorer._deck_session import _DeckSession
    from sabueso.explorer._service import _Service

    card = synthetic()
    source = _DeckSession(Deck([card, card]), tmp_path)
    member = source.panel()["items"][1]["ref"]
    source.dispatch({"name": "open", "item_ref": member, "revision": source.revision})
    source.dispatch({"name": "topic", "topic": "content", "revision": source.revision})
    body, _, _ = workspace._compose_workspace(_Service(tmp_path, source))
    del body["bundle_digest"]
    (active,) = body["cards"].values()
    (deck,) = body["decks"].values()
    nav = body["current"]["session"]
    overview = nav["card"]["history"][-1]
    logical = {
        key: value
        for key, value in active.items()
        if key not in ("digests", "bundle_digest")
    }
    assert logical["format"] == "sabueso.card_exploration@35"

    def packet(wire):
        return storage._seal(shared.pack(wire, threshold=0, min_saving=-(1024**2)))

    active = packet(logical)
    member_packet = packet(
        {
            **logical,
            "root_navigation_ref": overview["navigation_ref"],
            "root_view_ref": overview["view_ref"],
        }
    )
    (capture,) = deck["cards"]
    del deck["bundle_digest"]
    deck = deck_exploration_storage._seal({**deck, "cards": {capture: member_packet}})
    card_key = digest(canonical_json(active))
    deck_key = digest(canonical_json(deck))
    body["cards"], body["decks"] = {card_key: active}, {deck_key: deck}
    nav["component"] = deck_key
    for state in [nav["card"]["current"], *nav["card"]["history"]]:
        state["component"] = card_key
    bundle, _ = workspace._encode_workspace(body)

    reused = []
    rebind = storage._restore_matching_graph

    def bound(*args, **kwargs):
        result = rebind(*args, **kwargs)
        reused.append(result)
        return result

    monkeypatch.setattr(storage, "_restore_matching_graph", bound)
    physical = shared_wire._physical_digests
    encoded = []

    def encode_once(packet, values, *, wire=None):
        encoded.append((packet["bundle_digest"], wire is not None))
        return physical(packet, values, wire=wire)

    monkeypatch.setattr(shared_wire, "_physical_digests", encode_once)
    usage = []
    restored, _, _ = workspace._restore_reading(bundle, tmp_path, _logical_usage=usage)
    assert encoded == [
        (active["bundle_digest"], True),
        (member_packet["bundle_digest"], True),
    ]
    assert len(reused) == 1 and reused[0] is restored.explorer._saved_overviews[capture]
    assert (
        restored.card_session.current.view_ref == source.card_session.current.view_ref
    )
    assert restored.entry_position == 1 and restored.visit.member_ref == member
    assert (
        reused[0]._explorer._session
        is not restored.card_session.current._explorer._session
    )
    assert usage[0] > 2 * active["logical_bytes"]
    monkeypatch.setattr(workspace, "LOGICAL_LIMIT", usage[0] - 1)
    with pytest.raises(ArgumentError, match="max_logical_bytes"):
        workspace._restore_reading(bundle, tmp_path)


@pytest.mark.parametrize("defect", ["label", "selection", "context"])
def test_resealed_current_menu_cannot_change_original_presentation_or_capture(
    defect, tmp_path
):
    wire = storage._prepare(synthetic().explore().topics())
    record = wire["views"][wire["root_navigation_ref"]]
    if defect == "label":
        next(iter(record["state"]["items"].values()))["label"] = "Foreign label"
    elif defect == "selection":
        record["selected"] = []
    else:
        record["state"]["context"]["card_ref"] = "uniprot:foreign"
    storage._seal(wire)
    path = tmp_path / "resealed.json"
    path.write_text(json.dumps(wire), encoding="utf-8")
    with pytest.raises(StorageError):
        sabueso.read_exploration(path)


def test_molecule_target_keeps_current_menu_and_unexecuted_routes(pair, tmp_path):
    molecule, target = pair
    root = molecule.explore(related_cards=[target]).answer("measured_targets")
    endpoint = next(
        link
        for link in root.items()[0].related().items()
        if link._entry.value["role"] == "target_card"
    ).open()
    path = tmp_path / "target.json.gz"
    endpoint.save(path, compression="gzip")
    saved = sabueso.read_exploration(path)
    assert saved.native_payload == endpoint.native_payload
    assert saved.rows() == endpoint.rows()
    assert saved.back().view_ref == endpoint.back().view_ref
    assert saved.explorer.context["card_ref"] == target.pinned_ref()
    assert saved.context["molecule_card_ref"] == molecule.pinned_ref()
    assert saved.explorer.view("variants").outcome["status"] == "not_saved"


def test_source_owned_catalog_lookalike_is_only_literal_content(tmp_path):
    from sabueso.core.card_exploration_knowledge_comparison import frozen_protein_topics

    card = synthetic()
    card.unknown_stored["catalog_lookalike"] = frozen_protein_topics()
    root = next(
        item
        for item in card.explore().inspect().items()
        if item.label == "catalog_lookalike"
    ).open()
    path = tmp_path / "literal.json"
    root.save(path)
    saved = sabueso.read_exploration(path)
    assert saved.native_payload == frozen_protein_topics()
    assert saved.explorer._session["format"] != "sabueso.card_exploration@35"
