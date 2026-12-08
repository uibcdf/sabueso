"""Read-only access and one-time indexing for a supplied BRENDA JSON release."""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import tarfile
import zlib
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from sabueso._private.argdigest import arg_digest
from sabueso.core.errors import ConnectorError, StorageError
from sabueso.core.snapshot import canonical_json, digest
from sabueso.core.source_acquisition import _terminal, acquisition, missing_fixture
from sabueso.mappings.brenda import SYNONYM_FORMAT, synonym_key, synonym_rows
from sabueso.tools.db._record import source_record

DOWNLOAD = "https://www.brenda-enzymes.org/download.php"
INDEX_ENV = "SABUESO_BRENDA_SYNONYM_INDEX"


def _read_release(path, expected_sha256):
    with Path(path).open("rb") as stream:
        archive_sha256 = hashlib.file_digest(stream, "sha256").hexdigest()
        if expected_sha256 is not None and archive_sha256 != expected_sha256:
            raise StorageError("The SHA-256 of the BRENDA input differs from the pin.")
        stream.seek(0)
        if str(path).endswith((".tar.gz", ".tgz")):
            with tarfile.open(fileobj=stream, mode="r:gz") as archive:
                member = archive.next()
                if (
                    member is None
                    or not member.isfile()
                    or not member.name.endswith(".json")
                ):
                    raise StorageError("Expected a BRENDA archive with one JSON file.")
                with archive.extractfile(member) as native:
                    release = json.load(native)
                if archive.next() is not None:
                    raise StorageError("Expected a BRENDA archive with one JSON file.")
        else:
            release = json.load(stream)
    return release, archive_sha256


@arg_digest()
def build_synonym_index(
    path, index_path, *, expected_sha256=None, skip_digestion=False
):
    """Index the synonyms in a supplied BRENDA 2.0.0 JSON release or its tar.gz.

    The archive is read directly. The index keeps the release and input SHA-256
    and is published atomically after all of its source rows have been read.
    """
    index = Path(index_path)
    if index.resolve() == Path(path).resolve():
        raise StorageError("Use a separate path for the BRENDA synonym index.")
    try:
        release, archive_sha256 = _read_release(path, expected_sha256)
        if (
            not isinstance(release, dict)
            or not re.fullmatch(r"20\d{2}\.[12]", str(release.get("release", "")))
            or release.get("version") != "2.0.0"
            or not isinstance(release.get("data"), dict)
        ):
            raise StorageError("Expected a versioned BRENDA 2.0.0 JSON release.")

        metadata = {
            "format": SYNONYM_FORMAT,
            "release": release["release"],
            "schema": release["version"],
            "input_sha256": archive_sha256,
            "download": DOWNLOAD,
        }
        with TemporaryDirectory(prefix="brenda-index-", dir=index.parent) as staging:
            staged = Path(staging) / "synonyms.sqlite"
            with closing(sqlite3.connect(staged)) as db, db:
                db.execute("CREATE TABLE metadata (record TEXT NOT NULL)")
                db.execute(
                    "CREATE TABLE synonyms (name TEXT NOT NULL, record BLOB NOT NULL)"
                )
                inserted = db.executemany(
                    "INSERT INTO synonyms VALUES (?, ?)",
                    (
                        (
                            synonym_key(row["synonym"]["value"]),
                            zlib.compress(canonical_json(row).encode("utf-8"), level=3),
                        )
                        for row in synonym_rows(release["data"])
                    ),
                )
                metadata["synonym_count"] = inserted.rowcount
                db.execute("CREATE INDEX names ON synonyms (name)")
                db.execute(
                    "INSERT INTO metadata VALUES (?)", (canonical_json(metadata),)
                )
            os.replace(staged, index)
        return metadata
    except (OSError, ValueError, sqlite3.Error, tarfile.TarError) as error:
        raise StorageError(f"Cannot build the BRENDA synonym index: {error}") from error


def _summarize(result, query, fixture, requests):
    if isinstance(result, Exception):
        return {"outcome": _terminal(result, fixture, requests)}
    rows = result["record"]
    return {
        "outcome": "received" if rows else "empty",
        "count": len(rows),
        "source_version": {"value": result["version"], "basis": "database_release"},
        "response_identity": {
            "basis": "indexed_BRENDA_synonym_rows",
            "hash": digest(canonical_json(rows)),
        },
        "snapshot_receipt": result["snapshot_receipt"],
        "truncated": False,
    }


class SnapshotBrendaSynonymClient:
    """Query one read-only BRENDA release index built with ``build_synonym_index``."""

    @arg_digest()
    def __init__(self, index_path, *, skip_digestion=False):
        self.index_path = Path(index_path).absolute()

    @acquisition("BRENDA", "synonyms", fixture=True, summarize=_summarize)
    def synonyms(self, name):
        try:
            with closing(
                sqlite3.connect(self.index_path.as_uri() + "?mode=ro", uri=True)
            ) as db:
                headers = db.execute("SELECT record FROM metadata").fetchmany(2)
                if len(headers) != 1:
                    raise ConnectorError("Expected one BRENDA synonym index manifest.")
                metadata = json.loads(headers[0][0])
                if (
                    not isinstance(metadata, dict)
                    or metadata.get("format") != SYNONYM_FORMAT
                ):
                    raise ConnectorError("Unsupported BRENDA synonym index format.")
                rows = [
                    json.loads(zlib.decompress(row))
                    for (row,) in db.execute(
                        "SELECT record FROM synonyms WHERE name = ? ORDER BY rowid",
                        (synonym_key(name),),
                    )
                ]
        except sqlite3.Error as error:
            if not self.index_path.is_file():
                raise missing_fixture(
                    "The BRENDA synonym index is unavailable."
                ) from error
            raise ConnectorError(
                f"Cannot read the BRENDA synonym index: {error}"
            ) from error
        except (OSError, TypeError, ValueError, zlib.error) as error:
            raise ConnectorError(
                f"Cannot read the BRENDA synonym index: {error}"
            ) from error
        result = source_record(
            "BRENDA",
            "synonyms",
            {"name": name},
            None,
            metadata.get("release"),
            rows,
            truncated=False,
        )
        result["snapshot_receipt"] = metadata
        return result


def configured_synonym_client():
    index = os.environ.get(INDEX_ENV)
    return SnapshotBrendaSynonymClient(index) if index else None
