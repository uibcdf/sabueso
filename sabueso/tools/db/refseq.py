"""Public access to exact NCBI RefSeq protein versions."""

import re
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode

from sabueso._private.argdigest import arg_digest
from sabueso.core.errors import ArgumentError, ConnectorError
from sabueso.core.source_acquisition import acquisition, capture_acquisitions
from sabueso.mappings.refseq import ACCESSION, EXACT, SOURCE, parse_protein
from sabueso.tools.db import _keys
from sabueso.tools.db._http import stamp, urlopen
from sabueso.tools.db._record import online, source_record
from sabueso.tools.db.ncbi_gene import EFETCH

_MAX_RESPONSE_BYTES = 8 * 1024**2


def looks_like_refseq(identifier):
    if not isinstance(identifier, str):
        return False
    prefix, separator, accession = identifier.strip().upper().partition(":")
    if separator:
        return prefix == "REFSEQ"
    return bool(re.fullmatch(ACCESSION, prefix.partition(".")[0], re.ASCII))


def exact_accession(identifier):
    observed = (
        identifier.strip().upper().removeprefix("REFSEQ:")
        if isinstance(identifier, str)
        else ""
    )
    if not EXACT.fullmatch(observed):
        raise ArgumentError(
            "Supply an exact RefSeq protein accession and version, such as refseq:XP_628120.1.",
            argument="identifier",
        )
    return observed


def _summary(result, query, fixture, requests):
    if isinstance(result, Exception):
        return {}
    record, retrieved_at = result
    return {
        "outcome": "not_found" if record["status"] == "missing" else "received",
        "retrieved_at": retrieved_at,
        "response_identity": {
            "basis": "original_protein_xml",
            "hash": f"sha256:{record['record_sha256']}",
        },
        "record_status": record["status"],
        "source_version": {
            "value": record.get("accession"),
            "basis": "refseq_accession_version",
        },
    }


class OnlineRefSeqClient:
    def __init__(self, timeout=30.0, api_key=None):
        self.timeout = timeout
        self._api_key = api_key

    @acquisition("NCBI RefSeq", "protein", summarize=_summary)
    def protein(self, identifier):
        identifier = exact_accession(identifier)
        query = {"db": "protein", "id": identifier, "rettype": "gb", "retmode": "xml"}
        api_key = _keys.key("ncbi", self._api_key)
        if api_key:
            query["api_key"] = api_key
        retrieved = stamp("NCBI RefSeq")
        try:
            with urlopen(
                f"{EFETCH}?{urlencode(query)}",
                timeout=self.timeout,
                max_response_bytes=_MAX_RESPONSE_BYTES,
            ) as response:
                raw = response.read()
        except (HTTPError, URLError, OSError, TimeoutError) as error:
            if isinstance(error, HTTPError):
                error.close()
            raise ConnectorError("NCBI RefSeq protein retrieval failed.") from (
                None if api_key else error
            )
        return parse_protein(raw, identifier), retrieved.value


class FixtureRefSeqClient:
    def __init__(self, directory="temp_data", retrieved_at="fixture"):
        self.directory = Path(directory)
        self.retrieved_at = retrieved_at

    @acquisition("NCBI RefSeq", "protein", fixture=True, summarize=_summary)
    def protein(self, identifier):
        identifier = exact_accession(identifier)
        try:
            with (self.directory / "refseq" / f"{identifier}.xml").open("rb") as stream:
                raw = stream.read(_MAX_RESPONSE_BYTES + 1)
        except OSError as error:
            raise ConnectorError("The RefSeq fixture is unavailable.") from error
        if len(raw) > _MAX_RESPONSE_BYTES:
            raise ConnectorError("The RefSeq fixture exceeds the response limit.")
        return parse_protein(raw, identifier), self.retrieved_at


@arg_digest()
@capture_acquisitions
def get_protein(identifier, *, client=None, skip_digestion=False):
    """Read an exact NCBI Protein RefSeq record using its accession and version."""
    accession = exact_accession(identifier)
    record, retrieved_at = online(client, OnlineRefSeqClient).protein(accession)
    return source_record(
        SOURCE,
        "protein",
        {"accession": accession},
        retrieved_at,
        record.get("accession"),
        record,
    )
