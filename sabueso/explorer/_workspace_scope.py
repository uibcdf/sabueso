"""Opt-in, application-owned local cache for independently verified workspaces."""

import hashlib
import json
import os
import secrets
import sqlite3
import tempfile
from contextlib import closing
from copy import copy
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from types import SimpleNamespace

from sabueso.core.card_capture import _Capture
from sabueso.core.card_exploration_storage import _unique
from sabueso.core.deck_exploration import DeckCardContext, DeckExplorer
from sabueso.core.deck_exploration_storage import _restore_views
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.core.snapshot import canonical_json

from . import _literal_scope
from ._deck_session import _DeckSession
from ._session import _Session
from ._workspace import LIMIT, _decode, _restore_reading
from ._workspace_index import _digest, _Index, _store

FORMAT = "sabueso.verified_workspace_scope@3"
LOCAL_BYTES = 256 * 1024**2
TRAIL_LIMIT = 512
RETAINED_TRAIL_LIMIT = 16


def _private(path, *, create=False):
    if create:
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
    stat = path.lstat()
    if (
        path.is_symlink()
        or not path.is_dir()
        or (os.name == "posix" and (stat.st_uid != os.getuid() or stat.st_mode & 0o077))
    ):
        raise StorageError("The workspace cache directory must be private.")


def _receiving_revision():
    """Invalidate editable checkouts when the receiving implementation changes."""
    digest = hashlib.sha256(FORMAT.encode())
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


def _retained_trail(connection, reading):
    """Keep the already displayed positions of a small, fully verified trail."""
    card = reading.card_session if isinstance(reading, _DeckSession) else reading
    if len(card.history) >= RETAINED_TRAIL_LIMIT:
        return None
    candidate = reading.fork()
    points = []
    for step in range(len(card.history) + 1):
        if step:
            candidate.dispatch({"name": "back", "revision": candidate.revision})
        points.append({"panel": candidate.panel(), "identity": _point(candidate)})
    return _store(connection, list(reversed(points)))


def _manifest(connection, bundle, reading):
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
            result["trail"] = _retained_trail(connection, session)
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
    def _open(self, position, origin):
        key = self._inputs[position]
        if key not in self._readers:
            scope = self._members.get(key)
            if scope is None:
                raise _NeedsCompleteReading
            view = _restore_views_in_scope(self._index, scope)[0]
            access = view.explorer.access
            if access._focal_key != key or access._inputs != self._inputs:
                raise StorageError("The scoped Card differs from its Deck capture.")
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
            return _RetainedTrail(reader.fetch(manifest["trail"]), output)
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
        return _RetainedTrail(reader.fetch(manifest["trail"]), output, session)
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


def _point(session):
    def point(view, offset, text):
        return (
            view.view_ref,
            view.context,
            view._origin.view_ref if view._origin is not None else None,
            offset,
            text,
        )

    if isinstance(session, _DeckSession):
        deck = session._application_state()
        entry = session.visit.context if session.visit is not None else None
        card = session.card_session
    else:
        deck, entry, card = None, None, session
    trail = (
        tuple(
            point(*row)
            for row in (*card.history, (card.current, card.offset, card.text_offset))
        )
        if card
        else ()
    )
    return _digest(canonical_json([deck, entry, trail]).encode())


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


