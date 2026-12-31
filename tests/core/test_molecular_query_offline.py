import json
import socket
from dataclasses import replace
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, ConnectorError, StorageError
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.core.tile import Tile
from sabueso.tools.db import rcsb, uniprot

DATA = Path("temp_data")
ARCHIVE = DATA / "rcsb_structural_context"
COORDINATES = ARCHIVE / "coordinates/1tcd.bcif.gz"
ASSIGNMENTS = {
    0: {
        "identifier": "uniprot:P52270",
        "source": "Preparation fixture",
        "record": "1TCD-native-input",
        "locator": "entity[0]",
    }
}


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected network access")

    monkeypatch.setattr(socket.socket, "connect", forbidden)


@pytest.fixture
def deck():
    return sab.get_deck(
        "1TCD",
        rcsb_client=rcsb.FixtureRCSBClient(ARCHIVE),
        uniprot_client=uniprot.FixtureUniProtClient(DATA),
    )


@pytest.fixture(scope="module")
def model():
    return pytest.importorskip("molsysmt").convert(str(COORDINATES))


def test_captured_getters_and_binding_equivalence(deck):
    protein = deck.cards[0]
    expected = protein.get(field_path="sequence.primary.value")
    assert len(expected) == 251
    assert protein.get("unknown.path") is None
    assert protein.extract(["sequence.primary.value"]) == {
        "sequence.primary.value": expected
    }
    assert (
        deck.summarize(["sequence.primary.value"])[0]["sequence.primary.value"]
        == expected
    )
    assert protein.get(canonical_sequence=True) == expected
    assert deck.proteins.canonical_sequences() == [expected]
    assert deck.get(canonical_sequence=True) == [expected, None]
    assert deck.get(card_type="protein", canonical_sequence=True) == [expected]
    assert sab.query(cards=[protein, protein]).get(canonical_sequence=True) == [
        expected,
        expected,
    ]
    assert sab.query(cards=[]).get(canonical_sequence=True) == []
    assert Deck([]).query().proteins.canonical_sequences() == []
    assert sab.query(protein).get(canonical_sequence=True) == expected
    answer = protein.get(canonical_sequence=True, output="both")
    assert answer.value == expected
    assert answer.sources == protein.get(canonical_sequence=True, output="source")
    assert [(s.name, s.record_id, s.revision) for s in answer.sources] == [
        ("UniProt", "P52270", 1)
    ]
    assert answer.sources[0].capture_ref == protein.pinned_ref()
    assert deck.query().get(canonical_sequence=True, sequence_changes=True) == {
        "canonical_sequence": [expected, None],
        "sequence_changes": [[], None],
    }
    assert deck.proteins.sequence_changes(output="both")[0].status == "not_stated"
    reading = deck.query()
    deck.exclude(deck.cards[1].id, "Remove water after capturing the query")
    assert reading.get(canonical_sequence=True) == [expected, None]


def test_invalid_request_and_legacy_arguments(deck):
    with pytest.raises(ArgumentError):
        deck.get(canonical_sequence=1)
    with pytest.raises(ArgumentError):
        deck.get(canonical_sequence=False)
    with pytest.raises(ArgumentError):
        deck.get(unregistered=True)
    with pytest.raises(ArgumentError):
        deck.get(canonical_sequence=True, output="full")
    with pytest.raises(ArgumentError):
        deck.get(canonical_sequence=True, return_indices=True)
    with pytest.raises(ArgumentError):
        deck.cards[0].get("sequence.primary", canonical_sequence=True)
    with pytest.raises(ArgumentError):
        deck.tile().get(canonical_sequence=True)
    with pytest.raises(ArgumentError):
        sab.ambiguity_deck(True)
    assert sab.KnowledgeQuery(subject="P52270").subject == "uniprot:P52270"


def test_property_census_matches_types_and_generated_reference(deck):
    import yaml

    from sabueso.core.card import CARD_SCHEMA_VERSION
    from sabueso.core.tile import KINDS
    from tools.property_census import PAGE, render_page

    census = sab.list_properties()
    schema = yaml.safe_load(
        Path(f"schemas/card_schema_{CARD_SCHEMA_VERSION}.yaml").read_text()
    )
    enum = schema["card_base"]["meta"]["entity_type"]["value"]
    assert set(enum.removeprefix("enum[").removesuffix("]").split(", ")) == set(
        census["cards"]
    )
    assert set(KINDS.values()) == set(census["tiles"])
    assert census == {
        "cards": {
            "protein": (
                "canonical_sequence",
                "supplied_sequence",
                "annotated_binding_sites",
                "annotated_active_sites",
                "sequence_changes",
                "name",
                "organism",
                "taxon_id",
                "pdb_entries",
                "uniprot_accession",
                "refseq_accession",
                "q_biolip_sites",
                "road_sites",
                "reaction_participants",
                "reaction_ligand_links",
                "enzyme_kinetics",
                "enzyme_modulators",
                "regulatory_relations",
                "activity_regulators",
                "activity_regulation",
                "catalytic_activity",
                "ligand_effects",
                "inhibitors",
                "activators",
                "binding_sites",
                "reported_sites",
                "reported_ligands",
                "ligand_profiles",
                "ligand_site_links",
                "ligand_measurements",
                "binding_affinities",
                "mutation_effects",
                "site_mutations",
                "interface_mutations",
                "kinetic_participants",
                "variant_references",
                "site_effects",
                "catalytic_comparisons",
                "enzyme_activity",
                "functional_effects",
                "subcellular_locations",
                "isoforms",
                "oligomeric_state",
                "biological_assemblies",
                "deposited_ligand_measurements",
                "interfaces",
            ),
            "small_molecule": (
                "solubility",
                "name",
                "molecular_formula",
                "inchikey",
                "isomeric_smiles",
                "molecular_weight",
                "tpsa",
                "hydrogen_bond_donors",
                "hydrogen_bond_acceptors",
                "logp",
                "pubchem_cid",
                "inchi",
                "connectivity_smiles",
                "rotatable_bonds",
                "logd",
                "partition_coefficients",
                "pka",
                "intrinsic_solubility",
                "chemical_stability",
                "kinetic_solubility",
                "microsomal_clearance",
                "caco2_permeability",
                "caco2_efflux_ratio",
                "fraction_unbound",
                "molar_solubility",
                "tested_targets",
                "chembl_id",
                "aromatic_rings",
                "chebi_id",
                "chemical_classes",
                "chemical_roles",
            ),
            "peptide": ("entity_declaration", "observed_sequences"),
            "molecular_entity": ("entity_declaration", "component_id"),
        },
        "tiles": {
            "pdb_entry": (
                "resolution",
                "experimental_methods",
                "deposition_date",
                "primary_citation",
                "assembly_refs",
                "biological_assemblies",
                "deposited_ligand_measurements",
            ),
            "pdb_assembly": (
                "assembly_details",
                "assembly_generators",
                "assembly_operators",
                "interfaces",
                "pisa_summary",
            ),
            "interface": (
                "interface_context",
                "interface_participants",
                "interface_area",
                "contact_counts",
                "contacts",
                "residue_surfaces",
                "buried_residues",
            ),
            "prediction_confidence": ("global_confidence",),
            "disease": ("name", "definition", "synonyms", "equivalent_ids"),
            "publication": ("title", "journal", "publication_year"),
            "assay": ("assay_organism", "assay_confidence_score"),
            "clinical_study": (
                "title",
                "study_status",
                "study_conditions",
                "study_phases",
                "study_enrollment",
            ),
        },
    }
    protein = census["cards"]["protein"]
    assert sab.list_properties(card_type="protein") == protein
    assert deck.cards[0].list_properties() == protein
    assert deck.cards[0].query().list_properties() == protein
    assert deck.list_properties(card_type="protein") == protein
    assert deck.proteins.list_properties() == protein
    assert deck.query(card_type="protein").list_properties() == protein
    assert Deck([]).query().proteins.list_properties() == protein
    assert deck.proteins.list_properties(include_aliases=True) == (
        "canonical_sequence",
        "canonical_sequences",
        *protein[1:],
    )
    assert (
        deck.list_properties()
        == Deck([]).list_properties()
        == (
            *protein[:5],
            "solubility",
            "entity_declaration",
            "observed_sequences",
            "component_id",
            *protein[5:9],
            *census["cards"]["small_molecule"][2:6],
            *protein[9 : protein.index("oligomeric_state")],
            *census["cards"]["small_molecule"][6:],
            *protein[protein.index("oligomeric_state") :],
        )
    )
    assert deck.tile().list_properties() == sab.list_properties(tile_type="pdb_entry")
    assert sab.query(tiles=[]).list_properties() == (
        *census["tiles"]["pdb_entry"][:2],
        *census["tiles"]["publication"],
        *census["tiles"]["disease"][:2],
        *census["tiles"]["pdb_assembly"][:3],
        *census["tiles"]["prediction_confidence"],
        *census["tiles"]["assay"],
        "study_status",
        "study_conditions",
        *census["tiles"]["pdb_entry"][2:5],
        *census["tiles"]["disease"][2:],
        *census["tiles"]["clinical_study"][3:],
        *census["tiles"]["pdb_entry"][5:],
        "interfaces",
        "pisa_summary",
        *census["tiles"]["interface"],
    )
    assert Card(meta={"entity_type": "disease"}).list_properties() == ()
    assert Card().query().list_properties() == ()
    page = PAGE.read_text()
    assert render_page(page) == page


