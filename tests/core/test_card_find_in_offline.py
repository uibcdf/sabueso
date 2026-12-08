"""Archived 1TCD molecule and assembly placement with real MolSysMT extraction."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile

import pytest

import sabueso as sab
from sabueso.core.errors import ArgumentError
from sabueso.resolver import entity_resolver
from sabueso.tools.db import rcsb, uniprot

DATA = Path("temp_data")
ARCHIVE = DATA / "rcsb_structural_context"
ORIGINAL = ARCHIVE / "coordinates/1tcd.bcif.gz"


@pytest.fixture
def example(monkeypatch):
    msm = pytest.importorskip("molsysmt")

    def forbidden(*args, **kwargs):
        pytest.fail("Card.find_in attempted live access in the archived example.")

    def download(pdb_id, *, output_filename, **options):
        assert pdb_id.upper() == "1TCD"
        copyfile(ORIGINAL, output_filename)
        return output_filename

    client = rcsb.FixtureRCSBClient(ARCHIVE)
    monkeypatch.setattr("socket.socket.connect", forbidden)
    monkeypatch.setattr("molsysmt.form.file_bcif_gz.download", download)
    monkeypatch.setattr(rcsb, "OnlineRCSBClient", lambda: client)
    monkeypatch.setattr(
        entity_resolver,
        "OnlineUniProtClient",
        lambda: uniprot.FixtureUniProtClient(DATA),
    )
    return msm, sab.get_card(name="TIM", organism=5693), msm.convert("pdb_id:1TCD")


def test_public_card_find_in_and_extract(example):
    msm, card, molsys = example
    pin = card.pinned_ref()
    assert card.find_in(molsys) == [[0], [1]]
    assert card.find_in(molsys, oligomeric_state="homodimer") == [[0, 1]]
    for options, expected_chains in (
        ({}, [["A"], ["B"]]),
        ({"oligomeric_state": "homodimer"}, [["A", "B"]]),
    ):
        groups = card.find_in(molsys, **options)
        for group, chains in zip(groups, expected_chains, strict=True):
            extracted = msm.extract(molsys, element="molecule", selection=group)
            assert msm.get(extracted, n_molecules=True) == len(group)
            assert list(msm.get(extracted, element="chain", chain_id=True)) == chains
    assert card.pinned_ref() == pin


def test_details_cite_copies_and_deposited_membership(example):
    _, card, molsys = example
    detail = card.find_in(molsys, oligomeric_state="HOMODIMER", output="both")
    assert detail.status == "found" and detail.value == [[0, 1]]
    assert detail.binding["entry_revision"] == [1, 4, "2024-05-22"]
    (assembly,) = detail.binding["matches"]
    assert assembly["assembly_id"] == "1"
    assert [
        (row["label_asym_id"], row["operator_ids"], row["molecule_index"])
        for row in assembly["members"]
    ] == [("A", ["1"], 0), ("B", ["1"], 1)]
    assert any(source.locator == ["assemblies", 0] for source in detail.sources)
    assert (
        card.find_in(molsys, oligomeric_state="homodimer", output="source")
        == detail.sources
    )


def test_absence_and_unverified_coordinates_are_distinct(example):
    msm, card, molsys = example
    absent = card.find_in(molsys, oligomeric_state="trimer", output="both")
    assert absent.status == "absent" and absent.value == []
    waters = msm.extract(molsys, element="molecule", selection=[2])
    assert card.find_in(waters, output="both").reason == "no_protein_molecules"
    translated = msm.structure.translate(
        molsys,
        translation=[1, 0, 0] * msm.pyunitwizard.unit("angstrom"),
        in_place=False,
    )
    unknown = card.find_in(translated, output="both")
    assert unknown.status == "unresolved" and unknown.value == []
    assert {
        row["structure_ref"]
        for row in unknown.binding["references"]
        if row["status"] == "coordinate_positions_mismatch"
    } == {"pdb:1TCD"}


class DeclaredAssembly(rcsb.FixtureRCSBClient):
    def __init__(self, rewrite):
        super().__init__(ARCHIVE)
        self.rewrite = rewrite

    def fetch_structure(self, accession):
        entry, time = super().fetch_structure(accession)
        self.rewrite(entry["assemblies"])
        return entry, time


def test_required_symmetry_copy_never_becomes_a_deposited_index(example):
    _, card, molsys = example

    def rewrite(rows):
        assembly = rows[0]
        first = assembly["pdbx_struct_assembly_gen"][0]
        first["asym_id_list"] = ["A"]
        assembly["pdbx_struct_assembly_gen"].append(
            {**first, "ordinal": 2, "oper_expression": "2"}
        )
        assembly["pdbx_struct_oper_list"].append(
            {
                "id": "2",
                "type": "crystal symmetry operation",
                "symmetry_operation": "x+1,y,z",
            }
        )

    result = card.find_in(
        molsys,
        oligomeric_state="homodimer",
        output="both",
        structure_ref="pdb:1TCD",
        rcsb_client=DeclaredAssembly(rewrite),
    )
    assert result.status == "requires_generation" and result.value == []
    (declaration,) = result.binding["assemblies"]
    direct, generated = declaration["members"]
    assert direct["molecule_index"] == 0
    assert generated["label_asym_id"] == "A"
    assert generated["operator_ids"] == ["2"] and generated["molecule_index"] is None
    assert any(source.locator == ["assemblies", 0] for source in result.sources)


@pytest.mark.parametrize("defect", ["duplicate_id", "conflicting_composition"])
def test_competing_assembly_declarations_are_reported(example, defect):
    _, card, molsys = example

    def rewrite(rows):
        if defect == "duplicate_id":
            rows.append(deepcopy(rows[0]))
        else:
            rows[0]["rcsb_struct_symmetry"][0]["oligomeric_state"] = "Hetero 2-mer"

    result = card.find_in(
        molsys,
        oligomeric_state="homodimer",
        output="both",
        structure_ref="pdb:1TCD",
        rcsb_client=DeclaredAssembly(rewrite),
    )
    assert result.status == "conflicting" and result.value == []


@pytest.mark.parametrize(
    "options", [{"oligomeric_state": "dimeric??"}, {"output": "raw"}, {"limit": False}]
)
def test_unsupported_options_raise_even_when_digestion_is_skipped(example, options):
    _, card, molsys = example
    for skip in (False, True):
        with pytest.raises(ArgumentError):
            card.find_in(molsys, skip_digestion=skip, **options)
