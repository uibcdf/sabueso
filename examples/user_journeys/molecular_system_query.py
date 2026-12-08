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
        return_indices=True,
        output="both",
    )
    unassigned = deck.query(**scope).get(**properties)
    matched = deck.query(**scope, coordinate_source=coordinates).get(**properties)
    return unassigned, matched


def ligand_readings(fixtures):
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
    record = pdb_ccd.get_components(["BTS"], client=ccd_client)
    component = record["record"]["components"]["BTS"]
    key = component["rcsb_chem_comp_descriptor"]["InChIKey"]
    # The PDB HET record identifies the instance. CCD supplies its exact identity.
    assignments = {
        int(entity_index): {
            "identifier": f"inchikey:{key}",
            "source": "wwPDB PDB and Chemical Component Dictionary",
            "record": "1SUX / BTS",
            "locator": "HET BTS B 401; rcsb_chem_comp_descriptor.InChIKey",
        }
    }
    scope = dict(molecular_system=molsys, selection=selection)
    properties = dict(
        molecular_formula=True,
        inchikey=True,
        molecular_weight=True,
        return_indices=True,
        output="both",
    )
    unassigned = deck.query(**scope).get(**properties)
    matched = deck.query(**scope, entity_assignments=assignments).get(**properties)
    return unassigned, matched, component


def print_reading(label, reading):
    indices, columns = reading
    print(label)
    for row, index in enumerate(indices):
        print(f"  Molecule {index}")
        for name, answers in columns.items():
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path, default=Path("temp_data"))
    args = parser.parse_args()

    with patch(
        "socket.socket.connect",
        side_effect=RuntimeError("Unexpected fixture network access"),
    ):
        unassigned, matched = protein_readings(args.fixtures)
        print_reading("1TCD with MolSys and Deck", unassigned)
        print_reading("1TCD with its original coordinate file", matched)

        unassigned, matched, component = ligand_readings(args.fixtures)
        print_reading("1SUX BTS with MolSys and Deck", unassigned)
        print_reading("1SUX BTS with an explicit deposited assignment", matched)
        print(
            "  Original CCD BTS chem_comp.formula_weight =",
            component["chem_comp"]["formula_weight"],
        )


if __name__ == "__main__":
    main()