@pytest.mark.parametrize("skip_digestion", [False, True])
def test_scoped_getter_names_and_aliases(deck, skip_digestion):
    protein = deck.cards[0]
    flags = dict(canonical_sequences=True, sequence_changes=True)
    expected = deck.get(canonical_sequence=True, sequence_changes=True, output="both")
    assert deck.get(**flags, output="both", skip_digestion=skip_digestion) == expected
    assert (
        deck.query(skip_digestion=skip_digestion).get(**flags, output="both")
        == expected
    )
    assert protein.get(canonical_sequences=True) == protein.get(
        "sequence.primary.value"
    )
    for get in (deck.get, deck.query().get):
        for flags in (
            dict(canonical_sequence=True, canonical_sequences=True),
            dict(canonical_sequences=False, canonical_sequence=True),
        ):
            with pytest.raises(ArgumentError, match="one spelling"):
                get(**flags)
        with pytest.raises(ArgumentError, match="canonical, isoform or observed"):
            get(sequence=True)
        with pytest.raises(
            ArgumentError, match="Suggested spelling.*canonical_sequence"
        ):
            get(canonical_sequenc=True)
    for lookup in (
        sab.list_properties,
        Deck([]).list_properties,
        Deck([]).query,
        lambda **opts: Deck([]).get(canonical_sequence=True, **opts),
    ):
        with pytest.raises(ArgumentError, match="protien.*protein"):
            lookup(card_type="protien")
    with pytest.raises(ArgumentError, match="pdb_enrty.*pdb_entry"):
        sab.list_properties(tile_type="pdb_enrty")
    with pytest.raises(ArgumentError, match="either"):
        sab.list_properties(card_type="protein", tile_type="pdb_entry")
    with pytest.raises(ArgumentError, match="supplied Card"):
        protein.get(card_type="small_molecule", solubility=True)
    with pytest.raises(ArgumentError, match="solubility"):
        protein.get(canonical_sequence=True, solubility=False)
    assert deck.get(card_type="small_molecule", solubility=True) == []
    assert Deck([]).get(canonical_sequences=True) == []
    assert (
        Card(meta={"entity_type": "protein"})
        .get(canonical_sequence=True, output="both")
        .status
        == "unknown_coverage"
    )


def test_property_shortcuts_are_single_property(deck):
    for family in (deck.proteins, deck.query().proteins):
        for flags in (
            dict(canonical_sequence=False, sequence_changes=True),
            dict(sequence_changes=True),
            dict(canonical_sequences=True),
        ):
            with pytest.raises(ArgumentError, match="shortcut accepts"):
                family.canonical_sequences(**flags)
    for getter in (
        "canonical_sequences",
        "annotated_binding_sites",
        "annotated_active_sites",
        "sequence_changes",
    ):
        for output in ("value", "source", "both"):
            assert getattr(deck.proteins, getter)(output=output) == getattr(
                deck.query().proteins, getter
            )(output=output)


def test_active_site_roles_stay_separate_from_binding_and_changes(deck, model):
    card = deck.cards[0]
    report = card.get(
        annotated_binding_sites=True,
        annotated_active_sites=True,
        sequence_changes=True,
        output="both",
    )
    active = report["annotated_active_sites"]
    assert [
        (row["positions"], row["annotation"]["description"]) for row in active.value
    ] == [([96], "Electrophile"), ([168], "Proton acceptor")]
    assert all(row["kind"] == "active_site" for row in active.value)
    assert [(s.record_id, s.item_indices) for s in active.sources] == [
        ("P52270", (0,)),
        ("P52270", (1,)),
    ]
    sites = report["annotated_binding_sites"].value
    assert [row["positions"] for row in sites] == [[12], [14]]
    assert all(row["annotation"]["ligand"] == {"name": "substrate"} for row in sites)
    assert report["sequence_changes"].status == "not_stated"
    assert deck.proteins.annotated_active_sites() == [active.value]
    copies = deck.proteins.annotated_active_sites(molecular_system=model)
    assert [
        [row["placements"][0]["group_index"] for row in rows] for rows in copies
    ] == [[92, 164], [341, 413]]


def test_methods_remain_on_the_entry_tile(deck, monkeypatch):
    from sabueso.tools.db.europepmc import FixtureEuropePMCClient

    entry = deck.tile()
    publication = sab.get_tile(
        "pubmed:18585495", europepmc_client=FixtureEuropePMCClient(DATA)
    )
    reopened = Tile.from_dict(entry.to_dict())
    result = reopened.get(experimental_methods=True, output="both")
    assert result.value == ["X-RAY DIFFRACTION"]
    assert result.sources == entry.get(experimental_methods=True, output="source")
    assert result == entry.query().get(experimental_methods=True, output="both")
    (citation,) = result.sources
    assert (
        citation.name,
        citation.record_id,
        citation.locator,
        citation.capture_ref,
    ) == ("RCSB PDB", "1TCD", ["exptl"], entry.pinned_ref())
    answers = sab.query(tiles=[publication, entry, entry]).get(
        experimental_methods=True, output="both"
    )
    assert answers[0].status == "not_applicable"
    assert [answer.value for answer in answers] == [None, result.value, result.value]
    with pytest.raises(ArgumentError, match="experimental_methods"):
        publication.get(experimental_methods=True)
    with pytest.raises(ArgumentError, match="experimental_methods"):
        deck.get(experimental_methods=True)

    def forbidden(*args, **kwargs):
        pytest.fail("Invalid request reached source acquisition")

    monkeypatch.setattr(rcsb, "explore_entry", forbidden)
    captured = entry.to_dict()
    captured["fields"].pop("resolution")
    captured["fields"].pop("methods")
    missing = Tile(captured)
    query = missing.query(source_policy="acquire_missing")
    assert query.list_properties() == entry.list_properties()
    with pytest.raises(ArgumentError):
        query.get(resolution=True, canonical_sequence=True)
    assert (
        query.get(experimental_methods=True, output="both").status == "unknown_coverage"
    )


def test_one_property_can_serve_two_types(deck, monkeypatch):
    from sabueso.core.molecular_properties import (
        PROPERTIES,
        Property,
        PropertyAnswer,
        _citations,
    )
    from sabueso.core.source_assertion_store import assertion_value

    entry = deck.tile()
    assembly = entry.assembly("1")

    def read_first_statement(tile, pin, *, cite):
        assertion = tile.source_assertions[0]
        key = assertion["id"]
        citations = _citations({key: assertion}, {key: None}, pin) if cite else []
        return PropertyAnswer(assertion_value(assertion), citations, "known")

    monkeypatch.setitem(
        PROPERTIES,
        "first_statement",
        Property(
            read_first_statement,
            "The first retained statement for this test.",
            tile_types=("pdb_entry", "pdb_assembly"),
        ),
    )
    assert assembly.list_properties()[-1] == "first_statement"
    query = sab.query(tiles=[entry, assembly])
    assert query.list_properties().count("first_statement") == 1
    for tile, answer in zip(
        (entry, assembly), query.get(first_statement=True, output="both"), strict=True
    ):
        assert tile.get(first_statement=True) == answer.value
        assert answer.sources[0].assertion_id == tile.source_assertions[0]["id"]
        assert answer.sources[0].capture_ref == tile.pinned_ref()


def test_publication_properties_read_both_capture_formats(deck):
    from sabueso.tools.db import chembl, europepmc

    client = europepmc.FixtureEuropePMCClient(DATA)
    article = sab.get_tile("pubmed:18585495", europepmc_client=client)
    captured = chembl.get_target_assay_records(
        "CHEMBL5834", client=chembl.FixtureChEMBLClient(DATA)
    )
    paper = sab.get_tile("pubmed:35189560", source_result=captured)
    flags = dict(title=True, journal=True, publication_year=True)
    results = [
        (
            article,
            "Europe PMC",
            ["articles", 0],
            {"title": "title", "journal": "journalInfo", "publication_year": "pubYear"},
            "American heart journal",
            2008,
        ),
        (
            paper,
            "ChEMBL",
            ["documents", "CHEMBL5137001"],
            {"title": "title", "journal": "journal", "publication_year": "year"},
            "Bioorg Med Chem",
            2022,
        ),
    ]
    for tile, provider, path, fields, journal, year in results:
        reopened = Tile.from_dict(tile.to_dict())
        detailed = reopened.get(**flags, output="both")
        assert tile.list_properties() == tuple(flags)
        assert detailed == tile.query().get(**flags, output="both")
        expected = {
            "title": tile.fields["title"]["value"],
            "journal": journal,
            "publication_year": year,
        }
        assert tile.get(**flags) == expected
        assert reopened.get(**flags, output="source") == {
            name: answer.sources for name, answer in detailed.items()
        }
        for name, answer in detailed.items():
            assert answer.status == "known"
            assert answer.value == expected[name]
            assert type(answer.value) is type(expected[name])
            (citation,) = answer.sources
            assert citation.name == provider
            assert citation.record_id == tile.subject_ref
            assert citation.locator == [*path, fields[name]]
            assert citation.capture_ref == tile.pinned_ref()
            assert (
                citation.assertion_id
                in tile.fields[fields[name]]["source_assertion_ids"]
            )

    assert sab.query(tiles=[article, deck.tile(), paper, article]).get(
        publication_year=True
    ) == [2008, None, 2022, 2008]
    with pytest.raises(ArgumentError, match="publication_year"):
        deck.tile().get(publication_year=True)


