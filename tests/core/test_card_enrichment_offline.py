"""Incremental protein reads and local projections with original source inputs."""

import io
import socket
from copy import deepcopy
from email.message import Message
from pathlib import Path

import pytest

import sabueso as sab
from sabueso._private.smonitor.warnings import EnrichmentFailedWarning
from sabueso.core.card import Card
from sabueso.core.card_enrichment import CONCEPTS
from sabueso.core.deck import Deck
from sabueso.core.errors import (
    ArgumentError,
    ConnectorError,
    RecordNotFoundError,
    StorageError,
)
from sabueso.core.migration import rebuild_options
from sabueso.resolver import EntityResolver, FixtureRCSBClient, FixtureUniProtClient
from sabueso.tools.db import (
    _http,
    alphafold,
    bindingdb,
    brenda,
    chembl,
    interpro,
    pdbe_kb,
    skempi,
    unichem,
)

DATA = Path("temp_data")


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("Unexpected network read")

    monkeypatch.setattr(socket.socket, "connect", deny)


def resolver():
    return EntityResolver(
        FixtureUniProtClient(DATA), rcsb_client=FixtureRCSBClient(DATA)
    )


def protein(accession="P52270", **options):
    return sab.get_card(accession, resolver=resolver(), **options)


def clients():
    return dict(
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        bindingdb_client=bindingdb.FixtureBindingDBClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA),
        interpro_client=interpro.FixtureInterProClient(DATA),
        brenda_client=brenda.FixtureBrendaClient(),
    )


def sources(card):
    return {r["source"] for r in card.quality.get("enrichments", [])}


def test_sources_are_lazy_and_state_is_an_independent_revision(tmp_path):
    base = protein(profile="minimal")
    assert base.to_dict() == protein(profile="identity@1").to_dict()
    assert set(CONCEPTS) <= set(base.list_properties())
    before = base.pinned_ref()
    deck = Deck([base])
    assert len(base.proteins.binding_sites()) == 2
    assert base.plan_enrichment(binding_sites=True)["sources"] == ["PDBe-KB"]
    assert base.enrich(mutation_effects=True).pinned_ref() == before
    path = tmp_path / "history.db"
    sites = base.enrich(binding_sites=True, store=path, **clients())
    assert len(sites.proteins.binding_sites()) == 8
    assert sites.acquisition_trace["input_card_refs"] == [before]
    assert sites.acquisition_trace["card_ref"] == sites.pinned_ref()
    assert deck.cards[0].pinned_ref() == before
    assert sites.plan_enrichment(binding_sites=True)["acquire"] == {}
    repeated = sites.enrich(binding_sites=True)
    assert repeated.to_dict() == sites.to_dict() and repeated.acquisition_trace is None
    reopened = sab.KnowledgeStore(path).load(sites.pinned_ref())
    assert reopened.prune(binding_sites=True, store=path).pinned_ref() == before
    assert sab.KnowledgeStore(path).load(before).to_dict() == base.to_dict()
    assert reopened.to_dict() == sites.to_dict()
    repeated.sections.clear()
    assert sites.to_dict() == reopened.to_dict()


def test_progressive_acquisition_keeps_shared_assays_and_reaches_original_pin():
    original = protein()
    rich = original.enrich(binding_affinities=True, **clients())
    assert sources(rich) == {"ChEMBL", "BindingDB"}
    plan = rich.plan_enrichment(inhibitors=True)
    assert plan["sources"] == ["BRENDA"]
    both = rich.enrich(inhibitors=True, brenda_client=brenda.FixtureBrendaClient())
    assert len(both.proteins.inhibitors()) == 13
    assert both.proteins.binding_affinities() == rich.proteins.binding_affinities()
    reopened = Card.from_dict(both.to_dict())
    assert reopened.prune(inhibitors=True).pinned_ref() == rich.pinned_ref()
    roles = reopened.prune(binding_affinities=True)
    assert sources(roles) == {"ChEMBL", "BRENDA"}
    assert len(roles.proteins.inhibitors()) == 13
    assert roles.prune(inhibitors=True).pinned_ref() == original.pinned_ref()
    assert not roles.entity_identities


