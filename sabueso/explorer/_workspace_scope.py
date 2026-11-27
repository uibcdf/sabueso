"""Opt-in, application-owned local cache for independently verified workspaces."""

import hashlib
import os
import secrets
import sqlite3
from contextlib import closing
from copy import copy, deepcopy
from dataclasses import dataclass, replace
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from types import SimpleNamespace

from sabueso.core.card_capture import _Capture
from sabueso.core.card_exploration_storage import can_save
from sabueso.core.deck_exploration import DeckCardContext, DeckExplorer
from sabueso.core.deck_exploration_storage import _restore_views
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.core.snapshot import canonical_json

from . import _literal_scope
from ._deck_session import _DeckSession
from ._scope_generations import GenerationLease, ScopeGenerations, _file
from ._session import HISTORY_LIMIT, _Session
from ._workspace import (
    ACTIVITY_TOPIC,
    LIMIT,
    RETAINED_SOURCES,
    RETAINED_SOURCES_FORMAT,
    _decode,
    _restore_reading,
    _retained_sources_record,
)
from ._workspace import (
    FORMAT as ORIGINAL_FORMAT,
)
from ._workspace_index import _digest, _Index, _store

FORMAT = "sabueso.verified_workspace_scope@8"
LOCAL_BYTES = 256 * 1024**2
TRAIL_LIMIT = 512
RETAINED_TRAIL_LIMIT = 16
PROPERTIES_TOPIC = "properties"
MISSING_SOURCE_CLOSURE = "Required saved explanation/link closure was not retained."


def _source_detail_journal(journal):
    return (
        bool(journal)
        and journal[-1].get("name") == "open"
        and all(step.get("name") == "page" for step in journal[:-1])
    )


def _receiving_revision(*, drawing_source=False):
    """Invalidate editable checkouts when the receiving implementation changes."""
    digest = hashlib.sha256(FORMAT.encode())
    if drawing_source:
        digest.update(b"drawing-source-continuation")
    package = Path(__file__).resolve().parents[1]
    for folder in ("core", "explorer"):
        for path in sorted(package.joinpath(folder).rglob("*.py")):
            digest.update(path.relative_to(package).as_posix().encode())
            digest.update(hashlib.sha256(path.read_bytes()).digest())
    for name in ("pyunitwizard", "argdigest", "dep-digest", "smonitor"):
        try:
            release = version(name)
        except PackageNotFoundError:
            continue
        digest.update((name + "=" + release).encode())
    return digest.hexdigest()


def _application_scope(connection, session):
    if not isinstance(session, _Session):
        return None
    trail = [*session.history, (session.current, session.offset, session.text_offset)]
    scope = _store_scope(connection, [view for view, _, _ in trail])
    if scope is None:
        return None
    return {**scope, "pages": [[offset, text] for _, offset, text in trail]}


def _store_scope(connection, views):
    eager_sites = any(
        _literal_scope.site_view(view) or _literal_scope.site_links(view)
        for view in views
    )
    literal = _literal_scope.freeze(views, include_sites=eager_sites)
    if literal is None:
        return None
    scope = {"block": _store(connection, literal, packed=eager_sites)}
    if eager_sites:
        scope["packed"] = True
    elif (
        len(literal["captures"]) == 1
        and _literal_scope.SITE_TOPIC in literal["capabilities"]["scientific_topics"]
    ):
        scientific = _literal_scope.freeze(
            views,
            include_sites=True,
            store_operation=lambda wire: _store(connection, wire, packed=True),
        )
        if scientific is not None and len(scientific["views"]) > len(views):
            scope["sites"] = _store(connection, scientific, packed=True)
    return scope


def _retain_continuation(connection, prepared, point, key, action, *, source=None):
    candidate = prepared.fork()
    try:
        panel = candidate.dispatch(
            {**action, "revision": candidate.revision}, drawing_source=source
        )
    except (ArgumentError, StorageError):
        return
    if key == ACTIVITY_TOPIC and panel["outcome"]["status"] != "ok":
        return
    point[key] = _store(
        connection,
        {
            "action": action,
            "location": source,
            "origin": point["identity"],
            "destination": {"panel": panel, "identity": _point(candidate)},
        },
    )


def _retain_continuations(connection, prepared, point, location):
    if location is not None:
        _retain_continuation(
            connection,
            prepared,
            point,
            "drawing_source",
            {"name": "drawing_source"},
            source=location,
        )
    if any(topic["name"] == PROPERTIES_TOPIC for topic in point["panel"]["topics"]):
        _retain_continuation(
            connection,
            prepared,
            point,
            PROPERTIES_TOPIC,
            {"name": "topic", "topic": PROPERTIES_TOPIC},
        )


