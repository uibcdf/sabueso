"""The deposited sites are public. All claims in this module are synthetic."""

import socket

import pytest
import pyunitwizard as puw

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.resolver import EntityResolver, FixtureRCSBClient, FixtureUniProtClient
from sabueso.tools.db import chembl, pdbe_kb


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("Unexpected network request")

    monkeypatch.setattr(socket.socket, "connect", deny)


def protein(structures=("1SUX",), **options):
    return sab.get_card(
        "P52270",
        resolver=EntityResolver(
            FixtureUniProtClient(), rcsb_client=FixtureRCSBClient("temp_data")
        ),
        structures=list(structures),
        **options,
    )


def curate(card, **kwargs):
    settings = dict(
        pdb_id="1SUX",
        ligand_instance=("BTS", "J"),
        effect="no_effect",
        text="Synthetic example only. No change was reported under condition A.",
        publication="pubmed:15321726",
        curator="Synthetic test",
        locator="Synthetic passage A",
    )
    return card.add_site_effect(**{**settings, **kwargs})


def bts(rows):
    (site,) = [r for r in rows if r.get("ligand_ref") == "pdb.ligand:BTS"]
    return site


def test_primary_citation_contacts_and_assay_never_supply_an_effect():
    c = protein(
        chembl={},
        chembl_client=chembl.FixtureChEMBLClient("temp_data"),
        ligand_sites=True,
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient("temp_data"),
    )
    pin = c.pinned_ref()
    results = c.get(
        site_effects=True, ligand_effects=True, binding_sites=True, output="both"
    )
    answer = results["site_effects"]
    assert (
        answer.selection_rule == "deposited_site_effects@1" and answer.status == "known"
    )
    assert len(answer.value) == 8
    site = bts(answer.value)
    assert site["structure_ref"] == "pdb:1SUX" and site["asym_id"] == "J"
    assert site["primary_citation"]["pubmed"] == "15321726"
    assert site["publication_ref"] == "pubmed:15321726"
    assert site["positions"] == [71, 75, 102] and site["chains"] == ["A", "B"]
    assert puw.is_quantity(site["residues"][0]["min_distance"])
    assert all(
        r["effect_status"] == "not_curated" and r["effects"] == [] for r in answer.value
    )
    assert all(
        "measurements" not in r and "ligand_measurements" not in r for r in answer.value
    )
    assert {s.name for s in answer.sources} == {"RCSB PDB", "UniProt"}
    assert any(
        r.get("document", {}).get("pubmed") == "35189560"
        for r in results["ligand_effects"].value
    )
    assert len(results["binding_sites"].value) > len(answer.value)
    assert c.pinned_ref() == pin
    assert c.proteins.site_effects(output="source") == answer.sources


def test_curation_attaches_to_only_one_instance_and_survives_reopening(tmp_path):
    c = protein()
    c.add_literature_claim(
        "mechanism",
        "Synthetic free text.",
        "pubmed:15321726",
        "Synthetic test",
        about=["pdb:1SUX", "pdb.ligand:BTS"],
    )
    assert not bts(c.proteins.site_effects())["effects"]
    assert not c.enzyme_activity_table()
    record = curate(c, pdb_id="1sux", ligand_instance=["bts", "J"])
    answer = c.proteins.site_effects(output="both")
    site = bts(answer.value)
    assert site["effect_status"] == "curated"
    (effect,) = site["effects"]
    assert effect["effect"] == "no_effect"
    assert effect["claim"]["source_assertion_id"] == record["source_assertion_id"]
    assert all(not r["effects"] for r in answer.value if r is not site)
    (support,) = [s for s in answer.sources if s.name == "Literature"]
    assert support.item_indices == (answer.value.index(site),)
    assert support.locator == effect["claim"]["locator"] == "Synthetic passage A"
    combined = c.proteins.enzyme_activity(output="both")
    (flat,) = sab.enzyme_activity_table(combined)
    assert flat["category"] == "site_effect" and flat["site_effect"] == "no_effect"
    assert flat["asym_id"] == "J" and flat["role"] is None and flat["value"] is None
    assert flat["locator"] == "Synthetic passage A"
    assert flat["positions"] == "71; 75; 102"
    assert all(s.item_indices == (0,) for s in combined.sources)
    assert {s.assertion_id for s in combined.sources} == set(
        site["source_assertion_ids"]
    )
    assert support.capture_ref == c.pinned_ref()
    assert set(site["source_assertion_ids"]) == {
        s.assertion_id
        for s in answer.sources
        if answer.value.index(site) in s.item_indices
    }
    store = sab.KnowledgeStore(tmp_path / "knowledge.sqlite")
    restored = store.load(store.save(c))
    assert restored.get(site_effects=True, output="both") == answer
    deck = Deck([c, restored])
    first, second = deck.query().proteins.site_effects()
    assert first == second == answer.value
    bts(first)["effects"].clear()
    assert bts(second)["effects"]
    with pytest.raises(StorageError):
        c.prune(structures=True)
    annotations = sab.CurationStore(tmp_path / "annotations.jsonl")
    annotations.save(c)
    rebuilt = protein(curations=annotations)
    assert rebuilt.proteins.site_effects() == answer.value
    no_deposit = protein(("1TCD",), curations=annotations).proteins.site_effects(
        output="both"
    )
    assert no_deposit.status == "partial"
    assert all(not r["effects"] for r in no_deposit.value)
    assert no_deposit.value[-1]["reason"] == "site_effect_support_unverified"


