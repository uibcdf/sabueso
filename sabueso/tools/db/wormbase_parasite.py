"""Release-bound WormBase ParaSite family rows and exact protein FASTA records."""

import gzip
import re
import zlib
from hashlib import sha256
from http.client import HTTPException
from io import BytesIO
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode

from sabueso._private.argdigest import arg_digest
from sabueso._private.argdigest.argument.expected_record_sha256 import (
    digest_expected_record_sha256,
)
from sabueso._private.argdigest.argument.expected_sequence_sha256 import (
    digest_expected_sequence_sha256,
)
from sabueso._private.argdigest.argument.expected_sha256 import digest_expected_sha256
from sabueso._private.argdigest.argument.family_id import digest_family_id
from sabueso._private.argdigest.argument.peptide_id import digest_peptide_id
from sabueso._private.argdigest.argument.project import digest_project
from sabueso._private.argdigest.argument.projects import digest_projects
from sabueso._private.argdigest.argument.release import digest_release
from sabueso.core.errors import (
    ArgumentError,
    ConnectorError,
    RecordNotFoundError,
    StorageError,
)
from sabueso.core.snapshot import canonical_json
from sabueso.core.source_acquisition import (
    acquisition,
    capture_acquisitions,
    missing_fixture,
)
from sabueso.mappings.wormbase_parasite import (
    COLUMNS,
    SOURCE,
    archive_url,
    dataset_release,
    map_family_records,
    project_catalog,
)
from sabueso.tools.card.supplied_fasta import _selected_record
from sabueso.tools.db._http import _kept, request, stamp, urlopen
from sabueso.tools.db._record import online, source_record

MART = "https://parasite.wormbase.org/biomart/martservice"
DATASETS = MART + "?type=datasets&mart=parasite_mart"
FILTERS = (
    MART
    + "?type=filters&dataset=wbps_gene&virtualSchema=parasite_mart&mart=parasite_mart"
)
LIMITS = {
    "datasets": 256 * 1024,
    "filters": 2 * 1024**2,
    "family": 8 * 1024**2,
    "protein": 32 * 1024**2,
}
EXPANDED_BYTES = 128 * 1024**2


def _summarize(result, query, fixture, requests):
    if isinstance(result, Exception):
        return {}
    body, _, retrieved = result
    return {
        "outcome": "received",
        "count": 1,
        "retrieved_at": retrieved,
        "response_identity": {
            "basis": "original_bytes",
            "hash": f"sha256:{sha256(body).hexdigest()}",
        },
    }


class OnlineWormBaseParaSiteClient:
    def __init__(self, timeout=45.0):
        self.timeout = timeout

    @acquisition(SOURCE, "fetch", summarize=_summarize)
    def fetch(self, resource, url, form=None):
        retrieval = stamp(SOURCE)
        target = request(url, data=form.encode("ascii") if form else None)
        try:
            with urlopen(
                target, timeout=self.timeout, max_response_bytes=LIMITS[resource]
            ) as answer:
                if answer.status != 200:
                    raise ConnectorError(
                        f"Unexpected HTTP {answer.status} for {SOURCE} {resource}."
                    )
                return answer.read(), _kept(answer.headers), retrieval.value
        except HTTPError as error:
            error.close()
            if resource == "protein" and error.code == 404:
                raise RecordNotFoundError(
                    f"No release protein archive at {url}."
                ) from error
            raise ConnectorError(
                f"{SOURCE} {resource} returned HTTP {error.code}."
            ) from error
        except (URLError, HTTPException, OSError) as error:
            raise ConnectorError(
                f"{SOURCE} {resource} retrieval failed: {error}"
            ) from error


class FixtureWormBaseParaSiteClient:
    """Local response bytes keyed by (URL, encoded form or None)."""

    def __init__(self, responses):
        self.responses = responses

    @acquisition(SOURCE, "fetch", fixture=True, summarize=_summarize)
    def fetch(self, resource, url, form=None):
        if (url, form) not in self.responses:
            raise missing_fixture(f"{SOURCE} {resource} fixture unavailable.")
        return self.responses[url, form], {}, None


