"""Persistence helpers for Deck objects.

A deck is its cards plus its ``meta``: the traces that make it interpretable, such as a
resolution decision (``ambiguity_deck``) or per-source outcomes and unanchored records
(``ligand_deck``). Both are persisted (uibcdf/sabueso#26):

- JSONL: the first line is a header ``{"sabueso_deck": {"format": 1, "meta": {...}}}``,
  followed by one card per line. Files without a header still load, with empty meta.
- SQLite: the cards of a deck fill one table, and its meta is a row of ``deck_meta``
  keyed by that table. Saving a deck into a table replaces what the table held, so the
  table and its meta always describe the same deck.

``load_deck_*`` return a Deck; ``read_deck_*`` return ``(meta, cards)``. Every card is
verified on the way in (#32); unverified payloads never leave this module.
"""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any, Dict, List, Tuple

from sabueso._private.argdigest import arg_digest
from sabueso._private.argdigest.argument.table import digest_table
from sabueso.core.errors import StorageError

DECK_HEADER = "sabueso_deck"
DECK_FORMAT = 1
TYPED_DECK_FORMAT = 2
META_TABLE = "deck_meta"  # reserved in the table digester


def _deck_format(meta):
    from sabueso.core.deck import ENTITY_INVENTORY_KIND

    if (
        meta.get("kind") == ENTITY_INVENTORY_KIND
        or meta.get("molecular_membership") is True
    ):
        return TYPED_DECK_FORMAT
    return DECK_FORMAT


def _check_format(version, meta, location):
    if type(version) is not int or version != _deck_format(meta):
        raise StorageError(f"Unsupported Deck {location} format for these metadata.")


def _unwrap_value(node: Any) -> Any:
    if isinstance(node, dict) and "value" in node:
        return node["value"]
    return node


def save_deck_jsonl(deck: Any, path: str | Path) -> None:
    """Save a Deck to JSONL: a header line with the deck meta, then one card per line."""
    _save_deck_jsonl(deck, path, replace=True)


def _save_deck_jsonl(deck, path, *, replace):
    """Publish a complete file, with exclusive creation for reading transfers."""
    out = Path(path)
    deck.validate_entity_inventory()
    header = {DECK_HEADER: {"format": _deck_format(deck.meta), "meta": deck.meta}}
    staged = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=out.parent, delete=False
        ) as f:
            staged = Path(f.name)
            f.write(json.dumps(header) + "\n")
            for card in deck.cards:
                f.write(json.dumps(card.to_dict()) + "\n")
        if replace:
            os.replace(staged, out)
        else:
            try:
                os.link(staged, out)
            except FileExistsError as exc:
                raise StorageError(
                    "Choose a new destination for this reading."
                ) from exc
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)


def read_deck_jsonl(path: str | Path) -> Tuple[Dict[str, Any], List[Any]]:
    """``(meta, cards)`` from a JSONL deck; every card is verified (#32)."""
    from sabueso.core.card import Card

    meta, payloads = _read_deck_jsonl(path)
    return meta, [Card.from_dict(data) for data in payloads]


def _read_deck_jsonl(path: str | Path) -> Tuple[Dict[str, Any], List[dict]]:
    """``(meta, payloads)``, unverified; meta is empty without a header."""
    meta: Dict[str, Any] = {}
    cards: List[dict] = []
    header_seen = False
    with Path(path).open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            data = json.loads(line)
            if not isinstance(data, dict):
                raise StorageError("A Deck JSONL record must be an object.")
            if DECK_HEADER in data:
                if set(data) != {DECK_HEADER}:
                    raise StorageError("A Deck header cannot also contain a member.")
                if header_seen or cards:
                    raise StorageError(
                        "A Deck header must appear once before its members."
                    )
                header_seen = True
                envelope = data[DECK_HEADER]
                if not isinstance(envelope, dict):
                    raise StorageError("Unsupported Deck envelope format.")
                meta = envelope.get("meta", {})
                if not isinstance(meta, dict):
                    raise StorageError("Deck metadata must be an object.")
                _check_format(envelope.get("format"), meta, "envelope")
                continue
            cards.append(data)
    return meta, cards


