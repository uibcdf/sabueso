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
        ligand_profiles=True,
        ligand_deck=ligands,
        output="both",
    )
    sites = answers["reported_sites"]
    active = sab.site_table(sites, site="active")
    bts = sab.site_table(sites, ligand_ref=BTS)
    # An exact component selects the whole verified profile, including its assays.
    profiles = answers["ligand_profiles"]
    rows = sab.ligand_profile_table(profiles, ligand_ref=BTS, site="linked")
    assert len(rows.summary()) == len(rows) == 4
    assert rows[0]["source_assertion_ids"]
    # Apply several filters to the same capture, without acquiring anything.
    for filters, expected in (
        ({"endpoint": "affinity"}, "not_stated"),
        ({"category": "kinetics"}, "not_queried"),
        ({"endpoint": "IC-50"}, "label_mismatch"),
    ):
        selected = sab.ligand_profile_table(profiles, ligand_ref=BTS, **filters)
        assert not selected and selected.explain()["reason"] == expected
    return active, bts, rows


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
    assert reopened[2].explain() == original[2].explain()
    active, bts, rows = reopened
    print(rows)
    (role,) = [r for r in rows if r["source"] == "BRENDA"]
    assert role["compound_id"] == "80996" and role["value"] is None
    print("BRENDA", role["compound_id"], role["role"], role["shared_pubmed"])
    for row in active:
        print("Catalytic annotation", row["residue_labels"], row["description"])
    for row in bts:
        print(row["source"], row["kind"], row["ligand_ref"], row["residue_labels"])
    print("Kd or Ki", rows[0]["affinity_status"])
    print("Site effects", rows[0]["site_effect_status"])
    for row in rows:
        assert row["link_scope"] == "ligand_only"
        if row["category"] == "deposit":
            print(
                "Entry annotation",
                row["structure_ref"],
                row["provider"],
                row["endpoint"],
                row["value"],
            )
        elif row["category"] == "assay":
            print(
                "Tested form",
                row["molecule_ref"],
                row["relationship_id"],
                row["pubmed"],
                row["endpoint"],
                row["relation"],
                row["value"],
                row["role"] or "no declared action",
            )
    return active, bts, rows


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        walkthrough(Path("temp_data"), Path(folder))