def test_publication_properties_preserve_missing_invalid_and_disagreeing_claims():
    from sabueso.tools.db.europepmc import FixtureEuropePMCClient

    original = sab.get_tile(
        "pubmed:18585495", europepmc_client=FixtureEuropePMCClient(DATA)
    )

    def with_field(document, key, value, subject=None):
        capture = document.to_dict()
        capture.pop("pin")
        claim = make_source_assertion(
            f"publication.{key}",
            value,
            "Europe PMC",
            original.subject_ref,
            "2026-12-07",
            subject_ref=subject or original.subject_ref,
        )
        capture["source_assertions"].append(claim)
        capture["fields"][key] = {"value": value, "source_assertion_ids": [claim["id"]]}
        return Tile(capture)

    capture = original.to_dict()
    capture["fields"].pop("pubYear")
    assert (
        Tile(capture).get(publication_year=True, output="both").status
        == "unknown_coverage"
    )
    invalid = with_field(original, "pubYear", True)
    assert (
        invalid.get(publication_year=True, output="both").reason
        == "unsupported_source_value"
    )
    other_subject = with_field(original, "pubYear", "2008", subject="pubmed:123")
    assert (
        other_subject.get(publication_year=True, output="both").reason
        == "support_not_recorded"
    )
    incomplete = with_field(original, "year", "unreported")
    answer = incomplete.get(publication_year=True, output="both")
    assert (answer.value, answer.status) == (2008, "partial")
    agrees = with_field(original, "year", 2008)
    assert len(agrees.get(publication_year=True, output="source")) == 2
    conflict = with_field(original, "year", 2009)
    answer = conflict.get(publication_year=True, output="both")
    assert (answer.value, answer.status, answer.sources) == (None, "conflicting", [])
    assert [choice.value for choice in answer.alternatives] == [2008, 2009]
    assert all(len(choice.sources) == 1 for choice in answer.alternatives)


def test_molecular_entity_declaration_on_deck_and_reopened_card(deck):
    card = Card.from_dict(deck.cards[1].to_dict())
    declaration = card.get(entity_declaration=True, output="both")
    assert declaration.value["kind"] == "water"
    assert declaration.value["entity_id"] == "2"
    assert [instance["asym_id"] for instance in declaration.value["instances"]] == [
        "C",
        "D",
    ]
    code = card.query().get(component_id=True, output="both")
    assert code.value == "HOH"
    assert code.sources == declaration.sources
    (citation,) = code.sources
    assert citation.name == "RCSB PDB"
    assert citation.locator == [
        {"representation": "pdbml_header", "category": "entity", "id": "2"}
    ]
    assert citation.capture_ref == card.pinned_ref()
    assert deck.get(component_id=True) == [None, "HOH"]
    assert (
        Card(meta={"entity_type": "molecular_entity"})
        .get(entity_declaration=True, output="both")
        .status
        == "unknown_coverage"
    )


def test_peptide_declarations_follow_verified_native_binding():
    msm = pytest.importorskip("molsysmt")
    system = msm.convert("amino_acids_1:ACD")
    deck = sab.get_deck(system)
    (card,) = deck.cards
    assert card.meta["entity_type"] == "peptide"
    answer = card.get(observed_sequences=True, output="both")
    assert answer.value == [
        {
            "chain_index": 0,
            "asym_id": "A",
            "sequence": "ACD",
            "rule": "molsysmt_ordered_chain_groups@1",
        }
    ]
    (citation,) = answer.sources
    assert citation.name == "Molecular input"
    assert citation.capture_ref == card.pinned_ref()
    assert citation.locator == [
        {"representation": "molsys_topology", "entity_index": 0}
    ]
    assert Card.from_dict(card.to_dict()).get(observed_sequences=True) == answer.value
    assert card.get(entity_declaration=True)["kind"] == "peptide"
    indices, (bound,) = deck.query(molecular_system=system, card_type="peptide").get(
        observed_sequences=True, output="both", return_indices=True
    )
    assert indices == [0]
    assert bound.value == answer.value
    assert bound.binding["same_native_input"] is True
    assert deck.get(
        molecular_system=msm.convert("amino_acids_1:ACD"), observed_sequences=True
    ) == [None]
    with pytest.raises(ArgumentError, match="canonical_sequence"):
        card.get(canonical_sequence=True)

    assertion = card.source_assertion_store.find_by_field(
        "molecular_entity.declaration"
    )[0]
    declaration = {
        **assertion["asserted_value"],
        "instances": [
            *assertion["asserted_value"]["instances"],
            {"chain_index": 1, "sequence_projection": {"status": "unavailable"}},
        ],
    }
    partial_claim = make_source_assertion(
        assertion["field_path"],
        declaration,
        "Molecular input",
        assertion["source"]["record_id"],
        "supplied",
        subject_ref=assertion["subject_ref"],
    )
    partial = Card(meta=card.meta, source_assertion_store=[partial_claim])
    result = partial.get(observed_sequences=True, output="both")
    assert (result.value, result.status, result.reason) == (
        answer.value,
        "partial",
        "sequence_projection_unavailable",
    )


def test_populated_tile_censuses_preserve_source_fields(deck):
    from sabueso.tools.db import chembl, clinicaltrials, mondo

    assembly = deck.tile().assembly("1")
    disease = sab.get_tile("ORPHA:868", mondo_client=mondo.FixtureMONDOClient(DATA))
    captured = chembl.get_target_assay_records(
        "CHEMBL5834", client=chembl.FixtureChEMBLClient(DATA)
    )
    assay = sab.get_tile("chembl_assay:CHEMBL5138431", source_result=captured)
    publication = sab.get_tile("pubmed:35189560", source_result=captured)
    study = sab.get_tile(
        "NCT00123916",
        clinicaltrials_client=clinicaltrials.FixtureClinicalTrialsClient(DATA),
    )
    fixtures = (
        (
            assembly,
            "RCSB PDB",
            {
                "assembly_details": "declaration",
                "assembly_generators": "declaration",
                "assembly_operators": "declaration",
            },
        ),
        (
            disease,
            "MONDO",
            {
                "name": "names.canonical_name",
                "definition": "annotations.definition",
                "synonyms": "names.synonyms",
                "equivalent_ids": "identifiers.equivalent_ids",
            },
        ),
        (
            assay,
            "ChEMBL",
            {
                "assay_organism": "assay_organism",
                "assay_confidence_score": "confidence_score",
            },
        ),
        (
            study,
            "ClinicalTrials.gov",
            {
                "title": "protocolSection",
                "study_status": "protocolSection",
                "study_conditions": "protocolSection",
                "study_phases": "protocolSection",
                "study_enrollment": "protocolSection",
            },
        ),
    )
    for tile, provider, fields in fixtures:
        reopened = Tile.from_dict(tile.to_dict())
        additional = (
            ("interfaces", "pisa_summary") if reopened.kind == "pdb_assembly" else ()
        )
        assert reopened.list_properties() == (*fields, *additional)
        for name, raw_field in fields.items():
            flags = {name: True}
            direct = reopened.get(**flags, output="both")
            assert direct == reopened.query().get(**flags, output="both")
            assert direct.status == "known"
            (source,) = direct.sources
            assert source.capture_ref == reopened.pinned_ref()
            assert source.name == provider
            assert source.assertion_id in tile.fields[raw_field]["source_assertion_ids"]

    assert assembly.get(assembly_details=True)["oligomeric_count"] == 2
    assert assembly.get(assembly_generators=True)[0]["asym_id_list"] == [
        "A",
        "B",
        "C",
        "D",
    ]
    assert assembly.get(assembly_operators=True)[0]["symmetry_operation"] == "x,y,z"
    assert disease.get(name=True) == "triosephosphate isomerase deficiency"
    assert disease.get(definition=True)["references"] == ["Orphanet:868"]
    assert assay.get(assay_organism=True, assay_confidence_score=True) == {
        "assay_organism": "Trypanosoma cruzi",
        "assay_confidence_score": 9,
    }
    assert study.get(study_status=True) == "COMPLETED"
    assert study.get(study_conditions=True) == [
        "Chagas Disease",
        "Trypanosomiasis",
        "Heart Disease",
    ]
    study_title = study.fields["protocolSection"]["value"]["identificationModule"][
        "briefTitle"
    ]
    query = sab.query(tiles=[publication, assembly, study])
    assert query.list_properties().count("title") == 1
    assert query.get(title=True) == [publication.get(title=True), None, study_title]


def test_disease_synonym_scope_and_equivalences():
    from sabueso.tools.db.mondo import FixtureMONDOClient

    disease = sab.get_tile("ORPHA:868", mondo_client=FixtureMONDOClient(DATA))
    flags = dict(synonyms=True, equivalent_ids=True)
    answer = disease.get(**flags, output="both")
    assert {"name": "TPI deficiency", "kind": "related_synonym"} in answer[
        "synonyms"
    ].value
    assert "Orphanet:868" in answer["equivalent_ids"].value
    related_ids = disease.fields["identifiers.related_ids"]["value"]
    assert related_ids and set(related_ids).isdisjoint(answer["equivalent_ids"].value)
    assert disease.get(**flags, output="source") == {
        name: response.sources for name, response in answer.items()
    }
    assert sab.query(tiles=[disease, disease]).get(equivalent_ids=True) == [
        answer["equivalent_ids"].value,
        answer["equivalent_ids"].value,
    ]
    assert all(
        citation.name == "MONDO" and citation.record_id == "MONDO:0014221"
        for response in answer.values()
        for citation in response.sources
    )


