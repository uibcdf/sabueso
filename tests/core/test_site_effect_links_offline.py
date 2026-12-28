"""Public records, synthetic passages only. No paper is interpreted by these tests."""

import socket
from copy import deepcopy

import pytest

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.resolver import EntityResolver, FixtureRCSBClient, FixtureUniProtClient
from sabueso.tools.db import bindingdb, chembl, pdb_ccd, unichem

PAPER = "pubmed:35189560"
CCD = "pdb.ligand:BTS"
CHEMBL = "chembl:CHEMBL1161789"
BINDINGDB = "bindingdb:50597989"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("Unexpected network acquisition")

    monkeypatch.setattr(socket.socket, "connect", deny)


class SingleAssay(chembl.FixtureChEMBLClient):
    """Keep the exact tested record and its original source context."""

    def bioactivities(self, target, **options):
        result = super().bioactivities(target, **options)
        result["activities"] = [
            a for a in result["activities"] if a["activity_id"] == 24815542
        ]
        result["total_count"] = 1
        return result


def protein(client=None, **options):
    return sab.get_card(
        "P52270",
        resolver=EntityResolver(
            client or FixtureUniProtClient(), rcsb_client=FixtureRCSBClient("temp_data")
        ),
        structures=["1SUX"],
        chembl={},
        chembl_client=SingleAssay(),
        bindingdb={},
        bindingdb_client=bindingdb.FixtureBindingDBClient("temp_data"),
        unichem_client=unichem.FixtureUniChemClient("temp_data"),
        **options,
    )


def ligands(card):
    return sab.ligand_deck(
        card,
        ligand_refs=[CCD, CHEMBL, BINDINGDB],
        chembl_client=chembl.FixtureChEMBLClient(),
        ccd_client=pdb_ccd.FixtureCCDClient("temp_data"),
        unichem_client=unichem.FixtureUniChemClient("temp_data"),
    )


@pytest.fixture
def captured():
    card = protein()
    deck = ligands(card)
    links = card.ligand_table(ligand_deck=deck, site="linked")
    return card, deck, {r["source"]: r["relationship_id"] for r in links}


def record(card, **options):
    base = dict(
        pdb_id="1SUX",
        ligand_instance=("BTS", "J"),
        effect="conditional",
        publication=PAPER,
        text="Synthetic passage for testing only.",
        curator="Synthetic control",
        locator="Synthetic passage A",
    )
    return card.add_site_effect(**{**base, **options})


def selected(answer):
    return [e for r in answer.value for e in r["effects"]]