def test_one_shot_sources_survive_a_shared_request_and_refresh():
    initial = protein(chembl={}, **clients())
    extra = initial.enrich(inhibitors=True, brenda_client=brenda.FixtureBrendaClient())
    back = extra.prune(inhibitors=True)
    assert back.pinned_ref() == initial.pinned_ref()
    assert back.prune(inhibitors=True).pinned_ref() == initial.pinned_ref()
    fresh = extra.refresh(resolver=resolver(), **clients())
    assert sources(fresh.prune(inhibitors=True)) == {"ChEMBL"}
    assert not sources(extra.prune(profile="minimal"))
    assert extra.prune(profile="minimal").pinned_ref() == protein().pinned_ref()


def test_local_reload_preserves_links_for_a_new_assay_lookup():
    original = protein()
    again = Card.from_dict(original.to_dict())
    assert "UniProt" not in again.plan_enrichment(inhibitors=True)["sources"]
    assert len(again.enrich(inhibitors=True, **clients()).proteins.inhibitors()) == 13


def test_cannot_prune_the_core_or_replace_queried_limits():
    c = protein(chembl={}, **clients())
    with pytest.raises(ArgumentError):
        c.prune(mutation_effects=True)
    with pytest.raises(ArgumentError):
        c.enrich(chembl={"limit": 2})
    with pytest.raises(ArgumentError):
        Card().enrich(binding_sites=True)


def test_profile_round_trip_does_not_acquire_kinetics_or_coordinates():
    original = protein()
    full = original.enrich(profile="enzymology", **clients())
    other = protein(profile="enzymology@1", **clients())
    assert (
        sources(full)
        == sources(other)
        == {"ChEMBL", "BindingDB", "BRENDA", "PDBe-KB", "InterPro"}
    )
    assert full.proteins.inhibitors() == other.proteins.inhibitors()
    assert not sources(other.prune(profile="enzymology"))
    assert other.enrich(profile="enzymology").pinned_ref() == other.pinned_ref()
    assert full.proteins.binding_sites() == other.proteins.binding_sites()
    assert full.prune(profile="enzymology@1").to_dict() == original.to_dict()
    assert full.enrich(profile="enzymology").pinned_ref() == full.pinned_ref()


def test_structures_merge_and_project_without_losing_the_uniprot_link():
    calls = []

    class Count:
        def fetch_structure(self, pdb_id):
            calls.append(pdb_id)
            return FixtureRCSBClient(DATA).fetch_structure(pdb_id)

    base = protein()
    before = base.relationships("has_structure", "pdb:1SUX")
    sites = base.enrich(binding_sites=True, **clients())
    first = sites.enrich(structures="1sux", rcsb_client=Count())
    assert len(first.proteins.binding_sites()) == 16
    second = first.enrich(structures=["1SUX", "1TCD", "1TCD"], rcsb_client=Count())
    assert calls == ["1SUX", "1TCD"]
    assert rebuild_options(second)["structures"] == ["1SUX", "1TCD"]
    partial = second.prune(structures="1SUX")
    assert partial.relationships("has_structure", "pdb:1SUX") == before
    assert rebuild_options(partial)["structures"] == ["1TCD"]
    assert partial.prune(structures=True).pinned_ref() == sites.pinned_ref()
    assert (
        first.prune(structures=True, binding_sites=True).pinned_ref()
        == base.pinned_ref()
    )


def test_original_enrichment_scopes_are_prunable_independently():
    both = protein(interfaces=True, ligand_sites=True, **clients())
    interfaces = both.prune(ligand_sites=True)
    assert interfaces.pinned_ref() == protein(interfaces=True, **clients()).pinned_ref()
    assert interfaces.relationships("has_interface_with")
    assert not interfaces.relationships("has_ligand_site")
    assert interfaces.prune(interfaces=True).pinned_ref() == protein().pinned_ref()