def test_distinct_passages_and_copies_are_not_collapsed():
    c = protein()
    for effect in ("activation", "inhibition", "conditional", "inactivation"):
        curate(
            c,
            effect=effect,
            publication="doi:10.1016/J.JMB.2004.06.056",
            ligand_instance=("SO4", "D"),
            locator="Synthetic " + effect,
            text="Synthetic " + effect,
        )
    rows = c.proteins.site_effects()
    (annotated,) = [r for r in rows if r["effects"]]
    assert annotated["asym_id"] == "D" and annotated["ligand_ref"] == "pdb.ligand:SO4"
    assert {r["effect"] for r in annotated["effects"]} == {
        "activation",
        "inhibition",
        "conditional",
        "inactivation",
    }
    flat = c.enzyme_activity_table(category="site_effect")
    claims = {r["claim_id"] for r in flat}
    assert len(flat) == len(claims) == 4
    shared = set(annotated["source_assertion_ids"]) - claims
    assert annotated["deposit_assertion_id"] in shared
    for row in flat:
        assert row["site_ligand_ref"] == "pdb.ligand:SO4" and row["asym_id"] == "D"
        assert row["locator"] == "Synthetic " + row["site_effect"]
        assert set(row["source_assertion_ids"].split("; ")) == shared | {
            row["claim_id"]
        }
    assert (
        len(
            [
                r
                for r in rows
                if r["ligand_ref"] == "pdb.ligand:SO4" and not r["effects"]
            ]
        )
        == 6
    )


@pytest.mark.parametrize(
    "options",
    [
        {"pdb_id": "1TCD"},
        {"publication": "pubmed:35189560"},
        {"publication": "doi:10.1016/j.unrelated"},
        {"ligand_instance": ("BTS", "B")},
        {"ligand_instance": ("BTS", "j")},
        {"ligand_instance": ("SO4", "J")},
        {"ligand_instance": ("BTS", True)},
        {"ligand_instance": "BTS:J"},
        {"ligand_instance": ("BTS", "J:1")},
        {"effect": "inhibitor"},
        {"effect": "unknown", "skip_digestion": True},
        {"locator": " "},
        {"curator": ""},
        {"text": ""},
    ],
)
def test_reject_wrong_copy_unrelated_citation_or_unscoped_claim_without_mutation(
    options,
):
    c = protein()
    pin = c.pinned_ref()
    with pytest.raises(ArgumentError):
        curate(c, **options)
    assert c.pinned_ref() == pin


