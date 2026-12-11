"""The assembly inventory a caller can use before loading coordinates."""

from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.errors import ArgumentError
from sabueso.tools.db import rcsb

DATA = Path("temp_data")
STRUCTURES = DATA / "rcsb_structural_context"
ASSEMBLIES = DATA / "rcsb_nonpolymer_instances"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def forbidden(*args, **options):
        pytest.fail("Assembly candidates attempted network or coordinate access.")

    monkeypatch.setattr("socket.socket.connect", forbidden)
    monkeypatch.setattr(rcsb.FixtureRCSBClient, "fetch_coordinate_reference", forbidden)


def protein(entry):
    if entry == "3QST":
        return sab.create_protein_card("A2FT29", data_dir=STRUCTURES / "uniprot")
    return sab.create_protein_card("P52270", data_dir=DATA)


@pytest.mark.parametrize(
    "entry,directory,expected",
    [
        (
            "1TCD",
            STRUCTURES,
            [("1", [("A", ["1"], "identity"), ("B", ["1"], "identity")])],
        ),
        (
            "3QST",
            STRUCTURES,
            [("1", [("A", ["1"], "identity"), ("A", ["2"], "transformed")])],
        ),
        (
            "2V5B",
            ASSEMBLIES,
            [
                ("2", [("A", ["1"], "identity")]),
                ("1", [("A", ["1"], "identity"), ("A", ["2"], "transformed")]),
            ],
        ),
    ],
)
def test_original_chains_and_operator_copies(entry, directory, expected):
    client = rcsb.FixtureRCSBClient(directory)
    card = protein(entry)
    result = card.assembly_candidates(f"pdb:{entry}", rcsb_client=client)
    (joined,) = result["entries"]
    assert joined["status"] == "acquired"
    assert joined["entry_revision"] and joined["sources"][1]["sha256"]
    assert (
        result["rule"] == "assembly_candidates@1"
        and result["card_ref"] == card.pinned_ref()
    )
    assert (
        result["reference"]["sequence"]
        and result["reference"]["sources"][0]["name"] == "UniProt"
    )
    assert [
        (
            row["assembly_id"],
            [
                (r["label_asym_id"], r["operator_ids"], r["operation"])
                for r in row["occurrences"]
                if r["member"].get("target") == "matched"
            ],
        )
        for row in joined["assemblies"]
    ] == expected
    first = joined["assemblies"][0]
    assert (
        first["sources"][0]["source_metadata"]["entry_revision"]
        == joined["entry_revision"]
    )
    if entry == "1TCD":
        assert [
            r["member"]["observed_ranges"]["value"] for r in first["occurrences"][:2]
        ] == [[[4, 251]], [[3, 251]]]
    if entry == "3QST":
        assert [
            (r["member"]["component_id"], r["operator_ids"])
            for r in first["ligands"]["value"]
        ] == [("NA", ["1"]), ("NA", ["2"])]
    if entry == "2V5B":
        member = first["occurrences"][0]["member"]
        assert member["modified_residues"]["value"][0]["label_comp_id"] == "CSO"
        assert member["observed_ranges"]["status"] == "conflicting"


def test_partial_inventory_cannot_prove_ligand_absence():
    card = protein("1TCD")
    client = rcsb.FixtureRCSBClient(DATA)
    answer = card.assembly_candidates("pdb:1TCD", rcsb_client=client)
    (entry,) = answer["entries"]
    assert entry["inventory_status"] == "partial"
    assert entry["assemblies"][0]["ligands"]["status"] != "absent"


def test_ligand_in_just_one_operator_and_one_alternative(monkeypatch):
    client = rcsb.FixtureRCSBClient(STRUCTURES)
    card = protein("3QST")
    original = client.fetch_structure

    def fixture(accession):
        record, time = original(accession)
        (row,) = record["assemblies"]
        (generator,) = row["pdbx_struct_assembly_gen"]
        row["pdbx_struct_assembly_gen"] = [
            {**generator, "asym_id_list": ["A", "C"]},
            {**generator, "asym_id_list": ["B"], "oper_expression": "1"},
        ]
        record["assemblies"].append(
            {
                **row,
                "rcsb_assembly_container_identifiers": {"assembly_id": "2"},
                "pdbx_struct_assembly_gen": [
                    {
                        **generator,
                        "assembly_id": "2",
                        "asym_id_list": ["A", "C"],
                        "oper_expression": "1",
                    }
                ],
            }
        )
        return record, time

    monkeypatch.setattr(client, "fetch_structure", fixture)
    (entry,) = card.assembly_candidates("pdb:3QST", rcsb_client=client)["entries"]
    one, two = entry["assemblies"]
    (ligand,) = one["ligands"]["value"]
    assert ligand["label_asym_id"] == "B" and ligand["operator_ids"] == ["1"]
    assert two["ligands"]["status"] == "absent" and two["ligands"]["value"] == []
    with pytest.raises(ArgumentError, match="operation_budget"):
        card.assembly_candidates("pdb:3QST", rcsb_client=client, operation_budget=2)
