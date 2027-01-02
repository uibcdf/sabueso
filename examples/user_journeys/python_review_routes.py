"""Three offline questions over the retained Python review inputs."""

import socket
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import molsysmt as msm

import sabueso as sab

BTS = "pdb.ligand:BTS"


def ligand_question(tc, ligands):
    options = {"ligand_deck": ligands, "ligand_ref": BTS}
    assays = tc.ligand_profile_table(**options, category="assay")
    assert not tc.ligand_profile_table(**options, endpoint="affinity")
    (kd,) = tc.ligand_profile_table(ligand_deck=ligands, endpoint="affinity")
    assert kd["molecule_ref"] == "chembl:CHEMBL567076" and kd["endpoint"] == "Kd"
    for row in [*assays, kd]:
        print(
            row["molecule_ref"],
            row["endpoint"],
            row["relation"],
            row["value"],
            row["pubmed"],
        )
    sites = tc.site_table(**options)
    assert len(assays) == len(sites) == 2
    assert {row["structures"] for row in sites} == {"pdb:1SUX"}
    print("BTS sites", [(r["structures"], r["chains"], r["asym_id"]) for r in sites])


def active_groups(tc, deposit, model, molsys):
    unplaced = tc.proteins.at_positions("active", molecular_system=molsys)
    assert not unplaced.group_indices()
    print("Card alone", [(r["status"], r["reason"]) for r in unplaced])
    query = deposit.query(molecular_system=molsys, coordinate_source=model)
    rows = query.proteins.at_positions("active")
    groups = rows.group_indices()
    assert groups == [92, 164, 341, 413]
    names = msm.get(molsys, element="group", selection=groups, group_name=True)
    assert list(names) == ["HIS", "GLU", "HIS", "GLU"]
    reverse = query.proteins.at_groups(groups)
    assert [r["reference_position"] for r in reverse] == [96, 168, 96, 168]
    print(
        "MolSysMT groups", list(zip(groups, names)), rows[0]["coordinate"]["tile_ref"]
    )


def capture(tc, human, ligands, path):
    question = sab.KnowledgeQuery("P52270", "P60174", aspects=["identity"])
    reading = question.capture(
        tc,
        human,
        ligand_deck=ligands,
        canonical_sequence=True,
        reported_sites=True,
        ligand_profiles=True,
        sequence_changes=True,
    )
    return reading.to_jsonl(path)


def reopen(path, digest):
    store = sab.KnowledgeStore(path.parent / "receiver.sqlite")
    ref = store.import_reading(path, "received", expected_digest=digest)
    reading = store.load_reading(ref)
    assert reading.snapshot_id() == digest
    scope = reading.summary()
    assert scope["packet_query"]["aspects"] == ["identity"]
    assert scope["missing_inputs"]["paired_positions"] == ["residue_map"]
    for role, expected_positions in (("subject", [96, 168]), ("comparator", [96, 166])):
        rows = reading.at_positions("active", role=role)
        assert [r["reference_position"] for r in rows] == expected_positions
        print(role, [(r["reference_position"], r["residue"]) for r in rows])
        for row in rows:
            sites = [
                reading.source_assertion(c)
                for obs in row["observations"]
                for c in obs["sources"]
                if obs["value"].get("site") == "active"
            ]
            (site,) = [
                s for s in sites if s["field_path"] == "features_positional.active_site"
            ]
            assert (
                site["asserted_value"]["location"]["start"]["value"]
                == row["reference_position"]
            )
            print("Site support", site["id"])

    assays = reading.assays(ligand_ref=BTS)
    assert len(assays) == 2
    for row in assays:
        citation = next(
            c for c in row["sources"] if c.assertion_id == row["activity_assertion_id"]
        )
        original = reading.source_assertion(citation)
        native = original["asserted_value"]
        if row["source"] == "BindingDB":
            assert native["record"]["affinity"] == "33000"
            assert native["record"]["monomerid"] == "50597989"
        else:
            assert native["activity"]["activity_id"] == 24815542
            assert native["activity"]["standard_value"] == "33000.0"
            assert native["activity"]["standard_units"] == "nM"
        assert row["normalized"].to("uM").magnitude == 33
        print(row["source"], row["normalized"], row["pubmed"], original["id"])
    (overlap,) = assays.explain()["inputs"][0]["assay_context"]["shared_values"]
    assert not overlap["declared_copy"] and overlap["independence"] == "unresolved"
    print("Independence", overlap["independence"])
    plan = reading.plan_ligand_deck(ligand_scope="sites", limit=1)
    print("Site records", plan["counts"], "Next request", plan["acquire"])


def run(folder, directory):
    from examples.researcher_review.start import load_inputs

    tc, human, ligands, deposit, model, molsys = load_inputs(folder)
    ligand_question(tc, ligands)
    active_groups(tc, deposit, model, molsys)
    path = directory / "tim.jsonl"
    digest = capture(tc, human, ligands, path)
    print("Reading", digest, flush=True)
    subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), str(path), digest],
        cwd=directory,
        check=True,
    )


if __name__ == "__main__":
    with patch.object(socket.socket, "connect", side_effect=AssertionError("network")):
        if len(sys.argv) == 3:
            reopen(Path(sys.argv[1]), sys.argv[2])
        else:
            if __package__ is None:
                sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
            from devtools.verify_shared_data import shared_data_root

            kit = shared_data_root() / "validation/python-review-2026-12-30"
            with TemporaryDirectory() as directory:
                run(kit, Path(directory))
