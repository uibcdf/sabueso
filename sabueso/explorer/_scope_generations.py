"""Publication and leases for the explorer's private, disposable cache."""

import json
import os
import re
import shutil
import sqlite3
from contextlib import closing, contextmanager
from weakref import finalize

from sabueso.core.card_exploration_storage import _unique
from sabueso.core.errors import StorageError

_GENERATION = re.compile(r"([0-9a-f]{64}-([0-9a-f]{64}))-[0-9a-f]{24}")
_FILES = {"scope.sqlite", "lease.sqlite"}


def _private(path, *, create=False):
    if create:
        path.mkdir(mode=0o700, exist_ok=True)
    stat = path.lstat()
    if (
        path.is_symlink()
        or not path.is_dir()
        or (os.name == "posix" and (stat.st_uid != os.getuid() or stat.st_mode & 0o077))
    ):
        raise StorageError("The workspace cache directory must be private.")


def _file(path):
    if path.is_symlink() or not path.is_file():
        raise StorageError("The workspace cache file is unavailable.")
    return path


@contextmanager
def _lock(path, *, timeout=0):
    if path.is_symlink() or path.exists() and not path.is_file():
        raise StorageError("Invalid workspace cache lock path.")
    with closing(sqlite3.connect(path, timeout=timeout, isolation_level=None)) as db:
        db.execute("BEGIN IMMEDIATE")
        yield


def _connect_lease(path, mode):
    return sqlite3.connect(
        _file(path / "lease.sqlite").as_uri() + "?mode=" + mode,
        uri=True,
        timeout=0,
        isolation_level=None,
        check_same_thread=False,
    )


def _check_lease(db, name):
    if db.execute("SELECT name FROM cache_generation").fetchall() != [(name,)]:
        raise StorageError("Unexpected local cache generation.")


class GenerationLease:
    def __init__(self, path):
        db = _connect_lease(path, "ro")
        try:
            db.execute("BEGIN")
            _check_lease(db, path.name)
        except BaseException:
            db.close()
            raise
        self.path = path
        self.close = finalize(self, db.close)


class ScopeGenerations:
    def __init__(self, output):
        self.root = output.absolute() / ".sabueso-reader-cache"
        self.directory = self.root / "managed"

    def validate(self, *, create=False):
        if create:
            self.root.parent.mkdir(parents=True, exist_ok=True)
        _private(self.root, create=create)
        _private(self.directory, create=create)

    def writer(self):
        return _lock(self.directory / ".writer.sqlite")

    def catalog(self):
        return _lock(self.directory / ".catalog.sqlite", timeout=0.05)

    def head(self, key):
        return self.directory / (key + ".json")

    def receipt(self, key):
        try:
            with _file(self.head(key)).open("rb") as stream:
                data = stream.read(4097)
            if len(data) > 4096:
                return None
            value = json.loads(data, object_pairs_hook=_unique)
            generation = _GENERATION.fullmatch(value["generation"])
            if generation and generation.group(1) == key and value["identity"] == key:
                return value
        except (OSError, StorageError, ValueError, TypeError, KeyError, RecursionError):
            pass
        return None

    def generation(self, receipt):
        path = self.directory / receipt["generation"]
        _private(path)
        return path

    def acquire(self, key):
        self.validate()
        with self.catalog():
            receipt = self.receipt(key)
            if receipt is None:
                return None
            return receipt, GenerationLease(self.generation(receipt))

    def prepare(self, path, name):
        _private(path, create=True)
        lease = path / "lease.sqlite"
        with closing(sqlite3.connect(lease)) as db, db:
            db.execute("PRAGMA journal_mode=DELETE")
            db.execute("CREATE TABLE cache_generation (name TEXT PRIMARY KEY)")
            db.execute("INSERT INTO cache_generation VALUES (?)", (name,))
        return lease.stat().st_size

    def forget(self, key):
        head = self.head(key)
        if head.is_symlink():
            raise StorageError("Invalid workspace cache receipt path.")
        head.unlink(missing_ok=True)

    def _retire(self, path, key, is_head):
        _private(path)
        if any(
            entry.name not in _FILES or entry.is_symlink() for entry in path.iterdir()
        ):
            return
        with closing(_connect_lease(path, "rw")) as db:
            db.execute("BEGIN EXCLUSIVE")
            _check_lease(db, path.name)
            if is_head:
                self.forget(key)
        # The caller holds the catalog lock. No new session can lease this
        # generation between the exclusive check and removal.
        (path / "scope.sqlite").unlink(missing_ok=True)
        (path / "lease.sqlite").unlink()
        path.rmdir()

    def remaining(self, revision, budget):
        for path in self.directory.iterdir():
            match = _GENERATION.fullmatch(path.name)
            if not match:
                continue
            key, generation_revision = match.groups()
            receipt = self.receipt(key)
            is_head = receipt is not None and receipt["generation"] == path.name
            if is_head and generation_revision == revision:
                continue
            try:
                self._retire(path, key, is_head)
            except (OSError, StorageError, sqlite3.Error):
                continue
        for path in self.directory.iterdir():
            if not _GENERATION.fullmatch(path.name):
                continue
            _private(path)
            for member in path.iterdir():
                if member.name in _FILES:
                    budget -= _file(member).stat().st_size
        return budget

    @contextmanager
    def staging(self):
        # The caller holds the writer lock, including through publication.
        path = self.directory / ".staging"
        self._discard_staging(path)
        _private(path, create=True)
        try:
            yield path
        finally:
            self._discard_staging(path)

    @staticmethod
    def _discard_staging(path):
        if not (path.exists() or path.is_symlink()):
            return
        _private(path)
        for entry in path.iterdir():
            if entry.name == "receipt.json":
                _file(entry)
            elif entry.name == "generation":
                _private(entry)
                for file in entry.iterdir():
                    if file.name not in _FILES | {
                        "scope.sqlite-journal",
                        "lease.sqlite-journal",
                    }:
                        raise StorageError("Unexpected file in cache preparation.")
                    _file(file)
            else:
                raise StorageError("Unexpected path in cache preparation.")
        shutil.rmtree(path)