def _retain_activity(connection, prepared, point):
    if (
        isinstance(prepared, _DeckSession)
        and prepared.card_session.current._route_catalog
        and any(
            topic["name"] == ACTIVITY_TOPIC and topic["availability"] == "retained"
            for topic in point["panel"]["topics"]
        )
    ):
        _retain_continuation(
            connection,
            prepared,
            point,
            ACTIVITY_TOPIC,
            {"name": "topic", "topic": ACTIVITY_TOPIC},
        )


def _retain_sources(connection, prepared, point, state, scopes):
    if not any(
        topic["name"] == "sources" and topic.get("availability") == "retained"
        for topic in point["panel"]["topics"]
    ):
        return
    card = prepared.card_session if isinstance(prepared, _DeckSession) else prepared
    explorer = card.explorer
    key = (id(explorer.access), id(explorer._session), id(explorer._origin))
    if key not in scopes:
        try:
            view = explorer.view("sources")
            if not _literal_scope.source_view(view, entire_store=True) or (
                view._workload is not None and view._workload["request"] is not None
            ):
                return
            # Retain the original literal operation. The prepared application
            # trail owns its separate native origin and Deck occurrence.
            owner = copy(view.explorer)
            owner._origin = None
            record = _literal_scope.freeze(
                [replace(view, _origin=None, _explorer=owner, _workload=None)]
            )
        except (ArgumentError, StorageError):
            return
        if record is None:
            return
        scopes[key] = {
            "block": _store(connection, record, packed=True),
            "source_origin": view._origin.view_ref
            if view._origin is not None
            else None,
            "save_allowed": can_save(view),
            "view_ref": view.view_ref,
            "context": view.context,
            "workload": view._workload,
        }
    point["sources"] = _store(
        connection,
        {
            **scopes[key],
            "origin": point["identity"],
            "state": state,
        },
    )


def _retained_trail(connection, reading, *, drawing_location=None):
    """Keep the already displayed positions of a small, fully verified trail."""
    from sabueso.core.card_ligand_component_links_v1 import follows_instance

    from ._reference import independent_reading

    card = reading.card_session if isinstance(reading, _DeckSession) else reading
    if len(card.history) >= RETAINED_TRAIL_LIMIT:
        return None
    candidate = reading.fork()
    # Build continuations on a private native graph while the original is
    # admitted. Browsing here must not populate the primary reader's registry.
    try:
        if isinstance(reading, _DeckSession):
            prepared = reading.fork()
            prepared.card_session = independent_reading(card)
        else:
            prepared = independent_reading(reading)
    except ArgumentError:
        prepared = None
    location = None
    if drawing_location is not None and reading.panel().get("orientation"):
        try:
            location = drawing_location(reading)
        except (ArgumentError, StorageError):
            pass
    scopes = {}
    points = []
    following = None
    for step in range(len(card.history) + 1):
        if step:
            panel = candidate.dispatch({"name": "back", "revision": candidate.revision})
            if prepared is not None:
                prepared.dispatch({"name": "back", "revision": prepared.revision})
        else:
            panel = candidate.panel()
        reader = (
            candidate.card_session if isinstance(candidate, _DeckSession) else candidate
        )
        state = _point_state(candidate)
        point = {"panel": panel, "identity": _point_digest(state)}
        if following is not None and follows_instance(reader.current, following):
            point["ligand_card_next"] = points[-1]["panel"]["view_ref"]
        points.append(point)
        following = reader.current
        if prepared is not None:
            _retain_sources(connection, prepared, point, state, scopes)
            _retain_activity(connection, prepared, point)
            if step == 0:
                _retain_continuations(connection, prepared, point, location)
    return _store(connection, list(reversed(points)))


def _manifest(connection, bundle, reading, *, drawing_location=None):
    session, resolution, history = reading
    if session is None or resolution is not None or history:
        return None
    if isinstance(session, _Session):
        active = _application_scope(connection, session)
        if active is not None:
            return {"kind": "card", "active": active}
        trail = _retained_trail(connection, session)
        return {"kind": "card", "trail": trail} if trail else None
    if not isinstance(session, _DeckSession):
        return None
    state = bundle["current"]["session"]
    deck = bundle["decks"][state["component"]]
    owner = session.explorer
    members = {}
    for key, view in owner._saved_overviews.items():
        scope = _store_scope(connection, [view])
        if scope is not None:
            members[key] = scope
    result = {
        "kind": "deck",
        "deck": {key: value for key, value in deck.items() if key != "cards"},
        "captures": {
            key: [capture.pin, capture.snapshot, capture.data["meta"]]
            for key, capture in owner._captures.items()
        },
        "members": members,
    }
    if session.card_session is not None:
        active = _application_scope(connection, session.card_session)
        if active is None:
            result["trail"] = _retained_trail(
                connection, session, drawing_location=drawing_location
            )
            if not result["trail"]:
                return None
        else:
            result.update(
                active=active,
                entry_position=session.entry_position,
                entry_context=session.visit.explorer.context,
            )
    return result