def test_clinical_enrollment_preserves_registry_count_type_and_scope():
    from sabueso.tools.db.clinicaltrials import FixtureClinicalTrialsClient

    study = sab.get_tile(
        "NCT00123916", clinicaltrials_client=FixtureClinicalTrialsClient(DATA)
    )
    answer = study.get(study_phases=True, study_enrollment=True, output="both")
    assert answer["study_phases"].value == ["PHASE3"]
    assert answer["study_enrollment"].value == {"count": 2854, "type": "ACTUAL"}
    assert answer["study_enrollment"].sources == answer["study_phases"].sources
    (source,) = answer["study_enrollment"].sources
    assert source.locator == ["studies", "NCT00123916", "protocolSection"]

    def reading(enrollment, *, nct_id="NCT00123916"):
        document = study.to_dict()
        protocol = document["fields"]["protocolSection"]["value"]
        protocol["identificationModule"]["nctId"] = nct_id
        protocol["designModule"]["enrollmentInfo"] = enrollment
        claim = make_source_assertion(
            "clinical_study.protocolSection",
            protocol,
            "ClinicalTrials.gov",
            study.subject_ref,
            "fixture",
            subject_ref=study.subject_ref,
        )
        document["source_assertions"].append(claim)
        document["fields"]["protocolSection"]["source_assertion_ids"] = [claim["id"]]
        return Tile(document).get(study_enrollment=True, output="both")

    assert reading({"count": 0, "type": "ESTIMATED"}).value == {
        "count": 0,
        "type": "ESTIMATED",
    }
    partial = reading({"count": 12})
    assert (partial.value, partial.status) == ({"count": 12, "type": None}, "partial")
    assert partial.sources
    assert reading({}).status == "unknown_coverage"
    assert reading({"count": True}).status == "unavailable"
    foreign = reading({"count": 2854, "type": "ACTUAL"}, nct_id="NCT99999999")
    assert (foreign.value, foreign.status, foreign.sources) == (None, "unavailable", [])


def test_selected_support_and_conflicting_assertions(deck):
    protein = deck.cards[0]
    path = "sequence.primary"
    original = protein.get(path)["value"]
    node = protein.get(path)
    first = node["source_assertion_ids"][0]
    second = protein.source_assertion_store.add(
        make_source_assertion(
            path,
            original,
            "Reference fixture",
            "01",
            "2026-12-07",
            subject_ref="uniprot:P52270",
        )
    )
    node["source_assertion_ids"].append(second)
    assert [
        s.assertion_id for s in protein.get(canonical_sequence=True, output="source")
    ] == [first, second]
    conflict = protein.source_assertion_store.add(
        make_source_assertion(
            path,
            "MASK",
            "Reference fixture",
            "02",
            "2026-12-07",
            subject_ref="uniprot:P52270",
        )
    )
    protein.quality["conflicts"] = [
        {
            "field": path,
            "values": [original, "MASK"],
            "source_assertion_ids": [[first, second], [conflict]],
        }
    ]
    answer = protein.get(canonical_sequence=True, output="both")
    assert (
        answer.status == "conflicting" and answer.value is None and answer.sources == []
    )
    assert [x.value for x in answer.alternatives] == [original, "MASK"]
    assert protein.get("sequence.primary.value") == original

    legacy = Card(
        meta={"entity_type": "protein"},
        sections={"sequence": {"primary": {"value": "MASK"}}},
    )
    answer = legacy.get(canonical_sequence=True, output="both")
    assert answer.reason == "support_not_recorded"
    assert legacy.get("sequence.primary.value") == "MASK"
    legacy.get(path)["source_assertion_ids"] = ["dangling"]
    with pytest.raises(StorageError):
        legacy.get(canonical_sequence=True)


def test_protein_identity_and_deposited_entry_references(deck, model):
    from sabueso.core.relationship_store import make_relationship

    protein = deck.cards[0]
    flags = dict(name=True, organism=True, taxon_id=True, pdb_entries=True)
    expected = {
        "name": "Triosephosphate isomerase, glycosomal",
        "organism": "Trypanosoma cruzi",
        "taxon_id": 5693,
        "pdb_entries": [item["entry_ref"] for item in protein.pdb_entries()],
    }
    assert protein.get(**flags) == expected
    assert "pdb:1TCD" in expected["pdb_entries"] and len(expected["pdb_entries"]) == 7
    assert deck.get(**flags) == {key: [value, None] for key, value in expected.items()}
    assert protein.query().get(**flags, output="both") == protein.get(
        **flags, output="both"
    )
    indices, values = deck.get(
        **flags,
        molecular_system=model,
        entity_assignments=ASSIGNMENTS,
        selection=[1, 2, 0, 1],
        return_indices=True,
    )
    assert indices == [1, 2, 0, 1]
    assert values == {
        key: [value, None, value, value] for key, value in expected.items()
    }
    answer = protein.get(pdb_entries=True, output="both")
    idx = answer.value.index("pdb:1TCD")
    assert {cite.name for cite in answer.sources if idx in cite.item_indices} == {
        "UniProt",
        "RCSB PDB",
    }
    assert len({i for cite in answer.sources for i in cite.item_indices}) == 7
    assert all(c.capture_ref == protein.pinned_ref() for c in answer.sources)

    forged = Card.from_dict(protein.to_dict())
    forged.relationship_store.add(
        make_relationship(
            "uniprot:P52270",
            "has_structure",
            "pdb:9ZZZ",
            {},
            [answer.sources[0].assertion_id],
        )
    )
    partial = forged.get(pdb_entries=True, output="both")
    assert partial.value == expected["pdb_entries"]
    assert partial.status == "partial"


def test_compound_identity_keeps_native_representations_and_mass_precision():
    import pyunitwizard as puw

    from sabueso.tools.db import chembl, pdb_ccd, pubchem, unichem

    compound, _ = sab.resolve(
        "pubchem:3717450",
        pubchem_client=pubchem.FixturePubChemClient(DATA),
        unichem=False,
    )
    flags = dict(
        name=True,
        molecular_formula=True,
        inchikey=True,
        isomeric_smiles=True,
        molecular_weight=True,
    )
    readings = compound.get(**flags, output="both")
    assert readings["name"].status == "unknown_coverage"
    assert readings["molecular_formula"].value == "C46H56N4O10"
    assert readings["inchikey"].value == "OGWKCGZFUXNPDA-UHFFFAOYSA-N"
    assert readings["isomeric_smiles"].value == compound.get("identifiers.smiles.value")
    assert puw.get_value(readings["molecular_weight"].value, to_unit="dalton") == 825.0
    sources = compound.query().get(**flags, output="source")
    assert sources == {name: answer.sources for name, answer in readings.items()}
    (smiles_citation,) = sources["isomeric_smiles"]
    assert (
        compound.source_assertion_store.get(smiles_citation.assertion_id)["field_path"]
        == "identifiers.smiles"
    )

    stereospecific, _ = sab.resolve(
        "pubchem:5978",
        pubchem_client=pubchem.FixturePubChemClient(DATA),
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        ccd_client=pdb_ccd.FixtureCCDClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
    )
    assert stereospecific.get(name=True) == "VINCRISTINE"
    answer = stereospecific.get(molecular_weight=True, output="both")
    assert puw.get_value(answer.value, to_unit="dalton") == pytest.approx(824.97)
    assert {citation.name for citation in answer.sources} == {"ChEMBL", "PubChem"}
    assert all(
        citation.capture_ref == stereospecific.pinned_ref()
        for citation in answer.sources
    )
    assert "@" in stereospecific.get(isomeric_smiles=True)


def test_pdb_entry_reference_fields_keep_their_capture(deck, monkeypatch):
    entry = deck.tile()
    flags = dict(deposition_date=True, primary_citation=True, assembly_refs=True)
    reopened = Tile.from_dict(entry.to_dict())
    result = reopened.get(**flags, output="both")
    assert result == reopened.query().get(**flags, output="both")
    assert result["deposition_date"].value == "1998-01-29"
    assert result["primary_citation"].value["pdbx_database_id_PubMed"] == 9761683
    assert result["assembly_refs"].value == ["pdb_assembly:1TCD:1"]
    for key, path in (
        ("deposition_date", "rcsb_accession_info"),
        ("primary_citation", "rcsb_primary_citation"),
        ("assembly_refs", "assemblies"),
    ):
        (citation,) = result[key].sources
        assert citation.locator == [path]
        assert citation.capture_ref == entry.pinned_ref()

    def forbidden(*args, **kwargs):
        pytest.fail("An entry reference should not open another Tile or source")

    monkeypatch.setattr(Tile, "assembly", forbidden)
    monkeypatch.setattr(rcsb, "explore_entry", forbidden)
    assert reopened.get(assembly_refs=True) == result["assembly_refs"].value
    assert "pdb:1TCD" in deck.cards[0].get(pdb_entries=True)


def test_protein_function_and_isoforms_keep_item_sources(deck, model):
    protein = deck.cards[0]
    flags = dict(
        uniprot_accession=True,
        catalytic_activity=True,
        subcellular_locations=True,
        isoforms=True,
    )
    expected = protein.get(**flags)
    assert expected["uniprot_accession"] == "P52270"
    assert expected["catalytic_activity"][0]["rhea_id"] == "RHEA:18585"
    assert expected["catalytic_activity"][0]["ec_number"] == "5.3.1.1"
    assert expected["subcellular_locations"] == [{"location": "Glycosome"}]
    missing = protein.get(isoforms=True, output="both")
    assert (missing.value, missing.sources, missing.status) == ([], [], "not_stated")
    indices, values = deck.query(
        molecular_system=model, selection=[1, 2, 0, 1], entity_assignments=ASSIGNMENTS
    ).get(**flags, return_indices=True)
    assert indices == [1, 2, 0, 1]
    assert values == {
        name: [value, None, value, value] for name, value in expected.items()
    }

    human, _ = sab.resolve(
        "P60174",
        resolver=sab.resolver.EntityResolver(uniprot.FixtureUniProtClient(DATA)),
    )
    reopened = Card.from_dict(human.to_dict())
    result = reopened.get(**flags, output="both")
    assert result == reopened.query().get(**flags, output="both")
    assert [
        (item["isoform_id"], item["sequence_status"])
        for item in result["isoforms"].value
    ] == [
        ("P60174-1", "Displayed"),
        ("P60174-3", "Described"),
        ("P60174-4", "Described"),
    ]
    for name in ("isoforms", "catalytic_activity", "subcellular_locations"):
        answer = result[name]
        assert answer.status == "known"
        assert [
            (cite.name, cite.record_id, cite.item_indices) for cite in answer.sources
        ] == [("UniProt", "P60174", (i,)) for i in range(len(answer.value))]
        assert all(cite.capture_ref == reopened.pinned_ref() for cite in answer.sources)
    # A literal item can still be inspected when no retained claim supports it.
    reopened.get("annotations.isoforms.value").append({"isoform_id": "P60174-99"})
    partial = reopened.get(isoforms=True, output="both")
    assert partial.status == "partial"
    assert partial.value == result["isoforms"].value
    assert reopened.get("annotations.isoforms.value")[-1]["isoform_id"] == "P60174-99"


