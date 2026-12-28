"""RCSB PDB structure access (entry, polymer entities, UniProt alignments, ligands).

The entry also brings what choosing a structure needs: the entities' mutations and
expression tags (``rcsb_polymer_entity_feature``), their canonical sequence and
expression host, the residues without coordinates per chain
(``rcsb_polymer_instance_feature``), R-free and R-work, and the deposit and release
dates. Instance features are fetched whole and filtered by the mapping, because
GraphQL cannot filter them by type. When RCSB fails on the instance-level fields of an
entry, the entry is fetched again without them and marked ``_partial`` (#74).

Ligands come with the PDB "subject of investigation" flag and, per polymer chain, the
residues near each ligand instance (``rcsb_ligand_neighbors``, structure numbering).
Entry-level affinity annotations keep their provider and native endpoint.

``fetch_structure(pdb_id)`` returns ``(entry, retrieved_at)`` from one GraphQL request.
``fetch_structures(pdb_ids)`` asks for many entries at once (``entries(entry_ids:
[...])``, #98), 25 per request, and returns ``{pdb_id: (entry, retrieved_at) or the
error}``. An entry RCSB does not hold is left out of its answer, and is not found. An
entry whose instance-level fields fail is fetched again alone, with the fallback above;
a batch that fails as a whole is asked entry by entry.
``OnlineRCSBClient`` queries data.rcsb.org; ``FixtureRCSBClient`` reads saved responses
from ``<directory>/rcsb/<PDB_ID>.json``. Both raise ``RecordNotFoundError`` when RCSB holds
no entry and ``ConnectorError`` when the source cannot answer.
"""

from __future__ import annotations

import json
import re
from datetime import date
from hashlib import sha256
from pathlib import Path
from typing import Any, Dict, Tuple
from urllib.error import HTTPError, URLError
from urllib.request import Request

from sabueso._private.argdigest import arg_digest
from sabueso._private.argdigest.argument.expected_sha256 import digest_expected_sha256
from sabueso._private.argdigest.argument.pdb_revision import digest_pdb_revision
from sabueso.core.assembly_requests import DEFAULT_OPERATION_BUDGET
from sabueso.core.errors import (
    ArgumentError,
    ConnectorError,
    NotArchivedError,
    RecordNotFoundError,
)
from sabueso.core.rcsb_acquisition import summarize
from sabueso.core.snapshot import canonical_json, digest
from sabueso.core.source_acquisition import acquisition, capture_acquisitions
from sabueso.tools.db import _archive, _rcsb_history, _rcsb_search
from sabueso.tools.db._http import json_response_budget, stamp, urlopen
from sabueso.tools.db._rcsb_entry import (
    HEADER_BYTES,
    EntryResult,
    read_header,
    revision,
)
from sabueso.tools.db._record import online, source_record