class _NeedsCompleteReading(Exception):
    pass


class _ScopedDeck(DeckExplorer):
    def _read_member(self, key):
        scope = self._members.get(key)
        if scope is None:
            raise _NeedsCompleteReading
        view = _restore_views_in_scope(self._index, scope)[0]
        access = view.explorer.access
        if access._focal_key != key or access._inputs != self._inputs:
            raise StorageError("The scoped Card differs from its Deck capture.")
        return view

    def _open(self, position, origin):
        key = self._inputs[position]
        if key not in self._readers:
            view = self._read_member(key)
            self._readers = {key: view.explorer}
            self._saved_overviews = {key: view}
        return super()._open(position, origin)


def _restore_views_in_scope(reader, state):
    views = _literal_scope.restore(
        reader.fetch(state["block"], packed=state.get("packed", False))
    )
    if "sites" in state:
        views[0].explorer._session["_deferred_sites"] = (reader, state["sites"])
    return views


def _restore_application(reader, state, output):
    views = _restore_views_in_scope(reader, state)
    trail = [
        (view, offset, text)
        for view, (offset, text) in zip(
            views[: len(state["pages"])], state["pages"], strict=True
        )
    ]
    current, offset, text = trail.pop()
    session = _Session(current, output)
    session.offset, session.text_offset = offset, text
    session.history = trail
    return session


def _restore_scope(reader, manifest, output):
    if manifest["kind"] == "card":
        if "trail" in manifest:
            return _RetainedTrail(reader.fetch(manifest["trail"]), output, reader)
        return _restore_application(reader, manifest["active"], output)
    deck = manifest["deck"]
    owner = object.__new__(_ScopedDeck)
    owner._initialize_capture(
        deck["metadata"],
        {
            key: _Capture({"meta": meta}, snapshot, pin)
            for key, (pin, snapshot, meta) in manifest["captures"].items()
        },
        deck["inputs"],
    )
    owner.mode = "saved"
    owner._index, owner._members = reader, manifest["members"]
    if owner._capture_ref != deck["capture_ref"]:
        raise StorageError("The scoped Deck capture changed.")
    session = _DeckSession._from_view(_restore_views(owner, deck), output)
    if "trail" in manifest:
        return _RetainedTrail(reader.fetch(manifest["trail"]), output, reader, session)
    if "active" in manifest:
        session.card_session = _restore_application(reader, manifest["active"], output)
        position = session.entry_position = manifest["entry_position"]
        member = session.current.items()[session.current._positions.index(position)]
        session.visit = DeckCardContext(
            SimpleNamespace(context=manifest["entry_context"]),
            member.member_ref,
            session.current,
        )
    return session


def _card_point(view, offset, text):
    return (
        view.view_ref,
        view.context,
        view._origin.view_ref if view._origin is not None else None,
        offset,
        text,
    )


def _point_state(session):
    if isinstance(session, _DeckSession):
        deck = session._application_state()
        entry = session.visit.context if session.visit is not None else None
        card = session.card_session
    else:
        deck, entry, card = None, None, session
    trail = (
        tuple(
            _card_point(*row)
            for row in (*card.history, (card.current, card.offset, card.text_offset))
        )
        if card
        else ()
    )
    return deck, entry, trail


def _point_digest(state):
    return _digest(canonical_json(state).encode())


def _point(session):
    return _point_digest(_point_state(session))


def _deferred_sites(card):
    if card.explorer is None:
        return None
    return card.explorer._session.get("_deferred_sites")


def _read_sites(card, topic):
    explorer = getattr(card, "_loaded_site_explorer", None)
    if explorer is None:
        reader, block = _deferred_sites(card)
        views = _literal_scope.restore(
            reader.fetch(block, packed=True), fetch=reader.fetch
        )
        explorer = views[0].explorer
        if explorer.context != card.explorer.context:
            raise StorageError("The site scope belongs to another Card capture.")
        card._loaded_site_explorer = explorer
    return explorer.view(topic)


