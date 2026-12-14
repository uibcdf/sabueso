"""UniProt: record access (``OnlineUniProtClient``, ``FixtureUniProtClient``), and a
protein card from one UniProt record.

These helpers map a single UniProt entry into a card. They do **not** resolve the
entity: a secondary, demerged or isoform accession is taken as given, no identity links
are added, and no enrichment runs. The card's fields come from that one record, so the
aggregator's subject guard holds (uibcdf/sabueso#21). To resolve a query into a protein
entity, with its identity links, structures and enrichments, use
``resolve_protein_card``.
"""

from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Dict, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request

from sabueso._private.argdigest import arg_digest
from sabueso._private.argdigest.argument.entry_version import (
    CURRENT_ENTRY,
    digest_entry_version,
)
from sabueso.core.errors import ArgumentError, ConnectorError, RecordNotFoundError
from sabueso.core.snapshot import canonical_json, digest
from sabueso.core.source_acquisition import (
    _terminal,
    acquisition,
    capture_acquisitions,
    missing_fixture,
)
from sabueso.mappings import uniprot_history as history
from sabueso.mappings.uniprot_isoforms import (
    isoform_id,
    parse_fasta,
    select_isoform,
    validate_components,
)
from sabueso.tools.db import _unisave
from sabueso.tools.db._http import json_response_budget, stamp, urlopen
from sabueso.tools.db._record import online, source_record
from sabueso.tools.source_snapshot import _json, load_source_snapshot