def test_reopened_exact_assay_does_not_transfer_to_matching_measurement(
    captured, tmp_path
):
    card, deck, refs = captured
    assert set(refs) == {"ChEMBL", "BindingDB"}
    info = card.describe_property("site_effects")
    assert {"RCSB PDB", "ChEMBL", "BindingDB", "Literature"} <= set(info["sources"])
    assert not card.enzyme_activity_table(category="site_effect", ligand_deck=deck)
    key = record(card, measurement_ref=refs["ChEMBL"], ligand_deck=deck)[
        "source_assertion_id"
    ]
    reading = card.proteins.site_effects(ligand_deck=deck, output="both")
    assert (
        reading.status == "known"
        and reading.selection_rule == "deposited_site_effects@2"
    )
    assert reading.binding["ligand_deck_snapshot"] == deck.snapshot_id()
    assert {c["source"] for c in reading.coverage} == {"RCSB PDB", "ChEMBL"}
    (site,) = [s for s in reading.value if s["effects"]]
    assert site["publication_ref"] == "pubmed:15321726"
    profiles = card.proteins.ligand_profiles(ligand_deck=deck, output="both")
    (index,) = [i for i, r in enumerate(profiles.value) if r["site_effects"]]
    assert profiles.value[index]["site_effects"] == [site]
    (claim,) = [s for s in profiles.sources if s.assertion_id == key]
    assert claim.item_indices == (index,) and claim.locator == "Synthetic passage A"
    unlinked = card.proteins.ligand_profiles(output="both")
    assert unlinked.status == "partial"
    assert unlinked.binding["gaps"]["unresolved_claims"] == 1
    assert not any(r["site_effects"] for r in unlinked.value)
    statuses = {r["ligand_ref"]: r["status"]["site_effects"] for r in unlinked.value}
    assert statuses[CCD] == "unresolved"
    assert statuses["pdb.ligand:SO4"] == "not_curated"
    assert all(s.assertion_id != key for s in unlinked.sources)
    (effect,) = selected(reading)
    assert effect["claim"]["publication"] == PAPER
    assert effect["claim"]["source_assertion_id"] == key
    measurement = effect["measurement"]
    assert (
        measurement["molecule_ref"] == CHEMBL
        and measurement["assay"] == "CHEMBL5138431"
    )
    assert measurement["normalized"].to("micromolar").magnitude == pytest.approx(33)
    assert measurement["document_record"]["id"] == "CHEMBL5137001"
    assert {r["record"] for r in effect["identity"]["support"]} == {CCD, CHEMBL}
    assert {s.capture_ref for s in reading.sources} == {
        card.pinned_ref(),
        deck.cards[0].pinned_ref(),
    }
    assert {s.name for s in reading.sources} == {
        "UniProt",
        "RCSB PDB",
        "ChEMBL",
        "Literature",
        "UniChem",
        "PDB CCD",
    }
    assert all(
        s.item_indices == (reading.value.index(site),)
        for s in reading.sources
        if s.name not in ("RCSB PDB", "UniProt")
    )
    assert (
        card.get(site_effects=True, ligand_deck=deck, output="source")
        == reading.sources
    )
    assert all(
        r["link_scope"] == "ligand_only"
        for r in card.ligand_table(ligand_deck=deck, site="linked")
    )
    store = sab.KnowledgeStore(tmp_path / "store.sqlite")
    saved = store.load(store.save(card))
    restored = store.load_deck(store.save_deck(deck, "selected"))
    assert saved.get(site_effects=True, ligand_deck=restored, output="both") == reading
    missing = saved.proteins.site_effects(output="both")
    assert missing.status == "partial" and not selected(missing)
    assert missing.value[-1]["reason"] == "ligand_deck_required"
    assert missing.value[-1]["claim"]["source_assertion_id"] == key
    notes = sab.CurationStore(tmp_path / "notes.jsonl")
    notes.save(card)
    rebuild = protein(curations=notes)
    assert rebuild.get(site_effects=True, ligand_deck=deck) == reading.value
    for remove in ("structures", "chembl"):
        with pytest.raises(StorageError):
            card.prune(**{remove: True})


def test_each_passage_has_only_its_own_assay_sources_and_preserves_the_assay_row(
    captured,
):
    card, deck, refs = captured
    record(
        card, measurement_ref=refs["BindingDB"], ligand_deck=deck, effect="no_effect"
    )
    record(
        card,
        measurement_ref=refs["ChEMBL"],
        ligand_deck=deck,
        locator="Synthetic B",
        publication="doi:10.1016/J.BMC.2021.116577",
    )
    record(card, publication="pubmed:15321726", locator="Synthetic C")
    combined = card.proteins.enzyme_activity(ligand_deck=deck, output="both")
    assert combined.status == "known"
    (assay,) = sab.enzyme_activity_table(combined, category="inhibitor")
    assert assay["assay"] == "CHEMBL5138431" and assay["measurement_ref"] is None
    rows = sab.enzyme_activity_table([combined, combined], category="site_effect")
    assert len(rows) == 3
    assert rows == card.enzyme_activity_table(ligand_deck=deck, category="site_effect")
    repeated = Deck([card, card]).proteins.enzyme_activity_table(
        ligand_deck=deck, category="site_effect"
    )
    assert repeated == [dict(row, member_indices="0; 1") for row in rows]
    by_source = {row["measurement_source"]: row for row in rows}
    assert (
        by_source[None]["linked_value"] is None
        and by_source[None]["measurement_ref"] is None
    )
    assert not by_source[None]["identity_assertion_ids"]
    for source, other in [("BindingDB", "ChEMBL"), ("ChEMBL", "BindingDB")]:
        row = by_source[source]
        assert row["measurement_ref"] == refs[source]
        assert row["linked_endpoint"] == "IC50" and row["linked_relation"] == "="
        assert row["linked_value"].to("micromolar").magnitude == pytest.approx(33)
        assert row["value"] is None and row["identity_assertion_ids"]
        assert row["deposit_publication"] == "pubmed:15321726"
        assert source in row["source"] and other not in row["source"]
        assert "SA_" + other not in row["source_assertion_ids"]
        assert row["source_assertion_ids"].count("SA_Literature") == 1
    assert by_source["BindingDB"]["site_effect"] == "no_effect"
    assert by_source["BindingDB"]["tested_form"] == BINDINGDB
    assert by_source["ChEMBL"]["tested_form"] == CHEMBL
    by_source["ChEMBL"]["linked_value"].ito("micromolar")
    assert (
        sab.enzyme_activity_table(combined, category="site_effect")[1][
            "linked_value"
        ].magnitude
        == 33000
    )


