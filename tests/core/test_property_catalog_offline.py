"""Discover getter routes and explain their actual captured scope without acquisition."""

import json
import socket
from copy import deepcopy
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import bindingdb, chembl, pdbe_kb, rcsb, unichem, uniprot

DATA = Path("temp_data")


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("Unexpected network request")

    monkeypatch.setattr(socket.socket, "connect", deny)


def protein(**options):
    return sab.get_card(
        "P52270", resolver=EntityResolver(FixtureUniProtClient(DATA)), **options
    )


def test_public_descriptions_cover_the_census_and_follow_each_scope():
    for category, types in sab.list_properties().items():
        for kind, names in types.items():
            is_card = category == "cards"
            scope = {"card_type" if is_card else "tile_type": kind}
            direct = sab.list_properties(**scope, direct=True) if is_card else ()
            for name in names:
                descriptor = sab.describe_property(name, **scope)
                assert descriptor["name"] == name
                assert descriptor["description"] and descriptor["sources"]
                assert descriptor["card_types"] == ([kind] if is_card else [])
                assert descriptor["tile_types"] == ([] if is_card else [kind])
                assert descriptor["direct"] == (name in direct)
                assert bool(descriptor["direct_sources"]) == descriptor["direct"]
                assert json.loads(json.dumps(descriptor)) == descriptor
                for alias in descriptor["aliases"]:
                    assert sab.describe_property(alias, **scope) == descriptor
                if not is_card:
                    assert descriptor["enrichment"] is None
    assert sab.describe_property("name")["tile_types"] == ["disease"]
    assert sab.describe_property("name", tile_type="disease")["sources"] == ["MONDO"]
    assert sab.describe_property("interfaces", tile_type="pdb_assembly")["sources"] == [
        "PDBePISA"
    ]
    assert sab.describe_property("interfaces", card_type="protein")[
        "enrichment_sources"
    ] == ["PDBe-KB"]


def test_descriptions_share_aliases_and_never_mutate_the_catalogue():
    deck = sab.get_deck(
        "1TCD",
        rcsb_client=rcsb.FixtureRCSBClient(DATA / "rcsb_structural_context"),
        uniprot_client=uniprot.FixtureUniProtClient(DATA),
    )
    card = deck.cards[0]
    entry = deck.tile()
    info = sab.describe_property("canonical_sequence")
    assert info["aliases"] == ["canonical_sequences"]
    for parent in (
        card,
        card.proteins,
        deck,
        deck.proteins,
        deck.query(),
        deck.query().proteins,
    ):
        detached = parent.describe_property("canonical_sequences")
        assert detached == info
        detached["aliases"].clear()
        detached["sources"].clear()
        detached["enrichment"].clear()
    assert card.describe_property("canonical_sequence") == info
    assert "source_policy" in entry.describe_property("resolution")["optional_inputs"]
    assert entry.query().describe_property("resolution") == entry.describe_property(
        "resolution"
    )
    for subject in (
        entry,
        entry.query(),
        sab.query(tiles=[]),
        deck.small_molecules,
        Card(),
    ):
        with pytest.raises(ArgumentError):
            subject.describe_property("canonical_sequence")
    with pytest.raises(ArgumentError):
        card.query().small_molecules.describe_property("solubility")
    with pytest.raises(ArgumentError):
        deck.describe_property("title")
    with pytest.raises(ArgumentError, match="Suggested spelling.*protein"):
        sab.describe_property("name", card_type="protien")
    with pytest.raises(ArgumentError, match="Suggested spelling.*canonical_sequence"):
        card.describe_property("canonical_sequenc")
    with pytest.raises(ArgumentError, match="either"):
        sab.describe_property("name", card_type="protein", tile_type="disease")
    for bad in (None, "", True, [], "skip_digestion", "sequence"):
        with pytest.raises(ArgumentError):
            sab.describe_property(bad)


def test_every_public_enrichment_spec_runs_the_real_planner():
    from sabueso.core import card_enrichment, molecule_enrichment

    c = protein()
    molecule = sab.get_card(
        "chembl:CHEMBL90555",
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        unichem=False,
    )
    for subject, planner in ((c, card_enrichment), (molecule, molecule_enrichment)):
        planned = set()
        pin = subject.pinned_ref()
        for name in subject.list_properties():
            info = subject.describe_property(name)
            options = info["enrichment"]
            if options is None:
                assert not info["enrichment_sources"]
                continue
            planned.add(name)
            preview = subject.plan_enrichment(**options)
            assert preview["card_ref"] == pin
            assert {planner.SOURCES[k] for k in preview["requested"]} == set(
                info["enrichment_sources"]
            )
        assert set(planner.CONCEPTS) <= planned
        assert subject.pinned_ref() == pin
    assert c.describe_property("canonical_sequence")["enrichment_sources"] == []
    assert c.describe_property("variant_references")["enrichment"] is None
    roles = molecule.describe_property("chemical_roles")
    assert roles["direct_sources"] == ["PubChem", "UniChem", "ChEBI"]
    assert molecule.plan_enrichment(**roles["enrichment"])["sources"] == [
        "UniChem",
        "ChEBI",
    ]
    solubility = molecule.describe_property("solubility")
    assert solubility["client"] == "bigsoldb_client"
    assert solubility["enrichment"] is None
    answer = molecule.get(solubility=True, output="both")
    assert answer.status == "not_queried"
    assert answer.explain()["reason"] == "BigSolDB_not_configured"


