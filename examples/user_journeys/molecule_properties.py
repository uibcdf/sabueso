"""Follow two small-molecule questions using the public fixtures from the checkout."""

from pathlib import Path
from tempfile import TemporaryDirectory

import sabueso as sab
from sabueso.tools.db import bigsoldb, chebi, chembl, pubchem, unichem


def walkthrough(fixtures, directory):
    store = sab.KnowledgeStore(directory / "molecules.sqlite")
    seed = sab.get_card(
        "chembl:CHEMBL90555",
        chembl_client=chembl.FixtureChEMBLClient(fixtures),
        unichem=False,
    )
    answer = seed.get(chemical_roles=True, output="both")
    (step,) = answer.explain()["next_steps"]
    assert step["subject_ref"] == seed.pinned_ref()
    plan = seed.plan_enrichment(**step["options"])
    assert plan["sources"] == ["UniChem", "ChEBI"]
    print(seed.get(name=True), plan["sources"])
    rich = seed.enrich(
        **step["options"],
        unichem_client=unichem.FixtureUniChemClient(fixtures),
        chebi_client=chebi.FixtureChEBIClient(fixtures),
    )
    print("Reported roles", len(rich.get(chemical_roles=True)))
    reopened = store.load(store.save(rich))
    # The renewed question can reuse the original UniChem response.
    cid = reopened.get(pubchem_cid=True, output="both")
    (step,) = cid.explain()["next_steps"]
    assert reopened.plan_enrichment(**step["options"])["sources"] == ["PubChem"]
    compounds = pubchem.FixturePubChemClient(fixtures)
    combined = reopened.enrich(**step["options"], pubchem_client=compounds)
    lipophilicity = combined.get(logp=True, output="both")
    for source in lipophilicity.sources:
        for index in source.item_indices:
            print(source.name, source.record_id, lipophilicity.value[index])
    assert combined.prune(profile="minimal").pinned_ref() == seed.pinned_ref()

    # A separate public compound has measured rows in the supplied snapshot.
    caffeine = sab.get_card("pubchem:2519", pubchem_client=compounds, unichem=False)
    conditions = dict(solvent="water", temperature=("298 K", "298.15 K"))
    pending = caffeine.get(solubility=True, output="both", **conditions)
    (step,) = pending.explain()["next_steps"]
    assert step["method"] == "get" and step["required_inputs"] == ["bigsoldb_client"]
    client = bigsoldb.FixtureBigSolDBClient(fixtures / "bigsoldb/caffeine_2_0.json")
    query = caffeine.query(bigsoldb_client=client)
    result = query.get(**step["options"], molar_solubility=True)
    measured = result["solubility"]
    derived = result["molar_solubility"]
    for source, other in zip(measured.sources, derived.sources, strict=True):
        assert source.record_id == other.record_id
        row = measured.value[source.item_indices[0]]
        concentration = derived.value[other.item_indices[0]]
        print(
            row["publication_ref"],
            row["temperature"],
            row["value"],
            concentration["value"],
        )
    assert [s.locator[-1] for s in measured.sources] == [26581, 30310]
    assert len(query.get(solubility=True)) == 103


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        walkthrough(Path("temp_data"), Path(folder))
