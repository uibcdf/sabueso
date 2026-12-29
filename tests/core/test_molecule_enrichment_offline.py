"""Independent increments, molecular anchors and occurrence-aware Deck revisions."""

import json
import socket
from copy import deepcopy
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import (
    ArgumentError,
    ConnectorError,
    RecordNotFoundError,
    StorageError,
)
from sabueso.core.molecule_enrichment import CONCEPTS
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.resolver import EntityResolver
from sabueso.tools.db import (
    bigsoldb,
    chebi,
    chembl,
    openadmet,
    partition_distribution,
    pdb_ccd,
    pdbe_kb,
    pubchem,
    rcsb,
    sampl7,
    unichem,
    uniprot,
)

DATA = Path("temp_data")


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected network request")

    monkeypatch.setattr(socket.socket, "connect", forbidden)


def clients():
    return dict(
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        ccd_client=pdb_ccd.FixtureCCDClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
        pubchem_client=pubchem.FixturePubChemClient(DATA),
        chebi_client=chebi.FixtureChEBIClient(DATA),
    )


def get(key="pdb.ligand:BTS", **options):
    return sab.get_card(key, **clients(), **options)


def minimal():
    return get("chembl:CHEMBL90555", unichem=False)


def test_compound_census_suggestions_survive_reopening_and_run_on_the_pinned_card():
    seed = minimal()
    snapshot = bigsoldb.FixtureBigSolDBClient(DATA / "bigsoldb/caffeine_2_0.json")
    readers = {
        "bigsoldb_client": snapshot,
        "openadmet_client": openadmet.SnapshotOpenADMETClient(DATA / "solubility"),
        "sampl7_client": sampl7.SnapshotSAMPL7Client(DATA / "solubility"),
        "partition_client": partition_distribution.SnapshotPartitionClient(
            DATA / "partition_distribution" / partition_distribution.FILENAME,
            pubchem_client=pubchem.FixturePubChemClient(DATA),
        ),
    }
    for card in (
        seed,
        seed.enrich(chemical_roles=True, pubchem_cid=True, **clients()),
        get(unichem=False),
        get("pubchem:2519", unichem=False),
    ):
        pin = card.pinned_ref()
        query = card.query()
        reopened = Card.from_dict(card.to_dict(), expected_ref=pin)
        for key in card.list_properties():
            options = {key: True, "output": "both"}
            why = query.get(**options).explain()
            assert why == reopened.get(**options).explain()
            for step in why["next_steps"]:
                assert step["subject_ref"] == pin
                if step["method"] == "plan_enrichment":
                    preview = reopened.plan_enrichment(**step["options"])
                    assert step["sources"] and preview["sources"] == step["sources"]
                    assert not preview["blocked"]
                else:
                    assert step["method"] == "get"
                    (option,) = step["required_inputs"]
                    result = reopened.get(
                        **step["options"], **{option: readers[option]}
                    )
                    assert not result.explain()["next_steps"]
        assert card.pinned_ref() == reopened.pinned_ref() == pin