def _read(fetch, resource, url, form=None):
    body, headers, retrieved = fetch(resource, url, form)
    if not isinstance(body, bytes) or len(body) > LIMITS[resource]:
        raise ConnectorError(f"Invalid or oversized {SOURCE} {resource} response.")
    receipt = {
        "url": url,
        "headers": _kept(headers),
        "retrieved_at": retrieved,
        "sha256": sha256(body).hexdigest(),
        "size": len(body),
    }
    if form is not None:
        receipt["request_sha256"] = sha256(form.encode("ascii")).hexdigest()
    if resource == "protein":
        return body, receipt
    try:
        receipt["text"] = body.decode("utf-8")
    except UnicodeError as error:
        raise ConnectorError(f"Invalid UTF-8 in BioMart {resource}.") from error
    return receipt


def _xml(projects, family_filter, family_id):
    attributes = "".join(f'<Attribute name="{name}"/>' for name in COLUMNS)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Query virtualSchemaName="parasite_mart" formatter="TSV" header="0" '
        'uniqueRows="0" count="" datasetConfigVersion="0.6" completionStamp="1">'
        '<Dataset name="wbps_gene" interface="default">'
        f'<Filter name="species_id_1010" value="{",".join(projects)}"/>'
        f'<Filter name="{family_filter}" value="{family_id}"/>'
        f"{attributes}</Dataset></Query>"
    )


def _family(family_id, projects, release, fetch):
    family_id = digest_family_id(family_id)
    projects = digest_projects(projects)
    release = digest_release(release)
    if not re.fullmatch(r"WBPS[1-9][0-9]*", release):
        raise ArgumentError("Expected a WormBase ParaSite release such as WBPS19.")
    family_filter = "pfam_pf" if family_id.startswith("PF") else "interpro_id"
    datasets = _read(fetch, "datasets", DATASETS)
    current = dataset_release(datasets["text"])
    if current != release:
        raise ConnectorError(
            f"BioMart advertises {current}, requested {release}. Use a matching replay."
        )
    filters = _read(fetch, "filters", FILTERS)
    catalog = project_catalog(filters["text"], family_filter)
    supported = [p for p in projects if p in catalog]
    receipts = {"datasets": datasets, "filters": filters}
    query = {
        "family_id": family_id,
        "filter": family_filter,
        "projects": projects,
        "queried_projects": supported,
        "release": release,
    }
    if supported:
        query["xml"] = _xml(supported, family_filter, family_id)
        receipts["family"] = _read(
            fetch, "family", MART, urlencode({"query": query["xml"]})
        )
    retrieved = receipts.get("family", filters)["retrieved_at"]
    projection = map_family_records(receipts.get("family"), query, retrieved)
    result = source_record(
        SOURCE, "family_records", query, retrieved, release, projection.pop("record")
    )
    result.update(projection, receipts=receipts)
    result["family_sha256"] = sha256(canonical_json(result).encode()).hexdigest()
    return result


@arg_digest()
@capture_acquisitions
def get_family_records(
    family_id, *, projects, release, client=None, skip_digestion=False
):
    """Read Pfam or InterPro matches in explicitly named BioMart genome projects.

    Inspect coverage per project. The record contains every complete native
    row. Each translation points to all its zero-based row indices. A search
    with no supported projects makes no family request.
    """
    return _family(
        family_id, projects, release, online(client, OnlineWormBaseParaSiteClient).fetch
    )


def _selection(result, project, peptide_id):
    """Rebuild the query, scope and row identities from the retained responses."""

    def retained(resource, url, form):
        receipt = result["receipts"][resource]
        return receipt["text"].encode(), receipt["headers"], receipt["retrieved_at"]

    try:
        query = result["query"]
        rebuilt = _family(
            query["family_id"], query["projects"], query["release"], retained
        )
        submitted = {k: v for k, v in result.items() if k != "acquisition_trace"}
        if canonical_json(rebuilt) != canonical_json(submitted):
            raise ArgumentError(
                "Family response differs from its original scope or rows."
            )
    except (KeyError, TypeError, AttributeError, StorageError) as error:
        raise ArgumentError(
            "Expected the complete WormBase ParaSite family result."
        ) from error
    if rebuilt["truncated"]:
        raise ArgumentError("A truncated BioMart search cannot establish a selection.")
    for item in rebuilt["translations"]:
        if (item["project"], item["peptide_id"]) == (project, peptide_id):
            if item["status"] != "selectable":
                raise ArgumentError(f"Cannot open this translation: {item['status']}.")
            row = rebuilt["record"][item["row_indices"][0]]
            return rebuilt, item, row
    raise ArgumentError("No exact project and peptide_id pair in this family response.")