def test_descriptors_preserve_pywizard_quantities_and_logp_methods(deck):
    import pyunitwizard as puw

    from sabueso.tools.db import chembl, pdb_ccd, pubchem, unichem

    compound, _ = sab.resolve(
        "pubchem:5978",
        pubchem_client=pubchem.FixturePubChemClient(DATA),
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        ccd_client=pdb_ccd.FixtureCCDClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
    )
    reopened = Card.from_dict(compound.to_dict())
    flags = dict(
        tpsa=True, hydrogen_bond_donors=True, hydrogen_bond_acceptors=True, logp=True
    )
    result = reopened.get(**flags, output="both")
    direct = reopened.get(**flags)
    assert result == reopened.query().get(**flags, output="both")
    assert direct == {name: answer.value for name, answer in result.items()}
    assert reopened.get(**flags, output="source") == {
        name: answer.sources for name, answer in result.items()
    }
    assert puw.get_value(direct["tpsa"], to_unit="angstrom ** 2") == pytest.approx(
        171.17
    )
    assert puw.get_value(result["tpsa"].value, to_unit="nm ** 2") == pytest.approx(
        1.7117
    )
    assert {cite.name for cite in result["tpsa"].sources} == {"ChEMBL", "PubChem"}
    assert (
        type(direct["hydrogen_bond_donors"]) is int
        and direct["hydrogen_bond_donors"] == 3
    )
    assert (
        type(direct["hydrogen_bond_acceptors"]) is int
        and direct["hydrogen_bond_acceptors"] == 12
    )
    assert result["logp"].status == "known"
    assert result["logp"].value == [
        {"method": "ALogP", "value": 3.52},
        {"method": "XLogP3", "value": 2.8},
    ]
    assert [(cite.name, cite.item_indices) for cite in result["logp"].sources] == [
        ("ChEMBL", (0,)),
        ("PubChem", (1,)),
    ]
    assert all(
        cite.capture_ref == reopened.pinned_ref() for cite in result["logp"].sources
    )
    mixed = Deck([deck.cards[0], reopened, reopened])
    assert mixed.get(logp=True) == [None, direct["logp"], direct["logp"]]

    descriptors = reopened.get(
        chembl_id=True,
        pubchem_cid=True,
        inchi=True,
        connectivity_smiles=True,
        aromatic_rings=True,
        rotatable_bonds=True,
        output="both",
    )
    assert descriptors["chembl_id"].value == "CHEMBL90555"
    assert descriptors["pubchem_cid"].value == "5978"
    assert descriptors["inchi"].value.startswith("InChI=1S/")
    assert {s.name for s in descriptors["inchi"].sources} == {"PubChem", "ChEMBL"}
    assert descriptors["connectivity_smiles"].value != reopened.get(
        isomeric_smiles=True
    )
    assert descriptors["aromatic_rings"].value == 3
    counts = descriptors["rotatable_bonds"]
    assert counts.status == "known"
    assert counts.value == [
        {"method": "chembl:rtb", "value": 8},
        {"method": "pubchem:RotatableBondCount", "value": 10},
    ]
    assert [(s.name, s.item_indices) for s in counts.sources] == [
        ("ChEMBL", (0,)),
        ("PubChem", (1,)),
    ]
    assert mixed.get(rotatable_bonds=True) == [None, counts.value, counts.value]
    path = "properties.physchem.logp"
    store = reopened.source_assertion_store
    first = store.get(result["logp"].sources[0].assertion_id)
    contradictory = make_source_assertion(
        path,
        4.1,
        first["source"]["name"],
        first["source"]["record_id"],
        "2026-12-07",
        subject_ref=first["subject_ref"],
    )
    contradictory["source_metadata"] = {"method": "ALogP"}
    new_id = store.add(contradictory)
    reopened.quality.setdefault("conflicts", []).append(
        {
            "field": path,
            "values": [3.52, 4.1],
            "source_assertion_ids": [[first["id"]], [new_id]],
        }
    )
    conflict = reopened.get(logp=True, output="both")
    assert conflict.status == "conflicting"
    assert conflict.reason == "values_disagree_within_method"
    assert conflict.value == [*direct["logp"], {"method": "ALogP", "value": 4.1}]
    assert conflict.sources[-1].assertion_id == new_id
    assert conflict.sources[-1].item_indices == (2,)


def test_native_selection_repetitions_and_missing_binding(deck, model):
    protein = deck.cards[0]
    expected = protein.get(canonical_sequence=True)
    options = dict(molecular_system=model, return_indices=True)
    indices, values = Deck(deck.cards, meta=deck.meta).proteins.canonical_sequences(
        **options
    )
    assert indices == [0, 1] and values == [None, None]
    indices, values = deck.proteins.canonical_sequences(
        **options, entity_assignments=ASSIGNMENTS, selection=[1, 2, 0, 1]
    )
    assert indices == [1, 0, 1] and values == [expected] * 3
    rs = deck.get(
        **options,
        entity_assignments=ASSIGNMENTS,
        selection=[1, 2, 0, 1],
        card_type="protein",
        canonical_sequence=True,
    )
    assert rs == ([1, 2, 0, 1], [expected, None, expected, expected])
    assert deck.proteins.canonical_sequences(**options, selection=[]) == ([], [])
    assert deck.proteins.canonical_sequences(
        **options,
        entity_assignments=ASSIGNMENTS,
        selection=[0],
    ) == ([0], [expected])
    with pytest.raises(ArgumentError):
        deck.proteins.canonical_sequences(**options, selection=[True])
    distinct_revision = Card.from_dict(protein.to_dict())
    distinct_revision.meta["test_revision"] = "another"
    report = Deck([distinct_revision, protein]).proteins.canonical_sequences(
        **options,
        entity_assignments=ASSIGNMENTS,
        output="both",
    )[1]
    assert [answer.status for answer in report] == ["ambiguous", "ambiguous"]
    report = Deck([protein, protein]).proteins.canonical_sequences(
        **options,
        entity_assignments=ASSIGNMENTS,
        output="both",
    )[1]
    assert [answer.member_indices for answer in report] == [(0, 1), (0, 1)]


def test_protein_identity_and_residue_mapping_are_independent(deck, model):
    # The input supplies a local entity. A separate protein Card supplies
    # a compatible sequence. Neither input alone verifies the deposit.
    scope = dict(molecular_system=model, selection=[1, 0])
    local = sab.get_deck(model)
    bare = local.proteins.site_table(**scope)
    assert not bare and not bare.placements()
    assert "local entity" in bare.explain()["summary"]
    candidate = deck.cards[0].to_deck()
    unresolved = candidate.proteins.site_table(**scope)
    assert not unresolved and "candidates only" in repr(unresolved)
    details = unresolved.explain()["inputs"]
    assert [i["native"]["molecule_index"] for i in details] == [1, 0]
    for entry, count in zip(details, (249, 248), strict=True):
        (hit,) = entry["native"]["sequence_candidates"]
        assert hit["identifier"] == "uniprot:P52270"
        assert hit["observed_length"] == count
        assert entry["status"] == "unassigned"
    details[0]["native"]["sequence_candidates"].clear()
    assert unresolved.explain()["inputs"][0]["native"]["sequence_candidates"]
    missing = candidate.proteins.site_table(**scope, coordinate_source=COORDINATES)
    assert not missing and "PDB entry Tile" in repr(missing)
    assert (
        missing.explain()["inputs"][0]["native"]["coordinate_status"]
        == "missing_entry_tile"
    )

    assigned = candidate.proteins.site_table(
        **scope, entity_assignments=ASSIGNMENTS, site="active"
    )
    assert len(assigned) == 2 and "verified residue map" in repr(assigned)
    assert assigned.explain()["inputs"][0]["native"]["assignments"] == [ASSIGNMENTS[0]]
    assert [p["reference_position"] for p in assigned.placements()] == [96, 168] * 2
    assert all(
        row["status"] == "unmapped"
        and row["group_index"] is None
        and row["label_asym_id"] is None
        and row["source_assertion_ids"]
        for row in assigned.placements()
    )
    conflict = {0: {**ASSIGNMENTS[0], "identifier": "uniprot:P60174"}}
    disputed = deck.proteins.site_table(**scope, entity_assignments=conflict)
    assert not disputed.placements() and "assignments disagree" in repr(disputed)
    assert all(i["status"] == "ambiguous" for i in disputed.explain()["inputs"])
    context = disputed.explain()["inputs"][0]["native"]
    assert context["coordinate_identifier"] == "uniprot:P52270"
    assert context["assignments"] == [conflict[0]]


