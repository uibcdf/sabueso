"""Exact chemical support for one or two protein roles, with no network."""

import socket
from contextlib import nullcontext
from copy import deepcopy
from pathlib import Path
from unittest.mock import Mock

import pytest

import sabueso as sab
from examples.user_journeys.tim_comparison import comparison_inputs
from sabueso._private.smonitor.warnings import (
    EnrichmentFailedWarning,
    UnanchoredRecordsWarning,
)
from sabueso.core.errors import ArgumentError
from sabueso.tools.db import brenda, chembl, pdb_ccd, rcsb, unichem

DATA = Path("temp_data")
GOL = "pdb.ligand:GOL"
BTS = "pdb.ligand:BTS"
TESTED = "chembl:CHEMBL1161789"
MONOMER = "bindingdb:50597989"
SHARED = ["chembl:CHEMBL258634", "bindingdb:50332795", "bindingdb:246596"]


@pytest.fixture(autouse=True, scope="module")
def offline():
    with pytest.MonkeyPatch.context() as m:
        m.setattr(
            socket.socket,
            "connect",
            lambda *_: pytest.fail("Unexpected network access"),
        )
        yield


@pytest.fixture(scope="module")
def proteins(offline):
    return comparison_inputs(DATA)


@pytest.fixture(scope="module")
def reading(proteins):
    tile = sab.get_tile(
        "1TCD", rcsb_client=rcsb.FixtureRCSBClient(DATA / "rcsb_structural_context")
    )
    query = sab.KnowledgeQuery("P52270", "P60174", aspects=["identity"])
    return query.capture(
        *proteins,
        ligand_profiles=True,
        reported_sites=True,
        canonical_sequence=True,
        related_tiles=(tile, tile),
        residue_map={96: 95},
    )


@pytest.fixture()
def clients():
    return dict(
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        ccd_client=pdb_ccd.FixtureCCDClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
    )


def test_scope_counts_records_once_and_keeps_each_observation(reading):
    plan = reading.plan_ligand_deck(limit=1)
    assert plan["rule"] == "reading_ligand_plan@1"
    assert plan["counts"] == {"pending": 309}
    assert plan["acquire"] == {"ligand_refs": [GOL]} and len(plan["deferred"]) == 308
    assert plan["records_by_source"] == {"PDB CCD": 1}
    assert list(plan["records"][GOL]["roles"]) == ["subject", "comparator"]
    for role, record_count, measurement_count, sites in (
        ("subject", 272, 510, 14),
        ("comparator", 22, 23, 10),
    ):
        scoped = reading.plan_ligand_deck(role=role, ligand_scope="tested")
        assert (
            list(scoped["coverage"]) == [role]
            and "sites" not in scoped["coverage"][role]
        )
        assert scoped["counts"] == {"pending": record_count}
        assert (
            scoped["coverage"][role]["measurements"]["observations"]
            == measurement_count
        )
        assert plan["coverage"][role]["sites"]["observations"] == sites
    affinity = reading.plan_ligand_deck(endpoint="affinity", ligand_scope="tested")
    assert affinity["coverage"]["subject"]["measurements"]["observations"] == 1
    assert affinity["coverage"]["comparator"]["measurements"]["observations"] == 10
    assert "chembl:CHEMBL567076" in affinity["records"]
    assert TESTED not in affinity["records"]
    assert reading.plan_ligand_deck(endpoint="IC50", ligand_refs=TESTED)["counts"] == {
        "pending": 1
    }


@pytest.mark.parametrize(
    "options",
    [
        {"ligand_scope": "all"},
        {"endpoint": "Affinity"},
        {"ligand_scope": "sites", "endpoint": "Ki"},
        {"limit": 0},
        {"limit": True},
        {"retry": 1},
        {"role": "both"},
        {"ligand_refs": []},
        {"role": "comparator", "ligand_refs": BTS},
        {"ligand_scope": "enzyme", "ligand_refs": TESTED},
    ],
)
def test_only_reviewable_requests(reading, options):
    with pytest.raises(ArgumentError):
        reading.plan_ligand_deck(**options)


