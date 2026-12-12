"""Versioned wwPDB metadata from the RCSB mirror (Forgejo #14)."""

from __future__ import annotations

import re
from copy import deepcopy
from datetime import date
from hashlib import sha256
from html.parser import HTMLParser
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import urlsplit

from sabueso._private.argdigest.argument.pdb_revision import digest_pdb_revision
from sabueso.core.errors import (
    ConnectorError,
    NotArchivedError,
    OfflineError,
    RecordNotFoundError,
)
from sabueso.core.source_acquisition import missing_fixture
from sabueso.tools.db import _http, _rcsb_entry
from sabueso.tools.db._record import source_record

BASE = "https://files-versioned.rcsb.org/pdb_versioned/data/entries"
INDEX_BYTES = 256 * 1024
SOURCE = "RCSB PDB"
# pdbx_audit_revision_history.data_content_type in the PDBx v5 dictionary.
CONTENT_TYPES = {
    "Structure model",
    "Structure factors",
    "NMR restraints",
    "NMR shifts",
    "Additional map",
    "Chemical component",
    "EM metadata",
    "FSC",
    "Half map",
    "Image",
    "Mask",
    "Primary map",
}


def _address(accession, revision):
    """Build both addresses locally. Never use a link supplied by an index."""
    if not re.fullmatch(r"[0-9][A-Z0-9]{3}", accession):
        raise ConnectorError("Invalid PDB archive accession.")
    code = "pdb_0000" + accession.lower()
    base = f"{BASE}/{code[-3:-1]}/{code}/"
    if revision is None:
        return base, f"{code}.html", INDEX_BYTES
    version = digest_pdb_revision(revision).replace(".", "-")
    name = f"{code}_xyz-no-atom_v{version}.xml.gz"
    return base + name, name, _rcsb_entry.HEADER_BYTES


def download(accession, revision, timeout):
    url, _, limit = _address(accession, revision)
    retrieval = _http.stamp(SOURCE)
    try:
        with _http.urlopen(url, timeout=timeout, max_response_bytes=limit) as response:
            if response.status != 200:
                raise ConnectorError("Expected a complete wwPDB archive response.")
            return response.read(), retrieval.value
    except HTTPError as exc:
        exc.close()
        if exc.code == 404:
            raise RecordNotFoundError(f"No wwPDB resource at {url}.") from exc
        raise ConnectorError(
            f"wwPDB archive request failed with HTTP {exc.code}."
        ) from exc
    except (OSError, HTTPException) as exc:
        raise ConnectorError("Cannot read the wwPDB archive response.") from exc


def fixture(directory, accession, revision, retrieved_at):
    _, name, limit = _address(accession, revision)
    try:
        with (directory / "rcsb_versions" / name).open("rb") as stream:
            raw = stream.read(limit + 1)
    except FileNotFoundError as exc:
        raise missing_fixture(f"Missing wwPDB archive fixture {name}.") from exc
    except OSError as exc:
        raise ConnectorError(f"Cannot read wwPDB archive fixture {name}.") from exc
    if len(raw) > limit:
        raise ConnectorError("Oversized wwPDB archive fixture.")
    return raw, retrieved_at


def summarize(result, query, fixture, requests):
    """Attribute receipt of the original bytes independently of later parsing."""
    if isinstance(result, Exception):
        return {}
    raw, retrieved_at = result
    return {
        "outcome": "received",
        "count": 1,
        "retrieved_at": retrieved_at,
        "response_identity": {
            "basis": "original_bytes",
            "hash": "sha256:" + sha256(raw).hexdigest(),
        },
    }


