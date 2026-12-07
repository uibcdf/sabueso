"""Portable original application context over independently verified native files.

Workspaces contain Card/Deck readings, exact application trails and literal
source query reports. Version 2 can point to a retained Deck member's sources.
Reading never constructs Cards or reacquires sources.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import secrets
import tempfile
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from time import monotonic

from sabueso.core import exploration_transport as transport
from sabueso.core.card_exploration_storage import _prepare_bundle as prepare_card_bundle
from sabueso.core.card_exploration_storage import _restore as restore_card
from sabueso.core.card_exploration_storage import _unique
from sabueso.core.deck_exploration_storage import _prepare_bundle as prepare_deck_bundle
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.core.snapshot import SNAPSHOT_ID, canonical_json, digest

from ._deck_session import _DeckSession
from ._session import HISTORY_LIMIT, PAGE_SIZE, TEXT_SIZE, _Session
from ._tile_session import _TileSession

FORMAT = "sabueso.explorer_workspace@1"
RETAINED_SOURCES_FORMAT = "sabueso.explorer_workspace@2"
WORKSPACE_FORMATS = (FORMAT, RETAINED_SOURCES_FORMAT)
RETAINED_SOURCES = "retained_deck_sources"
ACTIVITY_TOPIC = "activity_context"
LIMIT = transport.BYTE_LIMIT
LOGICAL_LIMIT = 268435456
COMPONENT_LIMIT = 1024
# Retention is optional and uses a smaller allowance than ordinary admission.
_RECENT_DECODED_LIMIT = 32 * 1024**2
_RECENT_LOGICAL_LIMIT = 208 * 1024**2
_RECENT_SECONDS = 60
_CARD_PAGE_OFFSETS = {"page": "offset", "text_page": "text_offset"}
_CARD_POSITION_ACTIONS = {*_CARD_PAGE_OFFSETS, "back", "back_to"}


@dataclass(frozen=True)
class _RecentWorkspace:
    reading: tuple
    bundle_digest: str
    encoded_bytes: int
    encoded_sha256: str
    expires: float

    def matches(self, stream, size):
        if monotonic() >= self.expires or size != self.encoded_bytes:
            return False
        hasher = hashlib.sha256()
        remaining = size
        while remaining:
            part = stream.read(min(remaining, transport.CHUNK))
            if not part:
                return False
            remaining -= len(part)
            hasher.update(part)
        return (
            not stream.read(1) and self.encoded_sha256 == "sha256:" + hasher.hexdigest()
        )


@dataclass(frozen=True)
class _PreparedWorkspace:
    bundle: dict
    payload: bytes | bytearray
    position: str | None
    expected_digest: str
    check_save_closure: bool = False
    admission: tuple | None = None
    history_positions: tuple[str, ...] | None = None


def _require(condition, message):
    if not condition:
        raise StorageError(message)


def _keys(value, keys):
    return isinstance(value, dict) and set(value) == set(keys)


def _seal_prefix(checksum):
    # The workspace's closed set of top-level keys sorts after bundle_digest.
    return b'{"bundle_digest":' + canonical_json(checksum).encode("utf-8") + b","


def _workspace_parts(body, component_bytes):
    separator = b""
    for name, value in sorted(body.items()):
        yield separator + canonical_json(name).encode("utf-8") + b":"
        separator = b","
        if name not in ("cards", "decks"):
            yield canonical_json(value).encode("utf-8")
            continue
        yield b"{"
        member_separator = b""
        for address, component in sorted(value.items()):
            yield member_separator + canonical_json(address).encode("utf-8") + b":"
            member_separator = b","
            wire = component_bytes.get(address)
            yield (
                wire if wire is not None else canonical_json(component).encode("utf-8")
            )
        yield b"}"
    yield b"}"


def _encode_workspace(body, *, component_bytes=None):
    if component_bytes:
        parts = list(_workspace_parts(body, component_bytes))
        hasher = hashlib.sha256(b"{")
        for part in parts:
            hasher.update(part)
        checksum = "sha256:" + hasher.hexdigest()
        raw = b"".join((_seal_prefix(checksum), *parts))
    else:
        canonical = canonical_json(body)
        checksum = digest(canonical)
        raw = _seal_prefix(checksum) + canonical[1:].encode("utf-8")
    return {**body, "bundle_digest": checksum}, raw


def _decode(raw):
    return _decode_payload(raw)[0]


def _decode_payload(raw):
    decoded, _ = transport.read(
        io.BytesIO(raw),
        encoded_limit=LIMIT,
        decoded_limit=LIMIT,
        window_limit=transport.WINDOW_LIMIT,
    )
    return json.loads(decoded.decode("utf-8"), object_pairs_hook=_unique), decoded


def _resolution(resolution):
    if resolution is None:
        return None
    panel = {key: value for key, value in resolution.panel().items() if key != "mode"}
    return {
        "panel": panel,
        "choices": [
            {"ref": key, "value": value} for key, value in resolution.choices.items()
        ],
    }


class _OriginalResolution:
    """A literal retained query report; it is not a newly resolved source answer."""

    def __init__(self, record):
        _require(
            _keys(record, {"panel", "choices"}), "Malformed original query report."
        )
        panel = record["panel"]
        _require(
            _keys(
                panel,
                {
                    "format",
                    "revision",
                    "kind",
                    "query",
                    "status",
                    "entity_ref",
                    "has_card",
                    "choices",
                    "original_text",
                },
            )
            and panel["format"] == "sabueso.explorer_resolution@1"
            and panel["kind"]
            in ("uniprot", "pdb", "smiles", "disease", "pubchem", "pdb_ligand")
            and isinstance(panel["query"], str)
            and 0 < len(panel["query"]) <= 8300
            and isinstance(panel["revision"], str)
            and type(panel["has_card"]) is bool
            and isinstance(panel["status"], str)
            and bool(panel["status"])
            and (panel["entity_ref"] is None or isinstance(panel["entity_ref"], str))
            and isinstance(panel["original_text"], str),
            "Invalid original source report.",
        )
        original = json.loads(panel["original_text"], object_pairs_hook=_unique)
        _require(
            _keys(original, {"resolution", "acquisition_trace"})
            and isinstance(original["resolution"], dict)
            and original["resolution"].get("status") == panel["status"]
            and original["resolution"].get("entity_ref") == panel["entity_ref"],
            "Query report differs from its retained native answer.",
        )
        self.choices = {}
        from ._source_choices import declared_choices

        declared = declared_choices(panel["kind"], original["resolution"])
        cursor = 0
        _require(
            isinstance(record["choices"], list), "Invalid original source choices."
        )
        for row in record["choices"]:
            _require(
                _keys(row, {"ref", "value"})
                and isinstance(row["ref"], str)
                and row["ref"]
                and row["ref"] not in self.choices,
                "Invalid source choice reference.",
            )
            value = row["value"]
            matches = [
                i
                for i in range(cursor, len(declared))
                if canonical_json(declared[i]) == canonical_json(value)
            ]
            _require(
                matches,
                "A saved choice lacks its original source-declared basis or occurrence order.",
            )
            cursor = matches[0] + 1
            self.choices[row["ref"]] = deepcopy(value)
        _require(
            panel["choices"]
            == [
                {"ref": ref, "entity_ref": value["entity_ref"]}
                for ref, value in self.choices.items()
            ],
            "Source choice order or membership changed.",
        )
        self.kind, self.query = panel["kind"], panel["query"]
        self.original, self.acquisition = (
            original["resolution"],
            original["acquisition_trace"],
        )
        self.revision = secrets.token_hex(16)
        self._panel = deepcopy(panel)

    def panel(self):
        return {**deepcopy(self._panel), "revision": self.revision, "mode": "saved"}


def _card_page(view, offset, text):
    _require(
        type(offset) is int
        and offset >= 0
        and offset % PAGE_SIZE == 0
        and offset < max(1, len(view.items()))
        and type(text) is int
        and text >= 0
        and text % TEXT_SIZE == 0,
        "Invalid original application page.",
    )
    if text:
        value = view.native_payload
        _require(
            isinstance(value, str) and text < len(value),
            "Invalid original application text page.",
        )
    return view, offset, text


def _deck_member(session, position):
    _require(
        type(position) is int
        and position in session.current._positions
        and not session.metadata_open,
        "Foreign original Deck entry occurrence.",
    )
    return session.current.items()[session.current._positions.index(position)]


def _bound_deck_comparison(session, member, card):
    """Check the ordered pair when a comparison owns a separate capture."""
    from sabueso.core.card_exploration_knowledge_comparison import is_result

    root = card.history[0][0] if card.history else card.current
    result = root._selection._scientific
    if not is_result(result):
        return None
    inputs = result.native["inputs"]
    first, second = inputs["self"], inputs["other"]
    pair = (first, second)
    if root.explorer.access._inputs != pair:
        return None
    owner = session.explorer
    if (
        first != member.context["card_ref"]
        or first == second
        or not any(owner._inputs[pos] == second for pos in session.current._positions)
    ):
        return False
    return all(
        access._inputs == pair
        and set(access._captures) == set(pair)
        and all(
            access._captures[pin].ordered_digest == owner._captures[pin].ordered_digest
            for pin in pair
        )
        for access in (root.explorer.access, card.current.explorer.access)
    )


def _retained_sources(session):
    """Refer to the exact sources page of an already retained Deck member."""
    card = session.card_session
    if (
        card is None
        or len(card.history) != 1
        or session.explorer._saved_bundles is None
    ):
        return None
    member = _deck_member(session, session.entry_position)
    overview, _, _ = card.history[0]
    retained = member.open().overview()
    current, explorer = card.current, retained.explorer
    # Skip constructing a sources view when composing an unrelated reading.
    if (
        overview is not retained
        or current.explorer is not explorer
        or current._origin is not explorer._origin
        or current._display_request is not None
        or current.title != explorer._topic_label("sources")
    ):
        return None
    sources = explorer.view("sources")
    if (
        current.view_ref != sources.view_ref
        or not retained._can_save()
        or not sources._can_save()
    ):
        return None
    return _retained_sources_record(card, member.member_ref)


def _retained_sources_record(card, member_ref):
    overview, offset, text = card.history[0]
    return {
        "kind": RETAINED_SOURCES,
        "member_ref": member_ref,
        "overview": {
            "view_ref": overview.view_ref,
            "offset": offset,
            "text_offset": text,
        },
        "sources": {
            "view_ref": card.current.view_ref,
            "offset": card.offset,
            "text_offset": card.text_offset,
        },
    }


def _restore_deck_sources(session, position, record):
    member = _deck_member(session, position)
    _require(
        _keys(record, {"kind", "member_ref", "overview", "sources"})
        and record["kind"] == RETAINED_SOURCES
        and record["member_ref"] == member.member_ref,
        "The original sources belong to another Deck occurrence.",
    )
    visit = member.open()
    overview = visit.overview()
    sources = overview.explorer.view("sources")

    def page(view, state):
        _require(
            _keys(state, {"view_ref", "offset", "text_offset"})
            and state["view_ref"] == view.view_ref
            and view._can_save(),
            "The original Deck sources or their retained support changed.",
        )
        return _card_page(view, state["offset"], state["text_offset"])

    previous = page(overview, record["overview"])
    current, offset, text = page(sources, record["sources"])
    card = _Session(current, session.output_directory)
    card.history = [previous]
    card.offset, card.text_offset = offset, text
    session.visit, session.card_session, session.entry_position = visit, card, position


class _Composer:
    def __init__(self, verified_decks=None):
        self.cards, self.decks, self.native = {}, {}, {}
        self.component_bytes = {}
        self.physical = 0
        self.format = FORMAT
        self.verified_decks = verified_decks

    def _retain(self, target, packet):
        # Normalize native JSON before taking the address and retaining its wire.
        bundle = json.loads(canonical_json(packet), object_pairs_hook=_unique)
        raw = canonical_json(bundle).encode("utf-8")
        key = "sha256:" + hashlib.sha256(raw).hexdigest()
        if key not in target:
            self.physical += len(raw)
            transport._check("max_decoded_bytes", self.physical, LIMIT)
            target[key] = bundle
            self.component_bytes[key] = raw
        return key

    def card_state(self, view, offset, text_offset):
        session = view._explorer._session
        group = id(session)
        if group not in self.native:
            references = {}
            packet = prepare_card_bundle(
                view,
                max_decoded_bytes=LIMIT,
                max_logical_bytes=LOGICAL_LIMIT,
                _navigation_refs=references,
            )
            key = self._retain(self.cards, packet)
            self.native[group] = key, references
        key, references = self.native[group]
        _require(
            id(view) in references,
            "A reading in the application trail lacks original persistence. Save its supported native reading separately.",
        )
        return {
            "component": key,
            "navigation_ref": references[id(view)],
            "view_ref": view.view_ref,
            "offset": offset,
            "text_offset": text_offset,
        }

    def card_session(self, session):
        return {
            "kind": "card",
            "current": self.card_state(
                session.current, session.offset, session.text_offset
            ),
            "history": [
                self.card_state(view, offset, text_offset)
                for view, offset, text_offset in session.history
            ],
        }

    def session(self, session):
        if session is None:
            return None
        if getattr(session, "read_only", False):
            complete = getattr(session, "complete_for_save", None)
            if complete is None:
                raise ArgumentError(
                    "Open the original with the complete reader before saving."
                )
            session = (
                complete()
                if self.verified_decks is None
                else complete(_verified_decks=self.verified_decks)
            )
        if isinstance(session, _Session):
            return self.card_session(session)
        if isinstance(session, _TileSession):
            return session.record()
        _require(isinstance(session, _DeckSession), "Unsupported application context.")
        packet = prepare_deck_bundle(
            session.current,
            max_decoded_bytes=LIMIT,
            max_logical_bytes=LOGICAL_LIMIT,
            application=session._application_state(),
            additional=[view for view, _, _ in session.history],
        )
        key = self._retain(self.decks, packet)
        card = _retained_sources(session)
        if card is not None:
            self.format = RETAINED_SOURCES_FORMAT
        elif session.card_session is not None:
            card = self.card_session(session.card_session)
        return {
            "kind": "deck",
            "component": key,
            "entry_position": session.entry_position,
            "card": card,
        }

    def context(self, session, resolution):
        return {"session": self.session(session), "resolution": _resolution(resolution)}


def _compose_workspace(service, verified_decks=None):
    session = service.session
    prepare = getattr(session, "prepare_workspace_save", None)
    if (
        prepare is not None
        and service.resolution is None
        and not service.resolution_history
    ):
        retained, session = prepare(_verified_decks=verified_decks)
        if retained is not None:
            body, point = retained
            return (*_encode_workspace(body), point)
    composer = _Composer(verified_decks)
    current = composer.context(session, service.resolution)
    history = [
        composer.context(session, resolution)
        for session, resolution in service.resolution_history
    ]
    body = {
        "format": composer.format,
        "cards": composer.cards,
        "decks": composer.decks,
        "current": current,
        "history": history,
    }
    return (*_encode_workspace(body, component_bytes=composer.component_bytes), None)


def _replay_card_context(session, journal):
    """Apply accepted position changes within the same native Card packets."""
    if not isinstance(session, dict):
        return None
    deck = session.get("kind") == "deck"
    card = session.get("card") if deck else session
    if (
        not _keys(card, {"kind", "current", "history"})
        or card["kind"] != "card"
        or not isinstance(card["history"], list)
    ):
        return None
    history = card["history"]
    current = card["current"]
    index = len(history)
    for step in journal:
        name = step["name"]
        if name in _CARD_PAGE_OFFSETS:
            if not _keys(step, {"name", "offset"}) or type(step["offset"]) is not int:
                return None
            current = {**current, _CARD_PAGE_OFFSETS[name]: step["offset"]}
            continue
        if step == {"name": "back"}:
            previous = index - 1
        elif _keys(step, {"name", "history_index"}) and name == "back_to":
            previous = step["history_index"]
        else:
            return None
        if type(previous) is not int or not 0 <= previous < index:
            # Returning from a Card to the Deck belongs to the normal composer.
            return None
        index = previous
        current = history[index]
    updated = {**card, "current": current, "history": history[:index]}
    return {**session, "card": updated} if deck else updated


def _retained_topic_context(receiver, card, original, topic):
    from sabueso.core.card_exploration_storage import _freeze_view

    from ._literal_scope import site_view

    if card.explorer is None:
        return None
    component = original["current"]["component"]
    nodes = receiver.cards[component]
    names = {id(node): ref for ref, node in nodes.items()}
    view = card.explorer._topic(topic)
    # This saved topic creates a replay view. Keep the admitted graph at its
    # original nodes so a recent reopen sees the same graph as a fresh reader.
    if id(view) not in names:
        card.explorer._session["views"].pop(id(view), None)
    if topic == ACTIVITY_TOPIC:
        from sabueso.core.card_exploration_molecule_activity import is_view

        eligible = is_view
    else:
        eligible = site_view
    if (
        view._record_panel != topic
        or not eligible(view)
        or view.outcome["status"] != "ok"
    ):
        return None
    if any(
        origin is not None and id(origin) not in names
        for origin in (view._origin, view.explorer._origin)
    ):
        return None
    expected = canonical_json(_freeze_view(view, names))
    matches = [
        ref
        for ref, node in nodes.items()
        if node._record_panel == topic
        and eligible(node)
        and node.result_ref == view.result_ref
        and node._origin is view._origin
        and node._explorer._origin is view._explorer._origin
        and node._explorer.access is view._explorer.access
        and node._explorer._session is view._explorer._session
        and canonical_json(_freeze_view(node, names)) == expected
    ]
    if len(matches) != 1:
        return None
    return {
        "kind": "card",
        "current": {
            "component": component,
            "navigation_ref": matches[0],
            "view_ref": view.view_ref,
            "offset": 0,
            "text_offset": 0,
        },
        "history": [*original["history"], original["current"]][-HISTORY_LIMIT:],
    }


def _retained_assay_context(receiver, original, record, journal):
    """Map the replayed activity operations to their exact admitted nodes."""
    from sabueso.core.card_exploration_molecule_activity import is_context
    from sabueso.core.card_molecule_activity_operations_v1 import NODE

    candidate = original.fork()
    card = candidate.card_session
    if card.current._record_panel != ACTIVITY_TOPIC or not any(
        item.item_ref == journal[0]["item_ref"]
        and item.kind == "activity_context_record"
        for item in card.current.items()[card.offset : card.offset + PAGE_SIZE]
    ):
        return None
    current = record["current"]
    component = current["component"]
    nodes = receiver.cards[component]
    admitted_ids = {id(node) for node in nodes.values()}
    parent = card.current
    history = list(record["history"])
    for action, role in zip(journal, ("links", "assay_context"), strict=True):
        origin = card.current
        candidate.dispatch({**action, "revision": candidate.revision})
        view = card.current
        ref = (view._saved_state or {}).get(NODE)
        node = nodes.get(ref)
        if id(view) not in admitted_ids:
            view._explorer._session["views"].pop(id(view), None)
        # The saved operation only rebinds the original node to its replay
        # parent. Decline reuse when either original edge is different.
        if (
            node is None
            or node._origin is not parent
            or view._origin is not origin
            or view._saved_state is not node._saved_state
            or view._selection is not node._selection
            or view._explorer is not node._explorer
            or not is_context(view)
            or view._context_override["activity_context"] != role
            or view.outcome["status"] != "ok"
        ):
            return None
        history.append(current)
        current = {
            "component": component,
            "navigation_ref": ref,
            "view_ref": view.view_ref,
            "offset": card.offset,
            "text_offset": card.text_offset,
        }
        parent = node
    return {**record, "current": current, "history": history[-HISTORY_LIMIT:]}


def _prepare_scoped_workspace(
    encoded, expected_digest, position, journal, output_directory, progress
):
    """Prepare a candidate or return the complete reading already checked for it."""
    from ._literal_scope import SITE_TOPIC

    activity_topic = (
        bool(journal)
        and journal[-1] == {"name": "topic", "topic": ACTIVITY_TOPIC}
        and all(step.get("name") in ("back", "back_to") for step in journal[:-1])
    )
    topic = None
    if activity_topic:
        topic = ACTIVITY_TOPIC
    elif journal == ({"name": "topic", "topic": SITE_TOPIC},):
        topic = SITE_TOPIC
    assay = len(journal) == 2 and all(
        _keys(step, {"name", "item_ref"})
        and step["name"] == action
        and isinstance(step["item_ref"], str)
        for step, action in zip(journal, ("related", "open"), strict=True)
    )
    reuse_native = topic is not None or assay
    if not reuse_native and any(
        step.get("name") not in _CARD_POSITION_ACTIONS for step in journal
    ):
        return None, None
    try:
        bundle, payload = _decode_payload(encoded)
    except (ValueError, RecursionError) as error:
        raise StorageError(f"Cannot read original workspace: {error}") from error
    if not journal:
        return _PreparedWorkspace(bundle, payload, position, expected_digest), None
    del payload
    if (
        not _keys(
            bundle, {"format", "cards", "decks", "current", "history", "bundle_digest"}
        )
        or bundle["format"] != FORMAT
        or bundle["history"] != []
        or not _keys(bundle["current"], {"session", "resolution"})
        or bundle["current"]["resolution"] is not None
    ):
        return None, None
    if reuse_native:
        record = bundle["current"]["session"]
        deck = activity_topic or assay
        if not isinstance(record, dict) or record.get("kind") != (
            "deck" if deck else "card"
        ):
            return None, None
        positioned = _replay_card_context(record, () if assay else journal[:-1])
        if positioned is None:
            return None, None
        progress("verifying")
        receiver = _admit_components(bundle, output_directory, expected_digest, None)
        original, _ = receiver.context(bundle["current"])
        if assay:
            card = _retained_assay_context(
                receiver, original, positioned["card"], journal
            )
        elif activity_topic:
            reader = receiver.session(positioned) if len(journal) > 1 else original
            card = _retained_topic_context(
                receiver, reader.card_session, positioned["card"], topic
            )
        else:
            card = _retained_topic_context(receiver, original, positioned, topic)
        session = {**positioned, "card": card} if deck and card is not None else card
        if session is None:
            from ._workspace_scope import _point, _replay_actions

            _replay_actions(journal, original)
            _require(
                _point(original) == position,
                "The complete reader did not recover the scoped return point.",
            )
            return None, original
    else:
        # The new seal can omit or replace positions. Check the original first.
        _require(
            isinstance(bundle["cards"], dict)
            and isinstance(bundle["decks"], dict)
            and bundle["bundle_digest"] == expected_digest
            and _workspace_binding(bundle)[0] == expected_digest,
            "Workspace digest mismatch.",
        )
        session = _replay_card_context(bundle["current"]["session"], journal)
    if session is None:
        return None, None
    body = {key: value for key, value in bundle.items() if key != "bundle_digest"}
    body["current"] = {"session": session, "resolution": None}
    bundle, payload = _encode_workspace(body)
    admission = None
    if reuse_native:
        # The candidate keeps the admitted packet maps verbatim. Check its
        # new application context and account for its new canonical envelope.
        logical = receiver.component_logical_bytes + len(payload)
        transport._check("max_logical_bytes", logical, LOGICAL_LIMIT)
        reading, resolution = receiver.context(bundle["current"])
        admission = (reading, resolution, []), logical
    return (
        _PreparedWorkspace(
            bundle, payload, position, bundle["bundle_digest"], True, admission
        ),
        None,
    )


def _unchanged_scoped_source(source):
    from ._workspace_scope import _ScopedSaveSource

    return (
        isinstance(source, _ScopedSaveSource)
        and not source.journal
        and source.proof is not None
        and source.cache is not None
        and source.lease is not None
        and source.lease.close.alive
    )


def _check_scoped_original(source):
    identity, expected_digest = source.proof
    _require(
        source.cache._key(hashlib.sha256(source.original).hexdigest()) == identity,
        "The original bytes differ from the verified scoped reading.",
    )
    return expected_digest


def _prepare_scoped_query_workspace(service, progress):
    """Keep exact originals when copying a query or saving its first result."""
    copied = _prepare_saved_query_copy(service)
    if copied is not None:
        return copied
    if service.resolution is None or len(service.resolution_history) != 1:
        return None
    source, previous = service.resolution_history[0]
    if (
        not isinstance(service.session, _Session)
        or previous is not None
        or not _unchanged_scoped_source(source)
        or source.history_index is not None
    ):
        return None

    expected_digest = _check_scoped_original(source)
    try:
        original = _decode(source.original)
    except (ValueError, RecursionError) as error:
        raise StorageError(f"Cannot read original workspace: {error}") from error
    _require(original["bundle_digest"] == expected_digest, "Workspace digest mismatch.")
    if original["history"] or original["current"]["resolution"] is not None:
        return None

    composer = _Composer()
    current = composer.context(service.session, service.resolution)
    cards = {**composer.cards, **original["cards"]}
    if len(cards) + len(original["decks"]) > COMPONENT_LIMIT:
        return None
    bundle, payload = _encode_workspace(
        {
            "format": original["format"],
            "cards": cards,
            "decks": original["decks"],
            "current": current,
            "history": [original["current"]],
        },
        component_bytes=composer.component_bytes,
    )
    # Leave room for possible gzip expansion on the optional reuse route.
    if len(payload) > min(_RECENT_DECODED_LIMIT, LIMIT // 2):
        return None
    progress("verifying")
    logical = []
    try:
        admitted = _restore_reading(
            bundle,
            service.output_directory,
            bundle["bundle_digest"],
            _logical_usage=logical,
        )
    except ArgumentError as error:
        if error.extra.get("argument") == "max_logical_bytes":
            return None
        raise
    return _PreparedWorkspace(
        bundle,
        payload,
        None,
        bundle["bundle_digest"],
        admission=(admitted, logical[0]),
        history_positions=(source.identity,),
    )


def _same_saved_report(resolution, original):
    report = _resolution(resolution)
    if report is None or original is None:
        return report is original
    # Reopening issues a new operational revision without changing the report.
    report["panel"]["revision"] = original["panel"]["revision"]
    return report == original


def _prepare_saved_query_copy(service):
    from ._workspace_scope import _point, _ScopedSaveSource

    contexts = ((service.session, service.resolution), *service.resolution_history)
    source = next((reading for reading, _ in contexts if reading is not None), None)
    if not _unchanged_scoped_source(source) or (
        source.history_index is None
        and service.resolution is None
        and not service.resolution_history
    ):
        return None
    for reading, _ in contexts:
        if reading is None:
            continue
        if (
            not isinstance(reading, _ScopedSaveSource)
            or reading.journal
            or reading.original is not source.original
            or reading.proof != source.proof
            or reading.lease is not source.lease
        ):
            return None

    expected_digest = _check_scoped_original(source)
    try:
        bundle, payload = _decode_payload(source.original)
    except (ValueError, RecursionError) as error:
        raise StorageError(f"Cannot read original workspace: {error}") from error
    _require(bundle["bundle_digest"] == expected_digest, "Workspace digest mismatch.")
    count = len(service.resolution_history)
    if len(bundle["history"]) < count:
        return None
    shortened = len(bundle["history"]) > count
    current = bundle["history"][count] if shortened else bundle["current"]
    history = bundle["history"][:count]
    for index, ((reading, resolution), record) in enumerate(
        zip(contexts, (current, *history), strict=True), start=-1
    ):
        original_index = (count if shortened else None) if index == -1 else index
        if reading is not None and reading.history_index != original_index:
            return None
        if (reading is None) != (record["session"] is None) or not _same_saved_report(
            resolution, record["resolution"]
        ):
            return None
    current_point, *return_points = (
        _point(None) if reading is None else reading.identity for reading, _ in contexts
    )
    if shortened:
        bundle, payload = _retain_query_prefix(bundle, current, history)
        if len(payload) > min(_RECENT_DECODED_LIMIT, LIMIT // 2):
            return None
        expected_digest = bundle["bundle_digest"]
    return _PreparedWorkspace(
        bundle,
        payload,
        current_point,
        expected_digest,
        history_positions=tuple(return_points),
    )


def _retain_query_prefix(bundle, current, history):
    cards, decks = set(), set()
    for context in (current, *history):
        card = context["session"]
        if card is None:
            continue
        if card["kind"] == "deck":
            decks.add(card["component"])
            card = card["card"]
        if card is not None and card["kind"] == "card":
            cards.update(
                point["component"] for point in (card["current"], *card["history"])
            )
    return _encode_workspace(
        {
            "format": bundle["format"],
            "cards": {key: bundle["cards"][key] for key in cards},
            "decks": {key: bundle["decks"][key] for key in decks},
            "current": current,
            "history": history,
        }
    )


def save_workspace(
    service,
    path,
    *,
    overwrite=False,
    compression="gzip",
    _retain_for_reopen=False,
    _scope_cache=None,
    _progress=None,
    _before_publish=None,
    _prepared=None,
    _verified_decks=None,
):
    """Internal application saving; original Card/Deck formats stay unchanged."""
    if (
        not isinstance(path, (str, os.PathLike))
        or not str(path)
        or type(overwrite) is not bool
    ):
        raise ArgumentError("Use a nonempty workspace path and boolean overwrite.")
    codec, backend = transport.encoder(compression)
    if _prepared is None:
        bundle, raw, point = _compose_workspace(service, _verified_decks)
        expected_digest = bundle["bundle_digest"]
    else:
        bundle, raw = _prepared.bundle, _prepared.payload
        expected_digest, point = _prepared.expected_digest, _prepared.position
    transport._check("max_decoded_bytes", len(raw), LIMIT)
    logical_usage = (
        [] if _retain_for_reopen and len(raw) <= _RECENT_DECODED_LIMIT else None
    )
    if _progress is not None:
        _progress("verifying")
    if _prepared is not None and _prepared.admission is not None:
        admitted, logical = _prepared.admission
        if logical_usage is not None:
            logical_usage.append(logical)
    else:
        admitted = _restore_reading(
            bundle,
            service.output_directory,
            expected_digest,
            _logical_usage=logical_usage,
            _verified_decks=_verified_decks,
        )
    if _prepared is not None:
        _, resolution, history = admitted
        if _prepared.history_positions is not None:
            from ._workspace_scope import _point

            _require(
                len(history) == len(_prepared.history_positions),
                "The workspace did not retain the original query return contexts.",
            )
            _require(
                tuple(_point(reading) for reading, _ in history)
                == _prepared.history_positions,
                "The complete reader did not recover the scoped return point.",
            )
        else:
            _require(
                resolution is None and not history,
                "The scoped original contains a source query or query history.",
            )
    if point is not None:
        from ._workspace_scope import _point

        _require(
            _point(admitted[0]) == point,
            "The complete reader did not recover the scoped return point.",
        )
    if _prepared is not None and _prepared.check_save_closure:
        session = admitted[0]
        card = session.card_session if isinstance(session, _DeckSession) else session
        _require(
            card is not None and card.current._can_save(),
            "Required saved explanation/link closure was not retained. Return to a retained view or explicitly start a new local exploration.",
        )
    retain_recent = (
        logical_usage is not None and logical_usage[0] <= _RECENT_LOGICAL_LIMIT
    )
    if not retain_recent and _scope_cache is None:
        admitted = None
    destination, temporary = Path(path), None
    if _progress is not None:
        _progress("writing")
    try:
        fd, temporary = tempfile.mkstemp(
            dir=destination.parent, prefix=".sabueso-workspace-"
        )
        with os.fdopen(fd, "wb") as stream:
            receipt = transport.write(stream, raw, compression, codec, backend, LIMIT)
            stream.flush()
            os.fsync(stream.fileno())
        if _before_publish is not None:
            _before_publish()
        if overwrite:
            os.replace(temporary, destination)
        else:
            os.link(temporary, destination)
    except OSError as error:
        raise StorageError(f"Cannot save original workspace: {error}") from error
    finally:
        if temporary is not None:
            Path(temporary).unlink(missing_ok=True)
    result = {
        "path": str(destination),
        "bundle_digest": bundle["bundle_digest"],
        "transport": receipt,
    }
    if _scope_cache is not None:
        if _progress is not None:
            _progress("preparing_reopen")
        _scope_cache.remember(receipt["encoded_sha256"], bundle, admitted)
    if retain_recent:
        result["_recent"] = _RecentWorkspace(
            admitted,
            bundle["bundle_digest"],
            receipt["encoded_bytes"],
            receipt["encoded_sha256"],
            monotonic() + _RECENT_SECONDS,
        )
    return result


class _Receiver:
    def __init__(
        self, bundle, output_directory, logical, bindings, wire_bindings, verified_decks
    ):
        from sabueso.core._saved_result_replay import SavedResultReplay
        from sabueso.core.card_exploration_storage import _CaptureVerification
        from sabueso.core.deck_exploration_storage import _restore as restore_deck

        outer_logical = logical
        self.output_directory = output_directory
        self.retained_sources = bundle["format"] == RETAINED_SOURCES_FORMAT
        self.cards, self.decks = {}, {}
        result_replay = SavedResultReplay()
        capture_verification = _CaptureVerification()
        matching_cards = {} if len(bundle["cards"]) == 1 and bundle["decks"] else None
        for key, component in bundle["cards"].items():
            checksum, sealed_size = bindings["cards"][key]
            _require(key == checksum, "Workspace Card component changed.")
            remaining = LOGICAL_LIMIT - logical
            transport._check("max_logical_bytes", logical + 1, LOGICAL_LIMIT)
            nodes = {}
            root = restore_card(
                component,
                None,
                max_logical_bytes=remaining,
                _navigation_nodes=nodes,
                _result_replay=result_replay,
                _capture_verification=capture_verification,
                _matching_shared_cards=matching_cards,
                _wire_binding=wire_bindings["cards"].get(key),
            )
            self.cards[key] = nodes
            logical_bytes = root._explorer._session["validation"].get("logical_bytes")
            if logical_bytes is None:
                logical_bytes = sealed_size
            logical += logical_bytes
            transport._check("max_logical_bytes", logical, LOGICAL_LIMIT)

        for key, component in bundle["decks"].items():
            checksum, _ = bindings["decks"][key]
            _require(key == checksum, "Workspace Deck component changed.")
            remaining = LOGICAL_LIMIT - logical
            transport._check("max_logical_bytes", logical + 1, LOGICAL_LIMIT)
            view = verified_decks.get(key) if verified_decks is not None else None
            if view is None:
                view = restore_deck(
                    component,
                    None,
                    remaining,
                    _result_replay=result_replay,
                    _capture_verification=capture_verification,
                    _matching_shared_cards=matching_cards or None,
                    _wire_binding=wire_bindings["decks"].get(key),
                )
                if verified_decks is not None:
                    verified_decks[key] = view
            logical += view._owner._logical_receiving_bytes
            transport._check("max_logical_bytes", logical, LOGICAL_LIMIT)
            self.decks[key] = view
        self.logical_bytes = logical
        self.component_logical_bytes = logical - outer_logical

    def card_state(self, state):
        _require(
            _keys(
                state,
                {"component", "navigation_ref", "view_ref", "offset", "text_offset"},
            )
            and isinstance(state["component"], str)
            and state["component"] in self.cards
            and isinstance(state["navigation_ref"], str)
            and state["navigation_ref"] in self.cards[state["component"]],
            "Unknown original Card navigation point.",
        )
        view = self.cards[state["component"]][state["navigation_ref"]]
        _require(
            view.view_ref == state["view_ref"],
            "Application reading differs from its original node.",
        )
        return _card_page(view, state["offset"], state["text_offset"])

    def card_session(self, record):
        _require(
            _keys(record, {"kind", "current", "history"})
            and record["kind"] == "card"
            and isinstance(record["history"], list)
            and len(record["history"]) <= HISTORY_LIMIT,
            "Malformed original Card application trail.",
        )
        view, offset, text = self.card_state(record["current"])
        session = _Session(view, self.output_directory)
        session.offset, session.text_offset = offset, text
        session.history = [self.card_state(state) for state in record["history"]]
        return session

    def session(self, record):
        if record is None:
            return None
        _require(isinstance(record, dict), "Malformed workspace reading.")
        if record.get("kind") == "card":
            return self.card_session(record)
        if record.get("kind") == "tile":
            return _TileSession.restore(record)
        _require(
            _keys(record, {"kind", "component", "entry_position", "card"})
            and record["kind"] == "deck"
            and isinstance(record["component"], str)
            and record["component"] in self.decks,
            "Unknown original Deck workspace component.",
        )
        # The already verified native view owns metadata/history/page admission.
        # Each application context has its own operational state.
        session = _DeckSession._from_view(
            self.decks[record["component"]], self.output_directory
        )
        position = record["entry_position"]
        if record["card"] is None:
            _require(position is None, "A Deck entry requires its original Card trail.")
            return session
        record_card = record["card"]
        if (
            self.retained_sources
            and isinstance(record_card, dict)
            and (record_card.get("kind") == RETAINED_SOURCES)
        ):
            _restore_deck_sources(session, position, record_card)
            return session
        member = _deck_member(session, position)
        card = self.card_session(record["card"])
        owner, access = session.explorer, card.current._explorer.access
        comparison = _bound_deck_comparison(session, member, card)
        if comparison is None:
            comparison = (
                tuple(access._inputs) == owner._inputs
                and set(access._captures) == set(owner._captures)
                and all(
                    access._captures[k].ordered_digest
                    == owner._captures[k].ordered_digest
                    for k in owner._captures
                )
            )
        _require(
            comparison,
            "The Card trail belongs to a different Deck capture.",
        )
        session.visit, session.card_session, session.entry_position = (
            member.open(),
            card,
            position,
        )
        return session

    def context(self, record):
        _require(
            _keys(record, {"session", "resolution"}),
            "Malformed original query context.",
        )
        session = self.session(record["session"])
        resolution = (
            _OriginalResolution(record["resolution"])
            if record["resolution"] is not None
            else None
        )
        return session, resolution


def _workspace_binding(bundle, *, deck_bindings=None, card_bindings=None):
    """Hash canonical component bytes into their addresses and the envelope."""
    from sabueso.core._shared_exploration_wire import _bind_enclosed_card
    from sabueso.core.deck_exploration_storage import _bind_enclosed_deck

    outer = hashlib.sha256()
    logical = 0
    bindings = {"cards": {}, "decks": {}}

    def append(wire):
        nonlocal logical
        outer.update(wire)
        logical += len(wire)

    append(b"{")
    separator = b""
    for name in ("cards", "current", "decks", "format", "history"):
        append(separator + canonical_json(name).encode("utf-8") + b":")
        separator = b","
        value = bundle[name]
        if name not in bindings:
            append(canonical_json(value).encode("utf-8"))
            continue
        append(b"{")
        member_separator = b""
        for key in sorted(value):
            append(member_separator + canonical_json(key).encode("utf-8") + b":")
            member_separator = b","
            component = value[key]
            if name == "decks" and deck_bindings is not None:
                deck = _bind_enclosed_deck(component, append)
                if deck is not None:
                    address, receipt = deck
                    bindings[name][key] = (address, receipt.sealed_size)
                    deck_bindings[key] = receipt
                    continue
            card = (
                _bind_enclosed_card(component)
                if name == "cards" and card_bindings is not None
                else None
            )
            if card is None:
                wire = canonical_json(component).encode("utf-8")
            else:
                wire, card_bindings[key] = card
                del card
            bindings[name][key] = (
                "sha256:" + hashlib.sha256(wire).hexdigest(),
                len(wire),
            )
            append(wire)
            del wire
        append(b"}")
    append(b"}")
    checksum = "sha256:" + outer.hexdigest()
    return checksum, logical + len(_seal_prefix(checksum)) - 1, bindings


def _admit_components(bundle, output_directory, expected_digest, verified_decks):
    _require(
        _keys(
            bundle, {"format", "cards", "decks", "current", "history", "bundle_digest"}
        )
        and bundle["format"] in WORKSPACE_FORMATS,
        "Unknown or malformed original workspace format.",
    )
    _require(
        isinstance(bundle["cards"], dict)
        and isinstance(bundle["decks"], dict)
        and len(bundle["cards"]) + len(bundle["decks"]) <= COMPONENT_LIMIT
        and all(isinstance(key, str) for key in (*bundle["cards"], *bundle["decks"]))
        and isinstance(bundle["history"], list)
        and len(bundle["history"]) <= 32,
        "Invalid workspace component/history collection.",
    )
    wire_bindings = {"cards": {}, "decks": {}}
    actual, logical, bindings = _workspace_binding(
        bundle,
        deck_bindings=wire_bindings["decks"],
        card_bindings=wire_bindings["cards"],
    )
    _require(
        bundle["bundle_digest"] == actual
        and (expected_digest is None or expected_digest == actual),
        "Workspace digest mismatch.",
    )
    return _Receiver(
        bundle, output_directory, logical, bindings, wire_bindings, verified_decks
    )


def _restore(
    bundle,
    output_directory,
    expected_digest=None,
    *,
    _logical_usage=None,
    _verified_decks=None,
):
    receiver = _admit_components(
        bundle, output_directory, expected_digest, _verified_decks
    )
    session, resolution = receiver.context(bundle["current"])
    history = [receiver.context(context) for context in bundle["history"]]
    if _logical_usage is not None:
        _logical_usage.append(receiver.logical_bytes)
    return session, resolution, history


def _restore_reading(
    bundle,
    output_directory,
    expected_digest=None,
    *,
    _logical_usage=None,
    _verified_decks=None,
):
    """Validate the decoded original using the same verifier for both entry points."""
    try:
        return _restore(
            bundle,
            output_directory,
            expected_digest,
            _logical_usage=_logical_usage,
            _verified_decks=_verified_decks,
        )
    except (StorageError, ArgumentError):
        raise
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        AttributeError,
        RecursionError,
    ) as error:
        raise StorageError(f"Cannot read original workspace: {error}") from error


def read_workspace(
    path, output_directory, expected_digest=None, *, _recent=None, _scope_cache=None
):
    """Inert internal reopening; no GUI or provider runtime is imported."""
    if not isinstance(path, (str, os.PathLike)) or not str(path):
        raise ArgumentError("Use a nonempty original workspace path.")
    if expected_digest is not None and (
        not isinstance(expected_digest, str)
        or not SNAPSHOT_ID.fullmatch(expected_digest)
    ):
        raise ArgumentError("expected_digest requires sha256:<64 hex> or None.")
    try:
        with Path(path).open("rb") as stream:
            size = os.fstat(stream.fileno()).st_size
            transport._check("max_encoded_bytes", size, LIMIT)
            if _recent is not None and _recent.bundle_digest == expected_digest:
                if _recent.matches(stream, size):
                    return _recent.reading
                stream.seek(0)
            if _scope_cache is not None:
                encoded = stream.read(LIMIT + 1)
                transport._check("max_encoded_bytes", len(encoded), LIMIT)
                cached = _scope_cache.lookup_workspace(encoded, expected_digest)
                if cached is not None:
                    return cached
                bundle = _decode(encoded)
                admitted = _restore_reading(bundle, output_directory, expected_digest)
                _scope_cache.remember(
                    hashlib.sha256(encoded).hexdigest(), bundle, admitted
                )
                return admitted
            raw, _ = transport.read(
                stream,
                encoded_limit=LIMIT,
                decoded_limit=LIMIT,
                window_limit=transport.WINDOW_LIMIT,
            )
        bundle = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    except (StorageError, ArgumentError):
        raise
    except (OSError, ValueError, RecursionError) as error:
        raise StorageError(f"Cannot read original workspace: {error}") from error
    del raw
    return _restore_reading(bundle, output_directory, expected_digest)
