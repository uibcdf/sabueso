"""Bounded UniSave version indexes and day selection for UniProtKB."""

import re
from copy import deepcopy
from hashlib import sha256
from http.client import HTTPException
from urllib.error import HTTPError

from sabueso.core.errors import ConnectorError, RecordNotFoundError
from sabueso.core.source_acquisition import missing_fixture
from sabueso.mappings import uniprot_history as history
from sabueso.tools.db import _http
from sabueso.tools.db._entry_history import select_as_of
from sabueso.tools.db._record import source_record
from sabueso.tools.source_snapshot import _json


def download(identifier, timeout):
    accession = history.accession(identifier)
    retrieval = _http.stamp("UniProt")
    try:
        with _http.json_response_budget(history.MAX_BYTES):
            with _http.urlopen(
                history.versions_url(accession), timeout=timeout, expect_json=True
            ) as response:
                if response.status != 200 or response.headers.get("Link"):
                    raise ConnectorError(
                        "Expected one complete UniSave history response."
                    )
                raw = response.read()
                total = response.headers.get("X-Total-Results")
                release = response.headers.get("X-UniProt-Release")
    except HTTPError as exc:
        exc.close()
        if exc.code == 404:
            raise RecordNotFoundError(
                f"UniSave has no history for {accession}."
            ) from exc
        raise ConnectorError(
            f"UniSave history request failed with HTTP {exc.code}."
        ) from exc
    except (OSError, HTTPException, RecursionError) as exc:
        raise ConnectorError("Cannot read the UniSave history response.") from exc
    if total is not None:
        if not re.fullmatch(r"[0-9]{1,10}", total):
            raise ConnectorError("Invalid UniSave history count.")
        total = int(total)
    return {
        "record": raw,
        "retrieved_at": retrieval.value,
        "response_release": release,
        "total": total,
    }


def fixture(identifier, directory, retrieved_at, failing):
    accession = history.accession(identifier)
    if accession in failing:
        raise ConnectorError("UniSave request failed (simulated).")
    path = directory / "unisave" / f"{accession}.json"
    try:
        with path.open("rb") as stream:
            raw = stream.read(history.MAX_BYTES + 1)
    except FileNotFoundError as exc:
        raise missing_fixture(f"Missing UniSave fixture {path.name}.") from exc
    except OSError as exc:
        raise ConnectorError("Cannot read the UniSave history fixture.") from exc
    if len(raw) > history.MAX_BYTES:
        raise ConnectorError("Oversized UniSave history fixture.")
    return {"record": raw, "retrieved_at": retrieved_at}


def summarize(result, query, fixture, requests):
    """Cite the bytes received independently of subsequent interpretation."""
    if isinstance(result, Exception):
        return {}
    release = result.get("response_release")
    return {
        "outcome": "received",
        "count": 1,
        "retrieved_at": result["retrieved_at"],
        "source_version": {
            "value": release,
            "basis": "database_release" if release else "not_stated",
        },
        "response_identity": {
            "basis": "original_bytes",
            "hash": "sha256:" + sha256(result["record"]).hexdigest(),
        },
    }


def read_versions(client, accession):
    fetch = getattr(client, "fetch_entry_versions", None)
    if not callable(fetch):
        raise ConnectorError("The client cannot fetch a UniSave version history.")
    received = fetch(accession)
    if (
        not isinstance(received, dict)
        or received.get("truncated", False) is not False
        or received.get("next")
        or received.get("link")
    ):
        raise ConnectorError("Expected one complete UniSave history response.")
    raw = received.get("record")
    if not isinstance(raw, bytes) or not 0 < len(raw) <= history.MAX_BYTES:
        raise ConnectorError("Expected bounded UniSave history bytes.")
    query = {"accession": accession}
    url = history.versions_url(accession)
    fingerprint = sha256(raw).hexdigest()
    release = received.get("response_release")
    for value in (release, received.get("retrieved_at")):
        if value is not None and (not isinstance(value, str) or not value.strip()):
            raise ConnectorError("Invalid UniSave history retrieval metadata.")
    for key, expected in (
        ("source", "UniProt"),
        ("kind", "entry_versions"),
        ("query", query),
        ("url", url),
        ("sha256", fingerprint),
        ("version", release),
    ):
        if key in received and received[key] != expected:
            raise ConnectorError(
                f"UniSave history {key} differs from the request or response."
            )
    try:
        record = _json(raw.decode("utf-8"))
    except (ValueError, RecursionError) as exc:
        raise ConnectorError("Invalid UniSave history JSON.") from exc
    revisions = history.entry_history(record, accession)
    total = received.get("total")
    if total is not None and (type(total) is not int or total != len(revisions)):
        raise ConnectorError("UniSave history count differs from the returned rows.")
    return {
        **source_record(
            "UniProt",
            "entry_versions",
            query,
            received.get("retrieved_at"),
            release,
            record,
            truncated=False,
        ),
        "url": url,
        "sha256": fingerprint,
        "reported_total": total,
        "history": revisions,
        "versions": [row["version"] for row in revisions],
    }


def read_as_of(client, accession, day, include_entry, read_version):
    index = read_versions(client, accession)
    return _select(index, client, day, include_entry, read_version)


def _select(index, client, day, include_entry, read_version, previous=None):
    accession = index["query"]["accession"]
    revisions = index["history"]
    reference = {
        k: deepcopy(v)
        for k, v in index.items()
        if k not in ("history", "versions", "record")
    }
    reference["count"] = len(revisions)

    def read_entry(position):
        row = revisions[position]
        return read_version(client, accession, row["version"], revision=row)

    return select_as_of(
        revisions,
        rule="unisave_entry_as_of@1",
        query={"accession": accession, "as_of": day, "include_entry": include_entry},
        basis={"index": reference, "date_field": "firstReleaseDate"},
        read_entry=read_entry,
        previous=previous,
    )


def compare_annotation(
    client, accession, annotation, before, after, pdb_id, read_version
):
    """Use one history and at most one acquisition per distinct selected file."""
    index = read_versions(client, accession)
    first = _select(index, client, before, True, read_version)
    last = _select(index, client, after, True, read_version, previous=first)
    for side in (first, last):
        side.update(history.annotation_reading(side["entry"], annotation, pdb_id))

    reason = None
    if any(
        side["coverage"] in ("before_history", "last_recorded")
        for side in (first, last)
    ):
        reason = "date_outside_history"
    elif first["status"] != "known" or last["status"] != "known":
        reason = "two_known_values_required"
    return {
        "rule": "unisave_annotation_comparison@1",
        "query": {
            "accession": accession,
            "annotation": annotation,
            "pdb_id": pdb_id,
            "before": before,
            "after": after,
        },
        "before": first,
        "after": last,
        "value_changed": first["value"] != last["value"] if reason is None else None,
        "reason": reason,
    }