class _RetainedSources(_Session):
    """Read one verified literal source store under its original application trail."""

    def __init__(self, view, output, origin, binding):
        super().__init__(view, output)
        self.origin = origin
        self.binding = binding

    def panel(self):
        panel = super().panel()
        trail = self.origin["trail"]
        start = len(trail)
        panel["trail"] = [
            *trail,
            {"index": start, "title": self.origin["title"]},
            *(
                {**point, "index": start + 1 + point["index"]}
                for point in panel["trail"]
            ),
        ]
        panel["can_back"] = True
        if "deck_context" in self.origin:
            panel["deck_context"] = {
                **self.origin["deck_context"],
                "current_card": self.current.context,
            }
        return panel

    def identity(self):
        deck, entry, prefix = self.binding["state"]
        points = [
            _card_point(*row)
            for row in (*self.history, (self.current, self.offset, self.text_offset))
        ]
        first = points[0]
        points[0] = (*first[:2], self.binding["source_origin"], *first[3:])
        return _point_digest((deck, entry, [*prefix, *points]))


class _RetainedTrail:
    """Reopen verified panels and their bounded retained continuations."""

    def __init__(self, points, output, reader, deck=None):
        self.points, self.output_directory, self.deck = points, output, deck
        self.reader = reader
        self.position = len(points) - 1
        self.revision = secrets.token_hex(16)
        self.sources = None

    def panel(self):
        panel = (
            self.points[self.position]["panel"]
            if self.sources is None
            else self.sources.panel()
        )
        return {**panel, "revision": self.revision}

    def fork(self):
        result = copy(self)
        result.deck = self.deck.fork() if self.deck is not None else None
        result.sources = self.sources.fork() if self.sources is not None else None
        return result

    def identity(self):
        if self.sources is not None:
            return self.sources.identity()
        return self.points[self.position]["identity"]

    def retained_card_access(self, pins):
        """Resolve this panel's focal capture without advancing the Deck."""
        if self.deck is None:
            return None
        panel = self.panel()
        context = panel.get("deck_context", {}).get("current_card", {})
        pin = context.get("card_ref")
        if pin not in pins:
            return None
        try:
            access = self.deck.explorer._read_member(pin).explorer.access
        except (StorageError, _NeedsCompleteReading):
            return None
        if access._focal.snapshot != context.get("snapshot_id"):
            return None
        return access

    def _open_continuation(self, key, action, *, location=None):
        point = self.points[self.position]
        address = point.get(key)
        if address is None:
            raise _NeedsCompleteReading
        continuation = self.reader.fetch(address)
        if (
            continuation["action"] != action
            or continuation["location"] != location
            or continuation["origin"] != point["identity"]
        ):
            raise StorageError(
                "The cached continuation differs from its original binding."
            )
        destination = continuation["destination"]
        if key == ACTIVITY_TOPIC:
            current = point["panel"].get("deck_context")
            opened = destination["panel"].get("deck_context")
            if (
                not isinstance(current, dict)
                or not isinstance(opened, dict)
                or destination["panel"]["outcome"]["status"] != "ok"
                or any(
                    name not in opened
                    or name not in current
                    or canonical_json(opened[name]) != canonical_json(current[name])
                    for name in ("deck", "card", "entry_position", "member_ref")
                )
            ):
                raise StorageError(
                    "The activity result belongs to a different Deck occurrence."
                )
        self.points = [
            *self.points[: self.position + 1],
            destination,
        ]
        self.position += 1

    def _open_sources(self):
        point = self.points[self.position]
        address = point.get("sources")
        if address is None:
            raise _NeedsCompleteReading
        binding = self.reader.fetch(address)
        if (
            binding["origin"] != point["identity"]
            or _point_digest(binding["state"]) != point["identity"]
        ):
            raise StorageError("The cached Sources action has a different origin.")
        (view,) = _literal_scope.restore(
            self.reader.fetch(binding["block"], packed=True)
        )
        if (
            not _literal_scope.source_view(view, entire_store=True)
            or view.view_ref != binding["view_ref"]
            or view.context != binding["context"]
        ):
            raise StorageError("The cached source store differs from its focal Card.")
        self.sources = _RetainedSources(
            replace(view, _workload=binding["workload"]),
            self.output_directory,
            point["panel"],
            binding,
        )

    def _dispatch_sources(self, request):
        name = request["name"]
        sources = self.sources
        if name == "open" and self.position + 1 + len(sources.history) >= HISTORY_LIMIT:
            raise ArgumentError(
                "Return to an earlier reading before opening another; history is full."
            )
        if name == "back" and not sources.history:
            self.sources = None
        elif name == "back_to" and type(request["history_index"]) is int:
            index = request["history_index"]
            if not 0 <= index <= self.position + len(sources.history):
                raise ArgumentError(
                    "Choose an exact retained point in this reading trail."
                )
            if index <= self.position:
                self.position, self.sources = index, None
            else:
                sources.dispatch(
                    {
                        **request,
                        "history_index": index - self.position - 1,
                        "revision": sources.revision,
                    }
                )
        elif name == "deck" and self.deck is not None:
            self.position, self.sources = -1, None
            return self.deck.panel()
        else:
            sources.dispatch({**request, "revision": sources.revision})
            if not _literal_scope.source_view(sources.current):
                raise _NeedsCompleteReading
        self.revision = secrets.token_hex(16)
        return self.panel()

    def dispatch(self, request, *, drawing_source=None):
        name = request["name"]
        fields = {
            "back_to": {"history_index"},
            "topic": {"topic"},
            "open": {"item_ref"},
            "page": {"offset"},
            "text_page": {"offset"},
        }.get(name, set())
        if set(request) != {"name", "revision", *fields}:
            raise ArgumentError("Malformed retained return action.")
        if self.sources is not None:
            return self._dispatch_sources(request)
        if name == "topic" and request["topic"] == "sources":
            self._open_sources()
        elif name == "drawing_source":
            if drawing_source is None:
                raise _NeedsCompleteReading
            self._open_continuation(name, {"name": name}, location=drawing_source)
        elif name == "topic" and request["topic"] in (PROPERTIES_TOPIC, ACTIVITY_TOPIC):
            self._open_continuation(
                request["topic"], {"name": "topic", "topic": request["topic"]}
            )
        elif name == "ligand_card":
            expected = self.points[self.position].get("ligand_card_next")
            if (
                expected is None
                or self.position + 1 >= len(self.points)
                or self.points[self.position + 1]["panel"]["view_ref"] != expected
            ):
                raise _NeedsCompleteReading
            self.position += 1
        elif name == "back_to":
            index = request["history_index"]
            if type(index) is not int or not 0 <= index < self.position:
                raise ArgumentError(
                    "Choose an exact retained point in this reading trail."
                )
            self.position = index
        elif name == "back" and self.position:
            self.position -= 1
        elif self.deck is not None:
            self.position = -1
            return self.deck.panel()
        else:
            raise ArgumentError("There is no previous reading.")
        self.revision = secrets.token_hex(16)
        return self.panel()