def test_explanation_reuses_the_scoped_plan_without_acquiring_or_dropping_records():
    card = minimal()
    before = card.to_dict()
    bare = card.get(chemical_roles=True, output="both")
    (step,) = bare.explain()["next_steps"]
    assert step["rule"] == "molecule_query_guidance@1"
    assert step["method"] == "plan_enrichment"
    assert step["options"] == {"chemical_roles": True}
    assert step["subject_ref"] == card.pinned_ref()
    assert step["sources"] == ["UniChem", "ChEBI"]
    assert card.plan_enrichment(**step["options"])["sources"] == step["sources"]
    rich = card.enrich(**step["options"], **clients())
    assert card.to_dict() == before
    assert rich.get(chemical_roles=True, output="both").explain()["next_steps"] == []
    assert rich.get(name=True, output="both").status == "conflicting"
    assert rich.get(name=True, output="both").explain()["next_steps"] == []
    reopened = Card.from_dict(rich.to_dict(), expected_ref=rich.pinned_ref())
    query = Deck([reopened, reopened]).query()
    first, second = query.get(pubchem_cid=True, output="both")
    (next_step,) = first.explain()["next_steps"]
    assert next_step["sources"] == ["PubChem"]
    assert next_step["subject_ref"] == rich.pinned_ref()
    combined = reopened.enrich(**next_step["options"], **clients())
    values = combined.get(logp=True, output="both")
    assert [v["method"] for v in values.value] == ["ALogP", "XLogP3"]
    assert {s.name for s in values.sources} == {"PubChem", "ChEMBL"}
    assert values.explain()["next_steps"] == []
    assert "calculated" in values.explain()["summary"]
    assert combined.prune(profile="minimal").pinned_ref() == card.pinned_ref()
    step["options"].clear()
    next_step["sources"].clear()
    assert bare.explain()["next_steps"][0]["options"] == {"chemical_roles": True}
    assert second.explain()["next_steps"][0]["sources"] == ["PubChem"]
    assert first.explain() == second.explain()


def test_only_eligible_missing_descriptors_get_a_real_provider_option(monkeypatch):
    from sabueso.core.terms import TermsProfile

    card = get(unichem=False)
    (step,) = card.get(logp=True, output="both").explain()["next_steps"]
    assert step["options"] == {"pubchem": True}
    assert card.plan_enrichment(**step["options"])["sources"] == step["sources"]
    local = Card(meta={"entity_type": "small_molecule", "card_id": card.id})
    assert not local.get(logp=True, output="both").explain()["next_steps"]
    card.quality["terms_profile"] = TermsProfile("commercial").record()
    monkeypatch.setattr(TermsProfile, "admits", lambda self, source: False)
    assert not card.get(logp=True, output="both").explain()["next_steps"]


def test_missing_cid_precedes_snapshot_and_conditions_survive_both_steps():
    options = dict(
        molar_solubility=True,
        solvent=" WaTeR ",
        temperature=("298 K", "298.15 K"),
        output="both",
    )
    card = minimal()
    (step,) = card.get(**options).explain()["next_steps"]
    assert step["method"] == "plan_enrichment"
    assert step["options"] == {"pubchem_cid": True}
    assert step["sources"] == ["UniChem", "PubChem"]
    known = card.enrich(**step["options"], **clients())
    assert known.get(pubchem_cid=True) == "5978"
    (read,) = known.get(**step["read_options"]).explain()["next_steps"]
    assert read["method"] == "get" and read["options"] == step["read_options"]
    assert read["required_inputs"] == ["bigsoldb_client"]
    requests = []

    class Count(bigsoldb.FixtureBigSolDBClient):
        def fetch_solubility(self, cid):
            requests.append(cid)
            return super().fetch_solubility(cid)

    client = Count(DATA / "bigsoldb/caffeine_2_0.json")
    missing = card.get(**options, bigsoldb_client=client)
    assert missing.reason == "pubchem_cid_not_recorded"
    assert missing.explain()["next_steps"] == [step]
    caffeine = get("pubchem:2519", unichem=False)
    pin = caffeine.pinned_ref()
    report = caffeine.get(**options).explain()
    (read,) = json.loads(json.dumps(report))["next_steps"]
    assert read["subject_ref"] == pin and read["sources"] == ["BigSolDB"]
    assert not requests
    query = Deck([caffeine, caffeine]).query(bigsoldb_client=client)
    both = query.get(**read["options"], solubility=True)
    measured, derived = both["solubility"][0], both["molar_solubility"][0]
    assert measured.value[0]["measurement_kind"] == "experimental"
    assert derived.value[0]["measurement_kind"] == "source_derived"
    for answer in (measured, derived):
        assert [c.locator[-1] for c in answer.sources] == [26581, 30310]
        assert answer.coverage[0]["selection"]["total_rows"] == 103
        assert not answer.explain()["next_steps"]
        assert all(r["pH"] is r["method"] is r["form"] is None for r in answer.value)
    excluded = query.small_molecules.solubility(solvent="other", output="both")[0]
    assert excluded.reason == "no_matching_conditions"
    assert not excluded.explain()["next_steps"]
    assert len(query.small_molecules.solubility()[0]) == 103
    assert caffeine.pinned_ref() == pin and requests == ["2519"]


