"""Read source-backed properties by native molecule in two public MolSys examples."""

import argparse
from importlib.resources import as_file, files
from pathlib import Path
from unittest.mock import patch

import sabueso as sab
from sabueso.tools.db import pdb_ccd, rcsb, uniprot


def protein_readings(fixtures):
    import molsysmt as msm

    archive = fixtures / "rcsb_structural_context"
    coordinates = archive / "coordinates/1tcd.bcif.gz"
    molsys = msm.convert(str(coordinates))
    deck = sab.get_deck(
        "pdb_id:1TCD",
        rcsb_client=rcsb.FixtureRCSBClient(archive),
        uniprot_client=uniprot.FixtureUniProtClient(fixtures),
    )

    scope = dict(molecular_system=molsys, selection='molecule_type == "protein"')
    properties = dict(
        canonical_sequence=True,
        annotated_binding_sites=True,
        reported_sites=True,
        return_indices=True,
        output="both",
    )
    # Compare a protein Card alone with the Deck carrying the PDB entry.
    protein = deck.cards[0]
    unassigned = protein.query(**scope).get(**properties)
    matched = deck.query(**scope).get(**properties)
    return unassigned, matched


def ligand_query_inputs(fixtures):
    import molsysmt as msm

    ccd_client = pdb_ccd.FixtureCCDClient(fixtures)
    deck = sab.get_deck(
        "pdb_id:1SUX",
        rcsb_client=rcsb.FixtureRCSBClient(fixtures / "rcsb_nonpolymer_instances"),
        uniprot_client=uniprot.FixtureUniProtClient(fixtures),
        ccd_client=ccd_client,
    )
    with as_file(files("molsysmt.data.pdb").joinpath("1sux.pdb")) as coordinates:
        with coordinates.open(encoding="ascii") as stream:
            if not any(line.startswith("HET    BTS  B 401 ") for line in stream):
                raise ValueError("Expected the deposited 1SUX BTS record at B 401.")
        molsys = msm.convert(str(coordinates))

    selection = 'group_name == "BTS" and chain_id == "B" and group_id == "401"'
    (entity_index,) = msm.get(
        molsys, element="group", selection=selection, entity_index=True
    )
    # The deposited HET record establishes which native entity is BTS.
    assignments = {
        int(entity_index): {
            "identifier": "pdb.ligand:BTS",
            "source": "wwPDB",
            "record": "1SUX",
            "locator": "HET BTS B 401",
        }
    }
    scope = dict(molecular_system=molsys, selection=selection)
    return deck, scope, assignments


def ligand_readings(fixtures):
    deck, scope, assignments = ligand_query_inputs(fixtures)
    properties = dict(
        molecular_formula=True,
        inchikey=True,
        molecular_weight=True,
        return_indices=True,
        output="both",
    )
    unassigned = deck.query(**scope).get(**properties)
    matched = deck.query(**scope, entity_assignments=assignments).get(**properties)
    return unassigned, matched


def print_reading(label, reading):
    indices, columns = reading
    print(label)
    for row, index in enumerate(indices):
        print(f"  Molecule {index}")
        for name, answers in columns.items():
            if name == "reported_sites":
                continue
            answer = answers[row]
            value = answer.value
            if value is not None and name == "canonical_sequence":
                value = f"{len(value)} residues"
            if value is not None and name == "annotated_binding_sites":
                value = [
                    (placement["reference_position"], placement["group_index"])
                    for site in value
                    for placement in site["placements"]
                ]
            print(f"    {name} [{answer.status}] = {value}")
            for citation in answer.sources:
                items = (
                    f" items={citation.item_indices}" if citation.item_indices else ""
                )
                print(f"      {citation.name} {citation.record_id}{items}")
    if "reported_sites" in columns:
        sites = sab.site_table(columns["reported_sites"], site="active")
        print(sites.placements())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path, default=Path("temp_data"))
    args = parser.parse_args()

    with patch(
        "socket.socket.connect",
        side_effect=RuntimeError("Unexpected fixture network access"),
    ):
        unassigned, matched = protein_readings(args.fixtures)
        print_reading("1TCD against the protein Card alone", unassigned)
        print_reading("1TCD with the model captured by the Deck", matched)

        unassigned, matched = ligand_readings(args.fixtures)
        print_reading("1SUX BTS with MolSys and Deck", unassigned)
        print_reading("1SUX BTS with an explicit deposited assignment", matched)


if __name__ == "__main__":
    main()