class _ScopedReading:
    read_only = True

    def __init__(
        self, reading, original, journal=(), *, cache=None, lease=None, proof=None
    ):
        self.reading, self.original, self.journal = reading, original, journal
        self.cache, self.lease = cache, lease
        self.proof = proof
        self.reading.read_only = True

    @property
    def revision(self):
        return self.reading.revision

    @revision.setter
    def revision(self, value):
        self.reading.revision = value

    def panel(self):
        return {**self.reading.panel(), "can_save": False}

    def retained_record_query(self, item_ref):
        for item in self.panel()["items"]:
            if item["ref"] == item_ref and item.get("query_record") is not None:
                return item["query_record"]
        raise ArgumentError("Choose a supported record link from the current page.")

    def fork(self):
        return type(self)(
            self.reading.fork(),
            self.original,
            self.journal,
            cache=self.cache,
            lease=self.lease,
            proof=self.proof,
        )

    def reference_copy(self):
        """Give the reference its own native registries and cache lease."""
        if self.original is None:
            from ._reference import independent_reading

            return independent_reading(self.reading)
        if self.cache is not None and self.proof is not None:
            candidate = self.cache.lookup(self.original, self.proof[1])
            if candidate is not None:
                try:
                    self._replay(candidate)
                    if candidate._identity() == self._identity():
                        return candidate
                except (ArgumentError, StorageError):
                    pass
        return self._complete()

    def save_source(self):
        deck = self.reading if isinstance(self.reading, _DeckSession) else None
        card = deck.card_session if deck is not None else None
        source_detail = bool(
            card is not None
            and _source_detail_journal(self.journal)
            and card.history
            and _literal_scope.source_view(card.history[-1][0], entire_store=True)
            and _literal_scope.source_view(card.current)
        )
        return _ScopedSaveSource(
            self.original,
            deepcopy(self.journal),
            self._identity(),
            self.reading.output_directory,
            self.cache,
            self.proof,
            self.lease,
            not isinstance(self.reading, _DeckSession)
            or self.reading.card_session is not None,
            source_detail,
        )

    def cached_action(self, body):
        if isinstance(self.reading, _RetainedTrail):
            return body["name"] in ("back", "back_to") or (
                body["name"] == "deck" and self.reading.deck is not None
            )
        if self.original is None:
            return body["name"] in ("back", "back_to", "deck", "page", "text_page")
        return len(self.journal) < TRAIL_LIMIT and body["name"] in (
            "back",
            "back_to",
            "deck",
            "page",
            "text_page",
            "deck_next",
            "deck_previous",
        )

    def _supported(self, body):
        reading = self.reading
        name, topic = body["name"], body.get("topic")
        if isinstance(reading, _RetainedTrail):
            if reading.sources is not None:
                return self.cached_action(body) or name in ("open", "page", "text_page")
            return (
                self.cached_action(body)
                or name in ("drawing_source", "ligand_card")
                or name == "topic"
                and topic in ("sources", PROPERTIES_TOPIC, ACTIVITY_TOPIC)
            )
        card = reading.card_session if isinstance(reading, _DeckSession) else reading
        site = card is not None and _literal_scope.site_view(card.current)
        return (
            card is None
            or self.cached_action(body)
            or name == "drawing_source"
            or name == "topic"
            and topic == "sources"
            # The verified catalog can prove these option-free topics were absent.
            or name == "topic"
            and topic in ("ligand_instances", PROPERTIES_TOPIC)
            and card.explorer is not None
            and topic in card.explorer.capabilities.get("not_saved_topics", ())
            or name == "topic"
            and topic == _literal_scope.SITE_TOPIC
            and card.explorer is not None
            and (
                _deferred_sites(card) is not None
                or any(
                    _literal_scope.site_view(view)
                    for view in card.explorer._session["views"].values()
                )
            )
            or name == "open"
            and _literal_scope.source_view(card.current)
            or name == "open"
            and site
            or name in ("related", "explain")
            and _literal_scope.site_operation(card.current, body)
            or name == "open"
            and _literal_scope.site_links(card.current)
        )

    def dispatch(self, request, **kwargs):
        if not isinstance(request, dict) or request.get("revision") != self.revision:
            raise ArgumentError("The indexed reading changed.")
        name = request.get("name")
        if not isinstance(name, str) or name in ("save", "reopen"):
            raise ArgumentError("The scoped reading is read-only.")
        if self.original is None:
            return self.reading.dispatch(request, **kwargs)
        action = {key: value for key, value in request.items() if key != "revision"}
        candidate = self.reading.fork()
        repair = False
        if len(self.journal) < TRAIL_LIMIT and self._supported(request):
            try:
                scoped_kwargs = kwargs
                if (
                    name == "topic"
                    and request.get("topic") == _literal_scope.SITE_TOPIC
                ):
                    card = (
                        candidate.card_session
                        if isinstance(candidate, _DeckSession)
                        else candidate
                    )
                    if card is not None and _deferred_sites(card) is not None:
                        scoped_kwargs = {
                            **kwargs,
                            "topic_reader": lambda topic: _read_sites(card, topic),
                        }
                panel = candidate.dispatch(request, **scoped_kwargs)
            except _NeedsCompleteReading:
                pass
            except StorageError:
                repair = True
            else:
                self.reading = (
                    candidate.deck
                    if isinstance(candidate, _RetainedTrail) and candidate.position < 0
                    else candidate
                )
                self.reading.read_only = True
                if name == "drawing_source":
                    # The service supplies this checked locator separately
                    # from user action fields. Rebind it when replaying.
                    action["_drawing_source"] = kwargs["drawing_source"]
                self.journal = (*self.journal, action)
                return panel
        candidate = self._complete(repair=repair)
        candidate.read_only = True
        panel = candidate.dispatch({**action, "revision": candidate.revision}, **kwargs)
        self.reading, self.original, self.journal = candidate, None, ()
        self.lease = None
        return panel

    def complete_for_save(self, *, _verified_decks=None):
        if _sources_missing_save_closure(self):
            raise StorageError(
                f"{MISSING_SOURCE_CLOSURE} Return to a retained view before saving."
            )
        if self.original is None:
            candidate = self.reading.fork()
            candidate.read_only = False
            return candidate
        if _verified_decks is None:
            return self._complete()
        return self._complete(_verified_decks=_verified_decks)

    def retained_save_candidate(self):
        reading = self.reading
        if (
            self.original is None
            or self.lease is None
            or not self.lease.close.alive
            or self.proof is None
        ):
            return None
        if isinstance(reading, _RetainedTrail):
            if self.journal or reading.deck is None:
                return None
        else:
            if (
                not isinstance(reading, _DeckSession)
                or reading.card_session is None
                or reading.visit is None
            ):
                return None
            card = reading.card_session
            if (
                len(card.history) != 1
                or not _literal_scope.source_view(card.current, entire_store=True)
                or not can_save(card.current)
                or not can_save(card.history[0][0])
            ):
                return None
        key, bundle_digest = self.proof
        if self.cache._key(_digest(self.original)) != key:
            return None
        bundle = _decode(self.original)
        context = bundle["current"]
        deck = context["session"]
        if (
            bundle["bundle_digest"] != bundle_digest
            or bundle["history"]
            or bundle["cards"]
            or context["resolution"] is not None
            or deck["kind"] != "deck"
            or set(bundle["decks"]) != {deck["component"]}
            or not (
                (bundle["format"] == ORIGINAL_FORMAT and deck["card"] is None)
                or (
                    bundle["format"] == RETAINED_SOURCES_FORMAT
                    and deck["card"] is not None
                    and deck["card"]["kind"] == RETAINED_SOURCES
                )
            )
        ):
            return None
        if isinstance(reading, _RetainedTrail):
            if bundle["format"] != RETAINED_SOURCES_FORMAT:
                return None
            return (
                {
                    name: value
                    for name, value in bundle.items()
                    if name != "bundle_digest"
                },
                reading.points[reading.position]["identity"],
            )
        if bundle["format"] == ORIGINAL_FORMAT and self.journal[:2] != (
            {"name": "open", "item_ref": reading.visit.member_ref},
            {"name": "topic", "topic": "sources"},
        ):
            return None
        packet = bundle["decks"][deck["component"]]
        if reading._application_state() != packet["application"]:
            return None
        return (
            {
                "format": RETAINED_SOURCES_FORMAT,
                "cards": {},
                "decks": bundle["decks"],
                "current": {
                    "session": {
                        **deck,
                        "entry_position": reading.entry_position,
                        "card": _retained_sources_record(
                            card, reading.visit.member_ref
                        ),
                    },
                    "resolution": None,
                },
                "history": [],
            },
            _point(reading),
        )

    def _identity(self):
        if isinstance(self.reading, _RetainedTrail):
            return self.reading.identity()
        return _point(self.reading)

    def _replay(self, candidate):
        _replay_actions(self.journal, candidate)

    def _complete(self, *, repair=False, _verified_decks=None):
        bundle = _decode(self.original)
        expected_digest = None
        if _verified_decks is not None:
            state = bundle["current"]["session"]
            # Only the independently restored active Card is changed by these
            # actions. A retained Deck-member Card would share its native graph.
            if (
                bundle["format"] == ORIGINAL_FORMAT
                and not bundle["history"]
                and bundle["current"]["resolution"] is None
                and state["kind"] == "deck"
                and isinstance(state["card"], dict)
                and state["card"]["kind"] == "card"
                and _source_detail_journal(self.journal)
            ):
                expected_digest = self.proof[1]
            else:
                _verified_decks = None
        admitted = _restore_reading(
            bundle,
            self.reading.output_directory,
            expected_digest,
            _verified_decks=_verified_decks,
        )
        if repair and self.cache is not None:
            self.cache.remember(
                _digest(self.original), bundle, admitted, rejected=self.lease.path.name
            )
        candidate, _, _ = admitted
        self._replay(candidate)
        if _point(candidate) != self._identity():
            raise StorageError(
                "The complete reader did not recover the scoped return point."
            )
        return candidate


