"""Own the development MolSysSketcher stdio job for retained ligand drawings."""

from __future__ import annotations

import asyncio
import hashlib
import json
import math
import os
import re
import secrets
import stat
import sys
from contextlib import suppress
from dataclasses import dataclass, field
from pathlib import Path
from tempfile import TemporaryDirectory

from sabueso.core.errors import ArgumentError

WORKER_SHA256 = "3c57a3bb795cb5f0024b411efc884a80ee32d1969752040d4ec59be78b8774d3"
ARCHIVE_LIMIT = 128 * 1024
RESULT_LIMIT = 512 * 1024
DEADLINE_SECONDS = 15


def _archive_bytes(path, *, limit=ARCHIVE_LIMIT):
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            return None
        return stream.read(limit + 1)


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _same_document(actual, expected):
    if isinstance(expected, dict):
        return (
            isinstance(actual, dict)
            and actual.keys() == expected.keys()
            and all(
                _same_document(actual[key], value) for key, value in expected.items()
            )
        )
    if isinstance(expected, list):
        return (
            isinstance(actual, list)
            and len(actual) == len(expected)
            and all(
                _same_document(left, right) for left, right in zip(actual, expected)
            )
        )
    # The packed JavaScript document and Python worker share JSON numbers.
    if type(expected) in (int, float):
        return type(actual) in (int, float) and actual == expected
    return type(actual) is type(expected) and actual == expected


def _reply_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON member in preparation reply")
    return result


def _reply_number(text):
    value = float(text)
    if not math.isfinite(value):
        raise ValueError("Non-finite JSON number in preparation reply")
    return value


async def _receive(process, payload):
    process.stdin.write(payload)
    process.stdin.close()
    try:
        await process.stdout.readexactly(RESULT_LIMIT + 1)
    except asyncio.IncompleteReadError as error:
        body = json.loads(
            error.partial.decode("utf-8"),
            object_pairs_hook=_reply_object,
            parse_float=_reply_number,
            parse_constant=_reply_number,
        )
        return await process.wait(), body
    raise ValueError("Oversized drawing preparation result")


@dataclass(frozen=True)
class _FirstDrawing:
    provider: dict

    def matches(self, body, request):
        document = body.get("document")
        return (
            set(body) == {"kind", "schemaVersion", "document", "exports"}
            and isinstance(document, dict)
            and document.get("id") == request["documentId"]
            and _same_document(document.get("original"), request["original"])
            and _same_document(document.get("context"), request["context"])
            and _same_document(document.get("provider"), self.provider)
        )


@dataclass
class _Job:
    ref: str
    reading_revision: tuple[str, str]
    cancelled: asyncio.Event = field(default_factory=asyncio.Event)
    state: str = "running"
    code: str | None = None
    message: str | None = None
    document: dict | None = None
    result: dict | None = None

    def discard(self):
        self.cancelled.set()
        if self.state != "running":
            self.state = "cancelled"
            self.document = self.result = self.code = self.message = None

    def descriptor(self):
        descriptor = {
            "job_ref": self.ref,
            "state": self.state,
            "cancel_requested": self.state == "running" and self.cancelled.is_set(),
            "code": self.code,
            "message": self.message,
            "document": self.document,
        }
        if self.result is not None:
            descriptor["result"] = self.result
        return descriptor

    def fail(self, code, message):
        self.state = "failed"
        self.code, self.message = code, message