def load_deck_jsonl(path: str | Path) -> Any:
    """Load a JSONL deck, with its meta; every card is verified (#32)."""
    from sabueso.core.deck import Deck

    return Deck.from_jsonl(str(path))


@arg_digest()
def save_deck_sqlite(
    deck: Any,
    path: str | Path,
    table: str = "cards",
    id_field: str | None = None,
    skip_digestion: bool = False,
) -> None:
    """Save a Deck into a SQLite table (one row per card) and its meta into ``deck_meta``.

    The table's previous rows are replaced: a table holds one deck.
    """
    out = Path(path)
    deck.validate_entity_inventory()
    out.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(out)) as conn, conn:
        cur = conn.cursor()
        cur.execute(
            f"CREATE TABLE IF NOT EXISTS {table} ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "card_id TEXT, "
            "card_json TEXT NOT NULL)"
        )
        cur.execute(
            f"CREATE TABLE IF NOT EXISTS {META_TABLE} ("
            "deck_table TEXT PRIMARY KEY, "
            "format INTEGER NOT NULL, "
            "meta_json TEXT NOT NULL)"
        )
        cur.execute(f"DELETE FROM {table}")
        for card in deck.cards:
            card_json = json.dumps(card.to_dict())
            card_id = card.meta.get("card_id")
            if id_field:
                node = card.get(id_field)
                card_id = _unwrap_value(node)
            cur.execute(
                f"INSERT INTO {table} (card_id, card_json) VALUES (?, ?)",
                (card_id, card_json),
            )
        cur.execute(
            f"INSERT OR REPLACE INTO {META_TABLE} (deck_table, format, meta_json) "
            "VALUES (?, ?, ?)",
            (table, _deck_format(deck.meta), json.dumps(deck.meta)),
        )
        conn.commit()


@arg_digest()
def read_deck_sqlite(
    path: str | Path, table: str = "cards", skip_digestion: bool = False
) -> Tuple[Dict[str, Any], List[Any]]:
    """``(meta, cards)`` of the deck stored in ``table``; every card is verified (#32)."""
    from sabueso.core.card import Card

    meta, payloads = _read_deck_sqlite(path, table)
    return meta, [Card.from_dict(data) for data in payloads]


def _read_deck_sqlite(
    path: str | Path, table: str = "cards"
) -> Tuple[Dict[str, Any], List[dict]]:
    """``(meta, payloads)`` of the deck stored in ``table``, unverified.

    Reached from ``Deck.from_sqlite``, a classmethod ArgDigest does not wrap, so the
    table name is digested here as well: it is interpolated into SQL.
    """
    table = digest_table(table, caller="sabueso.core.deck.Deck.from_sqlite")
    with closing(sqlite3.connect(Path(path))) as conn, conn:
        cur = conn.cursor()
        cur.execute(f"SELECT card_json FROM {table} ORDER BY id ASC")
        cards = [json.loads(r[0]) for r in cur.fetchall()]
        cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
            (META_TABLE,),
        )
        meta: Dict[str, Any] = {}
        if cur.fetchone():
            cur.execute(
                f"SELECT format, meta_json FROM {META_TABLE} WHERE deck_table=?",
                (table,),
            )
            row = cur.fetchone()
            if row:
                meta = json.loads(row[1])
                if not isinstance(meta, dict):
                    raise StorageError("Deck metadata must be an object.")
                _check_format(row[0], meta, "SQLite metadata")
    return meta, cards


@arg_digest()
def load_deck_sqlite(
    path: str | Path, table: str = "cards", skip_digestion: bool = False
) -> Any:
    """Load the deck stored in ``table``, with its meta; every card is verified (#32)."""
    from sabueso.core.deck import Deck

    return Deck.from_sqlite(str(path), table=table)
