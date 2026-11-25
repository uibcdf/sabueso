"""Experimental, read-only index derived from a fully verified local workspace."""

import argparse
import hashlib
import json
import os
import secrets
import sqlite3
import tempfile
import zlib
from contextlib import closing
from copy import copy, deepcopy
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

from sabueso.core.card_capture import _Capture
from sabueso.core.card_exploration_storage import _unique
from sabueso.core.deck_exploration import DeckExplorer
from sabueso.core.deck_exploration_storage import _restore_views
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.core.exploration_transport import CHUNK
from sabueso.core.snapshot import canonical_json

from ._deck_session import _DeckSession
from ._workspace import (
    LIMIT,
    LOGICAL_LIMIT,
    RETAINED_SOURCES,
    _decode,
    _Receiver,
    _restore_deck_sources,
    _restore_reading,
    restore_card,
)

FORMAT = "sabueso.local_workspace_index@1"


def _require(condition, reason):
    if not condition:
        raise StorageError(reason)


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _identity(path, *, retain=False):
    hasher = hashlib.sha256()
    size = 0
    raw = bytearray() if retain else None
    with Path(path).open("rb") as stream:
        while part := stream.read(CHUNK):
            size += len(part)
            _require(size <= LIMIT, "Original workspace exceeds the encoded limit.")
            hasher.update(part)
            if raw is not None:
                raw.extend(part)
    return hasher.hexdigest(), raw


def _receipt(path):
    return path.with_name(path.name + ".receipt.json")


def _store(connection, value, *, packed=False):
    raw = canonical_json(value).encode()
    _require(len(raw) <= LIMIT, "Indexed block exceeds the decoded limit.")
    if packed:
        raw = zlib.compress(raw, level=1)
        _require(len(raw) <= LIMIT, "Packed index block exceeds the encoded limit.")
    key = _digest(raw)
    connection.execute("INSERT OR IGNORE INTO blocks VALUES (?, ?)", (key, raw))
    return key


def build_index(source, index):
    """Create an owned database and separate receipt after complete admission."""
    source, index = Path(source), Path(index)
    receipt = _receipt(index)
    _require(not index.exists() and not receipt.exists(), "Choose a new index path.")
    identity, raw = _identity(source, retain=True)
    bundle = _decode(raw)
    del raw
    session, resolution, history = _restore_reading(bundle, source.parent)
    state = bundle["current"]["session"]
    _require(
        session is not None and resolution is None and not history,
        "This prototype requires a Card or Deck reading without query history.",
    )
    with tempfile.TemporaryDirectory(prefix=".sabueso-index-", dir=index.parent) as tmp:
        database = Path(tmp) / "index.sqlite"
        with closing(sqlite3.connect(database)) as connection, connection:
            connection.execute(
                "CREATE TABLE blocks (ref TEXT PRIMARY KEY, body BLOB NOT NULL) WITHOUT ROWID"
            )
            if isinstance(session, _DeckSession):
                deck = bundle["decks"][state["component"]]
                owner = session.explorer
                manifest = {
                    "kind": "deck",
                    "deck": {k: v for k, v in deck.items() if k != "cards"},
                    "captures": {
                        key: [capture.pin, capture.snapshot, capture.data["meta"]]
                        for key, capture in owner._captures.items()
                    },
                    "members": {
                        key: _store(connection, value)
                        for key, value in deck["cards"].items()
                    },
                }
                if session.card_session is not None:
                    manifest["entry_position"] = state["entry_position"]
                    if state["card"]["kind"] == RETAINED_SOURCES:
                        manifest["entry_sources"] = state["card"]
                    else:
                        manifest.update(_card_index(connection, bundle, state["card"]))
                        manifest["entry_context"] = session.visit.explorer.context
            else:
                manifest = {"kind": "card", **_card_index(connection, bundle, state)}
                if session.current._route_catalog and not session.history:
                    manifest["overview"] = session.panel()
            anchor = _store(connection, manifest)
        database.chmod(0o600)
        pending_receipt = Path(tmp) / "receipt.json"
        with pending_receipt.open("w", encoding="utf-8") as stream:
            stream.write(
                canonical_json(
                    {"format": FORMAT, "source": identity, "manifest": anchor}
                )
            )
            stream.flush()
            os.fsync(stream.fileno())
        pending_receipt.chmod(0o600)
        os.link(database, index)
        try:
            os.link(pending_receipt, receipt)
        except OSError:
            if index.exists() and database.samefile(index):
                index.unlink()
            raise
    return anchor


def _card_index(connection, bundle, state):
    keys = {row["component"] for row in (state["current"], *state["history"])}
    return {
        "state": state,
        "cards": {
            key: _store(connection, bundle["cards"][key]) for key in sorted(keys)
        },
    }


class _Index:
    def __init__(self, path):
        self.path = path
        self.reads = []
        self.verifications = []

    def fetch(self, key, *, packed=False):
        started = perf_counter()
        try:
            with closing(
                sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True)
            ) as connection:
                connection.execute("PRAGMA trusted_schema=OFF")
                connection.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, LIMIT + 2048)
                row = connection.execute(
                    "SELECT body FROM blocks WHERE ref = ? AND length(body) <= ?",
                    (key, LIMIT),
                ).fetchone()
            _require(
                row is not None
                and isinstance(row[0], bytes)
                and _digest(row[0]) == key,
                "Indexed record is missing or changed.",
            )
            raw = row[0]
            if packed:
                decoder = zlib.decompressobj()
                raw = decoder.decompress(raw, LIMIT + 1)
                _require(
                    len(raw) <= LIMIT and decoder.eof and not decoder.unused_data,
                    "Invalid packed index block.",
                )
            value = json.loads(raw, object_pairs_hook=_unique)
        except (sqlite3.Error, zlib.error, ValueError, RecursionError) as error:
            raise StorageError("Cannot read the verified workspace index.") from error
        self.reads.append((key, len(row[0]), perf_counter() - started))
        del self.reads[:-256]
        return value

    def card(self, key, *, nodes=None):
        wire = self.fetch(key)
        started = perf_counter()
        view = restore_card(
            wire, None, max_logical_bytes=LOGICAL_LIMIT, _navigation_nodes=nodes
        )
        self.verifications.append((key, perf_counter() - started))
        del self.verifications[:-256]
        return view


