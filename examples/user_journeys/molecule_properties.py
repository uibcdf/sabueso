"""Follow small-molecule questions using the public fixtures from the checkout."""

from pathlib import Path
from tempfile import TemporaryDirectory

import sabueso as sab
from sabueso.tools.db import (
    bigsoldb,
    chebi,
    chembl,
    openadmet,
    partition_distribution,
    pubchem,
    sampl7,
    unichem,
)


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

    # Two reports at the same pH. Keep each row and its own support.
    folder = fixtures / "partition_distribution"
    identities = pubchem.FixturePubChemClient(folder, retrieved_at="2026-12-28")
    ibuprofen = sab.get_card("pubchem:3672", pubchem_client=identities, unichem=False)
    reader = partition_distribution.SnapshotPartitionClient(
        folder / partition_distribution.FILENAME, pubchem_client=identities
    )
    query = ibuprofen.query(partition_client=reader)
    readings = query.get(logd=True, ph=7.4, pka=True, output="both")
    logd = readings["logd"]
    for source in logd.sources:
        row = logd.value[source.item_indices[0]]
        print(source.record_id, row["value"], row["method"], row["reference_codes"])
    assert [r["row"] for r in logd.value] == [30, 141]
    assert len(query.get(logd=True)) == 4
    assert len(query.get(partition_coefficients=True)) == 8
    pka = readings["pka"]
    print(pka.explain()["summary"])
    assert [row["row"] for row in pka.value] == [30, 139, 140, 141]
    for group in pka.coverage[0]["reporting"]["groups"]:
        print(group["reported_value"], group["rows"], group["reference_codes"])

    # The same pKa number occurs with different original labels and citations.
    matches = pubchem.FixturePubChemClient(
        fixtures / "ionization", retrieved_at="2026-12-29"
    )
    trimethoprim = sab.get_card("pubchem:5578", pubchem_client=matches, unichem=False)
    client = partition_distribution.SnapshotPartitionClient(
        folder / partition_distribution.FILENAME, pubchem_client=matches
    )
    answer = trimethoprim.small_molecules.pka(partition_client=client, output="both")
    print(answer.explain()["summary"])
    assert answer.coverage[0]["reporting"]["missing_reference_rows"] == [67, 68, 69]

    folder = fixtures / "solubility"
    matches = pubchem.FixturePubChemClient(folder, retrieved_at="2026-12-29")
    challenge = sampl7.SnapshotSAMPL7Client(folder, pubchem_client=matches)
    measurements = openadmet.SnapshotOpenADMETClient(folder, pubchem_client=matches)
    readings = sab.get(
        "smiles:CC(=O)NS(=O)(=O)CCc1ccccc1",
        pubchem_client=matches,
        intrinsic_solubility=True,
        chemical_stability=True,
        pka=True,
        sampl7_client=challenge,
        output="both",
    )
    (estimate,) = readings["intrinsic_solubility"]
    print(estimate.value[0]["method"], estimate.value[0]["value"])
    assert estimate.value[0]["compound_id"] == "SM26"
    (stability,) = readings["chemical_stability"]
    (row,) = stability.value
    print(row["value"], row["duration"], row["reported_temperature"])
    assert row["compound_id"] == "SM26" and row["reported_value"] == "91.4"
    for source in stability.sources:
        print(source.record_id, source.locator)
    assert [s.item_indices for s in stability.sources] == [(0,), (0,)]

    (ionization,) = readings["pka"]
    print(ionization.explain()["summary"])
    assert ionization.value[0]["reported_error"] == "0.01"
    assert ionization.value[0]["uncertainty_kind"] == "standard_error_of_mean"
    limit = sampl7.get_pka("SM28", client=challenge)["reading"]
    print(limit["relation"], limit["limit"])
    assert limit["value"] is None and limit["uncertainty"] is None

    card = sab.get_card("pubchem:162755169", pubchem_client=matches, unichem=False)
    query = card.query(openadmet_client=measurements)
    bound = query.small_molecules.kinetic_solubility(output="both")
    print(bound.explain()["summary"])
    assert bound.value[0]["value"] is None and bound.value[0]["relation"] == "<"
    entry = openadmet.get_kinetic_solubility("E-0014104", client=measurements)
    print(entry["reading"]["relation"], entry["reading"]["limit"])

    clearance = query.get(microsomal_clearance=True, output="both")
    print(clearance.explain()["summary"])
    assert clearance.status == "partial"
    human = query.small_molecules.microsomal_clearance(assay_species="human")
    assert human == [clearance.value[0]]
    print(human[0]["species"], human[0]["value"])
    rat = query.small_molecules.microsomal_clearance(assay_species="rat", output="both")
    assert rat.status == "not_stated"
    record = openadmet.get_microsomal_clearance("E-0017321", client=measurements)
    assert [r["relation"] for r in record["readings"]] == ["<", None, ">"]

    plasma = query.small_molecules.fraction_unbound(output="both")
    assert plasma.value[0]["matrix"] == "plasma"
    assert plasma.value[0]["reported_value"] == "0.6"
    print(plasma.explain()["summary"])
    assert query.get(caco2_permeability=True, output="both").status == "not_stated"
    other = sab.get_card("pubchem:97618792", pubchem_client=matches, unichem=False)
    results = other.get(
        caco2_permeability=True,
        caco2_efflux_ratio=True,
        openadmet_client=measurements,
        output="both",
    )
    for answer in results.values():
        print(answer.value[0]["value"], answer.sources[0].locator)
    assert results["caco2_permeability"].value[0]["reported_value"] == "31.75"
    assert results["caco2_efflux_ratio"].value[0]["reported_value"] == "0.86"


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        walkthrough(Path("temp_data"), Path(folder))