def _replay_actions(journal, candidate):
    for step in journal:
        request = {**step, "revision": candidate.revision}
        source = request.pop("_drawing_source", None)
        if source is None:
            candidate.dispatch(request)
        else:
            candidate.dispatch(request, drawing_source=source)


@dataclass(frozen=True)
class _ScopedSaveSource:
    """Capture a scoped position without sharing its mutable reader graph."""

    original: bytes
    journal: tuple
    identity: str
    output_directory: Path
    cache: object
    proof: tuple | None
    lease: GenerationLease | None
    inside_card: bool
    source_detail: bool

    def receive(self):
        if self.cache is not None and self.proof is not None:
            candidate = self.cache.lookup(self.original, self.proof[1])
            if candidate is not None:
                try:
                    _replay_actions(self.journal, candidate)
                    if candidate._identity() == self.identity:
                        return candidate
                except (ArgumentError, StorageError):
                    pass

        candidate, _, _ = _restore_reading(
            _decode(self.original),
            self.output_directory,
            self.proof[1] if self.proof is not None else None,
        )
        _replay_actions(self.journal, candidate)
        if _point(candidate) != self.identity:
            raise StorageError(
                "The complete reader did not recover the scoped return point."
            )
        return candidate


def _sources_missing_save_closure(reading):
    """Recognize this specific save refusal without completing a scoped reading."""
    if isinstance(reading, _ScopedReading):
        reading = reading.reading
    if isinstance(reading, _RetainedTrail):
        return (
            reading.sources is not None and not reading.sources.binding["save_allowed"]
        )
    if isinstance(reading, _DeckSession):
        reading = reading.card_session
    return (
        isinstance(reading, _Session)
        and reading.explorer is not None
        and reading.explorer.mode == "saved"
        and _literal_scope.source_view(reading.current)
        and not can_save(reading.current)
    )


