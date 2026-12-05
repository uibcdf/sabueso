"""Read one selected annotation from the pinned OpenPLBind v2 metadata files."""

import json
import re
from copy import deepcopy
from pathlib import Path
from stat import S_ISREG

from smonitor import signal

from sabueso._private.argdigest import arg_digest
from sabueso._private.argdigest.argument.path import digest_path
from sabueso._private.argdigest.argument.pdb_id import digest_pdb_id
from sabueso.core.errors import (
    ArgumentError,
    ConnectorError,
    NotArchivedError,
    RecordNotFoundError,
)
from sabueso.core.snapshot import canonical_json, digest
from sabueso.core.source_acquisition import acquisition, capture_acquisitions
from sabueso.tools.source_snapshot import load_source_snapshot

from ._record import source_record

SOURCE = "OpenPLBind"
KIND = "selected_affinity"
RELEASE = "2021+ v2"
RELEASED = "2026-07-25"
RECORD_COUNT = 4039
RELEASE_FILES = {
    "training_manifest.tsv": (
        3010513,
        "3e6554dbb4bb3cd7404815e514d06441ee4d8e6bfb37d5bdd179fa8808006af4",
    ),
    "structure_index.tsv": (
        579346,
        "8997c8d119b6e4389ab2bda208ad1a716429439ef0960213f2cfccc72b98b274",
    ),
    "catalog.json": (
        1524399,
        "0d7c13535cb4eed049c3f7a49c70755f772b74476a3c0b7afbbff4bf8292e11c",
    ),
}


class OpenPLBindIntegrityError(ConnectorError):
    """A supplied file differs from the supported release or cannot be read."""


class OpenPLBindJoinError(ConnectorError):
    """The source records do not establish one consistent measurement/instance join."""


def _load(path, filename):
    size, digest = RELEASE_FILES[filename]
    try:
        file_stat = path.stat()
        if not S_ISREG(file_stat.st_mode) or file_stat.st_size != size:
            raise OpenPLBindIntegrityError(
                f"{filename} differs in size or file type from the pinned OpenPLBind release."
            )
        return load_source_snapshot(
            path,
            source_metadata={"source": SOURCE, "kind": filename, "version": RELEASE},
            file_format=filename.rsplit(".", 1)[-1],
            expected_sha256=digest,
        )
    except FileNotFoundError as error:
        raise NotArchivedError(f"Supply the OpenPLBind file {filename}.") from error
    except OpenPLBindIntegrityError:
        raise
    except (OSError, ConnectorError) as error:
        raise OpenPLBindIntegrityError(f"Invalid {filename}: {error}") from error


def _index(rows, id_key, filename):
    if not isinstance(rows, list):
        raise OpenPLBindIntegrityError(f"Expected a row list in {filename}.")
    indexed = {}
    for row in rows:
        pdb_id = row.get(id_key) if isinstance(row, dict) else None
        if not isinstance(pdb_id, str) or not re.fullmatch(r"[1-9][A-Z0-9]{3}", pdb_id):
            raise OpenPLBindIntegrityError(f"Malformed native PDB ID in {filename}.")
        if pdb_id in indexed:
            raise OpenPLBindJoinError(f"Duplicate {pdb_id} in {filename}.")
        indexed[pdb_id] = row
    return indexed


def _selected_record(pdb_id, manifest, structure, catalog):
    try:
        focal_components = json.loads(manifest["focal_component_ids"])
        component = structure["component_key"]
        exact_instance = (
            structure["status"] == "success"
            and structure["component_type"] == "nonpolymer"
            and focal_components == [component]
            and catalog["component"] == component
            and all(
                structure[key] not in ("", "Na")
                for key in ("component_key", "chain_id", "asym_id", "residue_number")
            )
        )
        same_annotation = (
            manifest["release_class"] == structure["release_class"] == catalog["class"]
            and manifest["primary_metric"] == catalog["metric"]
            and manifest["qualifier"] == catalog["qualifier"]
            and manifest["value"] == catalog["raw"]
            and manifest["unit"] == catalog["unit"]
            and manifest["selection_status"] == catalog["selection"]
        )
    except (KeyError, ValueError) as error:
        raise OpenPLBindIntegrityError(
            f"Malformed OpenPLBind row for {pdb_id}."
        ) from error
    if not exact_instance:
        raise OpenPLBindJoinError(f"No single supported ligand instance for {pdb_id}.")
    if not same_annotation:
        raise OpenPLBindJoinError(
            f"The selected annotation disagrees across files for {pdb_id}."
        )
    return {
        "training_manifest": manifest,
        "structure_index": structure,
        "catalog": catalog,
    }