def test_site_placement_reopens_with_the_original_model(deck, model, tmp_path):
    msm = pytest.importorskip("molsysmt")
    scope = dict(molecular_system=model, site="active")
    rows = deck.proteins.site_table(**scope)
    assert "rows.placements()" in repr(rows)
    points = rows.placements()
    assert [p["group_index"] for p in points] == [92, 164, 341, 413]
    assert [p["residue_label"] for p in points] == ["H96", "E168"] * 2
    assert [p["construct_position"] for p in points] == [94, 166] * 2
    assert [p["label_asym_id"] for p in points] == ["A", "A", "B", "B"]
    check = msm.get(
        model,
        element="group",
        selection=[p["group_index"] for p in points],
        group_name=True,
        molecule_index=True,
        output_type="dictionary",
    )
    assert check["group_name"] == ["HIS", "GLU"] * 2
    assert check["molecule_index"] == [p["molecule_index"] for p in points]
    for p in points:
        assert (
            p["file_sha256"]
            and p["construct_assertion_ids"]
            and p["card_assertion_ids"]
        )
        assert p["tile_ref"] == deck.tile().pinned_ref()
        assert p["protein_ref"] == deck.cards[0].pinned_ref()
    saved = tmp_path / "sites.jsonl"
    deck.to_jsonl(saved)
    reopened = Deck.from_jsonl(saved)
    assert not reopened.proteins.site_table(**scope).placements()
    again = reopened.proteins.site_table(**scope, coordinate_source=COORDINATES)
    assert {p["coordinate_rule"] for p in points} == {
        "pdb_captured_coordinate_correspondence@1"
    }
    assert again.placements() == points
    assert again.placements().explain() == points.explain()
    assert reopened.snapshot_id() == deck.snapshot_id()


def test_per_copy_placement_and_captured_query(deck, model):
    bound = deck.query(molecular_system=model, coordinate_source=COORDINATES)
    ids, values = bound.proteins.canonical_sequences(return_indices=True, output="both")
    assert ids == [0, 1] and all(len(copy.value) == 251 for copy in values)
    assert all(copy.sources[0].record_id == "P52270" for copy in values)
    a, b = bound.proteins.annotated_binding_sites()
    assert [item["placements"][0]["group_index"] for item in a] == [8, 10]
    assert [item["placements"][0]["group_index"] for item in b] == [257, 259]
    a[0]["annotation"].clear()
    assert bound.proteins.annotated_binding_sites()[0][0]["annotation"]
    selected = deck.proteins.annotated_binding_sites(
        molecular_system=model,
        coordinate_source=COORDINATES,
        selection="group_index == 8",
    )
    assert selected[0][0]["placements"][0]["status"] == "placed"
    assert selected[0][1]["placements"][0]["status"] == "outside_selection"

    tile_data = deck.tile().to_dict()
    tile_data.pop("pin")
    tile_data["revision"] = [1, 3, "2024-05-22"]
    request = sab.query(
        cards=[deck.cards[0]],
        tiles=[Tile(tile_data)],
        molecular_system=model,
        coordinate_source=COORDINATES,
        entity_assignments=ASSIGNMENTS,
    )
    assert len(request.proteins.canonical_sequences()[0]) == 251
    assert (
        request.proteins.annotated_binding_sites()[0][0]["placements"][0]["status"]
        == "unmapped"
    )
    assert (
        request.proteins.canonical_sequences(output="both")[0].binding[
            "coordinate_status"
        ]
        == "entry_revision_mismatch"
    )


def test_1tcd_fragment_sites_survive_deck_reopening_and_direct_lookup(
    deck, model, tmp_path
):
    msm = pytest.importorskip("molsysmt")
    # Parent B groups 254–258 correspond to canonical positions 9–13.
    fragment = msm.extract(model, element="group", selection=list(range(254, 259)))
    options = dict(
        molecular_system=fragment, coordinate_source=COORDINATES, output="both"
    )
    saved = tmp_path / "1tcd.jsonl"
    deck.to_jsonl(saved)
    restored = Deck.from_jsonl(saved)
    points = restored.proteins.site_table(
        molecular_system=fragment, coordinate_source=COORDINATES, site="binding"
    ).placements()
    assert [(p["residue_label"], p["status"], p["group_index"]) for p in points] == [
        ("N12", "placed", 3),
        ("K14", "outside_fragment", None),
    ]
    assert all(
        p["parent_molecule_index"] == 1
        and p["molecule_index"] == 0
        and p["label_asym_id"] == "B"
        for p in points
    )
    (expected,) = deck.proteins.annotated_binding_sites(**options)
    (reopened,) = restored.proteins.annotated_binding_sites(**options)
    assert expected == reopened
    (direct,) = sab.get(
        annotated_binding_sites=True,
        **options,
        rcsb_client=rcsb.FixtureRCSBClient(ARCHIVE),
        uniprot_client=uniprot.FixtureUniProtClient(DATA),
    )
    assert expected.value == direct.value
    assert [
        (source.record_id, source.assertion_id, source.item_indices)
        for source in direct.sources
    ] == [
        (source.record_id, source.assertion_id, source.item_indices)
        for source in expected.sources
    ]
    assert expected.subject_ref == restored.cards[0].pinned_ref()
    (unknown,) = deck.proteins.annotated_binding_sites(
        molecular_system=fragment, output="both"
    )
    assert unknown.status == "unassigned" and unknown.value is None
    assembly = deck.cards[0].find_in(
        fragment,
        oligomeric_state="homodimer",
        structure_ref="pdb:1TCD",
        rcsb_client=rcsb.FixtureRCSBClient(ARCHIVE),
        output="both",
    )
    assert assembly.status == "unresolved" and assembly.value == []
    for answer in (direct, reopened):
        coordinate = answer.binding["coordinate"]
        assert coordinate["entry_revision"] == (1, 4, "2024-05-22")
        assert coordinate["tile_ref"] == deck.tile().pinned_ref()
        assert (
            coordinate["file_sha256"]
            == "6f15f9412a97e38ffb01e0aec8ffa6016ac5d1ddf50042e0129583caf65be125"
        )
        assert coordinate["parent_group_range"] == [254, 258]
        assert (coordinate["label_asym_id"], coordinate["parent_molecule_index"]) == (
            "B",
            1,
        )
        assert [source.record_id for source in answer.sources] == ["P52270", "P52270"]
        assert [
            (row["reference_position"], row["status"], row["group_index"])
            for item in answer.value
            for row in item["placements"]
        ] == [
            (12, "placed", 3),
            (14, "outside_fragment", None),
        ]
        assert answer.value[0]["placements"][0]["chain_index"] == 0
    (selected,) = deck.proteins.annotated_binding_sites(
        selection="group_index == 0", **options
    )
    assert [item["placements"][0]["status"] for item in selected.value] == [
        "outside_selection",
        "outside_fragment",
    ]


@pytest.mark.parametrize(
    "change,reason",
    [
        ("translated", "coordinate_positions_mismatch"),
        ("partial_group", "coordinate_atom_scope_mismatch"),
        ("duplicate_id", "coordinate_atom_scope_mismatch"),
        ("discontinuous", "fragment_groups_not_contiguous"),
        ("revision", "entry_revision_mismatch"),
    ],
)
def test_unverified_fragment_preserves_sites_without_placing_them(
    deck, model, change, reason
):
    msm = pytest.importorskip("molsysmt")
    groups = (
        [254, 256, 257, 258] if change == "discontinuous" else list(range(254, 259))
    )
    fragment = msm.extract(model, element="group", selection=groups)
    if change == "translated":
        fragment = msm.structure.translate(
            fragment,
            translation=[1, 0, 0] * msm.pyunitwizard.unit("angstrom"),
            in_place=False,
        )
    elif change == "partial_group":
        fragment = msm.extract(fragment, selection="atom_index > 0")
    elif change == "duplicate_id":
        ids = msm.get(fragment, element="atom", atom_id=True)
        msm.set(fragment, element="atom", selection=[0], atom_id=[ids[1]])
    tile = deck.tile()
    if change == "revision":
        data = tile.to_dict()
        data.pop("pin")
        data["revision"] = [1, 3, "2024-05-22"]
        tile = Tile(data)

    (result,) = sab.query(
        cards=[deck.cards[0]],
        tiles=[tile],
        molecular_system=fragment,
        coordinate_source=COORDINATES,
        entity_assignments=ASSIGNMENTS,
    ).proteins.annotated_binding_sites(output="both")
    assert result.binding["coordinate_status"] == reason
    assert result.binding["coordinate"] is None
    assert [
        (item["positions"], item["placements"][0]["status"]) for item in result.value
    ] == [([12], "unmapped"), ([14], "unmapped")]
    assert all(s.record_id == "P52270" for s in result.sources)


def test_site_placements_keep_reference_gaps_and_missing_coordinates_separate(
    deck, model
):
    record = json.loads((DATA / "P52270.json").read_text())
    for position in (1, 3):
        point = {"value": position, "modifier": "EXACT"}
        record["features"].append(
            {
                "type": "Binding site",
                "description": "Synthetic placement control",
                "location": {"start": point, "end": point},
                "ligand": {"name": "synthetic"},
            }
        )
    card = sab.create_protein_card_from_json(record, retrieved_at="2026-12-07")
    query = sab.query(
        cards=[card],
        tiles=[deck.tile()],
        molecular_system=model,
        coordinate_source=COORDINATES,
    )
    outside = query.proteins.site_table(position=1).placements()
    assert len(outside) == 2
    assert all(
        p["reason"] == "outside_declared_mapping" and p["group_index"] is None
        for p in outside
    )
    first, second = query.proteins.site_table(position=3).placements()
    assert (
        first["reason"] == "unobserved_in_copy" and first["status"] == "unrepresented"
    )
    assert first["construct_position"] == second["construct_position"] == 1
    assert first["group_index"] is None and second["group_index"] == 248
    assert first["source_assertion_ids"] == second["source_assertion_ids"]


