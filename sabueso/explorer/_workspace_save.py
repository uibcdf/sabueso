"""Detach a workspace position for an independent, cancellable save."""

import secrets
from copy import deepcopy
from dataclasses import dataclass, replace
from pathlib import Path
from threading import Lock

from ._reference import independent_readings
from ._workspace_scope import _ScopedReading, _ScopedSaveSource


class _SaveCancelled(Exception):
    """The user cancelled before publication could start."""


@dataclass(frozen=True)
class _ResolutionCapture:
    report: dict
    choices: dict

    def panel(self):
        return self.report


@dataclass(frozen=True)
class _SaveCapture:
    session: object
    resolution: _ResolutionCapture | None
    resolution_history: tuple
    output_directory: Path

    @classmethod
    def detach(cls, service):
        contexts = ((service.session, service.resolution), *service.resolution_history)
        sources, native = [], []
        for session, _ in contexts:
            if isinstance(session, _ScopedReading) and session.original is not None:
                sources.append(session.save_source())
                native.append(None)
            else:
                sources.append(None)
                native.append(
                    session.reading if isinstance(session, _ScopedReading) else session
                )
        detached = []
        for source, copy, (session, resolution) in zip(
            sources, independent_readings(tuple(native)), contexts, strict=True
        ):
            if copy is not None and isinstance(session, _ScopedReading):
                copy.read_only = False
            report = (
                _ResolutionCapture(
                    deepcopy(resolution.panel()), deepcopy(resolution.choices)
                )
                if resolution is not None
                else None
            )
            detached.append((source if source is not None else copy, report))
        (session, resolution), *history = detached
        return cls(session, resolution, tuple(history), service.output_directory)

    def receive(self, check):
        sessions = (self.session, *(source for source, _ in self.resolution_history))
        scoped = sum(isinstance(session, _ScopedSaveSource) for session in sessions)
        originals = {} if scoped > 1 else None

        def receive(source):
            check()
            return (
                source.receive(originals=originals)
                if isinstance(source, _ScopedSaveSource)
                else source
            )

        return type(self)(
            receive(self.session),
            self.resolution,
            tuple(
                (receive(source), resolution)
                for source, resolution in self.resolution_history
            ),
            self.output_directory,
        )


class _BackgroundSave:
    def __init__(self, revision):
        self.ref = secrets.token_hex(16)
        self.revision = revision
        self.task = None
        self._lock = Lock()
        self._phase = "preparing"
        self._cancelled = False
        self._publishing = False

    def progress(self):
        with self._lock:
            return {
                "phase": "cancelling" if self._cancelled else self._phase,
                "cancel_ref": None if self._cancelled or self._publishing else self.ref,
            }

    def cancel(self):
        with self._lock:
            if self._publishing:
                return False
            self._cancelled = True
            return True

    def _check(self):
        if self._cancelled:
            raise _SaveCancelled

    def _progress(self, phase):
        with self._lock:
            self._check()
            self._phase = phase

    def _before_publish(self):
        with self._lock:
            self._check()
            self._publishing = True

    def write(self, capture, path, scope_cache, retain_for_reopen=True):
        from ._workspace import (
            _prepare_scoped_query_workspace,
            _prepare_scoped_workspace,
            save_workspace,
        )

        source = capture.session
        self._progress("preparing")
        prepared = _prepare_scoped_query_workspace(capture, self._progress)
        complete = None
        verified_decks = None
        if (
            isinstance(source, _ScopedSaveSource)
            and (not source.journal or source.inside_card)
            and source.proof is not None
            and source.lease is not None
            and source.lease.close.alive
            and source.history_index is None
            and capture.resolution is None
            and not capture.resolution_history
        ):
            prepared, complete = _prepare_scoped_workspace(
                source.original,
                source.proof[1],
                source.identity,
                source.journal,
                source.output_directory,
                self._progress,
            )
            if source.source_detail:
                verified_decks = {}
        if complete is not None:
            self._progress("preparing")
            capture = replace(capture, session=complete)
        elif prepared is None:
            capture = capture.receive(lambda: self._progress("preparing"))
        return save_workspace(
            capture,
            path,
            _retain_for_reopen=retain_for_reopen,
            _scope_cache=scope_cache,
            _progress=self._progress,
            _before_publish=self._before_publish,
            _prepared=prepared,
            _verified_decks=verified_decks,
        )