def _summarize(result, query, fixture, requests):
    if isinstance(result, Exception):
        summary = {"access": "supplied_file"}
        if isinstance(result, RecordNotFoundError):
            summary["outcome"] = "not_found"
            summary["source_version"] = {
                "value": RELEASE,
                "basis": "pinned_catalogue_release",
            }
        return summary
    return {
        "access": "supplied_file",
        "outcome": "received",
        "count": 1,
        "source_version": {"value": RELEASE, "basis": "pinned_catalogue_release"},
        "response_identity": {
            "basis": "selected_native_rows",
            "hash": digest(canonical_json(result["record"])),
        },
        "snapshot_receipts": deepcopy(result["snapshot_receipts"]),
    }


class SnapshotOpenPLBindClient:
    """Read the original v2 files supplied by the caller."""

    def __init__(self, training_manifest, structure_index, catalog):
        self.paths = {
            "training_manifest.tsv": Path(digest_path(training_manifest)).expanduser(),
            "structure_index.tsv": Path(digest_path(structure_index)).expanduser(),
            "catalog.json": Path(digest_path(catalog)).expanduser(),
        }

    @acquisition(SOURCE, KIND, fixture=True, summarize=_summarize)
    def selected_affinity(self, pdb_id):
        pdb_id = digest_pdb_id(pdb_id).upper()
        snapshots = {name: _load(path, name) for name, path in self.paths.items()}
        catalog = snapshots["catalog.json"]["record"]
        meta = catalog.get("meta") if isinstance(catalog, dict) else None
        if not isinstance(meta, dict) or (
            meta.get("version"),
            meta.get("released"),
            meta.get("processedStructures"),
            meta.get("activityLabels"),
        ) != (RELEASE, RELEASED, RECORD_COUNT, RECORD_COUNT):
            raise OpenPLBindIntegrityError(
                "Unexpected OpenPLBind catalogue release metadata."
            )

        manifest_rows = _index(
            snapshots["training_manifest.tsv"]["record"],
            "pdb_id",
            "training_manifest.tsv",
        )
        structure_rows = _index(
            snapshots["structure_index.tsv"]["record"], "pdb_id", "structure_index.tsv"
        )
        catalog_rows = _index(catalog.get("records"), "id", "catalog.json")
        if (
            manifest_rows.keys() != structure_rows.keys()
            or manifest_rows.keys() != catalog_rows.keys()
        ):
            raise OpenPLBindJoinError(
                "The three OpenPLBind files hold different PDB ID sets."
            )
        if len(manifest_rows) != RECORD_COUNT:
            raise OpenPLBindIntegrityError("Unexpected OpenPLBind release row count.")
        if pdb_id not in manifest_rows:
            raise RecordNotFoundError(
                f"OpenPLBind {RELEASE} has no row for {pdb_id}.", version=RELEASE
            )

        result = source_record(
            SOURCE,
            KIND,
            {"pdb_id": pdb_id},
            None,
            RELEASE,
            _selected_record(
                pdb_id,
                manifest_rows[pdb_id],
                structure_rows[pdb_id],
                catalog_rows[pdb_id],
            ),
        )
        result["snapshot_receipts"] = {
            name: snapshot["snapshot_receipt"] for name, snapshot in snapshots.items()
        }
        return result


@signal(tags=["api", "source", "local"])
@arg_digest()
@capture_acquisitions
def get_selected_affinity(pdb_id, client=None, skip_digestion=False):
    """Read the three native records for one PDB ID using the pinned local files."""
    if not isinstance(client, SnapshotOpenPLBindClient):
        raise ArgumentError(
            "Supply an explicit OpenPLBind file client.", argument="client"
        )
    return client.selected_affinity(pdb_id)