def test_changes_keep_curated_support_and_never_migrate_the_user_input():
    base = protein()
    base.add_literature_engagement(
        {"inchikey": "AAAAAAAAAAAAAA-UHFFFAOYSA-N", "records": ["chembl:CHEMBL1"]},
        [15],
        "unspecified",
        "doi:10.0000/constructed-engagement",
        "curator-a",
    )
    pin = base.pinned_ref()
    new = base.enrich(binding_sites=True, **clients())
    assert new.relationships("engages") == base.relationships("engages")
    assert new.prune(binding_sites=True).pinned_ref() == pin
    assert base.pinned_ref() == pin


def test_skempi_uses_retained_structure_and_rejects_a_dangling_map():
    base = protein("P00648")
    loaded = base.enrich(structures=["1BRS"], rcsb_client=FixtureRCSBClient(DATA))
    rich = loaded.enrich(
        interface_mutations=True, skempi_client=skempi.FixtureSKEMPIClient(DATA)
    )
    assert any(r["positions"] for r in rich.proteins.interface_mutations())
    with pytest.raises(StorageError):
        rich.prune(structures="1BRS")
    assert (
        rich.prune(structures=True, interface_mutations=True).pinned_ref()
        == base.pinned_ref()
    )


def test_failed_request_can_retry_while_successful_requests_stay_local():
    class Failure:
        def ligand_sites(self, identifier):
            raise ConnectorError("offline example")

    c = protein()
    with pytest.warns(EnrichmentFailedWarning):
        first = c.enrich(binding_sites=True, pdbe_kb_client=Failure())
    assert first.quality["enrichments"][0]["status"] == "error"
    second = first.enrich(binding_sites=True, **clients())
    assert [r["status"] for r in second.quality["enrichments"]] == ["added"]
    assert len(second.proteins.binding_sites()) == 8
    assert second.prune(binding_sites=True).pinned_ref() == c.pinned_ref()


def test_only_failed_chembl_target_is_retried_and_not_found_is_retained():
    c = protein()
    ident = c.get("identifiers.uniprot")["source_assertion_ids"][0]
    targets = c.source_assertion_store.get(ident)["source_metadata"]["chembl_targets"]
    targets.append("CHEMBL987654321")
    calls = []

    class Mixed(chembl.FixtureChEMBLClient):
        def bioactivities(self, target, **options):
            calls.append(target)
            if target == targets[0]:
                return super().bioactivities(target, **options)
            if calls.count(target) == 1:
                raise ConnectorError("simulated failure")
            raise RecordNotFoundError("absent")

    with pytest.warns(EnrichmentFailedWarning):
        partial = c.enrich(chembl={}, chembl_client=Mixed(DATA))
    second = partial.enrich(chembl={}, chembl_client=Mixed(DATA))
    assert calls == [*targets, targets[-1]]
    assert [r["status"] for r in second.quality["enrichments"]] == [
        "added",
        "not_found",
    ]
    assert second.relationships("has_bioactivity") == partial.relationships(
        "has_bioactivity"
    )
    assert second.plan_enrichment(chembl={})["acquire"] == {}


def test_pruning_assays_keeps_unrelated_identity_links():
    c = protein()
    c.register_identity(
        "inchikey:AAAAAAAAAAAAAA-UHFFFAOYSA-N",
        ["chembl:CHEMBL987654321"],
        "small_molecule",
        {"by": "UniChem"},
    )
    enriched = c.enrich(binding_affinities=True, **clients())
    assert enriched.prune(binding_affinities=True).pinned_ref() == c.pinned_ref()


def test_restricted_terms_survive_incremental_queries():
    c = protein(terms="commercial")
    preview = c.plan_enrichment(enzyme_kinetics=True)
    assert preview["sources"] == [] and "sabio_rk" in preview["blocked"]
    rich = c.enrich(enzyme_kinetics=True)
    assert rich.quality["enrichments"][0]["status"] == "not_queried"
    assert rich.quality["terms_profile"]["excluded"] == preview["excluded"]
    assert c.quality["terms_profile"]["excluded"] == []
    assert rich.prune(enzyme_kinetics=True).pinned_ref() == c.pinned_ref()


