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
    panel = Deck([ligand, human, tc])
    targets = ligand.get(tested_targets=True, target_deck=panel, output="both")
    assert [row["member_index"] for row in targets.coverage] == [1, 2]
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
        deck=panel,
        ligand_deck=ligands,
        related_tiles=[tile],
        canonical_sequence=True,
        reported_sites=True,
        ligand_profiles=True,
        site_mutations=True,
        enzyme_activity=True,
        oligomeric_state=True,
    )
    assert reading.role_indices == {"subject": [2], "comparator": [1]}
    return reading.save(store, "tim-proteins")


def inspect(store, pin):
    reading = store.load_reading(pin)
    pair = reading.comparison
    assert pair["position_pairs"] is None
    for key, roles in pair["properties"].items():
        print(key, roles["subject"], roles["comparator"])
    (ligand,) = reading.ligand_deck.cards
    assert reading.input_deck.cards[0].pinned_ref() == ligand.pinned_ref()
    print(reading, reading.role_indices)
    key = ligand.id.removeprefix("sabueso:small_molecule:")
    (form,) = [row for row in pair["ligands"]["profiles"] if row["anchor"] == key]
    profiles = reading.get(ligand_profiles=True, output="both")
    (ic50,) = [row for row in form["endpoints"] if row["endpoint"] == "IC50"]
    assert len(ic50["subject"]) == 2
    for pointer in ic50["subject"]:
        profile = profiles.value[pointer["profile_index"]]
        measurement = profile["ligand_measurements"][pointer["measurement_index"]]
        print(measurement["source"], measurement["relation"], measurement["normalized"])
    print("IC50 coverage", ic50["scope"])
    print("Human sites", len(reading.get(role="comparator", reported_sites=True)))
    sites = reading.get(reported_sites=True)
    citation = reading.get(reported_sites=True, output="source")[0]
    assert reading.source_assertion(citation)["id"] == citation.assertion_id
    fact = reading.packet.item("subject", sites[0]["source_assertion_ids"][0], store)
    print(reading.tiles[0].id, fact["source"]["name"], fact["id"])


if __name__ == "__main__":
    with (
        TemporaryDirectory() as directory,
        patch.object(socket.socket, "connect", side_effect=AssertionError("network")),
    ):
        path = Path(directory) / "questions.sqlite"
        pin = record(sab.KnowledgeStore(path), Path("temp_data"))
        saved = sab.KnowledgeStore(path).load_reading(pin)
        print("Check separately", saved.terms("internal_research")["unassessed"])
        transfer = Path(directory) / "questions.jsonl"
        expected = saved.to_jsonl(transfer)
        destination = sab.KnowledgeStore(Path(directory) / "receiver.sqlite")
        ref = destination.import_reading(transfer, "received", expected_digest=expected)
        assert destination.load_reading(ref).snapshot_id() == expected
        inspect(destination, ref)