def test_refuse_unscoped_measurements_before_writing(captured):
    card, deck, refs = captured
    pin = card.pinned_ref()
    for invalid in (
        {"publication": "pubmed:15321726"},
        {"ligand_instance": ("SO4", "D")},
        {"measurement_ref": "MG_0123456789012345"},
        {
            "measurement_ref": next(
                r["relationship_id"]
                for r in card.ligand_table()
                if r["molecule_ref"] not in (CHEMBL, BINDINGDB)
            )
        },
        {"measurement_ref": True},
        {"measurement_ref": None},
        {"measurement_ref": refs["BindingDB"], "publication": "doi:10.7270/Q2J67MZ9"},
        {"mutation_ref": 71},
        {"mutation_ref": "SA_UniProt_P60174_4f2ff70d395e3530"},
        {"ligand_deck": None},
    ):
        for skip in (False, True):
            with pytest.raises(ArgumentError):
                record(
                    card,
                    **{
                        "measurement_ref": refs["ChEMBL"],
                        "ligand_deck": deck,
                        "skip_digestion": skip,
                        **invalid,
                    },
                )
            assert card.pinned_ref() == pin


def test_review_loses_only_the_damaged_assignment(captured):
    card, deck, refs = captured
    for provider in ("ChEMBL", "BindingDB"):
        record(card, measurement_ref=refs[provider], ligand_deck=deck)
    for damage in ("citation", "document", "old", "value", "activity", "identity"):
        copy = Card.from_dict(card.to_dict())
        chemicals = deepcopy(deck)
        rel = copy.relationship_store.get(refs["ChEMBL"])
        fact = copy.source_assertion_store.get(rel["source_assertion_ids"][0])
        if damage == "citation":
            rel["qualifiers"]["document"]["pubmed"] = "15321726"
        elif damage == "document":
            fact["source_metadata"]["chembl_document"]["document_chembl_id"] = "CHEMBL1"
        elif damage == "old":
            fact["source_metadata"].pop("chembl_document")
        elif damage == "value":
            rel["qualifiers"]["measurement"]["value"] = 42
        elif damage == "activity":
            fact["asserted_value"]["activity"]["standard_value"] = "42"
        else:
            molecule = chemicals.cards[0]
            bridge = next(
                r
                for r in molecule.relationships("same_as")
                if r["subject_ref"] == CHEMBL
            )
            bridge["source_assertion_ids"] = []
        answer = copy.get(site_effects=True, ligand_deck=chemicals, output="both")
        assert answer.status == "partial", damage
        (valid,) = selected(answer)
        assert valid["measurement"]["source"] == "BindingDB"
        assert answer.value[-1]["reason"] == "site_effect_support_unverified"
        assert answer.value[-1]["effects"] == []