def test_refresh_is_a_new_acquisition_and_honours_pruned_scope(tmp_path):
    c = protein().enrich(binding_sites=True, enzyme_modulators=True, **clients())
    light = c.prune(binding_sites=True)
    full = light.refresh(
        resolver=resolver(),
        brenda_client=brenda.FixtureBrendaClient(),
        store=tmp_path / "fresh.db",
    )
    assert (
        sab.KnowledgeStore(tmp_path / "fresh.db").load(full.pinned_ref()).to_dict()
        == full.to_dict()
    )
    assert sources(full) == {"BRENDA"}
    assert full.quality["migration"][-1]["refresh_of"] == light.pinned_ref()
    assert sources(c) == {"BRENDA", "PDBe-KB"}


def test_legacy_target_link_requires_the_original_revision():
    c = protein()
    ident = c.get("identifiers.uniprot")["source_assertion_ids"][0]
    c.source_assertion_store.get(ident).pop("source_metadata")
    assert "UniProt" in c.plan_enrichment(chembl={})["sources"]

    class Drift(EntityResolver):
        def entry(self, accession):
            entry, when = FixtureUniProtClient(DATA).fetch_entry(accession)
            entry = deepcopy(entry)
            entry["entryAudit"]["entryVersion"] += 1
            return entry, when

    with pytest.raises(StorageError):
        c.enrich(chembl={}, resolver=Drift())
    result = c.enrich(chembl={}, resolver=resolver(), **clients())
    assert len(result.relationships("has_bioactivity")) == 493


def test_archive_extension_and_replay_preserve_original_input(tmp_path, monkeypatch):
    c = protein()
    calls = []

    def wire(request, **kwargs):
        calls.append(request.full_url)
        response = io.BytesIO((DATA / "brenda/modulators__P52270.json").read_bytes())
        response.status = 200
        response.headers = Message()
        return response

    monkeypatch.setattr(_http, "_urlopen", wire)
    archive = sab.RetrievalArchive(tmp_path / "roles.sqlite")
    with archive.recording():
        first = c.enrich(enzyme_modulators=True)
    with archive.replaying():
        replay = c.enrich(enzyme_modulators=True)
    assert len(calls) == 1
    assert first.proteins.enzyme_modulators() == replay.proteins.enzyme_modulators()
    assert (
        first.quality["retrievals"]["records"]
        == replay.quality["retrievals"]["records"]
    )
    assert "retrievals" not in c.quality
    assert replay.acquisition_trace["records"][0]["network_attempts"] == 0


def test_ranked_lineage_and_reaction_links_use_the_verified_entry():
    from sabueso.tools.db.ncbi_taxonomy import FixtureNCBITaxonomyClient
    from sabueso.tools.db.reactome import FixtureReactomeClient

    tc = protein()
    ranked = tc.enrich(taxonomy=True, taxonomy_client=FixtureNCBITaxonomyClient(DATA))
    assert ranked.get("annotations.taxonomy")["value"]
    assert ranked.prune(taxonomy=True).pinned_ref() == tc.pinned_ref()
    hs = protein("P60174")
    linked = hs.enrich(reactome=True, reactome_client=FixtureReactomeClient(DATA))
    assert linked.relationships("participates_in")
    assert linked.prune(reactome=True).pinned_ref() == hs.pinned_ref()


def test_predicted_structures_have_original_canonical_inputs():
    base = protein()
    new = base.enrich(
        predicted_structures=True,
        alphafold_client=alphafold.FixtureAlphaFoldClient(DATA),
    )
    other = protein(
        predicted_structures=True,
        alphafold_client=alphafold.FixtureAlphaFoldClient(DATA),
    )
    assert new.relationships("has_predicted_structure") == other.relationships(
        "has_predicted_structure"
    )
    assert new.prune(predicted_structures=True).pinned_ref() == base.pinned_ref()


@pytest.mark.parametrize(
    "options",
    [
        {},
        {"bindng_sites": True},
        {"skip_digestion": True, "ligand_sites": "yes"},
        {"brenda": False},
        {"binding_sites": 1},
        {"ligand_sites": "yes"},
        {"binding_sites": False},
        {"profile": "unknown"},
        {"chembl": {"limit": 0}},
        {"pdbe_kb_client": "url", "binding_sites": True},
        {"structures": "BAD"},
    ],
)
def test_invalid_scopes_never_acquire(options):
    with pytest.raises(ArgumentError):
        protein().enrich(**options)
