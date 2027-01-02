"""Replay two independent target selections and the exact ChEMBL form across targets."""

import socket
import sys
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from unittest.mock import patch

import sabueso as sab
from sabueso.tools.db import chembl, pubchem_bioassay


def check(path):
    archive = sab.RetrievalArchive(path)
    with (
        archive.replaying(),
        patch.object(socket.socket, "connect", side_effect=AssertionError("network")),
    ):
        records = chembl.get_target_assay_records(
            "CHEMBL5834", ligand_ref="chembl:CHEMBL1161789", endpoint="IC50", limit=3
        )
        data = records["record"]
        assert (
            data["total_count"] == 493
            and data["matched_count"] == 1
            and not data["selection_truncated"]
        )
        assert [a["activity_id"] for a in data["activities"]] == [24815542]
        pubchem = pubchem_bioassay.get_assays(
            "P52270", ligand_ref="pubchem:637760", limit=2
        )["record"]
        assert (
            pubchem["total_rows"] == 493
            and pubchem["matched_count"] == 2
            and not pubchem["selection_truncated"]
        )
        assert sorted(pubchem["concise"]) == ["548112", "548113"]
        ligand = sab.get_card("chembl:CHEMBL1161789", unichem=False)
        answer = ligand.get(
            tested_targets=True, output="both", source_policy="acquire_missing"
        )
        assert answer.status == "known" and len(answer.value) == 2
        print(
            "ChEMBL",
            records["version"],
            "activity",
            data["activities"][0]["activity_id"],
            "PubChem",
            sorted(pubchem["concise"]),
        )
        print(
            "Targets",
            [
                (r["target_id"], [m["activity_id"] for m in r["measurements"]])
                for r in answer.value
            ],
            answer.binding["activity_capture"],
        )
        assert {
            r["target_id"]: [m["activity_id"] for m in r["measurements"]]
            for r in answer.value
        } == {"CHEMBL2026": [1508997], "CHEMBL5834": [24815542]}
        assert answer.binding["activity_capture"].endswith(
            "58a8809fdbb3c96c732f97e8e8dbc8552345d3b63a4fff35998a128350dcc25a"
        )
        assert not answer.coverage[0]["truncated"]
        return answer


if __name__ == "__main__":
    if __package__ is None:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from devtools.verify_shared_data import shared_data_root

    source = shared_data_root() / "sources/tctim-assays-2026-12-31/scope.sqlite"
    with TemporaryDirectory() as folder:
        archive = copyfile(source, Path(folder) / "scope.sqlite")
        if (
            sha256(archive.read_bytes()).hexdigest()
            != "bb8aa9194af0a25d82c628a7ccb975b7d7561420f544b908eb02f112ff779602"
        ):
            raise ValueError("Unexpected source capture")
        check(archive)