def test_missing_or_unasked_inputs(proteins):
    query = sab.KnowledgeQuery("P52270", aspects=["identity"])
    with pytest.raises(ArgumentError, match="ligand_profiles"):
        query.capture(proteins[0], reported_sites=True).plan_ligand_deck()
    single = query.capture(proteins[0], ligand_profiles=True)
    with pytest.raises(ArgumentError, match="comparator"):
        single.plan_ligand_deck(role="comparator")
    with pytest.raises(ArgumentError):
        single.enrich_ligand_deck(plan=None)


def test_shared_record_acquired_once_under_two_original_pins(reading, clients):
    plan = reading.plan_ligand_deck(limit=1)
    client = clients["ccd_client"]
    client.components = Mock(wraps=client.components)
    for key in ("acquire", "options", "records", "coverage"):
        bad = deepcopy(plan)
        bad[key].clear()
        with pytest.raises(ArgumentError):
            reading.enrich_ligand_deck(plan=bad, **clients)
    client.components.assert_not_called()
    support = reading.enrich_ligand_deck(plan=plan, **clients)
    client.components.assert_called_once()
    assert len(support.cards) == 1
    (step,) = support.meta["operations"]
    origin = step["parameters"]["reading_scope"]
    assert origin["origins"] == {
        GOL: {role: item["ref"] for role, item in reading.packet.entities.items()}
    }
    assert origin["reading_snapshot"] == reading.snapshot_id()
    after = reading.with_ligand_deck(support)
    with pytest.raises(ArgumentError, match="Replan"):
        after.enrich_ligand_deck(plan=plan, **clients)
    done = after.plan_ligand_deck(ligand_refs=GOL, retry=True)
    assert done["counts"] == {"anchored": 1} and done["acquire"] is None
    assert (
        after.with_ligand_deck(after.enrich_ligand_deck(plan=done, **clients)) is after
    )
    client.components.assert_called_once()
    assert (
        after.plan_ligand_deck(limit=1)["acquire"]["ligand_refs"]
        == plan["deferred"][:1]
    )


def test_preserve_protein_questions_and_follow_reindexed_observations(
    reading, clients, tmp_path
):
    original = reading.snapshot_id()
    plan = reading.plan_ligand_deck(ligand_refs=[TESTED, BTS, MONOMER, *SHARED, BTS])
    support = reading.enrich_ligand_deck(plan=plan, **clients)
    assert len(support.cards) == 2 and len(support.acquisition_traces) == 2
    after = reading.with_ligand_deck(support)
    assert (
        reading.snapshot_id() == original
        and reading.ligand_deck is None
        and reading.ligand_changes is None
    )
    assert after.packet.to_dict() == reading.packet.to_dict()
    assert [t.pinned_ref() for t in after.tiles] == [
        t.pinned_ref() for t in reading.tiles
    ]
    assert (
        after.answers["subject"]["canonical_sequence"]
        == reading.answers["subject"]["canonical_sequence"]
    )
    (pair,) = after.comparison["position_pairs"]
    assert (pair["subject"]["position"], pair["comparator"]["position"]) == (96, 95)
    delta = after.ligand_changes
    assert delta["previous_snapshot"] == original
    assert delta["roles"]["subject"]["after"]["measurements"]["observations"] == 510
    for role in ("subject", "comparator"):
        shifts = delta["roles"][role]["changes"]
        for ref, row in shifts.items():
            for key, r in (("before", reading), ("after", after)):
                assert (
                    ref
                    in r.get(role=role, ligand_profiles=True)[
                        row[key]["profile_index"]
                    ]["records"]
                )
        if role == "subject":
            for ref in (TESTED, MONOMER):
                assert shifts[ref]["before"]["associated_site_refs"] == []
                assert shifts[ref]["after"]["associated_site_refs"] == [BTS]
    (common,) = [
        row
        for row in after.comparison["ligands"]["profiles"]
        if row["subject"] and row["comparator"]
    ]
    assert {r["endpoint"]: r["scope"] for r in common["endpoints"]} == {
        "IC50": "both",
        "Inhibition": "subject_only",
    }
    store = sab.KnowledgeStore(tmp_path / "saved.sqlite")
    old = reading.save(store, "tim")
    new = after.save(store, "tim")
    assert store.load_reading(old).snapshot_id() == original
    again = store.load_reading(new)
    assert again.ligand_changes == delta and again.acquisitions == after.acquisitions
    assert again.plan_ligand_deck(limit=2) == after.plan_ligand_deck(limit=2)
    delta.clear()
    assert after.ligand_changes == again.ligand_changes


