"""PDB Chemical Component Dictionary (CCD) records of structure ligands (uibcdf/sabueso#25).

A structure lists its ligands by chemical-component code (e.g. ``BTS``, ``SO4``). The
wwPDB Chemical Component Dictionary gives each code its chemistry: name, formula, type,
SMILES and a standard InChI/InChIKey. That InChIKey is what lets a structure ligand be
recognised as the same molecule that other sources describe
(``sabueso.tools.card.small_molecule``).

``components(comp_ids)`` returns ``{retrieved_at, components, missing}``: the records found,
keyed by code, and the requested codes that the CCD does not hold. RCSB omits unknown
codes from a batch without an error, so ``missing`` is computed, never assumed empty.
``OnlineCCDClient`` queries the RCSB GraphQL service; ``FixtureCCDClient`` reads
``<directory>/pdb_ccd/<CODE>.json``. Both raise ``ConnectorError`` on failures.
Pass ``definitions=["HEM"]`` to either client to include the original atom and
bond declarations for that code when requested and found. The corresponding
fixture is ``pdb_ccd/HEM.cif``. No definition files are opened by default.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Iterable, List
from urllib.error import HTTPError, URLError
from urllib.request import Request

from sabueso._private.argdigest import arg_digest
from sabueso._private.argdigest.argument.definitions import digest_definitions
from sabueso.core.chemical_identity_acquisition import note_response, observe
from sabueso.core.errors import ConnectorError
from sabueso.core.source_acquisition import capture_acquisitions
from sabueso.tools.db import _ccd_definition
from sabueso.tools.db._http import stamp, urlopen
from sabueso.tools.db._record import online, source_record

RCSB_GRAPHQL = "https://data.rcsb.org/graphql"
COMPONENTS_QUERY = """query($ids: [String!]!) { chem_comps(comp_ids: $ids) {
  chem_comp { id name formula type formula_weight pdbx_release_status pdbx_formal_charge }
  rcsb_chem_comp_descriptor { InChI InChIKey SMILES SMILES_stereo }
} }"""


def _codes(comp_ids: Iterable[str]) -> List[str]:
    return sorted({c.upper() for c in comp_ids if c})


class OnlineCCDClient:
    def __init__(self, timeout: float = 30.0, *, definitions=None) -> None:
        self.timeout = timeout
        self.definitions = digest_definitions(definitions)

    @observe("PDB CCD", "components")
    def components(self, comp_ids: Iterable[str]) -> Dict[str, Any]:
        codes = _codes(comp_ids)
        retrieval = stamp("PDB CCD")
        if not codes:
            return {"retrieved_at": retrieval.value, "components": {}, "missing": []}
        query = COMPONENTS_QUERY
        if self.definitions.intersection(codes):
            # Keep ordinary requests byte-identical for previous archives.
            query = query.replace(
                "pdbx_release_status", "pdbx_release_status pdbx_modified_date"
            )
        body = json.dumps({"query": query, "variables": {"ids": codes}}).encode("utf-8")
        request = Request(
            RCSB_GRAPHQL, data=body, headers={"Content-Type": "application/json"}
        )
        try:
            with urlopen(request, timeout=self.timeout, expect_json=True) as resp:  # nosec - trusted endpoint
                data = json.loads(resp.read().decode("utf-8"))
                note_response(data)
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
            if isinstance(exc, HTTPError):
                exc.close()
            raise ConnectorError(f"CCD request for {codes} failed: {exc}") from exc
        if data.get("errors"):
            raise ConnectorError(f"CCD request for {codes} failed: {data['errors']}")
        found = {
            record["chem_comp"]["id"]: record
            for record in (data.get("data") or {}).get("chem_comps") or []
            if record and record.get("chem_comp")
        }
        for code in codes:
            if code in found and code in self.definitions:
                try:
                    with urlopen(
                        _ccd_definition.url(code),
                        timeout=self.timeout,
                        max_response_bytes=_ccd_definition.MAX_BYTES,
                    ) as response:
                        raw = response.read()
                except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
                    if isinstance(exc, HTTPError):
                        exc.close()
                    raise ConnectorError(
                        f"CCD definition request for {code} failed."
                    ) from exc
                found[code]["ccd_definition"] = _ccd_definition.read_definition(
                    code, raw
                )
        return {
            "retrieved_at": retrieval.value,
            "components": found,
            "missing": [c for c in codes if c not in found],
        }


class FixtureCCDClient:
    def __init__(
        self,
        directory: str | Path = "temp_data",
        retrieved_at: str = "fixture",
        failing: set[str] | None = None,
        *,
        definitions=None,
    ) -> None:
        self.directory = Path(directory)
        self.retrieved_at = retrieved_at
        self.failing = set(failing or ())
        self.definitions = digest_definitions(definitions)

    @observe("PDB CCD", "components", fixture=True)
    def components(self, comp_ids: Iterable[str]) -> Dict[str, Any]:
        codes = _codes(comp_ids)
        if self.failing & set(codes):
            raise ConnectorError(f"CCD request for {codes} failed (simulated)")
        found: Dict[str, Any] = {}
        for code in codes:
            path = self.directory / "pdb_ccd" / f"{code}.json"
            if path.is_file():
                found[code] = json.loads(path.read_text(encoding="utf-8"))
                note_response(found[code], code=code)
                if code in self.definitions:
                    try:
                        with path.with_suffix(".cif").open("rb") as stream:
                            raw = stream.read(_ccd_definition.MAX_BYTES + 1)
                    except OSError as exc:
                        raise ConnectorError(
                            f"Unreadable CCD definition for {code}."
                        ) from exc
                    found[code]["ccd_definition"] = _ccd_definition.read_definition(
                        code, raw
                    )
        return {
            "retrieved_at": self.retrieved_at,
            "components": found,
            "missing": [c for c in codes if c not in found],
        }


# --- Public source access (uibcdf/sabueso#49) -----------------------------------------


@arg_digest()
@capture_acquisitions
def get_components(identifiers: Any, client: Any = None, skip_digestion: bool = False):
    """PDB Chemical Component Dictionary records by component code."""
    response = online(client, OnlineCCDClient).components(identifiers)
    return source_record(
        "PDB CCD",
        "components",
        {"codes": list(identifiers)},
        response.get("retrieved_at"),
        None,
        {"components": response.get("components"), "missing": response.get("missing")},
    )