@pytest.mark.parametrize(
    "change", ["primary", "native", "instance", "claim", "extraction", "locator"]
)
def test_changes_to_either_end_prevent_the_join(change):
    c = protein()
    key = curate(c)["source_assertion_id"]
    c = Card.from_dict(c.to_dict())
    site = bts(c.proteins.site_effects())
    claim = c.source_assertion_store.get(key)
    rel = c.relationship_store.get(site["relationship_id"])
    if change == "primary":
        rel["qualifiers"]["primary_citation"]["pubmed"] = "35189560"
    elif change == "native":
        native = c.source_assertion_store.get(site["deposit_assertion_id"])
        native["asserted_value"]["primary_citation"]["pubmed"] = "35189560"
    elif change == "instance":
        ligand = next(
            item for item in rel["qualifiers"]["ligands"] if item["comp_id"] == "BTS"
        )
        ligand["instances"][0]["asym_id"] = "Z"
    elif change == "claim":
        claim["asserted_value"]["text"] = "Another statement"
    elif change == "extraction":
        claim["acquisition"] = {
            "method": "rule_extraction",
            "tool": "test",
            "version": "1",
        }
    else:
        claim["source_metadata"]["curation"]["locator"] = "Changed"
    answer = c.get(site_effects=True, output="both")
    assert answer.status == "partial"
    assert not any(r["effects"] for r in answer.value)
    row = answer.value[-1]
    assert row["effect_status"] == "unresolved" and row["source_assertion_ids"] == [key]
    assert row["claim"]["source_assertion_id"] == key
    assert not row.get("positions") and not row.get("structure_ref")


def test_entry_coverage_separates_no_recorded_contacts_from_missing_inputs():
    c = protein(("1TCD",))
    answer = c.proteins.site_effects(output="both")
    assert answer.status == "not_stated" and answer.value == []
    (source,) = answer.sources
    assert source.record_id == "1TCD" and source.item_indices == ()
    (entry,) = answer.coverage[0]["deposits"]
    assert entry["neighbor_states"] == {"retained_null": 2}
    assert entry["instances"] == 0 and entry["source_assertion_ids"] == [
        source.assertion_id
    ]
    c.source_assertion_store.get(source.assertion_id)["asserted_value"].pop(
        "ligand_contact_inputs"
    )
    missing = c.proteins.site_effects(output="both")
    assert missing.status == "partial" and missing.value is None
    assert missing.coverage[0]["deposits"][0]["status"] == "unverified"
    assert missing.sources == []


def test_entry_coverage_keeps_contact_sets_and_citation_indices_separate():
    c = protein(("1TCD", "1SUX", "2OMA"))
    answer = c.proteins.site_effects(output="both")
    assert answer.status == "known"
    inventory = {
        e["structure_ref"]: e["instances"] for e in answer.coverage[0]["deposits"]
    }
    assert inventory == {"pdb:1TCD": 0, "pdb:1SUX": 8, "pdb:2OMA": 13}
    assert len(answer.value) == 21
    for citation in answer.sources:
        if citation.name != "RCSB PDB":
            continue
        indices = tuple(
            i
            for i, row in enumerate(answer.value)
            if row["structure_ref"] == "pdb:" + citation.record_id
        )
        assert indices == citation.item_indices
    assert {
        r["primary_citation"]["pubmed"]
        for r in answer.value
        if r["structure_ref"] == "pdb:2OMA"
    } == {"17989778"}
    # A missing projected ligand group must not look like a complete inventory.
    rel = c.relationship_store.get(bts(answer.value)["relationship_id"])
    rel["qualifiers"]["ligands"] = [
        item for item in rel["qualifiers"]["ligands"] if item["comp_id"] != "BTS"
    ]
    stale = c.proteins.site_effects(output="both")
    assert stale.status == "partial"
    assert len(stale.value) == 20


def test_unrequested_structures_are_distinct_from_sites_without_an_effect():
    c = sab.get_card("P52270", resolver=EntityResolver(FixtureUniProtClient()))
    answer = c.proteins.site_effects(output="both")
    assert answer.status == "not_queried" and answer.value is None
    with pytest.raises(ArgumentError):
        curate(c)


def test_position_retains_original_site_instance_and_explicit_effect(tmp_path):
    c = protein()
    record = curate(c)
    reading = sab.KnowledgeQuery("P52270", aspects=["identity"]).capture(
        c, canonical_sequence=True, site_effects=True, enzyme_activity=True
    )
    store = sab.KnowledgeStore(tmp_path / "position.sqlite")
    reopened = store.load_reading(reading.save(store, "instance"))
    site, other = reopened.at_positions([71, 72])
    (effect,) = [
        o
        for o in site["observations"]
        if o["property"] == "site_effects" and o["value"]["effects"]
    ]
    assert effect["value"]["asym_id"] == "J"
    assert puw.is_quantity(effect["value"]["residues"][0]["min_distance"])
    (claim,) = [c for c in effect["sources"] if c.name == "Literature"]
    assert reopened.source_assertion(claim)["id"] == record["source_assertion_id"]
    assert not any(o["value"].get("effects") for o in other["observations"])