def load_json(path: str | Path) -> Dict[str, Any]:
    """Load UniProt JSON from a local file."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _now_date() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def create_protein_card_from_json(
    uniprot_json: Dict[str, Any], retrieved_at: str | None = None
) -> Any:
    """Create a Protein Card from one UniProt record (offline, no entity resolution)."""
    from sabueso.core.aggregator import build_card_from_mapping
    from sabueso.mappings.uniprot import map_protein

    mapping = map_protein(uniprot_json, retrieved_at=retrieved_at or _now_date())
    accession = uniprot_json.get("primaryAccession")
    return build_card_from_mapping(
        mapping,
        meta={"entity_type": "protein"},
        entity_subjects={f"uniprot:{accession}"} if accession else None,
    )


def create_protein_card_from_file(
    path: str | Path, retrieved_at: str | None = None
) -> Any:
    """Create a Protein Card from a UniProt JSON file."""
    return create_protein_card_from_json(load_json(path), retrieved_at=retrieved_at)


def create_protein_card(
    uniprot_id: str, retrieved_at: str | None = None, data_dir: str | Path = "temp_data"
) -> Any:
    """
    Create a Protein Card by UniProt ID using a local JSON fixture.

    This is an offline helper. It expects a file named <ID>.json in data_dir.
    """
    path = Path(data_dir) / f"{uniprot_id}.json"
    return create_protein_card_from_file(path, retrieved_at=retrieved_at)


def fetch_uniprot_json(uniprot_id: str) -> Dict[str, Any]:
    """Deprecated: use ``get_entry(accession)["record"]`` (#49)."""
    from sabueso._private.smonitor.outcomes import report_deprecated

    report_deprecated(
        "sabueso.tools.db.uniprot.fetch_uniprot_json",
        'sabueso.tools.db.uniprot.get_entry(accession)["record"]',
    )
    entry, _ = OnlineUniProtClient().fetch_entry(uniprot_id)
    return entry


def create_protein_card_online(uniprot_id: str, retrieved_at: str | None = None) -> Any:
    """Deprecated: use ``sabueso.resolve(accession)``, which resolves the entity (#49)."""
    from sabueso._private.smonitor.outcomes import report_deprecated

    report_deprecated(
        "sabueso.create_protein_card_online", "sabueso.resolve(accession)"
    )
    entry, retrieved = OnlineUniProtClient().fetch_entry(uniprot_id)
    return create_protein_card_from_json(entry, retrieved_at=retrieved_at or retrieved)


# --- Record access (moved from sabueso.resolver.uniprot_client, uibcdf/sabueso#49) ---


UNIPROT_REST = "https://rest.uniprot.org/uniprotkb"
# Lineage and gene loci let the resolver tell paralogs from redundant entries (#55).
SEARCH_FIELDS = (
    "accession,reviewed,organism_name,organism_id,length,sequence,lineage,"
    "xref_veupathdb,xref_geneid"
)
SEARCH_SIZE = 500
_REFSEQ_SIZE = 100


def _refseq_query(identifier):
    from sabueso.tools.db.refseq import exact_accession

    return f"xref:refseq-{exact_accession(identifier)}"


def search_query(name: str, organism: int | str, include_subtaxa: bool = False) -> str:
    """UniProt query for a protein name within an organism (optionally its subtree)."""
    if isinstance(organism, int) or str(organism).isdigit():
        field = "taxonomy_id" if include_subtaxa else "organism_id"
        scope = f"{field}:{organism}"
    else:
        scope = f'organism_name:"{organism}"'
    return f'(protein_name:"{name}") AND ({scope})'


def search_key(name: str, organism: int | str, include_subtaxa: bool = False) -> str:
    """File stem used for saved search responses."""
    suffix = "_subtaxa" if include_subtaxa else ""
    return f"{name.replace(' ', '_')}__{str(organism).replace(' ', '_')}{suffix}"


def _version_request(identifier, entry_version):
    accession = history.accession(identifier)
    version = digest_entry_version(entry_version)
    if version is CURRENT_ENTRY:
        raise ArgumentError("UniSave requires an explicit entry version.")
    return accession, version


def _version_summary(result, query, fixture, requests):
    if isinstance(result, Exception):
        return {"outcome": _terminal(result, fixture, requests)}
    return {
        "outcome": "received",
        "count": 1,
        "retrieved_at": result["retrieved_at"],
        "source_version": {
            "value": result["version"],
            "basis": "native_DT_entry_version",
        },
        "sequence_version": result["sequence_version"],
        "response_release": result["response_release"],
        "response_identity": {
            "basis": "UniSave_flat_file",
            "hash": "sha256:" + result["sha256"],
        },
    }


def _version_response(document, accession, version, retrieved_at, release=None):
    data = history.parse_entry_version(document, accession, version)
    return {
        "record": document,
        "retrieved_at": retrieved_at,
        "version": str(data["entry_version"]),
        "sequence_version": data["sequence_version"],
        "sha256": data["sha256"],
        "response_release": release,
    }


class OnlineUniProtClient:
    def __init__(self, timeout: float = 30.0) -> None:
        self.timeout = timeout

    @acquisition("UniProt", "entry_versions", summarize=_unisave.summarize)
    def fetch_entry_versions(self, identifier):
        return _unisave.download(identifier, self.timeout)

    @acquisition("UniProt", "entry_version", summarize=_version_summary)
    def fetch_entry_version(self, identifier, entry_version):
        accession, version = _version_request(identifier, entry_version)
        retrieval = stamp("UniProt")
        try:
            with urlopen(
                history.version_url(accession, version),
                timeout=self.timeout,
                max_response_bytes=history.MAX_BYTES,
            ) as response:
                if response.status != 200:
                    raise ConnectorError("Expected a complete UniSave response.")
                document = response.read().decode("utf-8")
                release = response.headers.get("X-UniProt-Release")
        except HTTPError as exc:
            exc.close()
            if exc.code == 404:
                raise RecordNotFoundError(
                    f"UniSave did not find {accession} version {version}."
                ) from exc
            raise ConnectorError(
                f"UniSave request failed with HTTP {exc.code}."
            ) from exc
        except (OSError, UnicodeError) as exc:
            raise ConnectorError("Cannot read the UniSave response.") from exc
        return _version_response(document, accession, version, retrieval.value, release)

    @acquisition("UniProt", "search")
    def refseq_links(self, identifier):
        query = _refseq_query(identifier)
        params = urlencode(
            {
                "query": query,
                "format": "json",
                "size": _REFSEQ_SIZE,
                "fields": "accession,xref_refseq,xref_alphafolddb",
            }
        )
        retrieved = stamp("UniProt")
        try:
            with (
                json_response_budget(8 * 1024**2),
                urlopen(
                    f"{UNIPROT_REST}/search?{params}",
                    timeout=self.timeout,
                    expect_json=True,
                ) as response,
            ):
                data = _json(response.read().decode("utf-8"))
                total = response.headers.get("X-Total-Results")
                release = response.headers.get("X-UniProt-Release")
                if (
                    not isinstance(data, dict)
                    or "results" not in data
                    or "messages" in data
                ):
                    raise ValueError("Missing UniProtKB results.")
                return {
                    "query": query,
                    "total": int(total) if total is not None else None,
                    "release": release,
                    "retrieved_at": retrieved.value,
                    "results": data["results"],
                }
        except (HTTPError, URLError, OSError, ValueError, RecursionError) as error:
            if isinstance(error, HTTPError):
                error.close()
            raise ConnectorError(
                "UniProtKB RefSeq cross-reference search failed."
            ) from error

    @acquisition("UniProt", "entry")
    def fetch_entry(self, accession: str) -> Tuple[Dict[str, Any], str]:
        request = Request(
            f"{UNIPROT_REST}/{accession}.json", headers={"Accept": "application/json"}
        )
        retrieval = stamp("UniProt")
        try:
            with urlopen(request, timeout=self.timeout, expect_json=True) as resp:  # nosec - trusted endpoint
                return json.loads(resp.read().decode("utf-8")), retrieval.value
        except HTTPError as exc:
            exc.close()
            if exc.code == 404:
                raise RecordNotFoundError(f"UniProt has no record {accession}") from exc
            raise ConnectorError(
                f"UniProt request for {accession} failed: HTTP {exc.code}"
            ) from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise ConnectorError(
                f"UniProt request for {accession} failed: {exc}"
            ) from exc

    @acquisition("UniProt", "search")
    def search(
        self, name: str, organism: int | str, include_subtaxa: bool = False
    ) -> Dict[str, Any]:
        """Search entries by protein name and organism.

        ``total`` may exceed ``len(results)`` when the search is truncated.
        """
        query = search_query(name, organism, include_subtaxa)
        params = urlencode(
            {
                "query": query,
                "fields": SEARCH_FIELDS,
                "format": "json",
                "size": SEARCH_SIZE,
            }
        )
        retrieval = stamp("UniProt")
        try:
            with urlopen(  # nosec - trusted endpoint
                f"{UNIPROT_REST}/search?{params}",
                timeout=self.timeout,
                expect_json=True,
            ) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                results = data.get("results", [])
                total = int(resp.headers.get("X-Total-Results", len(results)))
                release = resp.headers.get("X-UniProt-Release")
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
            if isinstance(exc, HTTPError):
                exc.close()
            raise ConnectorError(f"UniProt search {query!r} failed: {exc}") from exc
        return {
            "query": query,
            "total": total,
            "release": release,
            "retrieved_at": retrieval.value,
            "results": results,
        }

    @acquisition("UniProt", "search")
    def search_pages(self, name, organism, include_subtaxa=False):
        """Capture full UniProtKB results with a bounded continuation chain."""
        from sabueso.tools.db.uniref import _next

        query = search_query(name, organism, include_subtaxa)
        endpoint = f"{UNIPROT_REST}/search"
        parameters = {"query": query, "format": "json", "size": str(SEARCH_SIZE)}
        url = f"{endpoint}?{urlencode(parameters)}"
        requested = set()
        pages, results = [], []
        total = release = gap = None
        retrieval = stamp("UniProt")
        while url:
            parsed = urlsplit(url)
            arguments = parse_qs(parsed.query)
            if (
                (parsed.scheme, parsed.netloc, parsed.path)
                != (
                    "https",
                    "rest.uniprot.org",
                    "/uniprotkb/search",
                )
                or parsed.fragment
                or arguments.get("query") != [query]
            ):
                gap = "foreign_continuation"
                break
            if url in requested or len(requested) == 100:
                gap = "continuation_cycle_or_limit"
                break
            requested.add(url)
            try:
                with urlopen(url, timeout=self.timeout, expect_json=True) as resp:  # nosec - verified UniProt endpoint
                    native = json.load(resp)
                    count = resp.headers.get("X-Total-Results")
                    count = int(count) if count is not None else None
                    page_release = resp.headers.get("X-UniProt-Release")
                    next_url = _next(resp.headers.get("Link"))
                if not isinstance(native, dict) or not isinstance(
                    native.get("results"), list
                ):
                    raise ValueError("Malformed UniProt search response.")
                if pages and (page_release != release or count != total):
                    raise ValueError("UniProt changed release or total across pages.")
            except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
                if isinstance(exc, HTTPError):
                    exc.close()
                if not pages:
                    raise ConnectorError(f"UniProt search failed: {exc}") from exc
                gap = "missing_or_incompatible_continuation"
                break
            total, release = count, page_release
            results.extend(native["results"])
            pages.append(
                {"url": url, "release": release, "total": count, "record": native}
            )
            url = next_url
        if gap is None and total is not None and total != len(results):
            gap = "reported_total_differs"
        return {
            "query": query,
            "total": total,
            "release": release,
            "retrieved_at": retrieval.value,
            "results": results,
            "pages": pages,
            "coverage_gap": gap,
        }


class FixtureUniProtClient:
    """Serve saved UniProt REST responses.

    Entries come from ``<directory>/<accession>.json`` and searches from
    ``<directory>/uniprot_search/<search_key>.json``. Identifiers or search keys listed in
    ``failing`` simulate a source failure.
    """

    def __init__(
        self,
        directory: str | Path = "temp_data",
        retrieved_at: str = "fixture",
        failing: set[str] | None = None,
    ) -> None:
        self.directory = Path(directory)
        self.retrieved_at = retrieved_at
        self.failing = set(failing or ())

    @acquisition(
        "UniProt", "entry_versions", fixture=True, summarize=_unisave.summarize
    )
    def fetch_entry_versions(self, identifier):
        return _unisave.fixture(
            identifier, self.directory, self.retrieved_at, self.failing
        )

    @acquisition("UniProt", "entry_version", fixture=True, summarize=_version_summary)
    def fetch_entry_version(self, identifier, entry_version):
        accession, version = _version_request(identifier, entry_version)
        if accession in self.failing:
            raise ConnectorError("UniSave request failed (simulated).")
        path = self.directory / "unisave" / f"{accession}.v{version}.txt"
        try:
            with path.open("rb") as stream:
                raw = stream.read(history.MAX_BYTES + 1)
            document = raw.decode("utf-8")
        except FileNotFoundError as exc:
            raise missing_fixture(f"Missing UniSave fixture {path.name}.") from exc
        except (OSError, UnicodeError) as exc:
            raise ConnectorError("Cannot read the UniSave fixture.") from exc
        return _version_response(document, accession, version, self.retrieved_at)

    @acquisition("UniProt", "search", fixture=True)
    def refseq_links(self, identifier):
        from sabueso.tools.db.refseq import exact_accession

        path = self.directory / "refseq" / f"{exact_accession(identifier)}.json"
        if identifier in self.failing:
            raise ConnectorError("UniProtKB RefSeq search failed (simulated).")
        if not path.is_file():
            raise missing_fixture("The UniProtKB RefSeq search fixture is unavailable.")
        try:
            saved = _json(path.read_text(encoding="utf-8"))
            return {**saved, "retrieved_at": self.retrieved_at}
        except (OSError, TypeError, ValueError, RecursionError) as error:
            raise ConnectorError(
                "Unreadable UniProtKB RefSeq search fixture."
            ) from error

    @acquisition("UniProt", "entry", fixture=True)
    def fetch_entry(self, accession: str) -> Tuple[Dict[str, Any], str]:
        if accession in self.failing:
            raise ConnectorError(f"UniProt request for {accession} failed (simulated)")
        path = self.directory / f"{accession}.json"
        if not path.is_file():
            raise RecordNotFoundError(f"UniProt has no record {accession}")
        return json.loads(path.read_text(encoding="utf-8")), self.retrieved_at

    @acquisition("UniProt", "search", fixture=True)
    def search(
        self, name: str, organism: int | str, include_subtaxa: bool = False
    ) -> Dict[str, Any]:
        key = search_key(name, organism, include_subtaxa)
        if key in self.failing:
            raise ConnectorError(f"UniProt search {key} failed (simulated)")
        path = self.directory / "uniprot_search" / f"{key}.json"
        if not path.is_file():
            raise missing_fixture(f"No saved UniProt search response for {key}")
        saved = json.loads(path.read_text(encoding="utf-8"))
        return {**saved, "retrieved_at": self.retrieved_at}


# --- Public source access (uibcdf/sabueso#49) -----------------------------------------


@arg_digest()
@capture_acquisitions
def get_refseq_links(identifier, *, client=None, skip_digestion=False):
    """Read one bounded UniProtKB search page with RefSeq and AlphaFold DB links."""
    from sabueso.tools.db.refseq import exact_accession

    accession = exact_accession(identifier)
    result = online(client, OnlineUniProtClient).refseq_links(accession)
    total = result.get("total")
    rows = result.get("results")
    if (
        result.get("query") != _refseq_query(accession)
        or not isinstance(rows, list)
        or len(rows) > _REFSEQ_SIZE
        or (total is not None and (type(total) is not int or total < len(rows)))
    ):
        raise ConnectorError("Invalid UniProtKB RefSeq search page.")
    return source_record(
        "UniProt",
        "refseq_links",
        {"query": result["query"], "size": _REFSEQ_SIZE},
        result["retrieved_at"],
        result.get("release"),
        {"total": total, "results": rows},
        truncated=None if total is None else total > len(rows),
    )


def _isoform_parent_summary(result, query, fixture, requests):
    if isinstance(result, Exception):
        return {"outcome": _terminal(result, fixture, requests)}
    _, status = select_isoform(result["record"], query["identifier"])
    out = {
        "outcome": "received",
        "count": 1,
        "retrieved_at": result.get("retrieved_at"),
        "source_version": {
            "value": (result["record"].get("entryAudit") or {}).get("entryVersion"),
            "basis": "parent_entry_version",
        },
        "response_identity": {
            "basis": "native_parent_entry",
            "hash": digest(canonical_json(result["record"])),
        },
        "isoform_declaration_status": status,
    }
    if "snapshot_receipt" in result:
        out.update(
            access="supplied_file",
            snapshot_receipt=deepcopy(result["snapshot_receipt"]),
        )
    return out


def _isoform_fasta_summary(result, query, fixture, requests):
    if isinstance(result, Exception):
        return {"outcome": _terminal(result, fixture, requests)}
    value, _ = parse_fasta(result["record"], query["identifier"])
    out = {
        "outcome": "received",
        "count": 1,
        "sequence_length": len(value),
        "retrieved_at": result.get("retrieved_at"),
        "source_version": {
            "value": None,
            "basis": "isoform_sequence_revision_not_stated",
        },
        "database_release": result.get("database_release"),
        "response_identity": {
            "basis": "native_isoform_FASTA",
            "hash": "sha256:" + hashlib.sha256(result["record"].encode()).hexdigest(),
        },
        "completeness_scope": "one_explicit_isoform; other_isoforms_unqueried",
    }
    if "snapshot_receipt" in result:
        out.update(
            access="supplied_file",
            snapshot_receipt=deepcopy(result["snapshot_receipt"]),
        )
    return out


class OnlineUniProtIsoformClient:
    """Read a native parent declaration and one explicitly requested isoform FASTA."""

    def __init__(self, timeout=30.0):
        self.timeout = timeout

    @acquisition("UniProt", "isoform_parent", summarize=_isoform_parent_summary)
    def parent(self, identifier):
        identifier = isoform_id(identifier)
        retrieval = stamp("UniProt")
        try:
            with urlopen(
                f"{UNIPROT_REST}/{identifier.rsplit('-', 1)[0]}.json",
                timeout=self.timeout,
                expect_json=True,
            ) as response:
                payload = _json(response.read().decode("utf-8"))
        except (HTTPError, URLError, OSError, ValueError, UnicodeError) as error:
            if isinstance(error, HTTPError):
                error.close()
            raise ConnectorError(
                f"UniProt isoform parent access failed: {error}"
            ) from error
        select_isoform(payload, identifier)
        return {"record": payload, "retrieved_at": retrieval.value}

    @acquisition("UniProt", "isoform_fasta", summarize=_isoform_fasta_summary)
    def sequence(self, identifier):
        identifier = isoform_id(identifier)
        retrieval = stamp("UniProt")
        try:
            with urlopen(
                f"{UNIPROT_REST}/{identifier}.fasta", timeout=self.timeout
            ) as response:
                document = response.read().decode("utf-8")
                release = response.headers.get("X-UniProt-Release")
        except (HTTPError, URLError, OSError, UnicodeError) as error:
            if isinstance(error, HTTPError):
                error.close()
            raise ConnectorError(
                f"UniProt isoform FASTA access failed: {error}"
            ) from error
        parse_fasta(document, identifier)
        return {
            "record": document,
            "retrieved_at": retrieval.value,
            "version": None,
            "database_release": release,
        }


class FixtureUniProtIsoformClient:
    """Unmodified parent JSON and explicit FASTA files in ``uniprot_isoforms``."""

    def __init__(self, directory="temp_data", retrieved_at=None):
        self.directory = Path(directory) / "uniprot_isoforms"
        self.retrieved_at = retrieved_at

    @acquisition(
        "UniProt", "isoform_parent", fixture=True, summarize=_isoform_parent_summary
    )
    def parent(self, identifier):
        identifier = isoform_id(identifier)
        accession = identifier.rsplit("-", 1)[0]
        path = self.directory / f"{accession}.json"
        if not path.is_file():
            raise missing_fixture(
                f"UniProt isoform parent fixture is unavailable: {path}"
            )
        result = load_source_snapshot(
            path,
            source_metadata={
                "source": "UniProt",
                "kind": "isoform_parent",
                "query": {"accession": accession},
                "retrieved_at": self.retrieved_at,
            },
        )
        select_isoform(result["record"], identifier)
        return result

    @acquisition(
        "UniProt", "isoform_fasta", fixture=True, summarize=_isoform_fasta_summary
    )
    def sequence(self, identifier):
        identifier = isoform_id(identifier)
        path = self.directory / f"{identifier}.fasta"
        if not path.is_file():
            raise missing_fixture(
                f"UniProt isoform FASTA fixture is unavailable: {path}"
            )
        try:
            raw = path.read_bytes()
            document = raw.decode("utf-8")
        except (OSError, UnicodeError) as error:
            raise ConnectorError(
                f"UniProt isoform FASTA fixture is unreadable: {error}"
            ) from error
        parse_fasta(document, identifier)
        return {
            "record": document,
            "retrieved_at": self.retrieved_at,
            "version": None,
            "database_release": None,
            "snapshot_receipt": {
                "format": "sabueso.uniprot_supplied_isoform_fasta@1",
                "access": "supplied_file",
                "path": str(path.resolve()),
                "read_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "document_sha256": hashlib.sha256(raw).hexdigest(),
                "file_format": "fasta",
                "source_metadata_basis": "fixture_client_declaration",
                "source_access_observed": False,
            },
        }


@arg_digest()
@capture_acquisitions
def get_isoform_sequence(identifier, client=None, skip_digestion=False):
    """Read one source-declared isoform sequence without reconstructing variants.

    The parent JSON and selected FASTA retain separate times and hashes. Unknown,
    not-described and external sequences remain unqueried; names never define IDs.
    The result does not enrich a card or query all isoforms automatically.
    """
    identifier = isoform_id(identifier)
    client = online(client, OnlineUniProtIsoformClient)
    result = client.parent(identifier)
    if not isinstance(result, dict) or result.get("truncated", False) is not False:
        raise ConnectorError("UniProt isoform parent client response is malformed.")
    _, status = select_isoform(result.get("record"), identifier)
    native_version = (result["record"].get("entryAudit") or {}).get("entryVersion")
    if result.get("version") is not None and str(result["version"]) != str(
        native_version
    ):
        raise ConnectorError(
            "UniProt parent client revision differs from the native audit."
        )
    parent = source_record(
        "UniProt",
        "isoform_parent",
        {"accession": identifier.rsplit("-", 1)[0]},
        result.get("retrieved_at"),
        native_version,
        deepcopy(result["record"]),
        truncated=False,
    )
    if "snapshot_receipt" in result:
        parent["snapshot_receipt"] = deepcopy(result["snapshot_receipt"])
    sequence = None
    if status == "declared":
        received = client.sequence(identifier)
        if (
            not isinstance(received, dict)
            or received.get("version") is not None
            or received.get("truncated", False) is not False
        ):
            raise ConnectorError(
                "UniProt isoform FASTA client revision/response is unsupported."
            )
        parse_fasta(received.get("record"), identifier)
        sequence = source_record(
            "UniProt",
            "isoform_fasta",
            {"isoform_id": identifier},
            received.get("retrieved_at"),
            None,
            received["record"],
            truncated=False,
        )
        sequence["database_release"] = received.get("database_release")
        if "snapshot_receipt" in received:
            sequence["snapshot_receipt"] = deepcopy(received["snapshot_receipt"])
    _, status, _ = validate_components(parent, sequence, identifier)
    return source_record(
        "UniProt",
        "isoform_sequence",
        {"isoform_id": identifier},
        (sequence or parent).get("retrieved_at"),
        None,
        {
            "parent_entry": parent,
            "isoform_sequence": sequence,
            "selection_status": status,
        },
        truncated=False,
    )


@arg_digest()
@capture_acquisitions
def get_entry_versions(identifier: str, client=None, skip_digestion=False):
    """Read the UniSave index for a primary accession, retaining the native rows.

    The history is ordered by entry version. Each row points back to the
    original response through its zero-based record_index.
    """
    return _unisave.read_versions(
        online(client, OnlineUniProtClient), history.accession(identifier)
    )


@arg_digest()
@capture_acquisitions
def get_entry_as_of(
    identifier: str,
    as_of: date | str,
    *,
    include_entry: bool = True,
    client: Any = None,
    skip_digestion: bool = False,
):
    """Select the last UniSave entry version released on or before a day.

    Pass a calendar date or YYYY-MM-DD. Use include_entry=False to skip the
    flat file. Only a verified file supplies entry. After the last documented
    release the result identifies the last recorded version in this index.
    """
    from sabueso._private.argdigest.argument.as_of import digest_as_of
    from sabueso._private.argdigest.argument.include_entry import digest_include_entry

    return _unisave.read_as_of(
        online(client, OnlineUniProtClient),
        history.accession(identifier),
        digest_as_of(as_of),
        digest_include_entry(include_entry),
        _read_entry_version,
    )


@arg_digest()
@capture_acquisitions
def compare_annotation(
    identifier: str,
    annotation: str,
    *,
    before: date | str,
    after: date | str,
    pdb_id: str | None = None,
    client: Any = None,
    skip_digestion: bool = False,
):
    """Compare two release days in one UniSave history.

    Choose "canonical_sequence" or "pdb_chains" with a specific pdb_id.
    The latter compares literal UniProt chain ranges. Each side retains
    its selected entry and original statements. value_changed is None
    when either day lacks one supported value within the history.
    """
    from sabueso._private.argdigest._shared import UNISAVE_COMPARISON
    from sabueso._private.argdigest.argument.after import digest_after
    from sabueso._private.argdigest.argument.annotation import digest_annotation
    from sabueso._private.argdigest.argument.before import digest_before
    from sabueso._private.argdigest.argument.pdb_id import digest_pdb_id

    accession = history.accession(identifier)
    annotation = digest_annotation(annotation, UNISAVE_COMPARISON)
    before = digest_before(before, UNISAVE_COMPARISON)
    after = digest_after(after, UNISAVE_COMPARISON)
    pdb_id = digest_pdb_id(pdb_id, UNISAVE_COMPARISON)
    if before > after:
        raise ArgumentError(
            "The first day cannot follow the second.", argument="before"
        )
    if annotation == "pdb_chains" and pdb_id is None:
        raise ArgumentError(
            "Supply the PDB accession for pdb_chains.", argument="pdb_id"
        )
    if annotation == "canonical_sequence" and pdb_id is not None:
        raise ArgumentError("Omit pdb_id for canonical_sequence.", argument="pdb_id")
    return _unisave.compare_annotation(
        online(client, OnlineUniProtClient),
        accession,
        annotation,
        before,
        after,
        pdb_id,
        _read_entry_version,
    )


@arg_digest()
@capture_acquisitions
def get_entry_version(identifier, entry_version, client=None, skip_digestion=False):
    """Read one exact UniSave flat file. The version is the UniProtKB entry number."""
    accession, version = _version_request(identifier, entry_version)
    return _read_entry_version(online(client, OnlineUniProtClient), accession, version)


def _read_entry_version(client, accession, version, *, revision=None):
    fetch = getattr(client, "fetch_entry_version", None)
    if not callable(fetch):
        raise ConnectorError("The client cannot fetch a UniSave entry version.")
    received = fetch(accession, version)
    query = {"accession": accession, "entry_version": version}
    if not isinstance(received, dict) or received.get("truncated", False) is not False:
        raise ConnectorError("Expected one complete UniSave client response.")
    document = received.get("record")
    data = history.parse_entry_version(document, accession, version)
    if revision is not None:
        history.check_selected_entry(data, revision)
    url = history.version_url(accession, version)
    for key, expected in (
        ("source", "UniProt"),
        ("kind", "entry_version"),
        ("version", str(version)),
        ("sha256", data["sha256"]),
        ("sequence_version", data["sequence_version"]),
        ("url", url),
        ("query", query),
    ):
        observed = received.get(key)
        if key == "version" and type(observed) is int:
            observed = str(observed)
        if observed is not None and canonical_json(observed) != canonical_json(
            expected
        ):
            raise ConnectorError(
                f"UniSave client {key} differs from the requested record."
            )
    envelope = source_record(
        "UniProt",
        "entry_version",
        query,
        received.get("retrieved_at"),
        version,
        document,
        truncated=False,
    )
    return {
        **envelope,
        "sha256": data["sha256"],
        "url": url,
        "response_release": received.get("response_release"),
    }


@arg_digest()
@capture_acquisitions
def get_entry(identifier: str, client: Any = None, skip_digestion: bool = False):
    """The UniProtKB entry of an accession, in a provenance envelope.

    ``version`` is the entry version. Raises RecordNotFoundError or ConnectorError.
    """
    entry, retrieved_at = online(client, OnlineUniProtClient).fetch_entry(identifier)
    if not isinstance(entry, dict) or (
        entry.get("entryAudit") is not None
        and not isinstance(entry["entryAudit"], dict)
    ):
        raise ConnectorError("UniProt entry or entry audit response is malformed.")
    version = (entry.get("entryAudit") or {}).get("entryVersion")
    return source_record(
        "UniProt", "entry", {"accession": identifier}, retrieved_at, version, entry
    )


@arg_digest()
@capture_acquisitions
def search(
    name: str,
    organism: int | str,
    include_subtaxa: bool = False,
    client: Any = None,
    skip_digestion: bool = False,
):
    """UniProtKB entries whose protein name matches, within an organism (NCBI taxonomy
    id or name; ``include_subtaxa`` adds strains and other taxa below it)."""
    result = online(client, OnlineUniProtClient).search(name, organism, include_subtaxa)
    return source_record(
        "UniProt",
        "search",
        {"name": name, "organism": organism, "include_subtaxa": include_subtaxa},
        result.get("retrieved_at"),
        result.get("release"),
        {"total": result.get("total"), "results": result.get("results")},
    )


class UniProtResult:
    """A detached UniProt entry or search result navigable without a client."""

    def __init__(self, envelope):
        self._envelope = deepcopy(
            {
                key: value
                for key, value in envelope.items()
                if key != "acquisition_trace"
            }
        )
        self._sections = (
            history.version_sections(self._envelope)
            if self._envelope["kind"] == "entry_version"
            else self._envelope["record"]
        )

    @property
    def original(self):
        return deepcopy(self._envelope)

    @property
    def coverage(self):
        record = self._envelope["record"]
        if self._envelope["kind"] == "entry_version":
            return {
                "scope": "unisave_entry_version",
                "status": "received",
                "version": self._envelope["version"],
                "sequence_version": self._sections["sequence_version"],
            }
        if self._envelope["kind"] == "entry":
            return {
                "scope": "uniprotkb_entry",
                "status": "received",
                "version": self._envelope["version"],
            }
        total = record.get("total")
        received = len(record.get("results") or [])
        return {
            "scope": "uniprotkb_search_projection",
            "status": (
                "complete"
                if total == received and not record.get("coverage_gap")
                else "partial"
            ),
            "received": received,
            "reported_total": total,
            "version": self._envelope["version"],
            "reason": record.get("coverage_gap"),
        }

    @property
    def acquisition_trace(self):
        return deepcopy(getattr(self, "_acquisition_trace", None))

    def sections(self):
        return tuple(self._sections)

    def section(self, key):
        return deepcopy(self._sections[key])


@capture_acquisitions
@arg_digest()
def explore_entry(
    identifier: str,
    client: Any = None,
    skip_digestion: bool = False,
    *,
    entry_version=CURRENT_ENTRY,
):
    """Explore a current UniProtKB entry or an explicit historical UniSave flat file."""
    if entry_version is not CURRENT_ENTRY:
        return UniProtResult(
            get_entry_version(identifier, entry_version, client=client)
        )
    return UniProtResult(get_entry(identifier, client=client))


@capture_acquisitions
@arg_digest()
def explore_search(
    name: str,
    organism: int | str,
    include_subtaxa: bool = False,
    client: Any = None,
    skip_digestion: bool = False,
):
    """Explore the returned matches and coverage of a UniProtKB name search."""
    client = online(client, OnlineUniProtClient)
    paged = getattr(client, "search_pages", None)
    if paged is None:
        return UniProtResult(
            search(name, organism, include_subtaxa=include_subtaxa, client=client)
        )
    result = paged(name, organism, include_subtaxa=include_subtaxa)
    return UniProtResult(
        source_record(
            "UniProt",
            "search",
            {"name": name, "organism": organism, "include_subtaxa": include_subtaxa},
            result["retrieved_at"],
            result["release"],
            {key: result[key] for key in ("total", "results", "pages", "coverage_gap")},
        )
    )


@capture_acquisitions
@arg_digest()
def get_canonical_sequence(
    uniprot_input, client=None, skip_digestion=False, *, entry_version=CURRENT_ENTRY
):
    """Read the native sequence for a current entry, exact version or existing capture."""
    if isinstance(uniprot_input, UniProtResult):
        if entry_version is not CURRENT_ENTRY:
            raise ArgumentError(
                "An existing UniProt capture already selects its revision."
            )
        envelope = uniprot_input.original
    elif entry_version is not CURRENT_ENTRY:
        envelope = get_entry_version(uniprot_input, entry_version, client=client)
    else:
        envelope = get_entry(uniprot_input, client=client)
    if envelope["kind"] == "entry_version":
        statement = history.map_version_sequence(envelope)
        sequence = statement["asserted_value"]
        result = source_record(
            "UniProt",
            "canonical_sequence",
            envelope["query"],
            envelope["retrieved_at"],
            envelope["version"],
            {
                "value": sequence,
                "length": len(sequence),
                "crc64": statement["source_metadata"]["crc64"],
            },
        )
        return {
            **result,
            "source_assertion": statement,
            "sha256": envelope["sha256"],
            "url": envelope["url"],
        }
    if envelope["kind"] != "entry":
        raise ConnectorError("A canonical sequence must come from a UniProtKB entry.")
    record = envelope["record"].get("sequence")
    return source_record(
        "UniProt",
        "canonical_sequence",
        envelope["query"],
        envelope["retrieved_at"],
        envelope["version"],
        record,
    )
