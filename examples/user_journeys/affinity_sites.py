"""Follow one TcTIM affinity question from a UniProt Card to a checked comparison."""

from pathlib import Path
from tempfile import TemporaryDirectory

import sabueso as sab
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import bindingdb, chembl, pdb_ccd, pdbe_kb, unichem


def walkthrough(fixtures, directory):
    bare = sab.get_card(
        "P52270", resolver=EntityResolver(FixtureUniProtClient(fixtures))
    )
    question = dict(endpoint="affinity", site="linked")
    initial = bare.ligand_profile_table(**question)
    (step,) = initial.explain()["next_steps"]
    assert step["method"] == "plan_enrichment"
    plan = bare.plan_enrichment(**step["options"])
    print("Protein sources", plan["acquire"])
    assert not plan["blocked"] and set(plan["acquire"]) == {
        "chembl",
        "bindingdb",
        "ligand_sites",
    }

    # Explicitly collect the reviewed protein sources from the public fixtures.
    molecules = chembl.FixtureChEMBLClient(fixtures)
    card = bare.enrich(
        **step["options"],
        chembl_client=molecules,
        bindingdb_client=bindingdb.FixtureBindingDBClient(fixtures),
        unichem_client=unichem.FixtureUniChemClient(fixtures),
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(fixtures),
    )
    components = pdb_ccd.FixtureCCDClient(fixtures)
    # Start with one component already checked for a different question.
    selected = sab.ligand_deck(
        card,
        ligand_refs=["pdb.ligand:BTS"],
        structure_ligands="all",
        ccd_client=components,
    )
    rows = card.ligand_profile_table(ligand_deck=selected, **question)
    why = rows.explain()
    assert not rows and why["reason"] == "unresolved_identity"
    (step,) = why["next_steps"]
    assert step["method"] == "plan_ligand_deck"
    print(why["summary"], step["records"])
    plan = card.plan_ligand_deck(ligand_deck=selected, **step["options"])
    assert plan["records_by_source"] == {"ChEMBL": 1, "PDB CCD": 5}
    assert "pdb.ligand:BTS" not in plan["acquire"]["ligand_refs"]

    # Supplement only this comparison, then repeat it on the reopened capture.
    complete = card.enrich_ligand_deck(
        selected, plan=plan, chembl_client=molecules, ccd_client=components
    )
    store = sab.KnowledgeStore(directory / "affinity.sqlite")
    reopened = store.load(store.save(card))
    deck = store.load_deck(store.save_deck(complete, "affinity"))
    answer = reopened.get(ligand_profiles=True, ligand_deck=deck, output="both")
    checked = sab.ligand_profile_table(answer, **question)
    assert not checked and checked.explain()["reason"] == "not_linked"
    assert not checked.explain()["next_steps"]
    print(checked.explain()["summary"])
    (assay,) = sab.ligand_profile_table(answer, endpoint="affinity")
    print(assay["molecule_ref"], assay["endpoint"], assay["value"].to("micromolar"))
    return assay


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        walkthrough(Path("temp_data"), Path(folder))
