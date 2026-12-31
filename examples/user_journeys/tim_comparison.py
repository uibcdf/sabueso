"""Read the two TIMs on their own sequence axes, then reopen a cited packet."""

from pathlib import Path
from tempfile import TemporaryDirectory

import sabueso as sab
from sabueso.resolver import EntityResolver, FixtureRCSBClient, FixtureUniProtClient
from sabueso.tools.db import bindingdb, pdbe_kb, unichem


def compare(tc, human, directory):
    query = sab.KnowledgeQuery(
        "P52270",
        comparator="P60174",
        aspects=["ligand_sites", "bioactivities", "sequence_features"],
        constraints={"bioactivity_sources": ["ChEMBL", "BindingDB"]},
    )
    packet = sab.compose_packet(query, tc, human)
    store = sab.KnowledgeStore(directory / "tim.sqlite")
    for card in (tc, human):
        store.save(card)
    pin = store.save_packet(packet, "tim-comparison")
    reopened = store.load_packet(pin)
    if reopened.to_dict() != packet.to_dict():
        raise ValueError("The stored facts, coverage or provenance changed.")

    for role in ("subject", "comparator"):
        sites = reopened.facts["ligand_sites"][role]
        assays = reopened.facts["bioactivities"][role]
        active = [s for s in sites["annotated_sites"] if s["kind"] == "active_site"]
        for site in active:
            support = reopened.item(role, site["source_assertion_id"], store)
            feature = support["asserted_value"]
            assert feature["type"] == "Active site"
            assert feature["location"]["start"]["value"] == site["start"]
            assert feature["location"]["end"]["value"] == site["end"]
            assert feature["description"] == site["description"]
        print(role, "active positions", [s["positions"] for s in active])
        print(
            "Ligand records", len(sites["items"]), "assay groups", len(assays["items"])
        )
        print("Coverage gaps", len(reopened.unknowns[role]["rows"]))
        assert sites["items"] and assays["items"]
    # The primary feature retains the complete wording and the original citation.
    human = store.load(reopened.entities["comparator"]["ref"])
    (change,) = human.mutation_table(position=105)
    feature = reopened.facts["sequence_features"]["comparator"][
        "features_positional.natural_variant"
    ]
    assert change["source_assertion_ids"] in feature["source_assertion_ids"]
    fact = reopened.item("comparator", change["source_assertion_ids"], store)
    assert fact["asserted_value"]["description"] == change["description"]
    for topic in ("activity", "oligomerization", "stability"):
        print(topic, change[topic + "_text"])
    print("PMID", change["pubmed"])
    return reopened


def locate(fixtures):
    """Read the reported ligand at position 71 and locate its residues in 1TCD."""
    answers = sab.get(
        "1TCD",
        selection=[0, 1],
        reported_sites=True,
        output="both",
        uniprot_client=FixtureUniProtClient(fixtures),
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(fixtures),
        rcsb_client=FixtureRCSBClient(fixtures / "rcsb_structural_context"),
    )
    rows = sab.site_table(answers, position=71)
    (site,) = [row for row in rows if row["ligand_ref"] == "pdb.ligand:BTS"]
    assert site["structures"] == "pdb:1SUX" and site["entry"] == "pdb:1TCD"
    assert not site["contact_groups"] and not site["ligand_indices"]
    placed = rows.placements()
    groups = [p["group_index"] for p in placed if p["site_index"] == site["site_index"]]
    assert groups == [67, 71, 98, 316, 320, 347]
    print(site["ligand_ref"], site["structures"], site["entry"], groups)
    return rows


def comparison_inputs(fixtures):
    from .tctim_ligands import capture

    tc, _, _ = capture(fixtures, complete=False)
    human = sab.get_card(
        "P60174",
        resolver=EntityResolver(FixtureUniProtClient(fixtures)),
        bindingdb={},
        bindingdb_client=bindingdb.FixtureBindingDBClient(fixtures),
        unichem_client=unichem.FixtureUniChemClient(fixtures),
        ligand_sites=True,
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(fixtures),
    )
    return tc, human


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        fixtures = Path("temp_data")
        locate(fixtures)
        compare(*comparison_inputs(fixtures), Path(folder))
