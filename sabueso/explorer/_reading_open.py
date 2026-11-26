"""One cancellable verification lane for original files selected in the explorer."""

import asyncio
import secrets
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from threading import Event

from sabueso.core.errors import ArgumentError


class _DiscardReading(Exception):
    """Stop at an admission boundary after the user discards the open."""


@dataclass
class _Opening:
    revisions: tuple
    ref: str = field(default_factory=lambda: secrets.token_hex(16))
    cancel: Event = field(default_factory=Event)
    phase: str = "decoding"
    worker: asyncio.Future | None = None


class _ReadingOpen:
    def __init__(self, prepare):
        self.prepare = prepare
        self.job = None
        self.executor = ThreadPoolExecutor(
            max_workers=1, thread_name_prefix="sabueso-open"
        )

    def require_slot(self):
        if self.job is not None and not self.job.worker.done():
            raise ArgumentError(
                "Wait for the current verification worker to finish before opening another reading."
            )

    def start(self, original, revisions):
        self.require_slot()
        loop = asyncio.get_running_loop()
        job = self.job = _Opening(revisions)

        def progress(phase):
            if job.cancel.is_set():
                raise _DiscardReading
            loop.call_soon_threadsafe(setattr, job, "phase", phase)

        def prepare():
            return self.prepare(original, progress=progress)

        def retired(worker):
            if not worker.cancelled():
                worker.exception()
            if self.job is job and job.cancel.is_set():
                self.job = None

        job.worker = loop.run_in_executor(self.executor, prepare)
        job.worker.add_done_callback(retired)
        return self.descriptor()

    def descriptor(self):
        job = self.job
        if job is None:
            return None
        return {
            "ref": job.ref,
            "state": "discarded"
            if job.cancel.is_set()
            else "finished"
            if job.worker.done()
            else "working",
            "phase": job.phase,
        }

    def _current(self, ref):
        job = self.job
        if job is None or job.ref != ref or job.cancel.is_set():
            raise ArgumentError("That reading opening is no longer current.")
        return job

    def discard(self, ref):
        job = self._current(ref)
        job.cancel.set()
        if job.worker.done():
            self.job = None

    def finish(self, ref, revisions):
        job = self._current(ref)
        if not job.worker.done():
            raise ArgumentError("The original reading is still being verified.")
        self.job = None
        if job.revisions != revisions:
            raise ArgumentError(
                "Your reading changed during verification. Select the file again to replace it."
            )
        return job.worker.result()

    async def close(self):
        job = self.job
        if job is not None:
            job.cancel.set()
            await asyncio.gather(job.worker, return_exceptions=True)
            self.job = None
        self.executor.shutdown()
