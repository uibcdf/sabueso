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
        enzyme_activity=True,
        ligand_deck=ligands,
        output="both",
    )
    sites = answers["reported_sites"]
    active = sab.site_table(sites, site="active")
    bts = sab.site_table(sites, ligand_ref=BTS)
    # Keep only explicit chemical correspondences to the selected record.
    links = answers["ligand_site_links"]
    forms = {
        form["molecule_ref"]
        for form in links.value
        if any(site["ligand_ref"] == BTS for site in form["binding_sites"])
    }
    measurements = [
        row
        for row in sab.ligand_table(links, site="linked")
        if row["molecule_ref"] in forms
    ]
    activity = sab.enzyme_activity_table(answers["enzyme_activity"])
    # Neither measurement has a reviewed passage assigning it to the site.
    assert not sab.enzyme_activity_table(
        answers["enzyme_activity"], category="site_effect"
    )
    roles = {
        row["relationship_id"]: row["role"]
        for row in activity
        if row["effect_scope"] == "assay_action"
    }
    return active, bts, measurements, roles


def walkthrough(fixtures, directory):
    molecules = chembl.FixtureChEMBLClient(fixtures)
    identities = unichem.FixtureUniChemClient(fixtures)
    protein = sab.get_card(
        "P52270",
        resolver=EntityResolver(
            FixtureUniProtClient(fixtures), rcsb_client=FixtureRCSBClient(fixtures)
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
    # These three records are the explicit selection for this example.
    ligands = sab.ligand_deck(
        protein,
        ligand_refs=[BTS, "chembl:CHEMBL1161789", "bindingdb:50597989"],
        chembl_client=molecules,
        ccd_client=pdb_ccd.FixtureCCDClient(fixtures),
        unichem_client=identities,
    )
    original = read(protein, ligands)
    store = sab.KnowledgeStore(directory / "sites.sqlite")
    protein_pin = store.save(protein)
    deck_pin = store.save_deck(ligands, "selected")
    reopened = read(store.load(protein_pin), store.load_deck(deck_pin))
    assert reopened == original
    active, bts, measurements, roles = reopened
    for row in active:
        print("Catalytic annotation", row["residue_labels"], row["description"])
    for row in bts:
        print(row["source"], row["kind"], row["ligand_ref"], row["residue_labels"])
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
    return reopened


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        walkthrough(Path("temp_data"), Path(folder))