RCSB_GRAPHQL = "https://data.rcsb.org/graphql"
_AFFINITY_FIELDS = """  rcsb_binding_affinity {
    comp_id provenance_code link reference_sequence_identity type symbol value unit }
"""
STRUCTURE_QUERY = (
    """query($id: String!) { entry(entry_id: $id) {
  rcsb_id
"""
    + _AFFINITY_FIELDS
    + """  exptl { method }
  rcsb_primary_citation {
    pdbx_database_id_PubMed pdbx_database_id_DOI title journal_abbrev year rcsb_authors }
  rcsb_entry_info { resolution_combined polymer_entity_count_protein }
  rcsb_accession_info { deposit_date initial_release_date
    major_revision minor_revision revision_date }
  refine { pdbx_refine_id ls_R_factor_R_free ls_R_factor_R_work }
  assemblies {
    rcsb_assembly_container_identifiers { assembly_id }
    pdbx_struct_assembly { oligomeric_details oligomeric_count details method_details }
    rcsb_struct_symmetry { kind type oligomeric_state stoichiometry }
    pdbx_struct_assembly_gen { assembly_id ordinal asym_id_list oper_expression }
    pdbx_struct_oper_list { id name type symmetry_operation }
  }
  polymer_entities {
    rcsb_id
    rcsb_polymer_entity { pdbx_description pdbx_mutation }
    entity_poly { rcsb_sample_sequence_length rcsb_mutation_count
      pdbx_seq_one_letter_code_can }
    rcsb_entity_host_organism { ncbi_scientific_name ncbi_taxonomy_id }
    rcsb_polymer_entity_feature { type name
      feature_positions { beg_seq_id end_seq_id } }
    rcsb_polymer_entity_container_identifiers { entity_id auth_asym_ids uniprot_ids }
    uniprots {
      rcsb_uniprot_container_identifiers { uniprot_id }
      rcsb_uniprot_protein { name { value provenance_code } }
    }
    rcsb_polymer_entity_align { reference_database_name reference_database_accession
      aligned_regions { entity_beg_seq_id ref_beg_seq_id length } }
    polymer_entity_instances {
      rcsb_polymer_entity_instance_container_identifiers { asym_id auth_asym_id
        auth_to_entity_poly_seq_mapping }
      rcsb_polymer_instance_feature {
        type provenance_source feature_positions { beg_seq_id end_seq_id } }
      rcsb_ligand_neighbors {
        ligand_asym_id ligand_comp_id ligand_is_bound seq_id comp_id distance }
    }
  }
  nonpolymer_entities {
    rcsb_nonpolymer_entity_container_identifiers { nonpolymer_comp_id }
    rcsb_nonpolymer_entity { pdbx_description }
    nonpolymer_entity_instances {
      rcsb_nonpolymer_instance_validation_score {
        is_subject_of_investigation is_subject_of_investigation_provenance }
    }
  }
  assembly_nonpolymer_entities: nonpolymer_entities {
    rcsb_id
    rcsb_nonpolymer_entity_container_identifiers {
      entry_id entity_id nonpolymer_comp_id asym_ids auth_asym_ids }
    nonpolymer_entity_instances {
      rcsb_id
      rcsb_nonpolymer_entity_instance_container_identifiers {
        entry_id entity_id asym_id auth_asym_id comp_id auth_seq_id }
    }
  }
} }"""
)

#: Instance-level fields a server-side error can make unavailable for an entry
#: (uibcdf/sabueso#74). Without them the entry is still mapped, and marked partial.
INSTANCE_FIELDS = """      rcsb_polymer_instance_feature {
        type provenance_source feature_positions { beg_seq_id end_seq_id } }
      rcsb_ligand_neighbors {
        ligand_asym_id ligand_comp_id ligand_is_bound seq_id comp_id distance }
"""
PARTIAL_QUERY = STRUCTURE_QUERY.replace(INSTANCE_FIELDS, "")
PARTIAL_MISSING = ["rcsb_polymer_instance_feature", "rcsb_ligand_neighbors"]
#: The same fields for many entries in one request (#98).
BATCH_QUERY = STRUCTURE_QUERY.replace(
    "query($id: String!) { entry(entry_id: $id) {",
    "query($ids: [String!]!) { entries(entry_ids: $ids) {",
)
BATCH_SIZE = 25
COORDINATE_REFERENCE_BYTES = 2 * 1024**2
COORDINATE_REFERENCE_EXPANDED_BYTES = 16 * 1024**2
MODEL_BYTES = 32 * 1024**2
MODEL_EXPANDED_BYTES = 128 * 1024**2


def fetch_many(client: Any, pdb_ids: Any) -> Dict[str, Any]:
    """``{pdb_id: (entry, retrieved_at) or the error}``: the client's batched lookup when
    it has one, else one entry at a time."""
    ids = [p.upper() for p in pdb_ids]
    if hasattr(client, "fetch_structures"):
        return client.fetch_structures(ids)
    out: Dict[str, Any] = {}
    for pdb_id in ids:
        try:
            out[pdb_id] = client.fetch_structure(pdb_id)
        except (RecordNotFoundError, ConnectorError) as exc:
            out[pdb_id] = exc
    return out


def _summarize_entry_resource(result, query, fixture, requests):
    if isinstance(result, Exception):
        return {}
    payload, retrieved = result
    return {
        "outcome": "received",
        "count": 1,
        "retrieved_at": retrieved,
        "response_identity": (
            {"basis": "original_bytes", "hash": f"sha256:{payload['sha256']}"}
            if query.get("kind") is None
            else {
                "basis": "decoded_native_record",
                "hash": digest(canonical_json(payload)),
            }
        ),
    }


