"""Review individual TIM assays and their citations after reopening a reading offline."""

import socket
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import sabueso as sab
from sabueso.tools.db import chembl, pdb_ccd, unichem

from .tim_comparison import comparison_inputs

FORM = "chembl:CHEMBL258634"
RECORDS = [
    FORM,
    "bindingdb:50332795",
    "bindingdb:246596",
    "pdb.ligand:BTS",
    "chembl:CHEMBL1161789",
    "bindingdb:50597989",
    "pdb.ligand:GOL",
]


def inputs(fixtures):
    question = sab.KnowledgeQuery("P52270", "P60174", aspects=["identity"])
    initial = question.capture(*comparison_inputs(fixtures), ligand_profiles=True)
    plan = initial.plan_ligand_deck(ligand_refs=RECORDS)
    support = initial.enrich_ligand_deck(
        plan=plan,
        chembl_client=chembl.FixtureChEMBLClient(fixtures),
        ccd_client=pdb_ccd.FixtureCCDClient(fixtures),
        unichem_client=unichem.FixtureUniChemClient(fixtures),
    )
    return initial, support


def capture(fixtures):
    initial, support = inputs(fixtures)
    return initial, initial.with_ligand_deck(support)


def inspect(reading):
    rows = reading.assays(ligand_ref=FORM, endpoint="IC50")
    print(rows)
    subject, human = rows.explain()["inputs"]
    assert (subject["measurements"], human["measurements"]) == (510, 23)
    assert (subject["matched"], human["matched"]) == (4, 1)
    assert len(subject["assay_context"]["shared_values"]) == 2
    assert [row["other_count"] for row in rows] == [1, 1, 1, 1, 4]
    for row in rows:
        print(
            row["role"], row["pubmed"], row["source_readout"], row["assay_description"]
        )
        for source in row["sources"]:
            statement = reading.source_assertion(source)
            assert statement["id"] == source.assertion_id
            print(source.name, source.record_id, source.assertion_id)
    assert len(reading.assays(ligand_ref=FORM, endpoint="Inhibition")) == 2
    # GOL has site observations on both proteins in this capture.
    gol = reading.assays(ligand_ref="pdb.ligand:GOL")
    assert not gol and all(i["matching_profiles"] for i in gol.explain()["inputs"])
    # The BTS measurements and the deposited site have separate source records.
    bts = reading.assays(ligand_ref="pdb.ligand:BTS", pubmed=35189560)
    assert len(bts) == 2
    for row in bts:
        assert row["link_scope"] == "ligand_only"
        assert "pdb:1SUX" in row["site_structures"]
        assert all(c.name != "RCSB PDB" for c in row["sources"])
        assert any(c.name == "RCSB PDB" for c in row["profile_sources"])
    print(bts)


if __name__ == "__main__":
    with (
        TemporaryDirectory() as folder,
        patch.object(socket.socket, "connect", side_effect=AssertionError("network")),
    ):
        initial, enriched = capture(Path("temp_data"))
        database = Path(folder) / "assays.sqlite"
        store = sab.KnowledgeStore(database)
        first = initial.save(store, "tim")
        second = enriched.save(store, "tim")
        assert (
            len(store.load_reading(first).assays(ligand_ref=FORM, endpoint="IC50")) == 2
        )
        inspect(sab.KnowledgeStore(database).load_reading(second))
