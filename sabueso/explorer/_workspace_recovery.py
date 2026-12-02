"""Opt-in, private recovery of a verified explorer workspace."""

import asyncio
import re
import sqlite3
import stat
from pathlib import Path
from time import monotonic

from sabueso.core.errors import ArgumentError, StorageError

from ._scope_generations import _lock, _private
from ._workspace_save import _BackgroundSave, _SaveCancelled, _SaveCapture

POLL_SECONDS = 0.5
IDLE_SECONDS = 2
CLEAN_CLOSE = b"C"
_TEMPORARY = re.compile(r"\.sabueso-workspace-[a-z0-9_]{8}\Z")


def _regular(path):
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return False
    if not stat.S_ISREG(mode):
        raise StorageError("A recovery file is not a regular owned file.")
    return True


class _WorkspaceRecovery:
    def __init__(self, output):
        self.directory = Path(output) / ".sabueso-recovery"
        self.checkpoint = self.directory / "checkpoint.json.gz"
        self.staged = self.directory / "pending.json.gz"
        self.offered = False
        self.revision = None
        self.error = None
        self._lease = None
        self._identity = None
        self._task = None
        self._job = None
        self._stopping = False

    def open(self):
        try:
            self.directory.parent.mkdir(parents=True, exist_ok=True)
            _private(self.directory, create=True)
            info = self.directory.lstat()
            self._identity = info.st_dev, info.st_ino
            marker = self.directory / "workspace-recovery-v1"
            if not (marker.exists() or marker.is_symlink()):
                if any(self.directory.iterdir()) and not marker.exists():
                    raise StorageError(
                        "The recovery directory has no ownership marker."
                    )
                marker.mkdir(mode=0o700, exist_ok=True)
            _private(marker)
            lock = self.directory / "lease.sqlite"
            _regular(lock)
            _regular(self.directory / "lease.sqlite-journal")
            lease = _lock(lock)
            lease.__enter__()
            self._lease = lease
            self.offered = _regular(self.checkpoint)
            self._discard_staging()
        except (OSError, sqlite3.Error, StorageError) as error:
            self.release()
            self.offered = False
            self.error = str(error)

    def _discard_staging(self):
        for path in self.directory.iterdir():
            if (path == self.staged or _TEMPORARY.fullmatch(path.name)) and _regular(
                path
            ):
                path.unlink()

    def _check_directory(self):
        _private(self.directory)
        info = self.directory.lstat()
        if (info.st_dev, info.st_ino) != self._identity:
            raise StorageError("The workspace recovery directory changed.")

    def start(self, service):
        if self._lease is not None:
            self._task = asyncio.create_task(self._run(service))

    def descriptor(self, revision):
        if self._lease is None:
            state = "unavailable"
        elif self.offered:
            state = "offered"
        elif self._job is not None:
            state = "writing"
        elif self.revision == revision:
            state = "ready"
        elif self.revision is not None:
            state = "earlier"
        else:
            state = "idle"
        return {"status": state, "error": self.error}

    def require_offer(self):
        if not self.offered:
            raise ArgumentError("There is no previous recovery checkpoint to open.")
        try:
            self._check_directory()
            if not _regular(self.checkpoint):
                raise StorageError("The recovery checkpoint is missing.")
        except OSError as error:
            raise StorageError(
                f"Cannot access the recovery checkpoint. {error}"
            ) from error
        return self.checkpoint

    def adopted(self, revision):
        self.offered = False
        self.revision = revision
        self.error = None

    def discard_offer(self):
        try:
            self.require_offer().unlink()
        except OSError as error:
            raise StorageError(
                f"Cannot discard the recovery checkpoint. {error}"
            ) from error
        self.offered = False
        self.error = None

    def retire_current(self):
        """An unresolved checkpoint from a previous run belongs to the user."""
        if self._lease is None or self.offered:
            return
        self.cancel()
        try:
            self._check_directory()
            if _regular(self.checkpoint):
                self.checkpoint.unlink()
            self.revision = None
            self.error = None
        except (OSError, StorageError) as error:
            self.error = f"Cannot retire the earlier recovery checkpoint. {error}"

    def cancel(self):
        if self._job is not None:
            self._job.cancel()

    async def stop(self):
        self._stopping = True
        self.cancel()
        if self._task is not None:
            await self._task

    def release(self):
        if self._lease is not None:
            lease, self._lease = self._lease, None
            lease.__exit__(None, None, None)

    async def _run(self, service):
        seen = None
        since = 0
        attempted = None
        while not self._stopping:
            await asyncio.sleep(POLL_SECONDS)
            async with service.lock:
                if self._stopping or self.offered:
                    continue
                revision = service._workspace_revision
                navigation = service._indexed_pending
                if revision != seen:
                    seen, since = revision, monotonic()
                if (
                    revision == attempted
                    or revision == self.revision
                    or monotonic() - since < IDLE_SECONDS
                    or service._background_save is not None
                    or service._save_phase is not None
                    or service.reading_open.descriptor() is not None
                    or navigation is not None
                    and not navigation[0].done()
                ):
                    continue
                state = service.workspace_state()
                if state["status"] != "unsaved" or not state["can_save"]:
                    continue
                attempted = revision
                job = self._job = _BackgroundSave(revision)
                try:
                    capture = await asyncio.to_thread(_SaveCapture.detach, service)
                except Exception as error:
                    self._job = None
                    self.error = f"Cannot prepare a recovery checkpoint. {error}"
                    continue
            await self._write(service, job, capture)

    async def _write(self, service, job, capture):
        try:
            self._check_directory()
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(
                service._save_executor, job.write, capture, self.staged, None, False
            )
            async with service.lock:
                if (
                    not self._stopping
                    and job.revision == service._workspace_revision
                    and job.revision != service._saved_workspace_revision
                ):
                    self._check_directory()
                    _regular(self.checkpoint)
                    self.staged.replace(self.checkpoint)
                    self.revision = job.revision
                    self.error = None
        except _SaveCancelled:
            pass
        except Exception as error:
            self.error = f"Cannot write a recovery checkpoint. {error}"
        finally:
            self._job = None
            try:
                self._check_directory()
                if _regular(self.staged):
                    self.staged.unlink()
            except (OSError, StorageError) as error:
                self.error = f"Cannot retire the incomplete checkpoint. {error}"
