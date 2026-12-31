"""Follow one TcTIM affinity question from a UniProt Card to a checked comparison."""

from pathlib import Path
from tempfile import TemporaryDirectory

import sabueso as sab
from sabueso.resolver import EntityResolver, FixtureRCSBClient, FixtureUniProtClient
from sabueso.tools.db import bindingdb, chembl, pdb_ccd, pdbe_kb, unichem


def walkthrough(fixtures, directory):
    bare = sab.get_card(
        "P52270", resolver=EntityResolver(FixtureUniProtClient(fixtures))
    )
    question = dict(endpoint="affinity", site="linked")
    initial = bare.ligand_profile_table(**question)
    assert "site_filter" not in initial.explain()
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
    (excluded,) = why["site_filter"]["examples"]
    print("Excluded by the site filter", excluded["molecule_ref"], excluded["value"])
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
    print(checked.explain()["summary"])
    comparison = checked.explain()["site_filter"]
    (assay,) = sab.ligand_profile_table(answer, **comparison["filters_without_site"])
    assert comparison["examples"] == [assay]
    assert assay["source_assertion_ids"] == excluded["source_assertion_ids"]
    print(assay["molecule_ref"], assay["endpoint"], assay["value"].to("micromolar"))

    # Compare the RCSB entry inventory with the forms already checked.
    (step,) = checked.explain()["next_steps"]
    plan = reopened.plan_enrichment(**step["options"])
    print("Unchecked PDB entries", plan["acquire"]["structures"])
    assert not plan["blocked"]
    reviewed = reopened.enrich(
        **step["options"], rcsb_client=FixtureRCSBClient(fixtures / "rcsb_affinity")
    )
    reviewed = store.load(store.save(reviewed))
    final = reviewed.get(ligand_profiles=True, ligand_deck=deck, output="both")
    rows = sab.ligand_profile_table(final, **question)
    why = rows.explain()
    assert not rows and why["reason"] == "not_linked" and not why["next_steps"]
    print(rows)
    entries = why["inputs"][0]["pdb_entry_scope"]["entries"]
    assert len(entries) == 7

    # A reported component need not have any site or identity support.
    codes = {code for entry in entries for code in entry["component_ids"]}
    assert codes == {"BTS", "GOL", "HEX", "PEG", "PGE", "SO4"}
    anchors = {
        record: profile["ligand_ref"]
        for profile in final.value
        if profile["identity"]["status"] == "anchored"
        for record in profile["records"]
    }
    for code in sorted(codes):
        assert anchors["pdb.ligand:" + code] != anchors[assay["molecule_ref"]]
    (confirmed,) = sab.ligand_profile_table(
        final, **why["site_filter"]["filters_without_site"]
    )
    assert why["site_filter"]["examples"] == [confirmed]
    assert confirmed["source_assertion_ids"] == assay["source_assertion_ids"]
    assert confirmed["value"] == assay["value"]
    assert confirmed["pubmed_supported"] and confirmed["pubmed"] == "19733070"
    fact = store.source_assertion(
        f"{reviewed.pinned_ref()}#{confirmed['activity_assertion_id']}"
    )
    assert fact["asserted_value"]["object_ref"] == confirmed["molecule_ref"]
    print(confirmed["source_readout"], "PMID", confirmed["pubmed"], fact["id"])
    return assay


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        walkthrough(Path("temp_data"), Path(folder))
