"""Optional loopback service with serialized access to the active reading."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import hmac
import io
import json
import os
import secrets
import signal
import stat
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from copy import copy
from functools import partial
from pathlib import Path
from time import monotonic
from urllib.parse import urlsplit

from depdigest import dep_digest

from sabueso.core.card import Card
from sabueso.core.errors import ArgumentError, SabuesoError, StorageError
from sabueso.core.exploration_transport import BYTE_LIMIT as READING_BYTE_LIMIT
from sabueso.explorer._deck_session import _DeckSession
from sabueso.explorer._layout import LIMIT as LAYOUT_LIMIT
from sabueso.explorer._layout import _Layout
from sabueso.explorer._linked_sketcher import URL as LINKED_SKETCHER_URL
from sabueso.explorer._queries import _Queries
from sabueso.explorer._reading_open import _ReadingOpen
from sabueso.explorer._resolution import _resolve
from sabueso.explorer._session import _Session

ASSETS = Path(__file__).parent / "_assets"
COOKIE = "sabueso_explorer"
CARD_DECK_BYTE_LIMIT = 16 * 1024**2
FILE_OPEN_LIMITS = {
    "card": CARD_DECK_BYTE_LIMIT,
    "deck": CARD_DECK_BYTE_LIMIT,
    "reading": READING_BYTE_LIMIT,
}
REFERENCE_ACTIONS = {
    "assay_molecule",
    "back",
    "back_to",
    "deck",
    "deck_next",
    "deck_previous",
    "metadata",
    "open",
    "orientation_field",
    "page",
    "publication_assay",
    "related",
    "text_page",
    "topic",
}


def _publish_bootstrap(path, configuration):
    """Expose only a complete, private descriptor without replacing a caller file."""
    path = Path(path)
    descriptor, temporary = tempfile.mkstemp(
        dir=path.parent, prefix=".sabueso-bootstrap-"
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            json.dump(configuration, output)
            output.flush()
            os.fsync(output.fileno())
            owned = os.fstat(output.fileno())
        os.link(temporary, path)
        return owned.st_dev, owned.st_ino
    finally:
        Path(temporary).unlink(missing_ok=True)


def _remove_bootstrap(path, owned):
    if owned is None:
        return
    try:
        current = path.lstat()
    except FileNotFoundError:
        return
    if (current.st_dev, current.st_ino) == owned:
        path.unlink()


def _read_original_file(path):
    """Read one bounded regular original through the opened file descriptor."""
    limit = FILE_OPEN_LIMITS["reading"]
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    try:
        with os.fdopen(os.open(path, flags), "rb") as stream:
            metadata = os.fstat(stream.fileno())
            if not stat.S_ISREG(metadata.st_mode):
                raise ArgumentError("Choose a regular file for the original reading.")
            if metadata.st_size > limit:
                raise ArgumentError(
                    f"This reading exceeds the {limit // 1024**2} MiB opening limit."
                )
            raw = stream.read(limit + 1)
    except OSError as error:
        raise StorageError(
            f"Cannot open the original reading: {error.strerror or error}."
        ) from error
    if len(raw) > limit:
        raise ArgumentError(
            f"This reading exceeds the {limit // 1024**2} MiB opening limit."
        )
    return raw


@dep_digest("aiohttp")
def _web():
    from aiohttp import web

    return web


class _Service:
    def __init__(self, output_directory, session=None, resolver=None):
        self.web = _web()
        self.session = session
        self.reference = None
        self.output_directory = output_directory
        self.origin = None
        self.token = secrets.token_urlsafe(32)
        self.lock = asyncio.Lock()
        self.resolution = None
        self.resolver = resolver
        self.resolution_history = []
        self.molecular = None
        self.sketcher = None
        self.sketcher_preparation = None
        self.linked_sketcher = None
        self.linked_sketcher_notice = None
        self.molecular_lock = asyncio.Lock()
        self.layout = _Layout(output_directory)
        self.queries = _Queries(self)
        self.reading_open = _ReadingOpen(self._prepare_reading)
        self.workspace_saved = None
        self._previous_workspace_saved = None
        self._recent_workspace = None
        self._workspace_revision = secrets.token_hex(16)
        self._saved_workspace_revision = None
        self._save_phase = None
        self._background_save = None
        self._save_executor = ThreadPoolExecutor(
            max_workers=1, thread_name_prefix="sabueso-workspace-save"
        )
        self._indexed_executor = None
        self._indexed_pending = None
        self.scope_cache = None
        self.recovery = None

    @property
    def _indexed(self):
        return getattr(self.session, "read_only", False)

    def _workspace_changed(self, *, replacement=False):
        self._workspace_revision = secrets.token_hex(16)
        if self.sketcher_preparation is not None:
            self.sketcher_preparation.reading_changed()
        if replacement and self.recovery is not None:
            self.recovery.retire_current()

    def _preparation_revision(self):
        return self._workspace_revision, self.session.revision if self.session else ""

    def _workspace_save_blocker(self):
        from ._workspace_scope import _sources_missing_save_closure

        if _sources_missing_save_closure(self.session):
            return "current_sources_closure"
        if any(
            _sources_missing_save_closure(reading)
            for reading, _ in self.resolution_history
        ):
            return "query_history_sources_closure"
        return None

    def workspace_state(self):
        """Cheap operational status; never serialize or acquire knowledge to check it."""
        present = bool(self.session or self.resolution or self.resolution_history)
        save_supported = present and all(
            not getattr(session, "read_only", False)
            or hasattr(session, "complete_for_save")
            for session in (
                self.session,
                *(reading for reading, _ in self.resolution_history),
            )
        )
        save_blocked = self._workspace_save_blocker() if save_supported else None
        job = self.queries.descriptor()
        return {
            "state_ref": self._workspace_revision,
            "status": "empty"
            if not present
            else "saved"
            if self._indexed
            and not save_supported
            or self._workspace_revision == self._saved_workspace_revision
            else "unsaved",
            "can_save": save_supported and save_blocked is None,
            "save_blocked": save_blocked,
            "pending_query": bool(job and job["state"] in {"running", "ready"}),
            "reading_revision": self.session.revision if self.session else "",
            "resolution_revision": self.resolution.revision if self.resolution else "",
        }

    def action(self, body):
        if self.session is None:
            raise ArgumentError("Open a Card before exploring it.")
        if isinstance(body, dict) and body.get("name") in ("save", "reopen"):
            self._require_no_background_save()
        if (
            self._indexed
            and isinstance(body, dict)
            and body.get("name") in ("save", "reopen")
        ):
            raise ArgumentError("The indexed prototype is read-only.")
        panel = self.session.dispatch(body, **self._drawing_arguments(body))
        if body["name"] == "reopen":
            self.reference = None
        if body["name"] != "save":
            self._workspace_changed(replacement=body["name"] == "reopen")
        elif self.sketcher_preparation is not None:
            self.sketcher_preparation.reading_changed()
        return panel

    def _drawing_arguments(self, body):
        if not isinstance(body, dict) or body.get("name") != "drawing_source":
            return {}
        if body.get("revision") == self.session.revision:
            location = self._drawing_location(self.session)
            if location is not None:
                return {"drawing_source": location}
        raise ArgumentError("Open a drawing from the current retained reading.")

    def _drawing_location(self, session):
        if self.sketcher is not None:
            location = self.sketcher.location(session)
            if location is not None:
                return location
        if self.linked_sketcher is not None:
            return self.linked_sketcher.location(session, session.panel())

    def reference_action(self, body):
        """Navigate a temporary reading using revisions private to that pane."""
        if not isinstance(body, dict) or not isinstance(body.get("name"), str):
            raise ArgumentError("Invalid reference reading action.")
        name = body["name"]
        current = self.reference
        if name == "pin":
            if (
                set(body) != {"name", "revision", "reference_revision"}
                or self.session is None
                or body["revision"] != self.session.revision
                or body["reference_revision"] != (current.revision if current else "")
            ):
                raise ArgumentError("The readings changed. Reload before pinning.")
            from ._reference import independent_reading

            copy_reference = getattr(self.session, "reference_copy", None)
            if self._indexed and copy_reference is None:
                raise ArgumentError("References require a verified workspace reading.")
            if (
                self._indexed_pending is not None
                and not self._indexed_pending[0].done()
            ):
                raise ArgumentError("Wait for the current navigation to finish.")
            candidate = (
                copy_reference()
                if copy_reference is not None
                else independent_reading(self.session)
            )
            candidate.revision = secrets.token_hex(16)
            candidate.saved = None
            panel = candidate.panel()
        else:
            if current is None or body.get("revision") != current.revision:
                raise ArgumentError("The reference reading changed or was closed.")
            if name == "close" and set(body) == {"name", "revision"}:
                self.reference = None
                return None
            if name not in REFERENCE_ACTIONS or (
                name == "topic" and body.get("topic") != "sources"
            ):
                raise ArgumentError(
                    "This action is unavailable in the reference reading."
                )
            candidate = current.fork()
            panel = candidate.dispatch(body)
        self.reference = candidate
        return panel

    def response(self, panel):
        from ._resolution import source_access_preview
        from ._source_choices import choice_details

        resolution = self.resolution.panel() if self.resolution else None
        if panel is not None and self._indexed:
            panel = {**panel, "can_save": False, "indexed": True}
            if hasattr(self.session, "reference_copy"):
                panel["can_pin_reference"] = True
        if panel is not None and self.session is not None:
            if panel["revision"] == self.session.revision:
                if self.sketcher is not None:
                    drawing = self.sketcher.describe(self.session, panel)
                    if drawing is not None:
                        if self.sketcher_preparation is not None:
                            drawing["preparation"] = {
                                "error": self.sketcher_preparation.error
                            }
                        panel = {**panel, "drawing": drawing}
                if self.linked_sketcher is not None:
                    linked = self.linked_sketcher.describe(self.session, panel)
                    if linked is not None:
                        panel = {**panel, "linked_drawing": linked}
        if resolution is not None:
            # Presentation-only descriptions never enter the original query wire.
            resolution["choice_details"] = choice_details(self.resolution)
            resolution["source_access"] = source_access_preview(self.resolution)
        return {
            "panel": panel,
            "resolution": resolution,
            "can_return_query": bool(self.resolution_history),
            "molecular": self.molecular.descriptor() if self.molecular else None,
            "presentation": self.layout.read(),
            "query_job": self.queries.descriptor(),
            "workspace_state": self.workspace_state(),
            "workspace_saved_file": self.workspace_saved[0].name
            if self.workspace_saved
            else None,
            **(
                {"recovery": self.recovery.descriptor(self._workspace_revision)}
                if self.recovery is not None
                else {}
            ),
        }

    def _query_request(self, body, *, choice=False, link=False):
        fields = {
            "revision",
            "resolution_revision",
            *(
                ("item_ref",)
                if link
                else ("choice_ref",)
                if choice
                else ("kind", "query")
            ),
        }
        if not isinstance(body, dict) or set(body) not in (
            fields,
            fields | ({"protein_source"} if not choice and not link else set()),
        ):
            raise ArgumentError("The source query has missing or unexpected arguments.")
        revision = self.session.revision if self.session else ""
        previous = self.resolution.revision if self.resolution else ""
        if body["revision"] != revision or body["resolution_revision"] != previous:
            raise ArgumentError(
                "The workspace changed; reload before querying a source."
            )
        if len(self.resolution_history) >= 32:
            raise ArgumentError(
                "Query history is full; return before querying another source."
            )
        if link:
            from ._record_queries import current_item_query

            item = current_item_query(self.session, body["item_ref"])
            kind, query = item["kind"], item["query"]
        elif choice:
            ref = body["choice_ref"]
            if (
                not isinstance(ref, str)
                or not self.resolution
                or ref not in self.resolution.choices
            ):
                raise ArgumentError("Choose a source-declared entity from this result.")
            item = self.resolution.choices[ref]
            kind, query = item["kind"], item["query"]
        else:
            kind, query = body["kind"], body["query"]
        from ._resolution import _protein_options, _query

        _protein_options(kind, body.get("protein_source", "identity"))
        _query(kind, query)  # Grammar before launching work; no source access.
        return kind, query

    @staticmethod
    def _source_options(body):
        source = body.get("protein_source", "identity")
        return {"protein_source": source} if source != "identity" else {}

    def _prepare_resolution(self, kind, query, *, protein_source="identity"):
        result = _resolve(kind, query, self.resolver, protein_source=protein_source)
        # Prepare before committing either context: an invalid answer must not
        # replace a valid captured reading or its original resolution.
        session = (
            _Session.from_card(result.card, self.output_directory)
            if result.card is not None
            else None
        )
        result.panel()
        if session is not None:
            session.panel()
        return result, session

    def _adopt_resolution(self, result, session):
        if self.session is not None or self.resolution is not None:
            self.resolution_history.append(
                (self.session.fork() if self.session else None, self.resolution)
            )
        if session is not None:
            self.session = session
        self.resolution = result
        self._workspace_changed()
        return self.response(self.panel())

    def resolve(self, body, *, choice=False):
        if self.queries.job and self.queries.job["thread"].is_alive():
            raise ArgumentError("A source query is already running.")
        kind, query = self._query_request(body, choice=choice)
        return self._adopt_resolution(
            *self._prepare_resolution(kind, query, **self._source_options(body))
        )

    def return_query(self, body):
        if not isinstance(body, dict) or set(body) != {
            "revision",
            "resolution_revision",
        }:
            raise ArgumentError("Invalid query return request.")
        revision = self.session.revision if self.session else ""
        previous = self.resolution.revision if self.resolution else ""
        if body["revision"] != revision or body["resolution_revision"] != previous:
            raise ArgumentError("The workspace changed; reload before returning.")
        if not self.resolution_history:
            raise ArgumentError("There is no previous query context.")
        self.session, original = self.resolution_history.pop()
        self.resolution = copy(original) if original else None
        if self.session:
            self.session.revision = secrets.token_hex(16)
        else:
            self.reference = None
        if self.resolution:
            self.resolution.revision = secrets.token_hex(16)
        self._workspace_changed()
        return self.response(self.panel())

    def panel(self):
        if self._indexed_pending:
            _, _, source, panel = self._indexed_pending
            if self.session is source:
                return panel
        return self.session.panel() if self.session else None

    async def indexed_action(self, body):
        async with self.lock:
            source = self.session
            if (
                not self._indexed
                or not isinstance(body, dict)
                or body.get("revision") != source.revision
            ):
                raise ArgumentError("The indexed reading changed.")
            if body.get("name") in ("save", "reopen"):
                raise ArgumentError("The indexed prototype is read-only.")
            if self._indexed_pending:
                previous, cancelled, _, _ = self._indexed_pending
                if not (previous.done() and cancelled.is_set()):
                    if cancelled.is_set() and getattr(
                        source, "cached_action", lambda _: False
                    )(body):
                        candidate = source.fork()
                        panel = candidate.dispatch(body)
                        self.session = candidate
                        self._workspace_changed()
                        return self.response(panel)
                    raise ArgumentError(
                        "The previous indexed request is still finishing."
                    )
            candidate = source.fork()
            before = source.panel()
            revision = self._workspace_revision
            cancel = asyncio.Event()
            dispatch = partial(
                candidate.dispatch, body, **self._drawing_arguments(body)
            )
            worker = asyncio.get_running_loop().run_in_executor(
                self._indexed_executor, dispatch
            )
            worker.add_done_callback(
                lambda future: future.exception() if not future.cancelled() else None
            )
            pending = self._indexed_pending = worker, cancel, source, before
        wait_cancel = asyncio.create_task(cancel.wait())
        try:
            await asyncio.wait(
                (worker, wait_cancel), return_when=asyncio.FIRST_COMPLETED
            )
            async with self.lock:
                if (
                    cancel.is_set()
                    or self.session is not source
                    or revision != self._workspace_revision
                ):
                    return {**self.response(self.panel()), "indexed_cancelled": True}
                panel = worker.result()
                self.session = candidate
                self._workspace_changed()
                return self.response(panel)
        finally:
            wait_cancel.cancel()
            if worker.done() and self._indexed_pending is pending:
                self._indexed_pending = None
            elif not worker.done():
                cancel.set()

    def load_card(self, data):
        if (
            not isinstance(data, dict)
            or not isinstance(data.get("meta"), dict)
            or not isinstance(data.get("sections"), dict)
        ):
            raise ArgumentError("Choose a serialized Sabueso Card JSON file.")
        session = _Session.from_card(Card.from_dict(data), self.output_directory)
        panel = session.panel()
        self.session = session
        self.reference = None
        self.resolution = None
        self.resolution_history = []
        self._recent_workspace = None
        self._workspace_changed(replacement=True)
        return panel

    def load_deck(self, raw):
        from sabueso.core.deck import Deck

        with tempfile.TemporaryDirectory(prefix="sabueso-deck-input-") as directory:
            path = Path(directory) / "input.jsonl"
            path.write_bytes(raw)
            session = _DeckSession(Deck.from_jsonl(str(path)), self.output_directory)
        panel = session.panel()
        self.session = session
        self.reference = None
        self.resolution = None
        self.resolution_history = []
        self._recent_workspace = None
        self._workspace_changed(replacement=True)
        return panel

    def load_reading(self, raw):
        session, resolution, history, workspace = self._prepare_reading(raw)
        panel = session.panel() if session else None
        self._install_reading(session, resolution, history, workspace=workspace)
        return panel

    def _prepare_reading(self, original, *, progress=None):
        from sabueso.core import exploration_transport as transport
        from sabueso.core.card_exploration_storage import _unique
        from sabueso.core.deck_exploration_storage import FORMAT as DECK_FORMAT

        from ._workspace import WORKSPACE_FORMATS, _restore_reading

        if progress is not None:
            progress("decoding")
        raw = original
        if isinstance(original, Path):
            raw = _read_original_file(original)
            if progress is not None:
                progress("decoding")
        cached = (
            self.scope_cache.lookup_workspace(raw)
            if self.scope_cache is not None
            else None
        )
        if cached is not None:
            return (*cached, True)
        decoded, _ = transport.read(
            io.BytesIO(raw),
            encoded_limit=transport.BYTE_LIMIT,
            decoded_limit=transport.BYTE_LIMIT,
            window_limit=transport.WINDOW_LIMIT,
        )
        try:
            data = json.loads(decoded.decode("utf-8"), object_pairs_hook=_unique)
        except (ValueError, UnicodeError, RecursionError) as exc:
            raise StorageError("Cannot read this original saved reading.") from exc
        deck_reading = isinstance(data, dict) and data.get("format") == DECK_FORMAT
        workspace = isinstance(data, dict) and data.get("format") in WORKSPACE_FORMATS
        del decoded
        if progress is not None:
            progress("verifying")
        if workspace:
            session, resolution, history = _restore_reading(data, self.output_directory)
            if self.scope_cache is not None:
                if progress is not None:
                    progress("preparing_reopen")
                self.scope_cache.remember(
                    hashlib.sha256(raw).hexdigest(),
                    data,
                    (session, resolution, history),
                )
        else:
            del data
            with tempfile.TemporaryDirectory(
                prefix="sabueso-reading-input-"
            ) as directory:
                path = Path(directory) / "original.json"
                path.write_bytes(raw)
                reader = _DeckSession if deck_reading else _Session
                session = reader.from_saved(path, self.output_directory)
            resolution, history = None, []
        return session, resolution, history, workspace

    def _opening_revisions(self):
        return (
            self._workspace_revision,
            self.session.revision if self.session else "",
            self.resolution.revision if self.resolution else "",
            self.reference.revision if self.reference else "",
            self.workspace_saved,
        )

    def _install_reading(
        self, session, resolution, history, *, workspace, recovered=False
    ):
        self.session = session
        self.reference = None
        self.resolution, self.resolution_history = resolution, history
        self.workspace_saved = None
        self._previous_workspace_saved = None
        self._recent_workspace = None
        self._workspace_changed(replacement=not recovered)
        if workspace:
            self._saved_workspace_revision = self._workspace_revision

    def _require_no_background_save(self):
        if self._background_save is not None:
            raise ArgumentError("Wait for the current workspace save to finish.")

    def _validate_workspace_request(self, body, *, reopen=False, background=False):
        if self._indexed and self.scope_cache is None:
            raise ArgumentError(
                "Open the original with the complete reader before saving."
            )
        revisions = {"revision", "resolution_revision"}
        if background:
            revisions.add("state_ref")
        fields = (revisions, revisions | {"saved_file"}) if reopen else (revisions,)
        if not isinstance(body, dict) or set(body) not in fields:
            raise ArgumentError("Malformed workspace action.")
        current = self.session.revision if self.session else ""
        resolution = self.resolution.revision if self.resolution else ""
        if (
            body["revision"] != current
            or body["resolution_revision"] != resolution
            or background
            and body["state_ref"] != self._workspace_revision
        ):
            raise ArgumentError(
                "The workspace changed; reload before saving or reopening it."
            )

    def _require_workspace_save(self):
        from ._workspace_scope import MISSING_SOURCE_CLOSURE

        blocker = self._workspace_save_blocker()
        if blocker == "current_sources_closure":
            raise StorageError(
                f"{MISSING_SOURCE_CLOSURE} Return to a retained view before saving."
            )
        if blocker == "query_history_sources_closure":
            raise StorageError(
                f"{MISSING_SOURCE_CLOSURE} Return to the previous query and "
                "navigate back from its Sources branch before saving."
            )

    def _new_workspace_path(self):
        output = Path(self.output_directory)
        try:
            output.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise StorageError(
                f"Cannot create the workspace output: {error}"
            ) from error
        return output / f"workspace-{secrets.token_hex(12)}.json.gz"

    def _register_workspace_save(self, path, receipt, revision):
        self._previous_workspace_saved = self.workspace_saved
        self.workspace_saved = (path, receipt["bundle_digest"])
        self._recent_workspace = receipt.get("_recent")
        self._saved_workspace_revision = revision
        if self.recovery is not None and revision == self._workspace_revision:
            self.recovery.retire_current()

    def workspace(self, body, *, reopen=False, _progress=None):
        self._require_no_background_save()
        self._validate_workspace_request(body, reopen=reopen)
        if reopen:
            from ._workspace import read_workspace

            destination = self.workspace_saved
            if "saved_file" in body:
                name = body["saved_file"]
                destination = next(
                    (
                        saved
                        for saved in (destination, self._previous_workspace_saved)
                        if saved is not None and saved[0].name == name
                    ),
                    None,
                )
                if destination is None:
                    raise ArgumentError(
                        "That saved workspace is no longer available for reopening."
                    )
            if destination is None:
                raise ArgumentError("Save this workspace before reopening it.")
            recent = None
            if destination == self.workspace_saved:
                recent, self._recent_workspace = self._recent_workspace, None
            session, resolution, history = read_workspace(
                destination[0],
                self.output_directory,
                destination[1],
                _recent=recent,
                _scope_cache=self.scope_cache,
            )
            panel = session.panel() if session else None
            self.session, self.resolution, self.resolution_history = (
                session,
                resolution,
                history,
            )
            self.reference = None
            self._workspace_changed(replacement=True)
            self._saved_workspace_revision = self._workspace_revision
        else:
            from ._workspace import save_workspace

            self._require_workspace_save()
            path = self._new_workspace_path()
            receipt = save_workspace(
                self,
                path,
                _retain_for_reopen=True,
                _scope_cache=self.scope_cache,
                _progress=_progress,
            )
            self._register_workspace_save(path, receipt, self._workspace_revision)
            panel = self.panel()
        return self.response(panel)

    def application(self):
        web = self.web

        @web.middleware
        async def boundary(request, handler):
            if self.origin is None or request.host != urlsplit(self.origin).netloc:
                raise web.HTTPForbidden(text="Different application host")
            if (
                request.method == "POST"
                and request.headers.get("Origin") != self.origin
            ):
                raise web.HTTPForbidden(text="Different application origin")
            if request.path.startswith("/api/"):
                token = request.cookies.get(COOKIE, "")
                if not hmac.compare_digest(token, self.token):
                    raise web.HTTPForbidden(text="Open the application session first")
            try:
                response = await handler(request)
            except (ArgumentError, SabuesoError) as error:
                response = web.json_response({"error": str(error)}, status=400)
            except (json.JSONDecodeError, UnicodeDecodeError):
                response = web.json_response(
                    {"error": "Invalid JSON input"}, status=400
                )
            response.headers["Cache-Control"] = "no-store"
            response.headers["X-Content-Type-Options"] = "nosniff"
            linked = self.linked_sketcher is not None
            linked_document = linked and request.path.startswith(LINKED_SKETCHER_URL)
            policy = (
                "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                "connect-src 'self'; img-src 'self' data:; font-src 'self'; "
                "base-uri 'none'; form-action 'none'"
            )
            policy += (
                "; frame-ancestors 'self'"
                if linked_document
                else "; frame-ancestors 'none'"
            )
            frames = ["'self'"] if linked else []
            if not linked_document and self.molecular and self.molecular.allowed_origin:
                frames.append(self.molecular.allowed_origin)
            if frames:
                policy += "; frame-src " + " ".join(frames)
            response.headers["Content-Security-Policy"] = policy
            return response

        app = web.Application(
            middlewares=[boundary], client_max_size=FILE_OPEN_LIMITS["card"]
        )

        async def asset(request):
            name = request.match_info.get("name", "index.html")
            if name not in {"index.html", "app.js", "app.css", "notices.txt"}:
                raise web.HTTPNotFound()
            return web.FileResponse(ASSETS / name)

        async def auth(request):
            body = await request.json()
            value = body.get("token") if isinstance(body, dict) else None
            if not isinstance(value, str) or not hmac.compare_digest(value, self.token):
                raise web.HTTPForbidden(text="Invalid session capability")
            response = web.json_response({"authenticated": True})
            response.set_cookie(COOKIE, self.token, httponly=True, samesite="Strict")
            return response

        async def sketcher_module(request):
            name = request.match_info["name"]
            if self.sketcher is None or name not in self.sketcher.modules:
                raise web.HTTPNotFound()
            return web.Response(
                body=self.sketcher.modules[name], content_type="text/javascript"
            )

        async def start_sketcher_preparation(request):
            preparation = self.sketcher_preparation
            if preparation is None or self.sketcher is None:
                raise web.HTTPNotFound()
            body = await request.json()
            async with self.lock:
                if (
                    self.session is None
                    or not isinstance(body, dict)
                    or set(body) != {"revision"}
                    or body["revision"] != self.session.revision
                ):
                    raise ArgumentError("The drawing reading changed. Open it again.")
                if self._indexed_pending and not self._indexed_pending[0].done():
                    raise ArgumentError("Wait for the current navigation to finish.")
                panel = await asyncio.to_thread(self.panel)
                source = await asyncio.to_thread(
                    self.sketcher.preparation_request, self.session, panel
                )
                return web.json_response(preparation.start(*source), status=202)

        async def sketcher_preparation(request):
            preparation = self.sketcher_preparation
            if preparation is None:
                raise web.HTTPNotFound()
            ref = request.match_info["ref"]
            if request.method == "POST":
                return web.json_response(preparation.cancel(ref))
            async with self.lock:
                return web.json_response(preparation.status(ref))

        async def linked_sketcher_asset(request):
            name = request.match_info["name"]
            async with self.lock:
                linked, session = self.linked_sketcher, self.session
                if linked is None or session is None or name not in linked.assets:
                    raise web.HTTPNotFound()

                def retained():
                    return linked.location(session, session.panel()) is not None

                if not await asyncio.to_thread(retained):
                    raise web.HTTPNotFound()
            content_type = {
                ".html": "text/html",
                ".json": "application/json",
                ".js": "text/javascript",
                ".mjs": "text/javascript",
            }[Path(name).suffix]
            return web.Response(body=linked.assets[name], content_type=content_type)

        async def panel(request):
            async with self.lock:
                result = await asyncio.to_thread(self.panel)
                reference = (
                    await asyncio.to_thread(self.reference.panel)
                    if self.reference is not None
                    else None
                )
                return web.json_response(
                    {
                        **self.response(result),
                        "reference": reference,
                        "file_open_limits": FILE_OPEN_LIMITS,
                        "linked_sketcher_notice": self.linked_sketcher_notice,
                        "reading_open": self.reading_open.descriptor(),
                    }
                )

        async def action(request):
            body = await request.json()
            if self._indexed and self._indexed_executor is not None:
                return web.json_response(await self.indexed_action(body))
            async with self.lock:
                result = await asyncio.to_thread(self.action, body)
            return web.json_response(self.response(result))

        async def cancel_indexed(request):
            body = await request.json()
            async with self.lock:
                if self._indexed_pending is None or body != {
                    "revision": self.session.revision if self.session else ""
                }:
                    raise ArgumentError("The indexed request changed.")
                self._indexed_pending[1].set()
                return web.json_response({"indexed_cancelled": True})

        async def reference_action(request):
            body = await request.json()
            async with self.lock:
                result = await asyncio.to_thread(self.reference_action, body)
                return web.json_response({"reference": result})

        async def workspace_state(request):
            async with self.lock:
                result = self.workspace_state()
            return web.json_response({"workspace_state": result})

        async def recovery(request):
            store = self.recovery
            if store is None:
                raise web.HTTPNotFound()
            if request.method == "GET":
                return web.json_response(
                    {"recovery": store.descriptor(self._workspace_revision)}
                )
            body = await request.json()
            async with self.lock:
                if request.path.endswith("-discard"):
                    if body != {}:
                        raise ArgumentError("Invalid recovery discard request.")
                    store.discard_offer()
                    return web.json_response(
                        {"recovery": store.descriptor(self._workspace_revision)}
                    )
                if self.reading_open.descriptor() is not None:
                    raise ArgumentError(
                        "Finish opening the current file before recovery."
                    )
                self._require_no_background_save()
                self._validate_workspace_request(body, background=True)

                from ._workspace import read_workspace

                source = store.require_offer()
                session, resolution, history = await asyncio.to_thread(
                    read_workspace, source, self.output_directory
                )
                result = await asyncio.to_thread(session.panel) if session else None
                self._install_reading(
                    session, resolution, history, workspace=False, recovered=True
                )
                store.adopted(self._workspace_revision)
                return web.json_response(self.response(result))

        async def load(request):
            body = await request.json()
            async with self.lock:
                self._require_no_background_save()
                revision = self.session.revision if self.session else ""
                resolution = self.resolution.revision if self.resolution else ""
                if (
                    request.headers.get("X-Sabueso-Revision") != revision
                    or request.headers.get("X-Sabueso-Resolution", "") != resolution
                ):
                    raise ArgumentError(
                        "The reading changed; reload before opening a Card."
                    )
                result = await asyncio.to_thread(self.load_card, body)
            return web.json_response(self.response(result))

        async def load_file(request):
            kind = request.path.rsplit("/", 1)[-1]
            background = kind == "reading-open"
            if background:
                kind = "reading"
            limit = FILE_OPEN_LIMITS[kind]
            async with self.lock:
                self._require_no_background_save()
                revision = self.session.revision if self.session else ""
                resolution = self.resolution.revision if self.resolution else ""
                if (
                    request.headers.get("X-Sabueso-Revision") != revision
                    or request.headers.get("X-Sabueso-Resolution", "") != resolution
                    or background
                    and request.headers.get("X-Sabueso-Workspace")
                    != self._workspace_revision
                ):
                    raise ArgumentError(
                        "The reading changed; reload before opening this file."
                    )
                if kind == "reading":
                    self.reading_open.require_slot()
                try:
                    if (
                        request.content_length is not None
                        and request.content_length > limit
                    ):
                        raise web.HTTPRequestEntityTooLarge(limit)
                    raw = await request.clone(client_max_size=limit).read()
                except web.HTTPRequestEntityTooLarge:
                    error = web.json_response(
                        {
                            "error": f"This input exceeds the {limit // 1024**2} MiB opening limit."
                        },
                        status=413,
                    )
                    error.force_close()
                    return error
                if background:
                    job = self.reading_open.start(raw, self._opening_revisions())
                    return web.json_response({"reading_open": job}, status=202)
                loader = self.load_reading if kind == "reading" else self.load_deck
                result = await asyncio.to_thread(loader, raw)
            return web.json_response(self.response(result))

        async def opening(request):
            if request.method == "GET":
                return web.json_response(
                    {"reading_open": self.reading_open.descriptor()}
                )
            body = await request.json()
            if not isinstance(body, dict) or set(body) != {"ref"}:
                raise ArgumentError("Choose the current reading opening.")
            async with self.lock:
                if request.path.endswith("-cancel"):
                    self.reading_open.discard(body["ref"])
                    return web.json_response({"discarded": True})
                self._require_no_background_save()
                session, resolution, history, workspace = self.reading_open.finish(
                    body["ref"], self._opening_revisions()
                )
                result = await asyncio.to_thread(session.panel) if session else None
                self._install_reading(session, resolution, history, workspace=workspace)
                return web.json_response(self.response(result))

        async def resolve(request):
            body = await request.json()
            async with self.lock:
                if request.path.endswith("-back"):
                    result = await asyncio.to_thread(self.return_query, body)
                else:
                    result = await asyncio.to_thread(
                        self.resolve, body, choice=request.path.endswith("-choice")
                    )
            return web.json_response(result)

        async def molecular(request):
            return web.json_response(
                {"molecular": self.molecular.descriptor() if self.molecular else None}
            )

        async def molecular_action(request):
            body = await request.json()
            async with self.molecular_lock:
                model = self.molecular
                if (
                    model is None
                    or not isinstance(body, dict)
                    or set(body) != {"lifecycle_revision"}
                    or body["lifecycle_revision"] != model.revision
                ):
                    raise ArgumentError(
                        "The molecular panel changed; reload its controls."
                    )
                if request.path.endswith("-reopen"):
                    await model.reopen()
                else:
                    await model.close_preview()
                return web.json_response({"molecular": model.descriptor()})

        async def query_job(request):
            if request.method == "GET":
                return web.json_response({"query_job": self.queries.descriptor()})
            body = await request.json()
            async with self.lock:
                if request.path.endswith("-cancel"):
                    result = {"query_job": self.queries.cancel(body)}
                elif request.path.endswith("-open"):
                    result = await asyncio.to_thread(self.queries.open, body)
                else:
                    result = {
                        "query_job": self.queries.start(
                            body,
                            choice=request.path.endswith("-choice"),
                            link=request.path.endswith("-link"),
                        )
                    }
            return web.json_response(result)

        async def expire_recent_workspace(destination):
            async with self.lock:
                if destination == self.workspace_saved:
                    self._recent_workspace = None

        expiry = None

        async def close_workers(application):
            if self.sketcher_preparation is not None:
                await self.sketcher_preparation.close()
            if self.recovery is not None:
                await self.recovery.stop()
            job = self._background_save
            if job is not None:
                job.cancel()
                await asyncio.gather(job.task, return_exceptions=True)
            if expiry is not None:
                expiry.cancel()
            self._save_executor.shutdown()
            await self.queries.close()
            await self.reading_open.close()

        app.on_cleanup.append(close_workers)

        def schedule_recent_expiry():
            nonlocal expiry
            if expiry is not None:
                expiry.cancel()
            expiry = None
            if self._recent_workspace is not None:
                loop = asyncio.get_running_loop()
                destination = self.workspace_saved

                def expire():
                    loop.create_task(expire_recent_workspace(destination))

                expiry = loop.call_later(
                    max(0, self._recent_workspace.expires - monotonic()), expire
                )

        async def workspace(request):
            body = await request.json()
            reopen = request.path.endswith("-reopen")
            async with self.lock:
                self._require_no_background_save()
                if self.recovery is not None:
                    self.recovery.cancel()

                def progress(phase):
                    self._save_phase = phase

                if not reopen:
                    progress("preparing")
                worker = asyncio.create_task(
                    asyncio.to_thread(
                        self.workspace,
                        body,
                        reopen=reopen,
                        _progress=None if reopen else progress,
                    )
                )
                try:
                    result = await asyncio.shield(worker)
                except asyncio.CancelledError:
                    # The worker still owns the serialized reading and output.
                    await worker
                    raise
                finally:
                    self._save_phase = None
                if not reopen:
                    schedule_recent_expiry()
            return web.json_response(result)

        async def run_background_save(job, body):
            from ._workspace_save import _SaveCancelled, _SaveCapture

            try:
                async with self.lock:
                    self._validate_workspace_request(body, background=True)
                    if self._indexed_pending and not self._indexed_pending[0].done():
                        raise ArgumentError(
                            "Wait for the current navigation to finish."
                        )
                    self._require_workspace_save()
                    capture, path = await asyncio.to_thread(
                        lambda: (_SaveCapture.detach(self), self._new_workspace_path())
                    )
                loop = asyncio.get_running_loop()
                receipt = await loop.run_in_executor(
                    self._save_executor, job.write, capture, path, self.scope_cache
                )
                async with self.lock:
                    self._register_workspace_save(path, receipt, job.revision)
                    schedule_recent_expiry()
                    return {
                        "workspace_saved_file": path.name,
                        "saved_workspace_revision": job.revision,
                    }
            except _SaveCancelled:
                return {"cancelled": True}
            finally:
                self._background_save = None

        async def save_background(request):
            from ._workspace_save import _BackgroundSave

            body = await request.json()
            async with self.lock:
                self._require_no_background_save()
                self.reading_open.require_slot()
                self._validate_workspace_request(body, background=True)
                if self.recovery is not None:
                    self.recovery.cancel()
                job = self._background_save = _BackgroundSave(body["state_ref"])
                job.task = asyncio.create_task(run_background_save(job, body))
                # Retain the save if its client leaves, and collect failures either way.
                job.task.add_done_callback(
                    lambda task: task.exception() if not task.cancelled() else None
                )
            return web.json_response(await asyncio.shield(job.task))

        async def save_progress(request):
            job = self._background_save
            return web.json_response(
                job.progress() if job is not None else {"phase": self._save_phase}
            )

        async def cancel_save(request):
            body = await request.json()
            job = self._background_save
            if job is None or body != {"ref": job.ref}:
                raise ArgumentError("That workspace save is no longer current.")
            return web.json_response({"cancellation_requested": job.cancel()})

        async def layout(request):
            raw = await request.read()
            if len(raw) > LAYOUT_LIMIT:
                raise ArgumentError("The presentation layout exceeds 64 KiB.")
            try:
                body = json.loads(raw)
            except RecursionError as error:
                raise ArgumentError(
                    "The presentation layout is too deeply nested."
                ) from error
            async with self.lock:
                result = await asyncio.to_thread(self.layout.save, body)
            return web.json_response(result)

        app.add_routes(
            [
                web.get("/", asset),
                web.get("/assets/{name}", asset),
                web.post("/auth", auth),
                web.get("/api/panel", panel),
                web.post("/api/action", action),
                web.post("/api/cancel-indexed", cancel_indexed),
                web.post("/api/reference", reference_action),
                web.post("/api/card", load),
                web.post("/api/deck", load_file),
                web.post("/api/reading", load_file),
                web.post("/api/reading-open", load_file),
                web.get("/api/reading-open", opening),
                web.post("/api/reading-open-cancel", opening),
                web.post("/api/reading-open-finish", opening),
                web.post("/api/resolve", resolve),
                web.post("/api/resolve-choice", resolve),
                web.post("/api/resolve-back", resolve),
                web.get("/api/query", query_job),
                web.post("/api/query-start", query_job),
                web.post("/api/query-choice", query_job),
                web.post("/api/query-link", query_job),
                web.post("/api/query-cancel", query_job),
                web.post("/api/query-open", query_job),
                web.post("/api/workspace-save", workspace),
                web.post("/api/workspace-save-background", save_background),
                web.post("/api/workspace-save-cancel", cancel_save),
                web.get("/api/workspace-save-progress", save_progress),
                web.get("/api/workspace-state", workspace_state),
                web.get("/api/recovery", recovery),
                web.post("/api/recovery-open", recovery),
                web.post("/api/recovery-discard", recovery),
                web.post("/api/workspace-reopen", workspace),
                web.get("/api/molecular", molecular),
                web.post("/api/molecular-close", molecular_action),
                web.post("/api/molecular-reopen", molecular_action),
                web.post("/api/layout", layout),
                web.get("/api/sketcher/module/{name}", sketcher_module),
                web.post("/api/sketcher/prepare", start_sketcher_preparation),
                web.get("/api/sketcher/prepare/{ref}", sketcher_preparation),
                web.post("/api/sketcher/prepare/{ref}/cancel", sketcher_preparation),
                web.get(LINKED_SKETCHER_URL + "{name:.+}", linked_sketcher_asset),
            ]
        )
        return app


async def _run(args, resolver=None):
    stop = asyncio.Event()
    executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="sabueso-reading")
    loop = asyncio.get_running_loop()
    loop.set_default_executor(executor)
    service = _Service(args.output_directory, resolver=resolver)
    runner, bootstrap_owned = None, None
    index = getattr(args, "experimental_index", None)
    preparer = getattr(args, "sketcher_preparer", None)
    renderer = getattr(args, "experimental_sketcher_renderer", None)
    sketcher = getattr(args, "sketcher_handoff", None)
    if renderer and not (preparer and sketcher):
        raise ArgumentError(
            "The experimental renderer requires a Sketcher handoff and worker."
        )
    recovery = getattr(args, "experimental_recovery", False)
    host_pipe, clean_close = None, False
    if preparer or recovery:
        from ._workspace_recovery import CLEAN_CLOSE

        host_pipe = sys.stdin.fileno()

        def retire_host():
            nonlocal clean_close
            loop.remove_reader(host_pipe)
            try:
                clean_close = os.read(host_pipe, 1) == CLEAN_CLOSE
            finally:
                stop.set()

        loop.add_reader(host_pipe, retire_host)
    try:
        if recovery:
            from ._workspace_recovery import _WorkspaceRecovery

            service.recovery = _WorkspaceRecovery(args.output_directory)
            service.recovery.open()
        if sketcher:
            from ._sketcher import _Sketcher

            service.sketcher = _Sketcher(sketcher, renderer)
        if preparer:
            from ._sketcher_preparation import _SketcherPreparation

            service.sketcher_preparation = _SketcherPreparation(
                preparer, service._preparation_revision
            )
        linked = getattr(args, "linked_sketcher_handoff", None)
        if linked:
            from ._linked_sketcher import _LinkedSketcher

            try:
                service.linked_sketcher = _LinkedSketcher(linked)
            except (OSError, ArgumentError, ValueError) as error:
                service.linked_sketcher_notice = (
                    f"Linked 1BRS preview unavailable: {error}"
                )
        if getattr(args, "experimental_scope", False):
            from ._workspace_scope import WorkspaceScope

            service.scope_cache = WorkspaceScope(
                service.output_directory,
                drawing_location=service._drawing_location
                if service.sketcher or service.linked_sketcher
                else None,
            )
            service._indexed_executor = ThreadPoolExecutor(
                max_workers=1, thread_name_prefix="sabueso-scoped"
            )
        if args.card:
            if args.card.stat().st_size > FILE_OPEN_LIMITS["card"]:
                raise ArgumentError("This Card exceeds the 16 MiB opening limit.")
            data = await asyncio.to_thread(
                lambda: json.loads(args.card.read_text(encoding="utf-8"))
            )
            await asyncio.to_thread(service.load_card, data)
        elif args.reading and index is not None:
            if args.reading.stat().st_size > FILE_OPEN_LIMITS["reading"]:
                raise ArgumentError("This reading exceeds the 64 MiB opening limit.")
            from ._workspace_index import open_index

            service.session = await asyncio.to_thread(
                open_index, args.reading, index, service.output_directory
            )
            service._indexed_executor = ThreadPoolExecutor(
                max_workers=1, thread_name_prefix="sabueso-indexed"
            )
        elif args.deck:
            if args.deck.stat().st_size > FILE_OPEN_LIMITS["deck"]:
                raise ArgumentError("This Deck exceeds the 16 MiB opening limit.")
            await asyncio.to_thread(service.load_deck, args.deck.read_bytes())
        model = getattr(args, "experimental_model", None)
        if model:
            from sabueso.explorer._molecular import _Molecular

            service.molecular = _Molecular(
                model, entry=getattr(args, "experimental_model_entry", None)
            )
            try:
                await service.molecular.start()
            except Exception as error:
                service.molecular.error = str(error)
                try:
                    await service.molecular.close()
                except Exception as cleanup_error:
                    service.molecular.error += (
                        f"; molecular cleanup failed: {cleanup_error}"
                    )
        runner = service.web.AppRunner(service.application(), access_log=None)
        await runner.setup()
        site = service.web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        port = site._server.sockets[0].getsockname()[1]
        service.origin = f"http://127.0.0.1:{port}"
        for signum in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(signum, stop.set)
        bootstrap_owned = _publish_bootstrap(
            args.bootstrap,
            {
                "url": f"{service.origin}/#token={service.token}",
                "molecular_origin": service.molecular.origin
                if service.molecular
                else None,
            },
        )
        if args.reading and index is None:
            # The first request observes the job after this event-loop turn.
            service.reading_open.start(args.reading, service._opening_revisions())
        if service.recovery is not None:
            service.recovery.start(service)
        await stop.wait()
    finally:
        if host_pipe is not None:
            loop.remove_reader(host_pipe)
        if service._indexed_pending is not None:
            service._indexed_pending[1].set()
        try:
            if runner:
                await runner.cleanup()
        finally:
            try:
                if service.sketcher_preparation:
                    await service.sketcher_preparation.close()
                if service.molecular:
                    await service.molecular.close()
            finally:
                if service.recovery is not None:
                    if clean_close:
                        service.recovery.retire_current()
                    service.recovery.release()
                _remove_bootstrap(args.bootstrap, bootstrap_owned)
                if service._indexed_executor is not None:
                    service._indexed_executor.shutdown(wait=True)
                executor.shutdown(wait=True)


def _main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--card", type=Path)
    inputs.add_argument("--reading", type=Path)
    parser.add_argument("--experimental-index", type=Path)
    parser.add_argument("--experimental-scope", action="store_true")
    parser.add_argument("--experimental-recovery", action="store_true")
    inputs.add_argument("--deck", type=Path)
    parser.add_argument("--experimental-model", type=Path)
    parser.add_argument("--experimental-model-entry")
    parser.add_argument("--sketcher-handoff", type=Path)
    parser.add_argument("--sketcher-preparer", type=Path)
    parser.add_argument("--experimental-sketcher-renderer", type=Path)
    parser.add_argument("--linked-sketcher-handoff", type=Path)
    parser.add_argument("--output-directory", type=Path, required=True)
    parser.add_argument("--bootstrap", type=Path, required=True)
    asyncio.run(_run(parser.parse_args()))


if __name__ == "__main__":
    _main()