@pytest.mark.parametrize("failed", [True, False])
def test_failure_is_distinct_from_missing_and_retry_is_opt_in(reading, failed):
    ref = "pdb.ligand:NA"
    plan = reading.plan_ligand_deck(ligand_refs=ref)
    missing = pdb_ccd.FixtureCCDClient(DATA, failing={"NA"} if failed else set())
    with pytest.warns(EnrichmentFailedWarning) if failed else nullcontext():
        attempted = reading.enrich_ligand_deck(plan=plan, ccd_client=missing)
    first = reading.with_ligand_deck(attempted)
    outcome = first.plan_ligand_deck(ligand_refs=ref)
    assert outcome["acquire"] is None
    assert outcome["counts"] == {("error" if failed else "not_found"): 1}
    retry = first.plan_ligand_deck(ligand_refs=ref, retry=True)
    assert retry["records"][ref]["previous_attempt"]["source"] == "PDB CCD"
    assert retry["acquire"] == {"ligand_refs": [ref]}
    deck = first.enrich_ligand_deck(
        plan=retry, ccd_client=pdb_ccd.FixtureCCDClient(DATA / "tim_comparison")
    )
    assert len(deck.acquisition_traces) == 2
    assert first.with_ligand_deck(deck).plan_ligand_deck(ligand_refs=ref)["counts"] == {
        "anchored": 1
    }


def test_compounds_with_multiple_structures_remain_visible(reading):
    plan = reading.plan_ligand_deck(ligand_scope="enzyme")
    assert plan["records_by_source"] == {"BRENDA": 4}
    with pytest.warns(UnanchoredRecordsWarning):
        deck = reading.enrich_ligand_deck(
            plan=plan, brenda_client=brenda.FixtureBrendaClient(DATA)
        )
    result = reading.with_ligand_deck(deck).plan_ligand_deck(ligand_scope="enzyme")
    assert (
        result["counts"] == {"anchored": 1, "unanchored": 3}
        and result["acquire"] is None
    )
    assert result["records"]["brenda.compound:80996"]["status"] == "anchored"
    assert {
        item["previous_attempt"]["detail"]
        for item in result["records"].values()
        if item["status"] == "unanchored"
    } == {"multiple_structures"}


def test_unqueried_sources_stay_unqueried_without_creating_an_empty_revision():
    from sabueso.resolver import EntityResolver, FixtureUniProtClient

    protein = sab.get_card(
        "P52270", resolver=EntityResolver(FixtureUniProtClient(DATA))
    )
    reading = sab.KnowledgeQuery("P52270", aspects=["identity"]).capture(
        protein, ligand_profiles=True
    )
    plan = reading.plan_ligand_deck(ligand_scope="tested")
    assert plan["counts"] == {} and plan["acquire"] is None
    assert plan["coverage"]["subject"]["measurements"]["records"] == 0
    sources = plan["coverage"]["subject"]["source_coverage"]
    assert {r["source"] for r in sources if r["state"] == "not_queried"} >= {
        "ChEMBL",
        "BindingDB",
    }
    support = reading.enrich_ligand_deck(plan=plan)
    assert not support.cards and not support.acquisition_traces
    assert reading.with_ligand_deck(support) is reading


def test_position_retains_assay_scope_and_original_pairing(reading, clients):
    plan = reading.plan_ligand_deck(ligand_refs=[TESTED, BTS, MONOMER])
    ligand_deck = reading.enrich_ligand_deck(plan=plan, **clients)
    augmented = reading.with_ligand_deck(ligand_deck)
    (point,) = augmented.at_positions(71)
    (profile,) = [
        obs
        for obs in point["observations"]
        if obs["property"] == "ligand_profiles" and BTS in obs["value"]["records"]
    ]
    assert profile["basis"] == "associated_binding_site"
    assert {m["molecule_ref"] for m in profile["value"]["ligand_measurements"]} == {
        TESTED,
        MONOMER,
    }
    assert all(
        augmented.source_assertion(c)["id"] == c.assertion_id
        for c in profile["sources"]
    )
    assert (
        augmented.paired_positions().summary() == reading.paired_positions().summary()
    )
    damaged = deepcopy(reading)
    damaged._deck.meta["comparison"]["position_pairs"][0]["subject"]["position"] = 97
    with pytest.raises(sab.StorageError, match="residue map"):
        damaged.with_ligand_deck(ligand_deck)