@pytest.mark.parametrize("problem", ["conflicting", "invalid", "support_not_recorded"])
def test_ambiguous_or_unsupported_cids_never_read_measurements(problem):
    card = get("pubchem:2519", unichem=False)
    path = "identifiers.pubchem"
    cid = "0" if problem == "invalid" else "5978"
    ref = card.source_assertion_store.add(
        make_source_assertion(path, cid, "PubChem", cid, "2026-12-07")
    )
    if problem == "conflicting":
        card.quality["conflicts"] = [
            {
                "field": path,
                "values": ["2519", cid],
                "source_assertion_ids": [card.get(path)["source_assertion_ids"], [ref]],
            }
        ]
        assert card.get(pubchem_cid=True, output="both").status == "conflicting"
    else:
        card.set(path, cid, [] if problem == "support_not_recorded" else [ref])

    class Forbidden(bigsoldb.FixtureBigSolDBClient):
        def fetch_solubility(self, cid):
            pytest.fail("A unique supported CID is required")

        def fetch_release(self):
            pytest.fail("A unique supported CID is required")

    for client in (None, Forbidden(DATA / "bigsoldb/caffeine_2_0.json")):
        results = card.get(
            solubility=True,
            molar_solubility=True,
            logd=True,
            partition_coefficients=True,
            pka=True,
            intrinsic_solubility=True,
            chemical_stability=True,
            kinetic_solubility=True,
            microsomal_clearance=True,
            caco2_permeability=True,
            caco2_efflux_ratio=True,
            fraction_unbound=True,
            openadmet_client=client,
            sampl7_client=client,
            partition_client=client,
            output="both",
            bigsoldb_client=client,
        )
        for answer in results.values():
            assert answer.reason == "pubchem_cid_" + problem
            assert answer.value is None and not answer.sources
            assert not answer.explain()["next_steps"]


def test_exact_anchor_and_shared_owners(tmp_path):
    c = minimal()
    assert set(CONCEPTS) <= set(c.list_properties())
    initial = c.pinned_ref()
    assert c.plan_enrichment(chemical_roles=True)["sources"] == ["UniChem", "ChEBI"]
    assert c.plan_enrichment(chembl_id=True)["sources"] == []
    rich = c.enrich(chemical_roles=True, **clients(), store=tmp_path / "history.db")
    assert c.pinned_ref() == initial
    assert rich.get(chemical_roles=True)
    assert rich.get(chebi_id=True) == "CHEBI:28445"
    reopened = Card.from_dict(rich.to_dict(), expected_ref=rich.pinned_ref())
    assert reopened.plan_enrichment(chemical_classes=True)["sources"] == []
    assert reopened.plan_enrichment(pubchem_cid=True)["sources"] == ["PubChem"]
    both = reopened.enrich(chemical_classes=True).prune(chemical_roles=True)
    assert both.get(chemical_classes=True)
    assert both.prune(chemical_classes=True).pinned_ref() == initial
    assert reopened.enrich(chemical_roles=True).pinned_ref() == reopened.pinned_ref()


def test_optional_support_reselects_conflicting_values_and_prunes_locally():
    seed = get(unichem=False)
    rich = seed.enrich(chembl_id=True, **clients())
    assert rich.get(chembl_id=True) == "CHEMBL1161789"
    assert rich.quality["conflicts"]
    assert rich.prune(profile="minimal").pinned_ref() == seed.pinned_ref()
    assert rich.refresh(**clients()).get(chembl_id=True) == "CHEMBL1161789"
    linked = seed.enrich(unichem=True, **clients())
    plus = linked.enrich(aromatic_rings=True, **clients())
    assert plus.prune(aromatic_rings=True).pinned_ref() == linked.pinned_ref()
    assert linked.prune(unichem=True).pinned_ref() == seed.pinned_ref()


