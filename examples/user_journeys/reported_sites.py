"""Follow a TcTIM site to its ligand and the assays on that chemical form."""

from pathlib import Path
from tempfile import TemporaryDirectory

import sabueso as sab
from sabueso.resolver import EntityResolver, FixtureRCSBClient, FixtureUniProtClient
from sabueso.tools.db import (
    bindingdb,
    brenda,
    chembl,
    interpro,
    pdb_ccd,
    pdbe_kb,
    unichem,
)

BTS = "pdb.ligand:BTS"


def read(protein, ligands):
    answers = protein.get(
        reported_sites=True,
        ligand_site_links=True,
        ligand_profiles=True,
        ligand_deck=ligands,
        output="both",
    )
    sites = answers["reported_sites"]
    active = sab.site_table(sites, site="active")
    bts = sab.site_table(sites, ligand_ref=BTS)
    # Find the profile by the source record even after chemical identification.
    (profile,) = [p for p in answers["ligand_profiles"].value if BTS in p["records"]]
    assert profile["status"]["binding_affinities"] == "not_stated"
    assert profile["status"]["site_effects"] == "not_curated"
    # Keep the separate table for exporting one row per direct measurement.
    measurements = [
        row
        for row in sab.ligand_table(answers["ligand_site_links"], site="linked")
        if row["molecule_ref"] in profile["records"]
    ]
    roles = {
        row["relationship_id"]: row["role"]
        for row in profile["ligand_effects"]
        if row["effect_scope"] == "assay_action"
    }
    return active, bts, measurements, roles, profile


def walkthrough(fixtures, directory):
    molecules = chembl.FixtureChEMBLClient(fixtures)
    identities = unichem.FixtureUniChemClient(fixtures)
    protein = sab.get_card(
        "P52270",
        resolver=EntityResolver(
            FixtureUniProtClient(fixtures),
            rcsb_client=FixtureRCSBClient(fixtures / "rcsb_affinity"),
        ),
        structures=["1SUX"],
        family_sites=True,
        ligand_sites=True,
        chembl={},
        bindingdb={},
        brenda=True,
        interpro_client=interpro.FixtureInterProClient(fixtures),
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(fixtures),
        chembl_client=molecules,
        bindingdb_client=bindingdb.FixtureBindingDBClient(fixtures),
        brenda_client=brenda.FixtureBrendaClient(fixtures),
        unichem_client=identities,
    )
    # Resolve the two tested forms and one deposited component first.
    tested = sab.ligand_deck(
        protein,
        ligand_refs=[BTS, "chembl:CHEMBL1161789", "bindingdb:50597989"],
        chembl_client=molecules,
        ccd_client=pdb_ccd.FixtureCCDClient(fixtures),
        unichem_client=identities,
    )
    # Add just the structure evidence for one BRENDA role on this protein.
    ligands = protein.enrich_ligand_deck(
        tested,
        ligand_refs="brenda.compound:80996",
        brenda_client=brenda.FixtureBrendaClient(fixtures),
    )
    original = read(protein, ligands)
    store = sab.KnowledgeStore(directory / "sites.sqlite")
    protein_pin = store.save(protein)
    deck_pin = store.save_deck(ligands, "selected")
    reopened = read(store.load(protein_pin), store.load_deck(deck_pin))
    assert reopened == original
    active, bts, measurements, roles, profile = reopened
    (role,) = [r for r in profile["ligand_effects"] if r["source"] == "BRENDA"]
    assert role["compound_id"] == "80996" and not role["measurements"]
    print("BRENDA", role["compound_id"], role["role"], role["shared_references"])
    for row in active:
        print("Catalytic annotation", row["residue_labels"], row["description"])
    for row in bts:
        print(row["source"], row["kind"], row["ligand_ref"], row["residue_labels"])
    for row in profile["deposited_ligand_measurements"]:
        print(
            "Entry annotation",
            row["structure_ref"],
            row["provider"],
            row["endpoint"],
            row["quantity"],
        )
    print("Kd or Ki", profile["status"]["binding_affinities"])
    print("Site effects", profile["status"]["site_effects"])
    for row in measurements:
        assert row["link_scope"] == "ligand_only"
        print(
            "Tested form",
            row["molecule_ref"],
            row["relationship_id"],
            row["pubmed"],
            row["type"],
            row["relation"],
            row["normalized"],
            roles.get(row["relationship_id"], "no declared action"),
        )
    return active, bts, measurements, roles


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        walkthrough(Path("temp_data"), Path(folder))