def test_sequence_changes_keep_original_kind_and_unrepresented_position(deck, model):
    record = json.loads((DATA / "P52270.json").read_text())
    for kind, position in [("Natural variant", 3), ("Mutagenesis", 12)]:
        point = {"value": position, "modifier": "EXACT"}
        record["features"].append(
            {
                "type": kind,
                "description": "Synthetic annotation for placement tests",
                "location": {"start": point, "end": point},
                "alternativeSequence": {
                    "originalSequence": record["sequence"]["value"][position - 1],
                    "alternativeSequences": ["Y"],
                },
            }
        )
    person = sab.create_protein_card_from_json(record, retrieved_at="2026-12-07")
    q = sab.query(
        cards=[person],
        tiles=[deck.tile()],
        molecular_system=model,
        coordinate_source=COORDINATES,
    )
    copies = q.proteins.sequence_changes(output="both")
    assert len(copies) == 2
    a, b = [
        {item["kind"]: item["placements"][0] for item in answer.value}
        for answer in copies
    ]
    assert a["natural_variant"]["status"] == "unrepresented"
    assert a["natural_variant"]["reason"] == "unobserved_in_copy"
    assert a["natural_variant"]["construct_position"] == 1
    assert a["natural_variant"]["group_index"] is None
    assert b["natural_variant"]["construct_position"] == 1
    assert b["natural_variant"]["group_index"] == 248
    proof = copies[0].binding["coordinate"]["construct"]
    assert proof["rule"] == "deposited_construct_correspondence@1"
    assert proof["card_ref"] == person.pinned_ref()
    assert proof["source_assertion_ids"] and proof["card_assertion_ids"]
    assert proof["unobserved_reference_ranges"] == [[3, 3]]
    assert (
        copies[1].binding["coordinate"]["construct"]["unobserved_reference_ranges"]
        == []
    )
    assert (a["mutagenesis"]["group_index"], b["mutagenesis"]["group_index"]) == (
        8,
        257,
    )
    assert all(len(answer.sources) == 2 for answer in copies)
    # Position 3 has no coordinates on the deposited A chain, and lies outside
    # this B fragment on its parent chain. Both fragments contain position 12.
    msm = pytest.importorskip("molsysmt")
    for start, first_status in ((5, "unrepresented"), (254, "outside_fragment")):
        fragment = msm.extract(
            model, element="group", selection=list(range(start, start + 5))
        )
        (answer,) = sab.query(
            cards=[person],
            tiles=[deck.tile()],
            molecular_system=fragment,
            coordinate_source=COORDINATES,
        ).proteins.sequence_changes(output="both")
        placements = {item["kind"]: item["placements"][0] for item in answer.value}
        assert placements["natural_variant"]["status"] == first_status
        assert placements["mutagenesis"]["group_index"] == 3


def test_direct_and_captured_placement_distinguish_unmapped_reference_and_copies(model):
    record = json.loads((DATA / "P52270.json").read_text())
    for position in (1, 3):
        point = {"value": position, "modifier": "EXACT"}
        record["features"].append(
            {
                "type": "Natural variant",
                "description": "Synthetic positional control",
                "location": {"start": point, "end": point},
                "alternativeSequence": {
                    "originalSequence": record["sequence"]["value"][position - 1],
                    "alternativeSequences": ["Y"],
                },
            }
        )

    class Variants(uniprot.FixtureUniProtClient):
        def fetch_entry(self, accession):
            assert accession == "P52270"
            return record, "2026-12-07"

    clients = dict(
        rcsb_client=rcsb.FixtureRCSBClient(ARCHIVE), uniprot_client=Variants(DATA)
    )
    deck = sab.get_deck("1TCD", **clients)
    flags = dict(sequence_changes=True, selection=[1, 0, 1], output="both")
    copies = deck.get(molecular_system=model, **flags)
    direct = sab.get("1TCD", **flags, **clients)
    assert [answer.value for answer in copies] == [answer.value for answer in direct]
    for answer, index in zip(copies, [1, 0, 1], strict=True):
        placements = {
            row["reference_position"]: row
            for item in answer.value
            for row in item["placements"]
        }
        assert placements[1]["status"] == "unrepresented"
        assert placements[1]["reason"] == "outside_declared_mapping"
        assert "construct_position" not in placements[1]
        assert placements[3]["molecule_index"] == index
        assert placements[3]["group_index"] == (248 if index else None)
        assert placements[3].get("reason") == (None if index else "unobserved_in_copy")
    copies[0].binding["coordinate"]["construct"]["segments"].clear()
    assert copies[2].binding["coordinate"]["construct"]["segments"]


def test_native_runtime_association_and_bound_capture(model):
    msm = pytest.importorskip("molsysmt")
    deck = sab.get_deck(
        model,
        entity_assignments=ASSIGNMENTS,
        uniprot_client=uniprot.FixtureUniProtClient(DATA),
    )
    expected = deck.proteins.canonical_sequences()[0]
    assert deck.proteins.canonical_sequences(molecular_system=model) == [expected] * 2
    filtered = deck.filter(lambda card: card.meta["entity_type"] == "protein")
    assert (
        filtered.proteins.canonical_sequences(molecular_system=model) == [expected] * 2
    )
    reading = deck.query(molecular_system=model)
    extracted = msm.extract(model, selection='chain_id == "B"')
    assert deck.proteins.canonical_sequences(molecular_system=extracted) == [None]
    assert reading.proteins.canonical_sequences() == [expected] * 2


def test_tile_resolution_units_reopening_and_acquisition(deck):
    import pyunitwizard as puw

    entry = deck.tile()
    reopened = Tile.from_dict(entry.to_dict())
    answer = reopened.get(resolution=True, output="both")
    assert puw.get_value(answer.value[0], to_unit="angstrom") == pytest.approx(1.83)
    assert answer.sources[0].capture_ref == entry.pinned_ref()
    assert (
        answer.sources
        == sab.query(tiles=[entry]).get(resolution=True, output="source")[0]
    )
    captured = entry.to_dict()
    captured.pop("pin")
    captured["fields"].pop("resolution")
    missing = Tile(captured)
    before = missing.pinned_ref()
    assert missing.get(resolution=True) is None

    class Observed(rcsb.FixtureRCSBClient):
        calls = 0

        def fetch_structure(self, accession):
            self.calls += 1
            return super().fetch_structure(accession)

    client = Observed(ARCHIVE)
    query = missing.query(source_policy="acquire_missing", rcsb_client=client)
    assert query.get(resolution=True, output="source") == answer.sources
    assert query.get(resolution=True, output="both").status == "known"
    assert query.get(resolution=True)[0] is not None
    assert client.calls == 1 and missing.pinned_ref() == before

    class Failing(Observed):
        def fetch_structure(self, accession):
            self.calls += 1
            raise ConnectorError("requested fixture unavailable")

    failing = Failing(ARCHIVE)
    query = missing.query(source_policy="acquire_missing", rcsb_client=failing)
    assert query.get(resolution=True, output="both").status == "unavailable"
    assert query.get(resolution=True, output="source") == [] and failing.calls == 1
    assert (
        missing.query(source_policy="acquire_missing", rcsb_client=failing).get(
            resolution=True
        )
        is None
    )
    assert failing.calls == 2


def test_solubility_fixture_measurements_and_source_scope(deck):
    import pyunitwizard as puw

    from sabueso.tools.db.bigsoldb import FixtureBigSolDBClient, get_solubility

    client = FixtureBigSolDBClient(DATA / "bigsoldb/caffeine_2_0.json")
    native = get_solubility(2519, client)
    assert native["coverage"] == "complete" and len(native["record"]) == 103
    assert get_solubility(999999, client)["coverage"] == "partial"
    caffeine = Card(
        meta={
            "entity_type": "small_molecule",
            "card_id": "sabueso:small_molecule:inchikey:RYYVLZVUVIJVGH-UHFFFAOYSA-N",
        }
    )
    cid = caffeine.source_assertion_store.add(
        make_source_assertion(
            "identifiers.pubchem",
            "2519",
            "PubChem",
            "2519",
            "2026-12-07",
        )
    )
    caffeine.set("identifiers.pubchem", "2519", [cid])
    compounds = Deck([deck.cards[0], caffeine])
    assert compounds.small_molecules.solubility() == [None]
    assert deck.small_molecules.solubility(bigsoldb_client=client) == []
    q = compounds.query(bigsoldb_client=client)
    answer = q.small_molecules.solubility(output="both")[0]
    assert answer.status == "known" and len(answer.value) == 103
    assert q.small_molecules.solubility(output="source") == [answer.sources]
    assert q.small_molecules.solubility() == [answer.value]
    assert answer.sources[0].name == "BigSolDB" and answer.sources[0].item_indices == (
        0,
    )
    by_row = {
        cite.locator[1]: answer.value[cite.item_indices[0]] for cite in answer.sources
    }
    alcohol, water = by_row[3812], by_row[26581]
    assert alcohol["solvent"] == "ethanol" and water["solvent"] == "water"
    assert puw.get_value(alcohol["temperature"], to_unit="kelvin") == pytest.approx(
        293.2
    )
    assert puw.get_value(water["value"], to_unit="dimensionless") == pytest.approx(
        0.00193
    )
    assert water["pH"] is None and water["method"] is None
    assert water["publication_ref"] == "doi:10.1016/j.fluid.2017.09.021"
    assert (
        caffeine.get(solubility=True, bigsoldb_client=client, output="source")
        == answer.sources
    )