class _Index(HTMLParser):
    """Read the directory heading and literal header filenames only."""

    def __init__(self):
        super().__init__()
        self.heading = None
        self.in_heading = False
        self.links = []
        self.complete = False

    def handle_starttag(self, tag, attrs):
        if tag == "h1":
            if self.heading is not None:
                raise ConnectorError("Ambiguous wwPDB archive index.")
            self.heading = ""
            self.in_heading = True
        if tag == "a":
            self.links.extend(value or "" for key, value in attrs if key == "href")

    def handle_data(self, data):
        if self.in_heading:
            self.heading += data

    def handle_endtag(self, tag):
        if tag == "h1":
            self.in_heading = False
        elif tag == "html":
            self.complete = True


def _listed_versions(accession, raw):
    index = _Index()
    try:
        document = raw.decode("utf-8")
        index.feed(document)
        index.close()
    except (ValueError, AssertionError) as exc:
        raise ConnectorError("Unreadable wwPDB archive index.") from exc
    url, _, _ = _address(accession, None)
    if (
        not index.complete
        or index.in_heading
        or (index.heading or "").strip() != "Index of " + urlsplit(url).path
    ):
        raise ConnectorError("Incomplete or mismatched wwPDB archive index.")
    prefix = f"pdb_0000{accession.lower()}_xyz-no-atom_v"
    versions = set()
    for link in index.links:
        if "_xyz-no-atom" not in link:
            continue
        match = re.fullmatch(prefix + r"([1-9][0-9]*)-(0|[1-9][0-9]*)\.xml\.gz", link)
        if not match:
            raise ConnectorError("Ambiguous wwPDB header filename.")
        try:
            version = tuple(map(int, match.groups()))
        except ValueError as exc:
            raise ConnectorError("Invalid wwPDB revision number.") from exc
        if version in versions:
            raise ConnectorError("Duplicate wwPDB header filename.")
        versions.add(version)
    if not versions:
        raise ConnectorError("No recognizable PDBML header in the archive index.")
    return document, [f"{major}.{minor}" for major, minor in sorted(versions)]


def _model_history(categories, accession):
    """Preserve every native row. Only Structure model revisions identify this header."""
    try:
        (entry,) = categories["entry"]
        if entry["id"].upper() != accession or "atom_site" in categories:
            raise ValueError("Expected the requested coordinate-free entry.")
        rows = []
        ordinals = set()
        for row in categories["pdbx_audit_revision_history"]:
            scope = row["data_content_type"]
            if scope not in CONTENT_TYPES:
                raise ValueError("Unknown revision scope.")
            if scope != "Structure model":
                continue
            numbers = []
            for key in ("ordinal", "major_revision", "minor_revision"):
                if not re.fullmatch(r"0|[1-9][0-9]*", row[key]):
                    raise ValueError("Invalid revision number.")
                numbers.append(int(row[key]))
            ordinal, major, minor = numbers
            if not ordinal or not major or ordinal in ordinals:
                raise ValueError("Invalid or repeated revision ordinal.")
            ordinals.add(ordinal)
            when = date.fromisoformat(row["revision_date"])
            if when.isoformat() != row["revision_date"]:
                raise ValueError("Invalid revision date.")
            rows.append((ordinal, (major, minor), when))
        rows.sort()
        if not rows or any(a[1] >= b[1] or a[2] > b[2] for a, b in zip(rows, rows[1:])):
            raise ValueError("Missing or inconsistent revision history.")
    except (KeyError, ValueError, TypeError, AttributeError) as exc:
        raise ConnectorError(
            f"Invalid wwPDB revision metadata for {accession}."
        ) from exc
    return [
        {
            "ordinal": ordinal,
            "version": f"{major}.{minor}",
            "revision_date": when.isoformat(),
        }
        for ordinal, (major, minor), when in rows
    ]