def test_tctim_unchecked_scope_and_actual_enrichment_are_distinct():
    c = protein()
    original = c.pinned_ref()
    info = c.describe_property("reported_ligands")
    assert info["enrichment"] == {"reported_ligands": True}
    assert "ligand_deck" in info["optional_inputs"]
    assert c.plan_enrichment(**info["enrichment"])["sources"] == [
        "ChEMBL",
        "BindingDB",
        "PDBe-KB",
        "UniChem",
    ]
    bare = c.get(reported_ligands=True, output="both")
    before = deepcopy(bare.coverage)
    report = bare.explain()
    assert report["property"] == "reported_ligands"
    assert bare.value == [] and report["status"] == "not_stated"
    assert report["reason"] == "binding_annotations_without_ligand_identity"
    assert report["coverage_by_state"]["known"] == ["UniProt"]
    assert len(report["coverage_by_state"]["not_queried"]) == 5
    assert report["unchecked_in_enrichment"] == ["ChEMBL", "BindingDB", "PDBe-KB"]
    assert report["unchecked_outside_enrichment"] == ["RCSB PDB", "PubChem BioAssay"]
    assert report["separate_options"] == {
        "RCSB PDB": "structures",
        "PubChem BioAssay": "pubchem_bioassay",
    }
    assert report["request_gaps"] == report["cited_sources"] == []
    (step,) = report["next_steps"]
    assert step["method"] == "plan_enrichment"
    assert step["options"] == {"ligand_sites": True, "chembl": {}, "bindingdb": {}}
    assert c.plan_enrichment(**step["options"])["acquire"] == step["options"]
    assert "BindingDB" in report["summary"]
    report["coverage_by_state"].clear()
    assert bare.coverage == before
    assert c.proteins.reported_ligands(output="both").explain() == bare.explain()
    assert (
        c.get(binding_affinities=True, output="both").explain()["status"]
        == "not_queried"
    )
    assert c.get(sequence_changes=True, output="both").explain()[
        "coverage_by_state"
    ] == {"not_stated": ["UniProt"]}
    clients = dict(
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        bindingdb_client=bindingdb.FixtureBindingDBClient(DATA),
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
    )
    enriched = c.enrich(**info["enrichment"], **clients)
    assert enriched.plan_enrichment(**info["enrichment"])["acquire"] == {}
    fresh = enriched.get(reported_ligands=True, output="both")
    assert len(fresh.value) == 263 and fresh.status == "known"
    assert fresh.explain()["unchecked_in_enrichment"] == []
    assert fresh.explain()["next_steps"] == []
    assert fresh.explain()["unchecked_outside_enrichment"] == [
        "RCSB PDB",
        "PubChem BioAssay",
    ]
    assert set(fresh.explain()["cited_sources"]) == {"ChEMBL", "BindingDB", "PDBe-KB"}
    (direct,) = sab.get(
        "P52270",
        reported_ligands=True,
        output="both",
        uniprot_client=FixtureUniProtClient(DATA),
        **clients,
    )
    assert direct.value == fresh.value
    assert direct.explain() == fresh.explain()
    assert c.pinned_ref() == original


def test_bindingdb_measurements_explain_empty_affinities_without_promoting_ic50():
    card = protein().enrich(
        bindingdb={},
        bindingdb_client=bindingdb.FixtureBindingDBClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
        chembl_client=chembl.FixtureChEMBLClient(DATA),
    )
    readings = card.get(
        binding_affinities=True, ligand_measurements=True, output="both"
    )
    measured = readings["ligand_measurements"]
    assert [row["type"] for row in measured.value] == ["IC50"] * 17
    affinity = readings["binding_affinities"]
    assert affinity.value == [] and affinity.sources == []
    report = affinity.explain()
    assert report["reason"] == "no_kd_or_ki_in_retained_measurements"
    assert report["coverage_by_state"]["known"] == ["BindingDB"]
    assert report["unchecked_in_enrichment"] == ["ChEMBL"]
    assert report["next_steps"][0]["options"] == {"chembl": {}}
    assert report["unchecked_outside_enrichment"] == ["PubChem BioAssay"]