def test_refresh_separates_primary_record_and_incremental_sources():
    seed = minimal()
    rich = seed.enrich(chemical_classes=True, pubchem_cid=True, **clients())
    assert rich.get(pubchem_cid=True) == "5978"
    assert rich.get(connectivity_smiles=True)
    fresh, resolution = sab.refresh_card(rich, **clients())
    assert resolution.identity_links == fresh.relationships("same_as")
    assert fresh.get(pubchem_cid=True) == "5978"
    assert fresh.get(chemical_classes=True) == rich.get(chemical_classes=True)
    assert fresh.quality["migration"][-1]["refresh_of"] == rich.pinned_ref()
    light = rich.prune(chebi=True)
    assert light.get(chemical_classes=True) is None
    assert light.refresh(**clients()).get(pubchem_cid=True) == "5978"
    assert light.prune(pubchem=True).pinned_ref() == seed.pinned_ref()
    one_shot = get("chembl:CHEMBL90555", pubchem=True, chebi=True)
    assert one_shot.sections == rich.sections
    assert one_shot.quality["conflicts"] == rich.quality["conflicts"]
    assert one_shot.prune(profile="minimal").pinned_ref() == one_shot.pinned_ref()
    assert one_shot.refresh(**clients()).get(chebi_id=True) == "CHEBI:28445"


def test_different_key_and_changed_links_never_become_support():
    class Wrong(unichem.FixtureUniChemClient):
        def compound(self, key):
            return super().compound(get(unichem=False).id.split(":")[-1])

    with pytest.raises(StorageError):
        minimal().enrich(chemical_roles=True, unichem_client=Wrong(DATA))
    c = minimal().enrich(unichem=True, **clients())
    fact = next(
        f
        for f in c.source_assertion_store.store.values()
        if f["source"]["name"] == "UniChem"
    )
    fact["asserted_value"]["sources"] = []
    with pytest.raises(StorageError):
        c.plan_enrichment(chemical_roles=True)


def test_projection_cannot_drop_another_providers_support():
    seed = minimal()
    altered = seed.enrich(chemical_roles=True, **clients())
    altered.quality["enrichments"][-1]["source_assertion_ids"].append(
        seed.source_assertion_store.to_list()[0]["id"]
    )
    with pytest.raises(StorageError):
        altered.prune(profile="minimal")


def test_absence_failure_retry_and_dependent_claim():
    class Absent(unichem.FixtureUniChemClient):
        def compound(self, key):
            raise RecordNotFoundError("absent")

    class Error(chebi.FixtureChEBIClient):
        def compounds(self, ids):
            raise ConnectorError("failed")

    base = minimal()
    missing = base.enrich(chemical_roles=True, unichem_client=Absent(DATA))
    assert [r["status"] for r in missing.quality["enrichments"]] == [
        "not_found",
        "not_queried",
    ]
    assert missing.plan_enrichment(chemical_roles=True)["sources"] == []
    report = missing.get(chemical_roles=True, output="both").explain()
    assert not report["next_steps"]
    assert report["request_gaps"][0] == {"source": "UniChem", "status": "not_found"}
    assert "no matching record" in report["summary"]
    assert missing.enrich(chemical_roles=True).pinned_ref() == missing.pinned_ref()
    from sabueso._private.smonitor.warnings import EnrichmentFailedWarning

    with pytest.warns(EnrichmentFailedWarning):
        broken = base.enrich(
            chemical_roles=True, **{**clients(), "chebi_client": Error(DATA)}
        )
    assert broken.plan_enrichment(chemical_roles=True)["sources"] == ["ChEBI"]
    report = broken.get(chemical_roles=True, output="both").explain()
    assert not report["next_steps"]
    assert report["request_gaps"] == [
        {"source": "ChEBI", "status": "error", "detail": "failed"}
    ]
    rich = broken.enrich(chemical_roles=True, **clients())
    assert rich.get(chemical_roles=True)
    rich.quality["retained_citation"] = rich.quality["enrichments"][-1][
        "source_assertion_ids"
    ][0]
    with pytest.raises(StorageError):
        rich.prune(profile="minimal")