def test_six_native_protein_copies_keep_molecule_order(deck, model, monkeypatch):
    import molsysmt as msm

    from sabueso.core.molecular_properties import PROPERTIES

    a, b, water = [
        msm.extract(model, selection=f"molecule_index == {i}") for i in range(3)
    ]
    system = msm.merge([a, b, water, a, b, a, b], keep_ids=False)
    # Use a synthetic assignment for the second protein to exercise two values.
    other, _ = sab.resolve(
        "P60174",
        resolver=sab.resolver.EntityResolver(uniprot.FixtureUniProtClient(DATA)),
    )
    original = deck.cards[0]
    proteins = Deck([other, original])
    assignments = {
        i: {**ASSIGNMENTS[0], "identifier": accession, "locator": f"entity[{i}]"}
        for i, accession in [
            (0, "P52270"),
            (1, "P60174"),
            (3, "P52270"),
            (4, "P60174"),
            (5, "P52270"),
            (6, "P60174"),
        ]
    }
    seq_a, seq_b = [card.get("sequence.primary.value") for card in (original, other)]
    definition = PROPERTIES["canonical_sequence"]
    calls = []

    def counted(card, pin, *, cite):
        calls.append(pin)
        return definition.reader(card, pin, cite=cite)

    monkeypatch.setitem(
        PROPERTIES, "canonical_sequence", replace(definition, reader=counted)
    )
    opts = dict(molecular_system=system, entity_assignments=assignments)
    assert proteins.get(canonical_sequence=True, **opts) == [
        seq_a,
        seq_b,
        None,
        seq_a,
        seq_b,
        seq_a,
        seq_b,
    ]
    assert len(calls) == 2
    selected = proteins.proteins.canonical_sequences(return_indices=True, **opts)
    assert selected == ([0, 1, 3, 4, 5, 6], [seq_a, seq_b, seq_a, seq_b, seq_a, seq_b])
    opts["entity_assignments"] = {
        i: assignment for i, assignment in assignments.items() if i in (0, 3, 5)
    }
    assert proteins.proteins.canonical_sequences(return_indices=True, **opts) == (
        [0, 1, 3, 4, 5, 6],
        [seq_a, None, seq_a, None, seq_a, None],
    )


def test_direct_property_census_tracks_the_getter_and_never_acquires():
    from sabueso.core.molecular_properties import PROPERTIES

    expected = tuple(k for k, p in PROPERTIES.items() if p.direct)
    assert sab.list_properties(direct=True) == expected
    compounds = sab.list_properties(direct=True, card_type="small_molecule")
    assert sab.list_properties(card_type="small_molecule") == compounds
    assert {
        "chembl_id",
        "aromatic_rings",
        "chebi_id",
        "chemical_classes",
        "chemical_roles",
        "molar_solubility",
        "logd",
        "partition_coefficients",
        "pka",
        "intrinsic_solubility",
        "chemical_stability",
        "kinetic_solubility",
        "microsomal_clearance",
        "caco2_permeability",
        "caco2_efflux_ratio",
        "fraction_unbound",
        "rotatable_bonds",
        "inchi",
        "pubchem_cid",
        "connectivity_smiles",
    }.issubset(compounds)
    assert sab.list_properties(direct=True, card_type="peptide") == ()
    proteins = sab.list_properties(
        direct=True, card_type="protein", include_aliases=True
    )
    assert "canonical_sequences" in proteins and "canonical_sequence" in proteins
    assert {
        "name",
        "organism",
        "pdb_entries",
        "isoforms",
        "subcellular_locations",
        "catalytic_activity",
    }.issubset(proteins)
    assert not {"supplied_sequence", "refseq_accession", "solubility"}.intersection(
        proteins
    )
    for key in sab.list_properties(direct=True, include_aliases=True):
        assert sab.get("1TCD", selection=[], **{key: True}) == []
    with pytest.raises(ArgumentError):
        sab.list_properties(direct=True, tile_type="pdb_entry")
    with pytest.raises(ArgumentError):
        sab.list_properties(direct="yes")


def test_native_groups_read_each_copy_and_never_project_without_a_binding(deck, model):
    from sabueso.tools.db import pdbe_kb

    expanded = deck.enrich(
        card_type="protein",
        interfaces=True,
        ligand_sites=True,
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA),
    )
    query = expanded.query(molecular_system=model, coordinate_source=COORDINATES)
    rows = query.proteins.at_groups([341, 92, 67, 8, 92])
    assert [r["reference_position"] for r in rows] == [96, 96, 71, 12, 96]
    assert [r["molecule_index"] for r in rows] == [1, 0, 0, 0, 0]
    assert rows[1] == rows[4] and rows[1] is not rows[4]
    assert rows[1]["reported_sites"].value[0]["site"] == "active"
    assert rows[3]["interfaces"] and 12 in rows[3]["interfaces"][0]["positions"]
    (site,) = rows[2]["reported_sites"].value
    assert site["site_ligand_ref"] == "pdb.ligand:BTS"
    assert site["structures"] == ["pdb:1SUX"]
    assert rows[2]["ligand_site_links"].status != "known"
    assert rows[0]["interface_mutations"].status == "not_queried"
    assert (
        expanded.cards[0].proteins.at_groups(92, molecular_system=model)[0]["status"]
        == "unmapped"
    )
    for bad in (True, -1, [], [4.1], [0, False]):
        with pytest.raises(ArgumentError):
            query.proteins.at_groups(bad)


def test_mixed_inventory_reading_keeps_native_groups_and_tiles(deck, model, tmp_path):
    import numpy as np

    from sabueso.tools.db import pdbe_kb

    panel = deck.enrich(
        card_type="protein",
        interfaces=True,
        ligand_sites=True,
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA),
    )
    query = sab.KnowledgeQuery("P52270", aspects=["identity"])
    indices = np.array([341, 92, 341, 67, 8, 99999], dtype=np.int32)
    reading = query.capture(
        deck=panel,
        molecular_system=model,
        coordinate_source=COORDINATES,
        group_indices=indices,
        canonical_sequence=True,
    )
    store = sab.KnowledgeStore(tmp_path / "native.sqlite")
    again = store.load_reading(reading.save(store, "native"))
    assert again.role_indices == {"subject": [0]}
    assert again.input_deck.snapshot_id() == panel.snapshot_id()
    assert again.input_deck.tile().pinned_ref() == panel.tile().pinned_ref()
    assert (
        store.load_tile(panel.tile().pinned_ref()).pinned_ref()
        == panel.tile().pinned_ref()
    )
    assert again.ligand_deck is None and again.tiles == ()
    assert again.get(canonical_sequence=True) == panel.cards[0].get(
        canonical_sequence=True
    )
    rows = again.groups
    assert [r["group_index"] for r in rows] == indices.tolist()
    assert [r["role"] for r in rows] == ["subject"] * 5 + [None]
    assert [r["molecule_index"] for r in rows[:3]] == [1, 0, 1]
    assert [r["reference_position"] for r in rows[:3]] == [96] * 3
    assert rows[0] == rows[2] and rows[0] is not rows[2]
    assert rows[3]["reported_sites"].value[0]["site_ligand_ref"] == "pdb.ligand:BTS"
    cite = rows[3]["reported_sites"].sources[0]
    assert again.source_assertion(cite)["id"] == cite.assertion_id
    assert rows[4]["interfaces"] and rows[-1]["status"] == "unmapped"
    assert again.summary()["groups"][-1]["status"] == "unmapped"
    assert again.groups == reading.groups
    for args in (
        dict(molecular_system=model),
        dict(coordinate_source=COORDINATES),
        dict(group_indices=indices),
    ):
        with pytest.raises(ArgumentError):
            query.capture(deck=panel, **args)
    for bad in (np.array([True]), np.array([[1, 2]]), np.array([3.0])):
        with pytest.raises(ArgumentError):
            panel.query(molecular_system=model).proteins.at_groups(bad)


def test_reading_ligand_update_rechecks_native_axis(deck, model):
    from sabueso.tools.db import pdb_ccd, pdbe_kb

    panel = deck.enrich(
        card_type="protein",
        ligand_sites=True,
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA),
    )
    query = sab.KnowledgeQuery("P52270", aspects=["identity"])
    native = dict(molecular_system=model, coordinate_source=COORDINATES)
    reading = query.capture(
        deck=panel,
        **native,
        group_indices=[341, 92, 341],
        ligand_profiles=True,
        reported_sites=True,
    )
    plan = reading.plan_ligand_deck(ligand_scope="sites", ligand_refs="pdb.ligand:BTS")
    ligands = reading.enrich_ligand_deck(
        plan=plan, ccd_client=pdb_ccd.FixtureCCDClient(DATA)
    )
    with pytest.raises(ArgumentError, match="original molecular system"):
        reading.with_ligand_deck(ligands)
    msm = pytest.importorskip("molsysmt")
    fragment = msm.extract(model, selection="molecule_index == 0")
    with pytest.raises(ArgumentError, match="captured positions"):
        reading.with_ligand_deck(
            ligands, molecular_system=fragment, coordinate_source=COORDINATES
        )
    updated = reading.with_ligand_deck(ligands, **native)
    assert updated.input_deck.snapshot_id() == panel.snapshot_id()
    assert updated.packet.snapshot_id() == reading.packet.snapshot_id()
    assert [r["group_index"] for r in updated.groups] == [341, 92, 341]
    assert [r["reference_position"] for r in updated.groups] == [96] * 3
    before, after = reading.get(reported_sites=True), updated.get(reported_sites=True)
    for original, revised in zip(before, after, strict=True):
        for field in (
            "site_ligand_ref",
            "source_assertion_ids",
            "reference",
            "positions",
            "recorded_residues",
        ):
            assert original.get(field) == revised.get(field)
    assert any(
        r["site_ligand_ref"] == "pdb.ligand:BTS" and r["identity"] for r in after
    )
    assert updated.plan_ligand_deck(ligand_refs="pdb.ligand:BTS")["counts"] == {
        "anchored": 1
    }