def read(client, accession, revision=None, expected_sha256=None):
    """Verify the response from any transport, including injected clients."""
    url, _, limit = _address(accession, revision)
    query = {"pdb_id": accession}
    kind = "entry_versions" if revision is None else "entry_version"
    if revision is not None:
        query["pdb_revision"] = revision
    fetch = getattr(client, f"fetch_{kind}", None)
    if not callable(fetch):
        raise ConnectorError(f"The client cannot fetch wwPDB {kind}.")
    result = fetch(accession) if revision is None else fetch(accession, revision)
    if not isinstance(result, tuple) or len(result) != 2:
        raise ConnectorError("Expected wwPDB archive bytes and retrieval time.")
    raw, retrieved = result
    if (
        not isinstance(raw, bytes)
        or not 0 < len(raw) <= limit
        or (retrieved is not None and not isinstance(retrieved, str))
    ):
        raise ConnectorError("Invalid or oversized wwPDB archive response.")
    fingerprint = sha256(raw).hexdigest()
    if expected_sha256 is not None and fingerprint != expected_sha256:
        raise ConnectorError(
            "The wwPDB archive SHA-256 differs from the expected digest."
        )
    if revision is None:
        record, versions = _listed_versions(accession, raw)
        metadata = {"versions": versions}
    else:
        header = _rcsb_entry.read_header(raw, expected_entry=accession)
        record = header["categories"]
        history = _model_history(record, accession)
        if history[-1]["version"] != revision:
            raise ConnectorError(
                "The final wwPDB Structure model revision differs from the request."
            )
        metadata = {"history": history, "xml_sha256": header["xml_sha256"]}
    envelope = source_record(SOURCE, kind, query, retrieved, revision, record)
    return {**envelope, "url": url, "sha256": fingerprint, **metadata}


def _audit_reference(response):
    """Cite the inputs without exposing a later header as historical content."""
    return deepcopy({key: value for key, value in response.items() if key != "record"})


def read_as_of(client, accession, day, history_revision, include_entry):
    """Select within one verified audit trail before checking file availability."""
    directory = None
    if history_revision is None:
        directory = read(client, accession)
        version = directory["versions"][-1]
    else:
        version = history_revision
    header = read(client, accession, version)
    history = header["history"]
    if directory and set(directory["versions"]).difference(
        row["version"] for row in history
    ):
        raise ConnectorError(
            "The wwPDB directory lists revisions missing from the model audit."
        )
    # Rows have increasing model ordinals and nondecreasing revision dates.
    # Include every revision on the requested day, including same-day updates.
    count = sum(row["revision_date"] <= day for row in history)
    selected = history[count - 1] if count else None
    following = history[count] if count < len(history) else None
    if selected is None:
        coverage = "before_history"
    elif selected["revision_date"] == day:
        coverage = "on_revision_date"
    elif following is not None:
        coverage = "between_revisions"
    else:
        coverage = "last_recorded"

    report = {
        "rule": "pdb_revision_as_of@1",
        "query": {
            "pdb_id": accession,
            "as_of": day,
            "history_revision": history_revision,
            "include_entry": include_entry,
        },
        "basis": {
            "directory": _audit_reference(directory) if directory else None,
            "header": _audit_reference(header),
            "category": "pdbx_audit_revision_history",
            "data_content_type": "Structure model",
        },
        "coverage": coverage,
        "revision": deepcopy(selected),
        "next_revision": deepcopy(following),
        "file_status": "not_applicable" if selected is None else "not_requested",
        "entry": None,
    }
    if selected is None or not include_entry:
        return report

    if selected["version"] == version:
        entry = header
    else:
        try:
            entry = read(client, accession, selected["version"])
            if entry["history"] != history[:count]:
                raise ConnectorError(
                    "The selected PDBML header disagrees with the model revision history."
                )
        except RecordNotFoundError:
            report["file_status"] = "not_found"
            return report
        except ConnectorError as exc:
            if getattr(exc, "acquisition_outcome", None) == "unavailable":
                report["file_status"] = "unavailable"
                return report
            report["file_status"] = (
                "not_queried"
                if isinstance(exc, (NotArchivedError, OfflineError))
                else "failed"
            )
            exc.revision_selection = report
            raise
    report.update(file_status="verified", entry=entry)
    return report