class _RetainedTrail:
    """Reopen the exact saved panels and let the complete reader handle new work."""

    def __init__(self, points, output, deck=None):
        self.points, self.output_directory, self.deck = points, output, deck
        self.position = len(points) - 1
        self.revision = secrets.token_hex(16)

    def panel(self):
        return {**self.points[self.position]["panel"], "revision": self.revision}

    def fork(self):
        result = copy(self)
        result.deck = self.deck.fork() if self.deck is not None else None
        return result

    def dispatch(self, request):
        name = request["name"]
        fields = {"history_index"} if name == "back_to" else set()
        if set(request) != {"name", "revision", *fields}:
            raise ArgumentError("Malformed retained return action.")
        if name == "back_to":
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

    def __init__(self, reading, original, journal=()):
        self.reading, self.original, self.journal = reading, original, journal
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
        return type(self)(self.reading.fork(), self.original, self.journal)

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
        if isinstance(reading, _RetainedTrail):
            return self.cached_action(body)
        card = reading.card_session if isinstance(reading, _DeckSession) else reading
        name = body["name"]
        site = card is not None and _literal_scope.site_view(card.current)
        return (
            card is None
            or self.cached_action(body)
            or name == "topic"
            and body.get("topic") == "sources"
            or name == "topic"
            and body.get("topic") == _literal_scope.SITE_TOPIC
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
            except (_NeedsCompleteReading, StorageError):
                pass
            else:
                self.reading = (
                    candidate.deck
                    if isinstance(candidate, _RetainedTrail) and candidate.position < 0
                    else candidate
                )
                self.reading.read_only = True
                self.journal = (*self.journal, action)
                return panel
        candidate, _, _ = _restore_reading(
            _decode(self.original), self.reading.output_directory
        )
        candidate.read_only = True
        for step in self.journal:
            candidate.dispatch({**step, "revision": candidate.revision})
        reading = self.reading
        previous = (
            reading.points[reading.position]["identity"]
            if isinstance(reading, _RetainedTrail)
            else _point(reading)
        )
        if _point(candidate) != previous:
            raise StorageError(
                "The complete reader did not recover the scoped return point."
            )
        panel = candidate.dispatch({**action, "revision": candidate.revision}, **kwargs)
        self.reading, self.original, self.journal = candidate, None, ()
        return panel


class WorkspaceScope:
    def __init__(self, output):
        self.output = Path(output)
        self.directory = self.output / ".sabueso-reader-cache"
        self.revision = _receiving_revision()

    def _entry(self, identity):
        return self.directory / (identity + "-" + self.revision)

    def lookup(self, raw, expected_digest=None):
        if len(raw) > LIMIT:
            return None
        entry = self._entry(_digest(raw))
        try:
            _private(self.directory)
            _private(entry)
            if any(
                (entry / name).is_symlink() for name in ("receipt.json", "scope.sqlite")
            ):
                return None
            with (entry / "receipt.json").open("rb") as stream:
                data = stream.read(4097)
            if len(data) > 4096:
                return None
            receipt = json.loads(data, object_pairs_hook=_unique)
            if receipt["format"] != FORMAT or receipt["identity"] != entry.name:
                return None
            if (
                expected_digest is not None
                and receipt["bundle_digest"] != expected_digest
            ):
                return None
            reader = _Index(entry / "scope.sqlite")
            manifest = reader.fetch(receipt["manifest"])
            if manifest["bundle_digest"] != receipt["bundle_digest"]:
                return None
            return _ScopedReading(_restore_scope(reader, manifest, self.output), raw)
        except (
            OSError,
            StorageError,
            ValueError,
            KeyError,
            TypeError,
            IndexError,
            RecursionError,
        ):
            return None

    def remember(self, encoded_sha256, bundle, reading):
        """Publish a derived cache after admission. Full reading needs no cache."""
        try:
            _private(self.directory, create=True)
            entry = self._entry(encoded_sha256.removeprefix("sha256:"))
            if entry.exists():
                return
            remaining = LOCAL_BYTES - sum(
                file.stat().st_size for file in self.directory.glob("*/scope.sqlite")
            )
            if remaining < 4096:
                return
            with tempfile.TemporaryDirectory(dir=self.directory) as temporary:
                pending = Path(temporary) / "generation"
                _private(pending, create=True)
                database = pending / "scope.sqlite"
                with closing(sqlite3.connect(database)) as connection, connection:
                    connection.execute("PRAGMA page_size = 4096")
                    connection.execute(
                        "PRAGMA max_page_count = " + str(remaining // 4096)
                    )
                    connection.execute(
                        "CREATE TABLE blocks (ref TEXT PRIMARY KEY, body BLOB NOT NULL) WITHOUT ROWID"
                    )
                    manifest = _manifest(connection, bundle, reading)
                    if manifest is None:
                        return
                    manifest["bundle_digest"] = bundle["bundle_digest"]
                    anchor = _store(connection, manifest)
                if database.stat().st_size > remaining:
                    return
                with (pending / "receipt.json").open("x", encoding="utf-8") as stream:
                    stream.write(
                        canonical_json(
                            {
                                "format": FORMAT,
                                "identity": entry.name,
                                "manifest": anchor,
                                "bundle_digest": bundle["bundle_digest"],
                            }
                        )
                    )
                    stream.flush()
                    os.fsync(stream.fileno())
                os.rename(pending, entry)
        except (
            OSError,
            sqlite3.Error,
            StorageError,
            ArgumentError,
            ValueError,
            KeyError,
        ):
            return
