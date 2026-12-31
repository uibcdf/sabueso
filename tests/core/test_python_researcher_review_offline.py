"""Rehearse the supplied public Python tasks with sockets blocked."""

import json
from pathlib import Path
from runpy import run_path

import pytest

import sabueso as sab
from examples.researcher_review.prepare_python import prepare
from examples.researcher_review.start import load_inputs


def test_python_review_inputs_and_reopening(tmp_path, monkeypatch):
    msm = pytest.importorskip("molsysmt")

    def blocked(*args, **kwargs):
        pytest.fail("The Python review attempted network access.")

    for target in (
        "socket.getaddrinfo",
        "socket.socket.connect",
        "socket.socket.connect_ex",
    ):
        monkeypatch.setattr(target, blocked)
    inputs = tmp_path / "inputs"
    prepare(Path("temp_data"), inputs)
    with pytest.raises(ValueError, match="empty"):
        prepare(Path("temp_data"), inputs)
    manifest = json.loads((inputs / "manifest.json").read_text())
    assert manifest["acceptance"] == "pending_independent_review"
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    loaded = run_path(str(inputs / "start.py"), run_name="__main__")
    tc, human, ligands, deposit, model, molsys = (
        loaded[key] for key in ("tc", "human", "ligands", "deposit", "model", "molsys")
    )

    bts = tc.ligand_profile_table(ligand_deck=ligands, ligand_ref="pdb.ligand:BTS")
    assert {r["source"] for r in bts} == {"ChEMBL", "BindingDB"}
    assert {r["role"] for r in bts} == {None, "inhibitor"}
    assert all(
        r["endpoint"] == "IC50"
        and r["pubmed"] == "35189560"
        and r["value"].to("uM").magnitude == pytest.approx(33)
        for r in bts
    )
    assert not tc.ligand_profile_table(
        ligand_deck=ligands, ligand_ref="pdb.ligand:BTS", endpoint="affinity"
    )
    (kd,) = tc.ligand_profile_table(ligand_deck=ligands, endpoint="affinity")
    assert kd["molecule_ref"] == "chembl:CHEMBL567076"
    assert kd["endpoint"] == "Kd" and kd["pubmed"] == "19733070"
    assert kd["value"].to("uM").magnitude == pytest.approx(10.4)
    assert tc.site_table(ligand_ref="pdb.ligand:BTS")

    scope = dict(site="active", molecular_system=molsys)
    alone = tc.proteins.site_table(**scope)
    assert not alone.placements()
    assert all(
        r["native"]["candidate_reason"] == "sequence_only"
        for r in alone.explain()["inputs"]
    )
    placed = deposit.proteins.site_table(**scope, coordinate_source=model).placements()
    groups = [p["group_index"] for p in placed]
    assert groups == [92, 164, 341, 413]
    assert [p["residue_label"] for p in placed] == ["H96", "E168"] * 2
    assert msm.get(molsys, element="group", selection=groups, group_name=True) == [
        "HIS",
        "GLU",
        "HIS",
        "GLU",
    ]

    assert [r["residue_labels"] for r in human.site_table(site="active")] == [
        "H96",
        "E166",
    ]
    store = sab.KnowledgeStore("reading.sqlite")
    pins = [store.save(card) for card in (tc, human)]
    answer = tc.get(canonical_sequence=True, output="both")
    (citation,) = answer.sources
    assert citation.capture_ref == pins[0]
    reopened = sab.KnowledgeStore("reading.sqlite")
    a, b = [reopened.load(pin) for pin in pins]
    assert [a.pinned_ref(), b.pinned_ref()] == pins
    assert a.get(canonical_sequence=True, output="both") == answer
    statement = reopened.source_assertion(f"{pins[0]}#{citation.assertion_id}")
    assert statement["source"]["record_id"] == "P52270"
    assert statement["asserted_value"] == answer.value
    assert set(path.name for path in work.iterdir()) == {"reading.sqlite"}

    (inputs / "1tcd.bcif.gz").write_bytes(b"damaged")
    with pytest.raises(ValueError, match="1tcd.bcif.gz"):
        load_inputs(inputs)