class _SketcherPreparation:
    def __init__(self, archive, current_revision):
        self.current_revision = current_revision
        self.loop = asyncio.get_running_loop()
        self.task = self.job = self.directory = self.worker = None
        self.error = None
        self.closed = False
        try:
            raw = _archive_bytes(archive)
        except OSError:
            self.error = "The MolSysSketcher preparation worker is unavailable."
            return
        if raw is None or hashlib.sha256(raw).hexdigest() != WORKER_SHA256:
            self.error = "Choose the verified MolSysSketcher preparation worker."
            return
        try:
            self.directory = TemporaryDirectory(prefix="sabueso-sketcher-preparation-")
            self.worker = Path(self.directory.name) / "preparer.pyz"
            self.worker.write_bytes(raw)
        except OSError:
            self.error = (
                "Sabueso could not stage the MolSysSketcher preparation worker."
            )

    def start(self, request, expected):
        if self.closed or self.error:
            raise ArgumentError(self.error or "Drawing preparation is closing.")
        if self.task is not None and not self.task.done():
            raise ArgumentError("The previous drawing preparation is still finishing.")
        payload = _canonical(request).encode("utf-8")
        job = self.job = _Job(secrets.token_hex(16), self.current_revision())
        self.task = self.loop.create_task(self._run(job, payload, request, expected))
        descriptor = job.descriptor()
        if isinstance(expected, _FirstDrawing):
            descriptor["request"] = request
        return descriptor

    def _current(self, ref):
        self._discard_stale()
        if self.job is None or self.job.ref != ref:
            raise ArgumentError("That drawing preparation is no longer current.")
        return self.job

    def status(self, ref):
        return self._current(ref).descriptor()

    def cancel(self, ref):
        job = self._current(ref)
        job.discard()
        return job.descriptor()

    def reading_changed(self):
        # The reading service also updates sessions in its single worker thread.
        self.loop.call_soon_threadsafe(self._discard_stale)

    def _discard_stale(self):
        if self.job and self.job.reading_revision != self.current_revision():
            self.job.discard()

    async def close(self):
        if self.closed:
            return
        self.closed = True
        try:
            if self.job:
                self.job.discard()
                await self.task
        finally:
            if self.directory:
                self.directory.cleanup()

    async def _invoke(self, job, payload):
        process = await asyncio.create_subprocess_exec(
            sys.executable,
            "-I",
            "-B",
            str(self.worker),
            "--stdio",
            cwd=self.worker.parent,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        result = asyncio.create_task(_receive(process, payload))
        cancel = asyncio.create_task(job.cancelled.wait())
        try:
            done, _ = await asyncio.wait(
                (result, cancel),
                timeout=DEADLINE_SECONDS,
                return_when=asyncio.FIRST_COMPLETED,
            )
            if cancel in done:
                return None
            if result not in done:
                raise TimeoutError
            return result.result()
        finally:
            cancel.cancel()
            result.cancel()
            process.stdin.close()
            if process.returncode is None:
                with suppress(ProcessLookupError):
                    process.kill()
            await asyncio.gather(result, cancel, return_exceptions=True)
            # Drain the owned pipe after killing the child before releasing its slot.
            await process.stdout.read()
            await process.wait()

    async def _run(self, job, payload, request, expected):
        try:
            reply = None if job.cancelled.is_set() else await self._invoke(job, payload)
            self._discard_stale()
            if reply is None or job.cancelled.is_set():
                job.state = "cancelled"
                return
            status, body = reply
            if not isinstance(body, dict):
                raise ValueError("Unexpected preparation response")
            code = body.get("code")
            if (
                status == 2
                and set(body) == {"status", "code"}
                and body["status"] == "failed"
                and isinstance(code, str)
                and re.fullmatch(r"MSS-RDKIT-[A-Z-]{1,32}", code)
            ):
                job.fail(code, "MolSysSketcher could not prepare the retained drawing.")
            elif (
                status == 0
                and body.get("kind") == "molecular-preparation-result"
                and type(body.get("schemaVersion")) is int
                and body["schemaVersion"] == 1
            ):
                if isinstance(expected, _FirstDrawing):
                    if not expected.matches(body, request):
                        raise ValueError(
                            "The preparation reply does not match the retained request"
                        )
                    job.result = body
                elif _same_document(body.get("document"), expected):
                    job.document = body["document"]
                else:
                    raise ValueError(
                        "The prepared document does not match the admitted drawing"
                    )
                job.state = "ready"
            else:
                raise ValueError(
                    "The prepared document does not match the admitted drawing"
                )
        except TimeoutError:
            job.fail("timeout", "MolSysSketcher did not finish the drawing in time.")
        except (OSError, ValueError, RecursionError):
            job.fail("worker_failed", "Sabueso could not verify the prepared drawing.")
        finally:
            if (
                job.cancelled.is_set()
                or job.reading_revision != self.current_revision()
            ):
                job.state = "cancelled"
                job.document = job.result = job.message = job.code = None