def _summarize_coordinate_reference(result, query, fixture, requests):
    if isinstance(result, Exception):
        return {}
    return {
        "outcome": "received",
        "count": 1,
        "response_identity": {
            "basis": "original_bytes",
            "hash": f"sha256:{sha256(result).hexdigest()}",
        },
    }


def _read_coordinate_reference(path):
    with path.open("rb") as stream:
        data = stream.read(COORDINATE_REFERENCE_BYTES + 1)
    if not 0 < len(data) <= COORDINATE_REFERENCE_BYTES:
        raise ConnectorError(
            "The coordinate reference exceeds the retained byte budget or is empty."
        )
    return data


class OnlineRCSBClient:
    def __init__(self, timeout: float = 30.0) -> None:
        self.timeout = timeout

    @acquisition("RCSB PDB", "entry_versions", summarize=_rcsb_history.summarize)
    def fetch_entry_versions(self, pdb_id):
        return _rcsb_history.download(pdb_id, None, self.timeout)

    @acquisition("RCSB PDB", "entry_version", summarize=_rcsb_history.summarize)
    def fetch_entry_version(self, pdb_id, pdb_revision):
        return _rcsb_history.download(
            pdb_id, digest_pdb_revision(pdb_revision), self.timeout
        )

    @acquisition("RCSB PDB", "model", summarize=_summarize_coordinate_reference)
    def fetch_model(self, pdb_id: str) -> bytes:
        """Read the deposited BinaryCIF model through the archive-aware transport."""
        return self._model_bytes(pdb_id, self.timeout, MODEL_BYTES)

    def _model_bytes(self, pdb_id, timeout, limit):
        accession = pdb_accession(pdb_id)
        stamp("RCSB PDB")
        url = f"https://models.rcsb.org/{accession.lower()}.bcif.gz"
        try:
            with urlopen(url, timeout=timeout, max_response_bytes=limit) as response:
                data = response.read()
            if not data:
                raise ConnectorError(f"RCSB model {accession} is empty.")
            return data
        except HTTPError as exc:
            exc.close()
            if exc.code == 404:
                raise RecordNotFoundError(f"RCSB has no model {accession}") from exc
            raise ConnectorError(f"RCSB model {accession}: HTTP {exc.code}.") from exc
        except (URLError, OSError) as exc:
            raise ConnectorError(f"RCSB model unavailable for {accession}.") from exc

    @acquisition(
        "RCSB PDB", "coordinate_reference", summarize=_summarize_coordinate_reference
    )
    def fetch_coordinate_reference(self, pdb_id: str) -> bytes:
        """Use the same archive key as a direct model read with the Deck byte limit."""
        return self._model_bytes(
            pdb_id, min(self.timeout, 10.0), COORDINATE_REFERENCE_BYTES
        )

    @acquisition("RCSB PDB", "entry_header", summarize=_summarize_entry_resource)
    def fetch_entry_header(self, pdb_id: str):
        retrieval = stamp("RCSB PDB")
        url = f"https://files.rcsb.org/download/{pdb_id.lower()}-noatom.xml.gz"
        try:
            with json_response_budget(HEADER_BYTES):
                with urlopen(url, timeout=self.timeout, bounded_json=True) as response:  # nosec - fixed archive URL
                    raw = response.read(HEADER_BYTES + 1)
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            if isinstance(exc, HTTPError):
                exc.close()
            raise ConnectorError(
                f"RCSB header request for {pdb_id} failed: {exc}"
            ) from exc
        return read_header(raw), retrieval.value

    @acquisition("RCSB PDB", "entry_resource", summarize=_summarize_entry_resource)
    def fetch_entry_resource(self, pdb_id, kind, member_id=None):
        allowed = {
            "entry",
            "assembly",
            "polymer_entity",
            "nonpolymer_entity",
            "branched_entity",
            "polymer_entity_instance",
            "nonpolymer_entity_instance",
            "branched_entity_instance",
        }
        if kind not in allowed or not re.fullmatch(r"[0-9][A-Z0-9]{3}", pdb_id):
            raise ConnectorError("Invalid RCSB entry resource address.")
        if (kind == "entry" and member_id is not None) or (
            kind != "entry" and not re.fullmatch(r"[A-Za-z0-9_]+", member_id or "")
        ):
            raise ConnectorError("Invalid RCSB entry member ID.")
        retrieval = stamp("RCSB PDB")
        suffix = "" if member_id is None else "/" + member_id
        url = f"https://data.rcsb.org/rest/v1/core/{kind}/{pdb_id}{suffix}"
        try:
            with urlopen(url, timeout=self.timeout, expect_json=True) as response:  # nosec - fixed RCSB endpoint
                record = json.load(response)
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
            if isinstance(exc, HTTPError):
                exc.close()
            raise ConnectorError(
                f"RCSB {kind} request failed for {pdb_id}{suffix}: {exc}"
            ) from exc
        return record, retrieval.value

    def _post(
        self, query: str, pdb_id: str, variables: Dict[str, Any] | None = None
    ) -> Dict[str, Any]:
        def encode(fields):
            return json.dumps(
                {"query": fields, "variables": variables or {"id": pdb_id.upper()}}
            ).encode("utf-8")

        body = encode(query)
        mode = _archive.active()
        if mode and mode.name == "replay" and _AFFINITY_FIELDS in query:
            # A pinned pre-affinity build takes precedence even when the same
            # archive contains a newer answer to the expanded request.
            previous = encode(query.replace(_AFFINITY_FIELDS, "", 1))
            if mode.has_planned("POST", RCSB_GRAPHQL, body):
                return self._send(body, pdb_id)
            if not mode.has_planned("POST", RCSB_GRAPHQL, previous):
                try:
                    return self._send(body, pdb_id)
                except NotArchivedError:
                    pass
            return self._send(previous, pdb_id)
        return self._send(body, pdb_id)

    def _send(self, body, pdb_id):
        request = Request(
            RCSB_GRAPHQL, data=body, headers={"Content-Type": "application/json"}
        )
        try:
            with urlopen(request, timeout=self.timeout, expect_json=True) as resp:  # nosec - trusted endpoint
                return json.loads(resp.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
            if isinstance(exc, HTTPError):
                exc.close()
            raise ConnectorError(f"RCSB request for {pdb_id} failed: {exc}") from exc

    @acquisition("RCSB PDB", "structure", summarize=summarize)
    def fetch_structure(self, pdb_id: str) -> Tuple[Dict[str, Any], str]:
        """The entry, or, when RCSB fails on its instance-level fields, the entry
        without them, marked ``_partial`` (``{"missing": [...], "reason": ...}``)."""
        retrieval = stamp("RCSB PDB")
        data = self._post(STRUCTURE_QUERY, pdb_id)
        partial = None
        errors = data.get("errors") or []
        if errors and all(
            "polymer_entity_instances" in [str(p) for p in e.get("path") or []]
            for e in errors
        ):
            reason = str(errors[0].get("message") or "")[:300]
            data = self._post(PARTIAL_QUERY, pdb_id)
            errors = data.get("errors") or []
            partial = {"missing": list(PARTIAL_MISSING), "reason": reason}
        if errors:
            raise ConnectorError(f"RCSB request for {pdb_id} failed: {errors}")
        entry = (data.get("data") or {}).get("entry")
        if entry is None:
            raise RecordNotFoundError(f"RCSB has no entry {pdb_id}")
        if partial:
            entry["_partial"] = partial
        return entry, retrieval.value

    def fetch_structures(self, pdb_ids: Any) -> Dict[str, Any]:
        ids = list(dict.fromkeys(p.upper() for p in pdb_ids))
        return self._fetch_structures(ids)

    @acquisition("RCSB PDB", "structures", summarize=summarize, aggregate=True)
    def _fetch_structures(self, pdb_ids: list[str]) -> Dict[str, Any]:
        ids = pdb_ids
        out: Dict[str, Any] = {}
        for i in range(0, len(ids), BATCH_SIZE):
            batch = ids[i : i + BATCH_SIZE]
            retrieval = stamp("RCSB PDB")
            try:
                data = self._post(BATCH_QUERY, ",".join(batch), {"ids": batch})
            except ConnectorError:
                data = None  # asked entry by entry below
            entries = ((data or {}).get("data") or {}).get("entries")
            errors = (data or {}).get("errors") or []
            # An error names the entry it touched by its index in the answer.
            touched = {
                e["path"][1]
                for e in errors
                if len(e.get("path") or []) > 1 and e["path"][0] == "entries"
            }
            if entries is None or any(len(e.get("path") or []) < 2 for e in errors):
                again = list(batch)  # the batch failed as a whole
            else:
                held = {
                    entry["rcsb_id"].upper(): index
                    for index, entry in enumerate(entries)
                    if entry is not None
                }
                unnamed = any(entry is None for entry in entries)
                again = []
                for pdb_id in batch:
                    index = held.get(pdb_id)
                    if index is not None and index not in touched:
                        out[pdb_id] = (entries[index], retrieval.value)
                    elif index is not None or unnamed:
                        again.append(pdb_id)  # alone, with the partial fallback
                    else:
                        out[pdb_id] = RecordNotFoundError(f"RCSB has no entry {pdb_id}")
            for pdb_id in again:
                try:
                    out[pdb_id] = self.fetch_structure(pdb_id)
                except (RecordNotFoundError, ConnectorError) as exc:
                    out[pdb_id] = exc
        return out


class FixtureRCSBClient:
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
        "RCSB PDB", "entry_versions", fixture=True, summarize=_rcsb_history.summarize
    )
    def fetch_entry_versions(self, pdb_id):
        return _rcsb_history.fixture(self.directory, pdb_id, None, self.retrieved_at)

    @acquisition(
        "RCSB PDB", "entry_version", fixture=True, summarize=_rcsb_history.summarize
    )
    def fetch_entry_version(self, pdb_id, pdb_revision):
        return _rcsb_history.fixture(
            self.directory, pdb_id, digest_pdb_revision(pdb_revision), self.retrieved_at
        )

    @acquisition(
        "RCSB PDB",
        "sequence_search",
        fixture=True,
        summarize=_rcsb_search.summarize_page,
    )
    def search_sequence(self, query):
        """Read one response indexed by the exact sequence digest and page parameters."""
        from sabueso.core.source_acquisition import missing_fixture
        from sabueso.tools.source_snapshot import _json

        name = sha256(canonical_json(query).encode()).hexdigest()
        path = self.directory / "rcsb_search" / f"{name}.json"
        try:
            record = _json(path.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise missing_fixture("RCSB search fixture not available.") from exc
        except (OSError, ValueError) as exc:
            raise ConnectorError("RCSB search fixture is unreadable.") from exc
        return {"record": record, "retrieved_at": self.retrieved_at}

    @acquisition(
        "RCSB PDB",
        "coordinate_reference",
        fixture=True,
        summarize=_summarize_coordinate_reference,
    )
    def fetch_coordinate_reference(self, pdb_id: str) -> bytes:
        accession = pdb_accession(pdb_id)
        path = self.directory / "coordinates" / f"{accession.lower()}.bcif.gz"
        try:
            return _read_coordinate_reference(path)
        except OSError as exc:
            raise ConnectorError(
                f"RCSB coordinate reference unavailable for {accession}."
            ) from exc

    @acquisition(
        "RCSB PDB", "entry_header", fixture=True, summarize=_summarize_entry_resource
    )
    def fetch_entry_header(self, pdb_id: str):
        path = self.directory / "rcsb_headers" / f"{pdb_id}.xml.gz"
        try:
            with path.open("rb") as stream:
                raw = stream.read(HEADER_BYTES + 1)
        except OSError as exc:
            raise ConnectorError(
                f"RCSB header fixture unavailable for {pdb_id}."
            ) from exc
        return read_header(raw), self.retrieved_at

    @acquisition(
        "RCSB PDB", "entry_resource", fixture=True, summarize=_summarize_entry_resource
    )
    def fetch_entry_resource(self, pdb_id, kind, member_id=None):
        base = self.directory / "rcsb_core" / kind
        path = (
            base / f"{pdb_id}.json"
            if member_id is None
            else base / pdb_id / f"{member_id}.json"
        )
        try:
            return json.loads(path.read_text(encoding="utf-8")), self.retrieved_at
        except (OSError, ValueError) as exc:
            raise ConnectorError(
                f"RCSB {kind} fixture is unavailable or malformed."
            ) from exc

    @acquisition("RCSB PDB", "structure", fixture=True, summarize=summarize)
    def fetch_structure(self, pdb_id: str) -> Tuple[Dict[str, Any], str]:
        pdb_id = pdb_id.upper()
        if pdb_id in self.failing:
            raise ConnectorError(f"RCSB request for {pdb_id} failed (simulated)")
        path = self.directory / "rcsb" / f"{pdb_id}.json"
        if not path.is_file():
            raise RecordNotFoundError(f"RCSB has no entry {pdb_id}")
        return json.loads(path.read_text(encoding="utf-8")), self.retrieved_at

    def fetch_structures(self, pdb_ids: Any) -> Dict[str, Any]:
        return self._fetch_structures(list(dict.fromkeys(p.upper() for p in pdb_ids)))

    @acquisition(
        "RCSB PDB", "structures", fixture=True, summarize=summarize, aggregate=True
    )
    def _fetch_structures(self, pdb_ids: list[str]) -> Dict[str, Any]:
        out = {}
        for pdb_id in pdb_ids:
            try:
                out[pdb_id] = self.fetch_structure(pdb_id)
            except (RecordNotFoundError, ConnectorError) as error:
                out[pdb_id] = error
        return out


# --- Public source access (uibcdf/sabueso#49) -----------------------------------------


@capture_acquisitions
@arg_digest()
def get_entry(identifier: str, client: Any = None, skip_digestion: bool = False):
    """The RCSB PDB entry Sabueso maps (GraphQL: entities, UniProt alignments,
    assemblies, ligands and primary citation), in a provenance envelope. Not the
    coordinates: loading structures belongs to MolSysMT."""
    entry, retrieved_at = online(client, OnlineRCSBClient).fetch_structure(identifier)
    return source_record(
        "RCSB PDB", "entry", {"pdb_id": identifier.upper()}, retrieved_at, None, entry
    )


def pdb_accession(identifier):
    """Normalize an explicit or bare classic PDB entry query before acquisition."""
    from sabueso.resolver.entity_resolver import PDB_QUERY_NAMESPACES

    text = identifier.strip() if isinstance(identifier, str) else ""
    prefix, separator, value = text.partition(":")
    accession = value if separator else prefix
    if (separator and prefix.lower() not in PDB_QUERY_NAMESPACES) or not re.fullmatch(
        r"[0-9][A-Za-z0-9]{3}", accession
    ):
        raise ArgumentError(
            "Expected a classic PDB entry accession.", argument="identifier"
        )
    return accession.upper()


@capture_acquisitions
@arg_digest()
def get_entry_versions(
    identifier: str, client: Any = None, skip_digestion: bool = False
):
    """List exact PDBML header versions advertised by the wwPDB archive.

    The returned ``versions`` are filename declarations. Use
    ``get_entry_version`` to retrieve and verify a particular header.
    """
    return _rcsb_history.read(
        online(client, OnlineRCSBClient), pdb_accession(identifier)
    )


@capture_acquisitions
@arg_digest()
def get_entry_version(
    identifier: str,
    pdb_revision: str,
    client: Any = None,
    *,
    expected_sha256: str | None = None,
    skip_digestion: bool = False,
):
    """Read one exact coordinate-free PDBML header, e.g. ``("1TCD", "1.4")``.

    ``record`` retains the native categories and ``history`` lists the model
    revisions in audit order. The optional digest pins the original gzip bytes.
    This call never consults the directory or current entry services.
    """
    return _rcsb_history.read(
        online(client, OnlineRCSBClient),
        pdb_accession(identifier),
        digest_pdb_revision(pdb_revision),
        digest_expected_sha256(expected_sha256),
    )


@capture_acquisitions
@arg_digest()
def get_entry_as_of(
    identifier: str,
    as_of: date | str,
    *,
    history_revision: str | None = None,
    include_entry: bool = True,
    client: Any = None,
    skip_digestion: bool = False,
):
    """Select the last model revision recorded on or before a calendar day.

    Use the highest listed PDBML header as the audit source, or name the
    exact header with ``history_revision``. Pass ``include_entry=False`` to
    skip retrieval of the selected file. The result keeps ``revision``,
    ``coverage`` and ``file_status`` separate. Only a verified file supplies
    ``entry``. After the final audit date, the result describes the
    last recorded revision in the chosen history.
    """
    from sabueso._private.argdigest.argument.as_of import digest_as_of
    from sabueso._private.argdigest.argument.history_revision import (
        digest_history_revision,
    )
    from sabueso._private.argdigest.argument.include_entry import digest_include_entry

    return _rcsb_history.read_as_of(
        online(client, OnlineRCSBClient),
        pdb_accession(identifier),
        digest_as_of(as_of),
        digest_history_revision(history_revision),
        digest_include_entry(include_entry),
    )


@capture_acquisitions
@arg_digest()
def compare_annotation(
    identifier: str,
    annotation: str,
    *,
    accession: str,
    before: date | str,
    after: date | str,
    history_revision: str | None = None,
    client: Any = None,
    skip_digestion: bool = False,
):
    """Compare deposited reference segments across two PDB release days.

    Use "reference_segments" and the base UniProt accession stated in
    the deposit. Both sides use a single PDBML audit. Only verified
    headers supply annotations. Inspect value_changed for True, False
    or None and each side's coverage, file_status and source_assertions.
    """
    from sabueso._private.argdigest._shared import PDB_COMPARISON
    from sabueso._private.argdigest.argument.accession import digest_accession
    from sabueso._private.argdigest.argument.after import digest_after
    from sabueso._private.argdigest.argument.annotation import digest_annotation
    from sabueso._private.argdigest.argument.before import digest_before
    from sabueso._private.argdigest.argument.history_revision import (
        digest_history_revision,
    )

    pdb_id = pdb_accession(identifier)
    digest_annotation(annotation, PDB_COMPARISON)
    accession = digest_accession(accession, PDB_COMPARISON)
    before = digest_before(before, PDB_COMPARISON)
    after = digest_after(after, PDB_COMPARISON)
    if before > after:
        raise ArgumentError(
            "The first day cannot follow the second.", argument="before"
        )
    return _rcsb_history.compare_segments(
        online(client, OnlineRCSBClient),
        pdb_id,
        accession,
        before,
        after,
        digest_history_revision(history_revision),
    )


def _entry_resources(client, accession, expected_revision):
    fetch = getattr(client, "fetch_entry_resource", None)
    if fetch is None:
        return [], [{"kind": "core_entry_resources", "reason": "client_scope"}]

    def acquire(kind, member=None):
        query = {"pdb_id": accession, "kind": kind, "member_id": member}
        try:
            native, retrieved = fetch(accession, kind, member)
            if not isinstance(native, dict):
                raise ConnectorError("RCSB returned a malformed core resource.")
            if kind == "entry":
                valid = (
                    native.get("rcsb_id") == accession
                    and expected_revision is not None
                    and (
                        revision(native.get("rcsb_accession_info")) == expected_revision
                    )
                )
            else:
                ids = native.get(f"rcsb_{kind}_container_identifiers") or {}
                key = (
                    "asym_id"
                    if kind.endswith("_instance")
                    else "assembly_id"
                    if kind == "assembly"
                    else "entity_id"
                )
                valid = ids.get("entry_id") == accession and str(ids.get(key)) == member
            if not valid:
                raise ConnectorError(
                    "RCSB core resource identity or revision disagrees with the entry."
                )
        except (ConnectorError, RecordNotFoundError) as exc:
            gaps.append({**query, "reason": str(exc)})
            return None
        records.append(source_record("RCSB PDB", kind, query, retrieved, None, native))
        return native

    records, gaps = [], []
    root = acquire("entry")
    if root is None:
        return records, gaps
    directory = root.get("rcsb_entry_container_identifiers")
    if not isinstance(directory, dict):
        return records, [
            {"kind": "entry", "reason": "RCSB resource directory unavailable"}
        ]
    for kind in ("assembly", "polymer_entity", "nonpolymer_entity", "branched_entity"):
        member_ids = directory.get(f"{kind}_ids")
        if member_ids is None:
            continue
        if not isinstance(member_ids, list):
            gaps.append({"kind": kind, "reason": "Invalid resource directory."})
            continue
        for member_id in dict.fromkeys(member_ids):
            native = acquire(kind, str(member_id))
            if native is None or kind == "assembly":
                continue
            ids = native.get(f"rcsb_{kind}_container_identifiers", {}).get("asym_ids")
            if not isinstance(ids, list):
                gaps.append(
                    {
                        "kind": kind,
                        "member_id": member_id,
                        "reason": "Instance directory unavailable.",
                    }
                )
                continue
            for asym_id in dict.fromkeys(ids):
                acquire(f"{kind}_instance", str(asym_id))
    return records, gaps


@capture_acquisitions
@arg_digest()
def explore_entry(
    identifier: str,
    scope: str = "all",
    client: Any = None,
    skip_digestion: bool = False,
):
    """Read an RCSB entry into an explorable capture with explicit coverage."""
    accession = pdb_accession(identifier)
    if scope not in {"all", "deposited"}:
        raise ArgumentError("Expected 'all' or 'deposited'.", argument="scope")
    client = online(client, OnlineRCSBClient)
    entry = get_entry(accession, client=client)
    complete = EntryResult(entry, scope=scope)
    resources, gaps = (
        _entry_resources(client, accession, complete.revision)
        if scope == "all"
        else ([], [])
    )
    envelope = None
    reason = None
    get_header = getattr(client, "fetch_entry_header", None)
    if get_header is None:
        reason = "The client supplies no archive header."
    else:
        try:
            header, retrieved = get_header(accession)
        except (ConnectorError, RecordNotFoundError) as exc:
            reason = str(exc)
        else:
            envelope = source_record(
                "RCSB PDB",
                "entry_header",
                {"pdb_id": accession},
                retrieved,
                None,
                header,
            )
    return EntryResult(
        entry, envelope, reason, scope=scope, resources=resources, gaps=gaps
    )


@capture_acquisitions
@arg_digest()
def get_deposited_entities(
    entry_input: Any, client: Any = None, skip_digestion: bool = False
):
    """Read the deposited inventory from an entry query or an existing capture."""
    if isinstance(entry_input, EntryResult):
        return entry_input.inventory
    return explore_entry(entry_input, scope="deposited", client=client).inventory


@capture_acquisitions
@arg_digest()
def get_homologs(
    sequence_or_card,
    *,
    limit=100,
    page_size=25,
    identity_cutoff=0.3,
    evalue_cutoff=0.1,
    allow_remote=False,
    client=None,
    skip_digestion=False,
):
    """Read experimental polymer entity hits without creating target relationships.

    A raw protein sequence or exact Card supplies the query. Only allow_remote=True
    authorizes transmission. Replay and injected pages work without that permission.
    A custom client receives the digest and request parameters, never the raw input.
    """
    from sabueso._private.argdigest.argument.allow_remote import digest_allow_remote
    from sabueso._private.argdigest.argument.evalue_cutoff import digest_evalue_cutoff
    from sabueso._private.argdigest.argument.identity_cutoff import (
        digest_identity_cutoff,
    )
    from sabueso._private.argdigest.argument.limit import digest_limit
    from sabueso._private.argdigest.argument.page_size import digest_page_size

    return _rcsb_search.search(
        sequence_or_card,
        digest_limit(limit),
        digest_page_size(page_size),
        digest_identity_cutoff(identity_cutoff),
        digest_evalue_cutoff(evalue_cutoff),
        digest_allow_remote(allow_remote),
        client,
    )


@capture_acquisitions
@arg_digest()
def get_template_assemblies(
    hit, *, client=None, operation_budget=DEFAULT_OPERATION_BUDGET, skip_digestion=False
):
    """Resolve one unchanged search occurrence against the deposited PDB entry.

    Reads entry and header by identifier only. Copies refer to the hit entity. No
    sequence is sent and no homology, eligibility or target identity is inferred.
    """
    from sabueso._private.argdigest.argument.hit import digest_hit
    from sabueso.core.assembly_candidates import template_assemblies
    from sabueso.core.assembly_requests import budget

    hit = digest_hit(hit)
    operation_budget = budget(operation_budget)
    result = {
        "rule": "rcsb_template_assemblies@1",
        "hit_pin": hit["pin"],
        "structure_ref": hit["structure_ref"],
        "entity_id": hit["entity_id"],
        "assemblies": [],
        "retrievals": None,
    }
    with _archive.collecting() as made:
        try:
            entry = explore_entry(
                hit["structure_ref"], scope="deposited", client=client
            )
        except (ConnectorError, RecordNotFoundError) as error:
            result.update(status="unavailable", reason=type(error).__name__)
        else:
            result.update(
                template_assemblies(entry, hit["entity_id"], operation_budget)
            )
    if _archive.active():
        result["retrievals"] = _archive.manifest(_archive.active(), made)
    return result