class WorkspaceScope:
    def __init__(self, output, *, drawing_location=None):
        self.output = Path(output)
        self.generations = ScopeGenerations(self.output)
        self.directory = self.generations.directory
        self.drawing_location = drawing_location
        self.revision = _receiving_revision(drawing_source=drawing_location is not None)

    def _key(self, identity):
        return identity + "-" + self.revision

    def _load(self, receipt, path, expected_digest):
        if receipt["format"] != FORMAT or (
            expected_digest is not None and receipt["bundle_digest"] != expected_digest
        ):
            raise StorageError(
                "The local cache receipt belongs to another original or revision."
            )
        reader = _Index(_file(path / "scope.sqlite"))
        manifest = reader.fetch(receipt["manifest"])
        if manifest["bundle_digest"] != receipt["bundle_digest"]:
            raise StorageError("The local cache manifest differs from its receipt.")
        return _restore_scope(reader, manifest, self.output)

    def lookup(self, raw, expected_digest=None):
        if len(raw) > LIMIT:
            return None
        lease = None
        try:
            leased = self.generations.acquire(self._key(_digest(raw)))
            if leased is None:
                return None
            receipt, lease = leased
            reading = self._load(receipt, lease.path, expected_digest)
            return _ScopedReading(
                reading,
                raw,
                cache=self,
                lease=lease,
                proof=(receipt["identity"], receipt["bundle_digest"]),
            )
        except (
            OSError,
            sqlite3.Error,
            StorageError,
            ValueError,
            KeyError,
            TypeError,
            IndexError,
            RecursionError,
        ):
            if lease is not None:
                lease.close()
            return None

    def _healthy(self, receipt, bundle_digest):
        lease = None
        try:
            lease = GenerationLease(self.generations.generation(receipt))
            self._load(receipt, lease.path, bundle_digest)
            return True
        except (
            OSError,
            sqlite3.Error,
            StorageError,
            ValueError,
            KeyError,
            TypeError,
            IndexError,
            RecursionError,
        ):
            return False
        finally:
            if lease is not None:
                lease.close()

    def remember(self, encoded_sha256, bundle, reading, *, rejected=None):
        """Publish a derived cache after admission. Full reading needs no cache."""
        try:
            generations = self.generations
            generations.validate(create=True)
            key = self._key(encoded_sha256.removeprefix("sha256:"))
            with generations.writer():
                receipt = generations.receipt(key)
                if (
                    receipt is not None
                    and receipt["generation"] != rejected
                    and self._healthy(receipt, bundle["bundle_digest"])
                ):
                    return
                with generations.catalog():
                    generations.forget(key)
                    remaining = generations.remaining(self.revision, LOCAL_BYTES)
                with generations.staging() as staging:
                    if remaining >= 4096:
                        self._publish(staging, key, remaining, bundle, reading)
        except (
            OSError,
            sqlite3.Error,
            StorageError,
            ArgumentError,
            ValueError,
            KeyError,
        ):
            return

    def _publish(self, staging, key, remaining, bundle, reading):
        generations = self.generations
        name = f"{key}-{secrets.token_hex(12)}"
        pending = staging / "generation"
        remaining -= generations.prepare(pending, name)
        if remaining < 4096:
            return
        database = pending / "scope.sqlite"
        with closing(sqlite3.connect(database)) as connection, connection:
            connection.execute("PRAGMA page_size = 4096")
            connection.execute("PRAGMA max_page_count = " + str(remaining // 4096))
            connection.execute(
                "CREATE TABLE blocks (ref TEXT PRIMARY KEY, body BLOB NOT NULL) WITHOUT ROWID"
            )
            manifest = _manifest(
                connection, bundle, reading, drawing_location=self.drawing_location
            )
            if manifest is None:
                return
            manifest["bundle_digest"] = bundle["bundle_digest"]
            anchor = _store(connection, manifest)
        if database.stat().st_size > remaining:
            return
        with (staging / "receipt.json").open("x", encoding="utf-8") as stream:
            stream.write(
                canonical_json(
                    {
                        "format": FORMAT,
                        "identity": key,
                        "generation": name,
                        "manifest": anchor,
                        "bundle_digest": bundle["bundle_digest"],
                    }
                )
            )
            stream.flush()
            os.fsync(stream.fileno())
        with generations.catalog():
            os.rename(pending, self.directory / name)
            os.replace(staging / "receipt.json", generations.head(key))
