"""Read BigSolDB 2.0 records from the pinned Zenodo CSV or its public fixture."""

from copy import deepcopy
from functools import cached_property
from pathlib import Path

from smonitor import signal

from sabueso._private.argdigest import arg_digest
from sabueso.core.errors import ConnectorError
from sabueso.tools.source_snapshot import load_source_snapshot

from ._record import source_record

SOURCE = "BigSolDB"
VERSION = "2.0"
DOI = "10.5281/zenodo.15094979"
SHA256 = "879f55f39db977e295c705e304d011d89d6e10da1daaa3f069181108c1de38b0"
SIZE = 18280116
ROW_COUNT = 103944


class SnapshotBigSolDBClient:
    """Use the original BigSolDB 2.0 CSV supplied by the caller."""

    def __init__(self, path):
        self.path = Path(path)

    @cached_property
    def _rows(self):
        try:
            if not self.path.is_file() or self.path.stat().st_size != SIZE:
                raise ConnectorError("Expected the original BigSolDB 2.0 CSV.")
            captured = load_source_snapshot(
                self.path,
                file_format="csv",
                expected_sha256=SHA256,
                source_metadata={
                    "source": SOURCE,
                    "kind": "solubility",
                    "version": VERSION,
                },
            )
        except OSError as exc:
            raise ConnectorError("Unable to read the BigSolDB snapshot.") from exc
        rows = captured["record"]
        if len(rows) != ROW_COUNT:
            raise ConnectorError(
                "The BigSolDB row count differs from the pinned release."
            )
        return rows

    def fetch_solubility(self, cid):
        """Return original rows with their one-based data row numbers."""
        return [
            {"row": i, "record": deepcopy(row)}
            for i, row in enumerate(self._rows, 1)
            if row["PubChem_CID"] == cid
        ], True


class FixtureBigSolDBClient:
    """Use original rows frozen for explicitly covered CIDs."""

    def __init__(self, path):
        self.path = Path(path)

    @cached_property
    def _capture(self):
        return load_source_snapshot(
            self.path,
            file_format="json",
            source_metadata={
                "source": SOURCE,
                "kind": "solubility",
                "version": VERSION,
            },
        )["record"]

    def fetch_solubility(self, cid):
        if self._capture["release_sha256"] != SHA256:
            raise ConnectorError("The fixture names a different BigSolDB release.")
        compounds = self._capture["compounds"]
        return deepcopy(compounds.get(cid, [])), cid in compounds


@signal(tags=["api", "source"])
@arg_digest()
def get_solubility(cid, bigsoldb_client, skip_digestion=False):
    """Return the original BigSolDB rows declaring this exact PubChem CID."""
    if bigsoldb_client is None:
        from sabueso.core.errors import ArgumentError

        raise ArgumentError(
            "Supply a BigSolDB snapshot or fixture client.", argument="bigsoldb_client"
        )
    rows, complete = bigsoldb_client.fetch_solubility(cid)
    result = source_record(SOURCE, "solubility", {"cid": cid}, None, VERSION, rows)
    result.update(
        dataset_doi=DOI,
        release_sha256=SHA256,
        coverage="complete" if complete else "partial",
    )
    return result