def _admit_card(reader, manifest, output):
    # The complete importer already verified the envelope's aggregate limits.
    # Reuse the current native application predicates for each restored point.
    receiver = object.__new__(_Receiver)
    receiver.output_directory = output
    receiver.cards = {}
    for key, address in manifest["cards"].items():
        receiver.cards[key] = nodes = {}
        reader.card(address, nodes=nodes)
    return receiver.card_session(manifest["state"])


class _DeferredOverview:
    read_only = True
    history = ()

    def __init__(self, reader, manifest, output):
        self.reader, self.manifest, self.output = reader, manifest, output
        self.revision = secrets.token_hex(16)
        self.session = None

    def fork(self):
        clone = copy(self)
        if self.session is not None:
            clone.session = self.session.fork()
        return clone

    def panel(self):
        result = (
            self.session.panel()
            if self.session
            else deepcopy(self.manifest["overview"])
        )
        return {**result, "revision": self.revision, "can_save": False}

    def dispatch(self, request, **kwargs):
        if request.get("revision") != self.revision:
            raise ArgumentError("The indexed reading changed.")
        if request.get("name") in {"save", "reopen"}:
            raise ArgumentError("The indexed prototype is read-only.")
        candidate = (
            self.session.fork()
            if self.session
            else _admit_card(self.reader, self.manifest, self.output)
        )
        candidate.dispatch({**request, "revision": candidate.revision}, **kwargs)
        self.session = candidate
        self.revision = candidate.revision
        return self.panel()


class _IndexedDeck(DeckExplorer):
    def _open(self, position, origin):
        key = self._inputs[position]
        if key not in self._readers:
            root = self._index.card(self._blocks[key])
            access = root.explorer.access
            _require(
                access._focal_key == key and tuple(access._inputs) == self._inputs,
                "Indexed Card belongs to another Deck occurrence pool.",
            )
            self._readers = {key: root.explorer}
            self._saved_overviews = {key: root}
        return super()._open(position, origin)


def _read_index(source, index):
    index = Path(index).resolve()
    try:
        with _receipt(index).open("rb") as stream:
            raw = stream.read(4097)
        _require(len(raw) <= 4096, "Invalid workspace index receipt size.")
        receipt = json.loads(raw, object_pairs_hook=_unique)
        _require(receipt["format"] == FORMAT, "Unsupported workspace index revision.")
        identity, _ = _identity(source)
        _require(
            receipt["source"] == identity,
            "The original workspace changed. Rebuild its index.",
        )
        reader = _Index(index)
        return reader, reader.fetch(receipt["manifest"])
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as error:
        raise StorageError("Cannot open the derived workspace index.") from error


def check_index(source, index):
    """Visit every indexed native packet with its complete historical verifier."""
    reader, manifest = _read_index(source, index)
    for address in dict.fromkeys(
        (*manifest.get("members", {}).values(), *manifest.get("cards", {}).values())
    ):
        reader.card(address)


def open_index(source, index, output):
    """Open one local indexed reading against its separately retained receipt."""
    reader, manifest = _read_index(source, index)
    try:
        if manifest["kind"] == "card":
            session = (
                _DeferredOverview(reader, manifest, output)
                if "overview" in manifest
                else _admit_card(reader, manifest, output)
            )
        else:
            owner = object.__new__(_IndexedDeck)
            deck = manifest["deck"]
            owner._initialize_capture(
                deck["metadata"],
                {
                    key: _Capture({"meta": meta}, snapshot, pin)
                    for key, (pin, snapshot, meta) in manifest["captures"].items()
                },
                deck["inputs"],
            )
            owner.mode = "saved"
            owner._index, owner._blocks = reader, manifest["members"]
            _require(
                owner._capture_ref == deck["capture_ref"],
                "Indexed Deck capture changed.",
            )
            session = _DeckSession._from_view(_restore_views(owner, deck), output)
            if "entry_sources" in manifest:
                _restore_deck_sources(
                    session, manifest["entry_position"], manifest["entry_sources"]
                )
            elif "entry_position" in manifest:
                position = manifest["entry_position"]
                session.card_session = _admit_card(reader, manifest, output)
                member = session.current.items()[
                    session.current._positions.index(position)
                ]
                # Following a related Card can change the current focal Card
                # while the original Deck occurrence keeps its own context.
                from sabueso.core.deck_exploration import DeckCardContext

                session.visit = DeckCardContext(
                    SimpleNamespace(context=manifest["entry_context"]),
                    member.member_ref,
                    session.current,
                )
                session.entry_position = position
        session.read_only = True
        session.reader = reader
        return session
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        RecursionError,
    ) as error:
        raise StorageError("Cannot open the derived workspace index.") from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("index", type=Path)
    parser.add_argument(
        "--check", action="store_true", help="Verify all indexed native packets"
    )
    args = parser.parse_args()
    if args.check:
        check_index(args.source, args.index)
    else:
        build_index(args.source, args.index)


if __name__ == "__main__":
    main()
