"""Read the original deposit and establish its native molecule order."""

from gzip import GzipFile
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zlib import error as DeflateError

from sabueso.tools.db import rcsb
from sabueso.tools.db._rcsb_entry import revision
from sabueso.tools.tile import pdb_tile

from . import molecular_query_native as native
from .errors import ConnectorError


def deposited_model(msm, client, accession):
    fetch = getattr(client, "fetch_model", None) or client.fetch_coordinate_reference
    compressed = fetch(accession)
    try:
        with GzipFile(fileobj=BytesIO(compressed)) as stream:
            data = stream.read(rcsb.MODEL_EXPANDED_BYTES + 1)
    except (OSError, EOFError, DeflateError) as exc:
        raise ConnectorError(f"Unreadable PDB model {accession}.") from exc
    if not data or len(data) > rcsb.MODEL_EXPANDED_BYTES:
        raise ConnectorError(
            f"PDB model {accession} is empty or exceeds the byte limit."
        )
    with TemporaryDirectory(prefix="sabueso-direct-model-") as scratch:
        path = Path(scratch) / "deposit.bcif"
        path.write_bytes(data)
        try:
            container = msm.convert(
                str(path), to_form="mmcif.PdbxContainers.DataContainer"
            )
        except (OSError, ValueError, KeyError, RuntimeError) as exc:
            raise ConnectorError(f"Invalid BinaryCIF model for {accession}.") from exc
    source_accession = coordinate_accession(container)
    if source_accession != accession:
        raise ConnectorError(f"PDB model does not declare {accession}.")
    system = msm.convert(container, get_missing_bonds=False)
    return system, container, sha256(compressed).hexdigest()


def coordinate_accession(container):
    entries = native._rows(container, "entry")
    return str(entries[0]["id"]).upper() if len(entries) == 1 else None


def deposited_components(scope, system, container, checksum):
    """Locate a declared standalone nonpolymer component for each native copy."""
    nonpolymers = {
        (str(row["entity_id"]), row["comp_id"])
        for row in native._rows(container, "pdbx_entity_nonpoly")
    }
    if not nonpolymers:
        return {}
    formulas = {
        row["id"]: row.get("formula") for row in native._rows(container, "chem_comp")
    }
    atoms = {str(row["id"]): row for row in native._rows(container, "atom_site")}
    native_atoms = native._atom_scope(scope.msm, system)
    represented = {}
    incomplete = set()
    for atom, molecule in zip(
        native_atoms["atom_id"], native_atoms["molecule_index"], strict=True
    ):
        if molecule is None:
            continue
        if atom in atoms:
            row = atoms[atom]
            represented.setdefault(molecule, set()).add(
                (
                    str(row["label_entity_id"]),
                    row["label_comp_id"],
                    row["label_asym_id"],
                )
            )
        else:
            incomplete.add(molecule)
    accession = coordinate_accession(container)
    history = native._rows(container, "pdbx_audit_revision_history")
    entry_revision = (
        revision(max(history, key=lambda row: int(row["ordinal"]))) if history else None
    )
    resolved = {}
    for index, locators in represented.items():
        if (
            index in incomplete
            or len(locators) != 1
            or scope.types[index] not in ("small molecule", "unknown")
        ):
            continue
        entity, code, asym = next(iter(locators))
        if (entity, code) in nonpolymers:
            resolved[index] = {
                "entry": f"pdb:{accession}",
                "entity_id": entity,
                "label_asym_id": asym,
                "component_id": code,
                "formula": formulas.get(code),
                "file_sha256": checksum,
                "entry_revision": entry_revision,
            }
    return resolved


def model_context(
    scope, system, client, *, deposit, coordinate_source, positional, card_for
):
    """Verify source-to-copy correspondence and retain declared reference spans."""
    if deposit is not None:
        container, checksum = deposit
    else:
        from hashlib import file_digest

        path = Path(coordinate_source)
        with path.open("rb") as stream:
            checksum = file_digest(stream, "sha256").hexdigest()
        container = scope.msm.convert(
            str(path), to_form="mmcif.PdbxContainers.DataContainer"
        )
        with path.open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() != checksum:
                return {}, {}, None, "coordinate_file_changed"
    accession = coordinate_accession(container)
    if accession is None:
        return {}, {}, None, "coordinate_entry_unavailable"
    entry = rcsb.explore_entry(accession, scope="deposited", client=client)
    tile = pdb_tile(entry)
    bindings, reason = native._archive_bindings(
        scope,
        system,
        container,
        checksum,
        [tile],
        capture_groups=positional,
        card_for=card_for,
        check_positions=True,
        original=system if deposit is not None else None,
        allow_fragment=coordinate_source is not None,
    )
    by_label = {
        instance["asym_id"]: row
        for row in entry.inventory["entities"]
        for instance in row["instances"]
    }
    rows = {}
    if reason is None:
        by_atom = {str(row["id"]): row for row in native._rows(container, "atom_site")}
        atoms = native._atom_scope(scope.msm, system)
        labels = {}
        for atom, index in zip(atoms["atom_id"], atoms["molecule_index"], strict=True):
            if index is not None:
                labels.setdefault(index, set()).add(by_atom[atom]["label_asym_id"])
        rows = {
            index: {
                **by_label[next(iter(names))],
                "coordinate_label_asym_id": next(iter(names)),
            }
            for index, names in labels.items()
            if len(names) == 1 and next(iter(names)) in by_label
        }
    return bindings, rows, tile, reason