def test_deck_selection_deduplicates_equal_pins_and_detaches_every_occurrence():
    c = minimal()
    other = get(unichem=False)
    deck = Deck([c, other, c])
    request = dict(chemical_roles=True, member_indices=[2, 0])
    report = deck.plan_enrichment(**request)
    assert report["distinct_cards"] == 1
    assert [r["member_index"] for r in report["members"]] == [0, 2]
    calls = []

    class Observed(chebi.FixtureChEBIClient):
        def compounds(self, ids):
            calls.append(ids)
            return super().compounds(ids)

    result = deck.enrich(**request, **{**clients(), "chebi_client": Observed(DATA)})
    assert calls == [["CHEBI:28445"]]
    assert result.cards[0].pinned_ref() == result.cards[2].pinned_ref()
    assert result.cards[0] is not result.cards[2]
    assert result.cards[1] is not other
    assert result.cards[1].pinned_ref() == other.pinned_ref()
    assert result.prune(**request).snapshot_id() == deck.snapshot_id()
    selected = result.refresh(member_indices=0, **clients())
    assert selected.cards[2].pinned_ref() == result.cards[2].pinned_ref()
    assert selected.cards[0].pinned_ref() != result.cards[0].pinned_ref()
    assert result.acquisition_trace["records"]


@pytest.mark.parametrize("indices", [True, -1, 2, [], [1, 1], ["0"], 1.1])
def test_member_indices_are_exact(indices):
    with pytest.raises(ArgumentError):
        Deck([minimal()]).enrich(member_indices=indices, chemical_roles=True)


def test_pdb_inventory_rebinds_only_selected_member(tmp_path):
    d = sab.get_deck(
        "1TCD",
        rcsb_client=rcsb.FixtureRCSBClient(DATA / "rcsb_structural_context"),
        uniprot_client=uniprot.FixtureUniProtClient(DATA),
    )
    original = deepcopy(d.meta)
    before = d.snapshot_id()
    assert d.plan_enrichment(card_type="protein", binding_sites=True)["sources"] == [
        "PDBe-KB"
    ]
    with pytest.raises(ArgumentError):
        d.enrich(binding_sites=True)
    with pytest.raises(ArgumentError):
        d.enrich(card_type="protein", member_indices=1, binding_sites=True)
    rich = d.enrich(
        card_type="protein",
        binding_sites=True,
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA),
    )
    assert rich.tile().pinned_ref() == d.tile().pinned_ref()
    assert len(rich.cards[0].get(binding_sites=True)) == 8
    assert rich.cards[1].pinned_ref() == d.cards[1].pinned_ref()
    assert original == d.meta
    rich.validate_entity_inventory()
    assert rich.prune(card_type="protein", binding_sites=True).snapshot_id() == before
    r = rich.refresh(
        card_type="protein",
        resolver=EntityResolver(
            uniprot.FixtureUniProtClient(DATA),
            rcsb_client=rcsb.FixtureRCSBClient(DATA / "rcsb_structural_context"),
        ),
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA),
    )
    r.validate_entity_inventory()
    assert len(r.cards[0].get(binding_sites=True)) == 8
    assert r.tile().pinned_ref() == d.tile().pinned_ref()


def test_whole_ligand_deck_refresh_preserves_seed_records():
    from sabueso.tools.card.small_molecule import single_molecule_card

    c = single_molecule_card(
        ccd=clients()["ccd_client"].components(["BTS"]),
        chembl=clients()["chembl_client"].molecules(["CHEMBL1161789"]),
    )
    d = Deck([c])
    updated = d.refresh(**clients())
    assert updated.cards[0].relationships("same_as") == c.relationships("same_as")
    assert updated.cards[0].id == c.id