def _protein(body, peptide_id, gene_id):
    try:
        with gzip.GzipFile(fileobj=BytesIO(body)) as stream:
            fasta = stream.read(EXPANDED_BYTES + 1)
    except (OSError, EOFError, zlib.error) as error:
        raise ConnectorError(
            "Invalid or incomplete WormBase ParaSite gzip archive."
        ) from error
    if len(fasta) > EXPANDED_BYTES:
        raise ConnectorError("WormBase ParaSite expanded FASTA exceeds the byte limit.")
    try:
        selected, sequence, normalization = _selected_record(fasta, peptide_id)
    except ArgumentError as error:
        raise ConnectorError(
            f"Invalid WormBase ParaSite FASTA selection: {error}"
        ) from error
    genes = [
        token.removeprefix("gene=")
        for token in normalization["fasta_header"].split()[1:]
        if token.startswith("gene=")
    ]
    if genes and genes != [gene_id]:
        raise ConnectorError(
            "The FASTA gene declaration conflicts with BioMart or is ambiguous."
        )
    return (
        selected.encode(),
        normalization["raw_input_sha256"],
        sha256(sequence.encode()).hexdigest(),
        "matched" if genes else "not_stated",
    )


@arg_digest()
@capture_acquisitions
def get_protein_record(
    source_result,
    *,
    project,
    peptide_id,
    expected_sha256=None,
    expected_record_sha256=None,
    expected_sequence_sha256=None,
    client=None,
    skip_digestion=False,
):
    """Read one exact translation from the release archive of a family result.

    Verify optional SHA-256 pins for the gzip, selected FASTA and normalized
    sequence, respectively. Pass **result["card_input"] to Sabueso's
    get_protein_card_from_fasta to create a reference scoped to this record.
    """
    project = digest_project(project)
    peptide_id = digest_peptide_id(peptide_id)
    expected_sha256 = digest_expected_sha256(expected_sha256)
    expected_record_sha256 = digest_expected_record_sha256(expected_record_sha256)
    expected_sequence_sha256 = digest_expected_sequence_sha256(expected_sequence_sha256)
    family, item, row = _selection(source_result, project, peptide_id)
    release = family["version"]
    url = archive_url(project, row["production_name_1010"], release)
    body, receipt = _read(
        online(client, OnlineWormBaseParaSiteClient).fetch, "protein", url
    )
    if expected_sha256 and expected_sha256 != receipt["sha256"]:
        raise ConnectorError("WormBase ParaSite archive SHA-256 mismatch.")
    selected, record_hash, sequence_hash, gene_check = _protein(
        body, peptide_id, row["wbps_gene_id"]
    )
    if expected_record_sha256 and expected_record_sha256 != record_hash:
        raise ConnectorError("WormBase ParaSite record SHA-256 mismatch.")
    if expected_sequence_sha256 and expected_sequence_sha256 != sequence_hash:
        raise ConnectorError("WormBase ParaSite sequence SHA-256 mismatch.")
    query = {
        "project": project,
        "peptide_id": peptide_id,
        "release": release,
        "family_id": family["query"]["family_id"],
        "family_sha256": family["family_sha256"],
    }
    result = source_record(
        SOURCE, "protein_record", query, receipt["retrieved_at"], release, selected
    )
    result.update(
        archive=receipt,
        gene_check=gene_check,
        record_sha256=record_hash,
        sequence_sha256=sequence_hash,
        translation=item,
        source_assertions=[family["source_assertions"][i] for i in item["row_indices"]],
        card_input={
            "fasta": selected,
            "record_id": peptide_id,
            "taxon_id": int(row["taxonomy_id_1010"]),
            "source_release": release,
            "source_ref": url,
            "artifact_sha256": receipt["sha256"],
            "expected_record_sha256": record_hash,
            "expected_sequence_sha256": sequence_hash,
        },
    )
    return result
