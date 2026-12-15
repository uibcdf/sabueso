"""Read a PDBePISA assembly or an individual interface through the shared transport."""

from http.client import IncompleteRead
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote

from sabueso._private.argdigest import arg_digest
from sabueso._private.argdigest.argument.assembly_id import digest_assembly_id
from sabueso._private.argdigest.argument.interface_id import digest_interface_id
from sabueso.core.errors import ConnectorError, RecordNotFoundError
from sabueso.core.snapshot import canonical_json, digest
from sabueso.core.source_acquisition import (
    acquisition,
    capture_acquisitions,
    missing_fixture,
)
from sabueso.mappings.pdbe_pisa import SOURCE, validate
from sabueso.tools.db import rcsb
from sabueso.tools.db._http import json_response_budget, stamp, urlopen
from sabueso.tools.db._record import online, source_record
from sabueso.tools.source_snapshot import _json

URL = "https://www.ebi.ac.uk/pdbe/api/pisa"


def _summarize(result, query, fixture, requests):
    if isinstance(result, Exception):
        return {}
    native, received = result
    return {
        "outcome": "received",
        "count": 1,
        "retrieved_at": received,
        "response_identity": {
            "basis": "decoded_native_record",
            "hash": digest(canonical_json(native)),
        },
    }


class OnlinePDBePISAClient:
    def _read(self, kind, pdb_id, assembly_id, interface_id=None):
        suffix = "/".join(
            quote(value, safe="") for value in (pdb_id.lower(), assembly_id)
        )
        if interface_id is not None:
            suffix += "/" + quote(interface_id, safe="")
        when = stamp(SOURCE)
        try:
            with (
                json_response_budget(16 * 1024**2),
                urlopen(f"{URL}/{kind}/{suffix}", expect_json=True) as stream,
            ):
                return _json(stream.read().decode("utf-8")), when.value
        except HTTPError as exc:
            exc.close()
            if exc.code == 404:
                raise RecordNotFoundError(
                    f"PDBePISA has no {kind} for {suffix}."
                ) from exc
            raise ConnectorError(
                f"PDBePISA request for {suffix}: HTTP {exc.code}."
            ) from exc
        except (IncompleteRead, URLError, OSError, ValueError) as exc:
            raise ConnectorError(
                f"PDBePISA response unavailable for {suffix}."
            ) from exc

    @acquisition(SOURCE, "assembly", summarize=_summarize)
    def assembly(self, pdb_id, assembly_id):
        return self._read("assembly", pdb_id, assembly_id)

    @acquisition(SOURCE, "interface", summarize=_summarize)
    def interface(self, pdb_id, assembly_id, interface_id):
        return self._read("interface", pdb_id, assembly_id, interface_id)


class FixturePDBePISAClient:
    def __init__(self, directory="temp_data/pdbe_pisa", retrieved_at="fixture"):
        self.directory = Path(directory)
        self.retrieved_at = retrieved_at

    def _read(self, kind, *ids):
        path = self.directory / (kind + "__" + "__".join(ids) + ".json")
        try:
            return _json(path.read_text(encoding="utf-8")), self.retrieved_at
        except FileNotFoundError as exc:
            raise missing_fixture(
                f"PDBePISA fixture missing for {'/'.join(ids)}."
            ) from exc

    @acquisition(SOURCE, "assembly", fixture=True, summarize=_summarize)
    def assembly(self, pdb_id, assembly_id):
        return self._read("assembly", pdb_id, assembly_id)

    @acquisition(SOURCE, "interface", fixture=True, summarize=_summarize)
    def interface(self, pdb_id, assembly_id, interface_id):
        return self._read("interface", pdb_id, assembly_id, interface_id)


@arg_digest()
@capture_acquisitions
def get_assembly(identifier, assembly_id, client=None, skip_digestion=False):
    """Read the requested outer assembly ID, retaining PISA's own nested ID.

    This standalone record does not establish copy correspondence. Use
    ``entry.assembly(assembly_id, pisa=True)`` to check a deposited assembly.
    """
    pdb_id = rcsb.pdb_accession(identifier)
    assembly_id = digest_assembly_id(assembly_id)
    payload, retrieved = online(client, OnlinePDBePISAClient).assembly(
        pdb_id, assembly_id
    )
    validate(payload, pdb_id, assembly_id)
    return source_record(
        SOURCE,
        "assembly",
        {"pdb_id": pdb_id, "assembly_id": assembly_id},
        retrieved,
        payload[pdb_id.lower()]["pisa_version"],
        payload,
    )


@arg_digest()
@capture_acquisitions
def get_interface(
    identifier, assembly_id, interface_id, client=None, skip_digestion=False
):
    """Return the original PISA contact and residue arrays for an interface."""
    pdb_id = rcsb.pdb_accession(identifier)
    assembly_id = digest_assembly_id(assembly_id)
    interface_id = str(digest_interface_id(interface_id))
    payload, retrieved = online(client, OnlinePDBePISAClient).interface(
        pdb_id, assembly_id, interface_id
    )
    validate(payload, pdb_id, assembly_id, interface_id)
    return source_record(
        SOURCE,
        "interface",
        {"pdb_id": pdb_id, "assembly_id": assembly_id, "interface_id": interface_id},
        retrieved,
        None,
        payload,
    )