def test_real_change_citation_is_independent_of_deposit_and_residue_overlap():
    card = sab.get_card(
        "P60174",
        resolver=EntityResolver(
            FixtureUniProtClient(), rcsb_client=FixtureRCSBClient("temp_data")
        ),
        structures=["1HTI"],
    )
    (variant,) = card.mutation_table(effect="activity")
    (site,) = card.proteins.site_effects()
    assert variant["positions"] == "105" and 105 not in site["positions"]
    assert not site["effects"]
    options = dict(
        pdb_id="1HTI",
        ligand_instance=("PGA", "C"),
        mutation_ref=variant["source_assertion_ids"],
    )
    with pytest.raises(ArgumentError):
        record(card, **options, publication=site["publication_ref"])
    record(card, **options, publication="pubmed:18562316")
    reading = card.get(site_effects=True, output="both")
    (item,) = selected(reading)
    assert item["mutation"]["positions"] == [105]
    assert item["mutation"]["annotation"]["feature_id"] == "VAR_007536"
    assert "temperature-dependent" in item["mutation"]["annotation"]["description"]
    assert "measurement" not in item
    (flat,) = card.enzyme_activity_table(category="site_effect")
    assert flat["mutation_ref"] == variant["source_assertion_ids"]
    assert flat["mutation_positions"] == "105" and "105" not in flat["positions"]
    assert (
        flat["publication"] == "pubmed:18562316"
        and flat["deposit_publication"] == "pubmed:8061610"
    )
    assert flat["measurement_ref"] is None
    assert (
        card.mutation_table(effect="activity")[0]["description"]
        == variant["description"]
    )
    for damage in ("eco", "native", "projected", "revision"):
        copy = Card.from_dict(card.to_dict())
        fact = copy.source_assertion_store.get(flat["mutation_ref"])
        if damage == "eco":
            fact["source_metadata"]["eco"] = []
        elif damage == "native":
            fact["asserted_value"]["description"] = "Changed"
        elif damage == "projected":
            fact["normalized_value"]["description"] = "Changed"
        else:
            fact["source_metadata"]["sequence_version"] += 1
        stale = copy.get(site_effects=True, output="both")
        assert stale.status == "partial" and not selected(stale), damage


def test_joint_selection_requires_both_citations_and_never_splits_the_feature():
    class SyntheticFeature(FixtureUniProtClient):
        def fetch_entry(self, accession):
            entry, date = super().fetch_entry(accession)
            point = {"value": 71, "modifier": "EXACT"}
            entry["features"].append(
                {
                    "type": "Mutagenesis",
                    "description": "Synthetic joint control only.",
                    "location": {"start": point, "end": point},
                    "alternativeSequence": {
                        "originalSequence": "R",
                        "alternativeSequences": ["A", "G"],
                    },
                    "evidences": [
                        {
                            "evidenceCode": "ECO:0000269",
                            "source": "PubMed",
                            "id": "35189560",
                        }
                    ],
                }
            )
            return entry, date

    card = protein(SyntheticFeature())
    deck = ligands(card)
    (change,) = card.mutation_table()
    assert change["binding_positions"] == "71"
    measured = next(
        r
        for r in card.ligand_table(ligand_deck=deck, site="linked")
        if r["source"] == "ChEMBL"
    )
    assert not card.enzyme_activity_table(category="site_effect", ligand_deck=deck)
    selectors = dict(
        mutation_ref=change["source_assertion_ids"],
        measurement_ref=measured["relationship_id"],
        ligand_deck=deck,
    )
    with pytest.raises(ArgumentError):
        record(card, **selectors, publication="doi:" + measured["doi"])
    record(card, **selectors)
    (effect,) = selected(card.proteins.site_effects(output="both", ligand_deck=deck))
    assert effect["mutation"]["annotation"]["substitution"]["alternatives"] == [
        "A",
        "G",
    ]
    assert effect["measurement"]["relationship_id"] == measured["relationship_id"]
    (flat,) = card.enzyme_activity_table(category="site_effect", ligand_deck=deck)
    assert flat["mutation_ref"] == change["source_assertion_ids"]
    assert flat["positions"] == "71; 75; 102" and flat["mutation_positions"] == "71"
    assert flat["measurement_ref"] == measured["relationship_id"]
    assert flat["mutation_ref"] in flat["source_assertion_ids"]
    assert not selected(card.get(site_effects=True, output="both"))