def test_gaps_follow_the_actual_pdbe_request_and_terms():
    c = protein()
    c.quality.setdefault("enrichments", []).append(
        {
            "source": "PDBe-KB",
            "data": "interface_residues",
            "status": "not_queried",
            "reason": "not_archived",
        }
    )
    result = c.get(
        binding_sites=True, reported_ligands=True, interfaces=True, output="both"
    )
    assert result["binding_sites"].status == "known"
    assert result["reported_ligands"].status == "not_stated"
    assert result["reported_ligands"].explain()["request_gaps"] == []
    missing = result["interfaces"].explain()["request_gaps"]
    assert len(missing) == 1 and missing[0]["reason"] == "not_archived"
    c.quality["enrichments"][0]["data"] = "ligand_sites"
    ligand = c.get(reported_ligands=True, output="both")
    assert ligand.status == "partial"
    (gap,) = ligand.explain()["request_gaps"]
    assert (
        gap["area"]
        == ligand.coverage[gap["coverage_index"]]["area"]
        == "relationships.has_ligand_site"
    )
    gap.clear()
    assert ligand.explain()["request_gaps"][0]["reason"] == "not_archived"
    denied = protein(terms="commercial").enrich(enzyme_kinetics=True)
    answer = denied.get(enzyme_kinetics=True, output="both")
    assert answer.status == "not_queried"
    assert "commercial" in answer.explain()["request_gaps"][0]["detail"]


def test_empty_tables_distinguish_omitted_and_blocked_kinetics():
    bare = protein()
    denied = protein(terms="commercial").enrich(enzyme_kinetics=True)
    assert bare.site_table(site="active").explain()["next_steps"] == []
    assert bare.enzyme_activity_table(category="mutation").explain()["next_steps"] == []
    (first,) = bare.ligand_profile_table(endpoint="affinity", site="linked").explain()[
        "next_steps"
    ]
    assert first["method"] == "plan_enrichment"
    assert first["sources"] == ["PDBe-KB", "ChEMBL", "BindingDB"]
    assert bare.plan_enrichment(**first["options"])["acquire"] == first["options"]
    for view in ("ligand_profiles", "enzyme_activity"):
        omitted = bare.table(view, category="kinetics").explain()
        assert omitted["next_steps"][0]["options"] == {"sabio_rk": True}
        assert (
            omitted["reason"] == "not_queried" and "sabio_rk=True" in omitted["summary"]
        )
        gap = denied.table(view, category="kinetics").explain()
        assert gap["next_steps"] == []
        assert gap["reason"] == "request_gap" and "sabio_rk=True" not in gap["summary"]
        assert "commercial" in gap["inputs"][0]["request_gaps"][0]["detail"]
        assert gap["inputs"][0]["coverage_by_state"]["not_queried"]
    assert (
        bare.ligand_profile_table(endpoint="affinity").explain()["reason"]
        == "not_queried"
    )
    assert bare.ligand_profile_table().explain()["reason"] == "not_stated"


@pytest.mark.parametrize(
    "filters",
    [
        {"endpoint": "affinity", "category": "kinetics"},
        {"endpoint": "IC50", "category": "role"},
        {"endpoint": "Kd", "category": "site_only"},
        {"construct": "Wildtype", "category": "assay"},
        {"composition": "single_accession", "endpoint": "inhibition_assays"},
    ],
)
def test_incompatible_filters_do_not_recommend_source_requests(filters):
    rows = protein().ligand_profile_table(**filters)
    why = rows.explain()
    assert not rows and why["filter_conflict"]
    assert why["reason"] == "no_match" and why["filters"] == filters
    assert why["next_steps"] == [] and why["suggestions"] == {}


def test_one_retained_target_cannot_hide_another_missing_from_replay():
    c = protein().enrich(chembl={}, chembl_client=chembl.FixtureChEMBLClient(DATA))
    original = c.get(binding_affinities=True, output="both")
    assert original.status == "known"
    c.quality["enrichments"].append(
        {
            "source": "ChEMBL",
            "target": "CHEMBL987654321",
            "status": "not_queried",
            "reason": "not_archived",
        }
    )
    answer = c.get(binding_affinities=True, output="both")
    assert answer.status == "partial"
    assert answer.value == original.value
    (gap,) = answer.explain()["request_gaps"]
    assert gap["source"] == "ChEMBL" and gap["target"] == "CHEMBL987654321"
    assert answer.coverage[gap["coverage_index"]]["count"] == 493


def test_explanations_preserve_repeated_cells_and_unavailable_inputs():
    direct = sab.get(
        "P52270",
        output="both",
        canonical_sequences=True,
        uniprot_client=FixtureUniProtClient(DATA),
    )
    card = protein()
    deck = Deck([card, Card(meta={"entity_type": "peptide"}), card])
    a, other, b = deck.query().get(canonical_sequences=True, output="both")
    assert a.explain() == b.explain() == direct[0].explain()
    assert a.explain()["property"] == "canonical_sequence"
    assert a.explain()["cited_sources"] == ["UniProt"]
    assert other.explain()["status"] == "not_applicable"
    assert other.explain()["coverage_by_state"] == {}
    assert other.explain()["next_steps"] == []
    assert a.member_indices == (0,) and b.member_indices == (2,)
