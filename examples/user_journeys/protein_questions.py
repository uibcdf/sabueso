"""Follow one tested form through a pair of protein Cards, then reopen the original facts."""

import socket
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import sabueso as sab
from sabueso.core.deck import Deck
from sabueso.tools.db import chembl, pdb_ccd, rcsb, unichem

from .tim_comparison import comparison_inputs


def record(store, fixtures):
    tc, human = comparison_inputs(fixtures)
    ligands = sab.ligand_deck(
        tc,
        ligand_refs=["pdb.ligand:BTS", "chembl:CHEMBL1161789", "bindingdb:50597989"],
        chembl_client=chembl.FixtureChEMBLClient(fixtures),
        ccd_client=pdb_ccd.FixtureCCDClient(fixtures),
        unichem_client=unichem.FixtureUniChemClient(fixtures),
    )
    (ligand,) = ligands.cards
    answer = tc.get(
        ligand=ligand,
        ligand_measurements=True,
        binding_affinities=True,
        binding_sites=True,
        enzyme_activity=True,
        output="both",
    )
    assert not answer["binding_affinities"].value
    print("BTS", len(answer["binding_sites"].value), "site observations")
    for row in answer["ligand_measurements"].value:
        print(
            row["molecule_ref"],
            row["type"],
            (row["document_record"] or {}).get("pubmed"),
        )
    targets = ligand.get(
        tested_targets=True, target_deck=Deck([tc, human]), output="both"
    )
    print(
        "Target coverage",
        [(item["member_index"], item["state"]) for item in targets.coverage],
    )
    assert targets.value[0]["measurements"] == answer["ligand_measurements"].value
    tile = sab.get_tile(
        "1TCD", rcsb_client=rcsb.FixtureRCSBClient(fixtures / "rcsb_structural_context")
    )
    question = sab.KnowledgeQuery(
        "P52270",
        "P60174",
        aspects=["ligand_sites", "bioactivities", "sequence_features"],
        constraints={"bioactivity_sources": ["ChEMBL", "BindingDB"]},
    )
    reading = question.capture(
        tc,
        human,
        ligand_deck=ligands,
        related_tiles=[tile],
        reported_sites=True,
        ligand_profiles=True,
        site_mutations=True,
        enzyme_activity=True,
        oligomeric_state=True,
    )
    return reading.save(store, "tim-proteins")


def inspect(store, pin):
    reading = store.load_reading(pin)
    pair = reading.comparison
    assert pair["position_pairs"] is None
    for key, roles in pair["properties"].items():
        print(key, roles["subject"], roles["comparator"])
    (ligand,) = reading.ligand_deck.cards
    tc = reading.proteins["subject"]
    assert len(tc.get(ligand=ligand, ligand_measurements=True)) == 2
    sites = reading.answers["subject"]["reported_sites"]["value"]
    fact = reading.packet.item("subject", sites[0]["source_assertion_ids"][0], store)
    print(reading.tiles[0].id, fact["source"]["name"], fact["id"])


if __name__ == "__main__":
    with (
        TemporaryDirectory() as directory,
        patch.object(socket.socket, "connect", side_effect=AssertionError("network")),
    ):
        path = Path(directory) / "questions.sqlite"
        pin = record(sab.KnowledgeStore(path), Path("temp_data"))
        inspect(sab.KnowledgeStore(path), pin)
