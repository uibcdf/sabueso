"""``sabueso.resolve``: one entry point, routed by the query's namespace (uibcdf/sabueso#38)."""

import re

import argdigest
import pytest

import sabueso
from sabueso.core.card import Card
from sabueso.core.errors import (
    ArgumentError,
    ConnectorError,
    RecordNotFoundError,
    ResolverError,
)
from sabueso.resolver import (
    EntityQuery,
    EntityResolver,
    FixtureRCSBClient,
    FixtureUniProtClient,
)
from sabueso.tools.db.chembl import FixtureChEMBLClient
from sabueso.tools.db.pdb_ccd import FixtureCCDClient
from sabueso.tools.db.unichem import FixtureUniChemClient

BTS_KEY = "XBNHRNFODJOFRU-UHFFFAOYSA-N"
BTS = f"sabueso:small_molecule:inchikey:{BTS_KEY}"


@pytest.fixture(scope="module")
def resolver():
    return EntityResolver(
        FixtureUniProtClient("temp_data"), rcsb_client=FixtureRCSBClient("temp_data")
    )


def _molecule_clients():
    return dict(
        chembl_client=FixtureChEMBLClient("temp_data"),
        ccd_client=FixtureCCDClient("temp_data"),
        unichem_client=FixtureUniChemClient("temp_data"),
    )


@pytest.mark.parametrize("query", ["P52270", "uniprot:P52270"])
def test_a_protein_identifier_resolves_to_its_protein_card(resolver, query):
    card, resolution = sabueso.resolve(query, resolver=resolver)
    assert card.id == "sabueso:protein:uniprot:P52270"
    assert resolution.decision["route"] == {
        "entity_type": "protein",
        "tool": "resolve_protein_card",
        "basis": "default",
    }


def test_get_card_by_name_and_taxon_matches_the_accession(resolver):
    accession_card = sabueso.get_card("P52270", resolver=resolver)
    card = sabueso.get_card(
        name="triosephosphate isomerase", organism="5693", resolver=resolver
    )
    assert card.id == accession_card.id == "sabueso:protein:uniprot:P52270"
    assert card.get(canonical_sequence=True) == accession_card.get(
        canonical_sequence=True
    )
    decision = card.quality["entity_resolution"]["decision"]
    assert decision["query"]["organism"] == 5693
    assert decision["rules"] == ["name_organism_single_match"]
    assert decision["sources"][0]["name"] == "UniProt search"
    restored = Card.from_dict(card.to_dict())
    assert restored.quality["entity_resolution"]["decision"] == decision


def test_get_card_sends_the_short_name_and_organism_to_uniprot(monkeypatch, resolver):
    fixture_search = resolver.uniprot.search

    def search(name, organism, include_subtaxa):
        assert (name, organism, include_subtaxa) == ("TIM", "Trypanosoma cruzi", False)
        return fixture_search("triosephosphate isomerase", 5693)

    monkeypatch.setattr(resolver.uniprot, "search", search)
    card = sabueso.get_card(name="TIM", organism="Trypanosoma cruzi", resolver=resolver)
    assert card.id == "sabueso:protein:uniprot:P52270"


def test_get_card_passes_enrichments_to_the_protein_builder(resolver):
    from sabueso.tools.db.pdbe_kb import FixturePDBeKBClient

    card = sabueso.get_card(
        name="triosephosphate isomerase",
        organism=5693,
        resolver=resolver,
        structures=["1TCD"],
        interfaces=True,
        pdbe_kb_client=FixturePDBeKBClient("temp_data"),
    )
    assert card.get(biological_assemblies=True)
    assert card.get(interfaces=True)


def test_get_card_exposes_unresolved_candidates(resolver):
    with pytest.raises(ResolverError, match="ambiguous") as raised:
        sabueso.get_card("P00938", resolver=resolver)
    resolution = raised.value.extra["resolution"]
    assert resolution["status"] == "ambiguous"
    assert [item["entity_ref"] for item in resolution["candidates"]] == [
        "sabueso:protein:uniprot:P60174",
        "sabueso:protein:uniprot:P60175",
    ]


@pytest.fixture
def recorda_calls(monkeypatch, tmp_path):
    recorda = pytest.importorskip("recorda")
    if not hasattr(recorda, "call"):
        pytest.skip("Recorda per-call API required")
    monkeypatch.setenv("RECORDA_JOURNAL_DIR", str(tmp_path))
    return recorda


def test_get_card_records_one_resolution_in_a_private_journal(resolver, recorda_calls):
    card, view = sabueso.get_card("P52270", resolver=resolver, return_recorda=True)
    (operation,) = view.operations
    assert operation["name"] == "sabueso.get_card"
    assert view.status == recorda_calls.inspect(view.journal_path).status == "succeeded"
    result = operation["outputs"]["resolution"]
    assert result["status"] == "resolved"
    assert result["card_ref"] == card.pinned_ref()
    assert result["rules"]["items"] == ["active_primary_accession"]
    assert result["sources"]["items"][0]["record"] == "P52270"
    assert result["acquisition_trace_id"] == card.acquisition_trace["id"]
    assert result["acquisitions"]["items"][0]["response_sha256"]
    assert card.get(canonical_sequence=True) not in view.to_json()


@pytest.mark.parametrize(
    "query, error, status, rule",
    [
        ("P00938", ResolverError, "ambiguous", "inactive_demerged_ambiguous"),
        ("P52270", ConnectorError, "error", "source_error"),
    ],
)
def test_get_card_preserves_native_failure_and_resolution(
    recorda_calls, tmp_path, query, error, status, rule
):
    resolver = EntityResolver(FixtureUniProtClient("temp_data", failing={"P52270"}))
    with pytest.raises(error) as raised:
        sabueso.get_card(query, resolver=resolver, return_recorda=True)
    resolution = raised.value.extra["resolution"]
    assert resolution["status"] == status
    (path,) = tmp_path.glob("*.jsonl")
    (operation,) = recorda_calls.inspect(path).operations
    assert operation["status"] == "failed"
    assert any(
        str(path) in note and operation["id"] in note for note in raised.value.__notes__
    )
    result = operation["outputs"]["resolution"]
    assert result["status"] == status and rule in result["rules"]["items"]
    assert result["card_ref"] is None
    assert result["candidates"]["items"] == [
        row["entity_ref"] for row in resolution["candidates"]
    ]


def test_get_card_records_native_validation_errors(recorda_calls, tmp_path):
    with pytest.raises(ArgumentError):
        sabueso.get_card(" ", return_recorda=True)
    (path,) = tmp_path.glob("*.jsonl")
    (operation,) = recorda_calls.inspect(path).operations
    assert operation["name"] == "sabueso.get_card"
    assert operation["status"] == "failed" and operation["outputs"] == {}


def test_return_recorda_requires_a_bool():
    with pytest.raises(ArgumentError):
        sabueso.get_card("P52270", return_recorda=1, skip_digestion=True)


def test_older_recorda_remains_optional(resolver, recorda_calls, monkeypatch, tmp_path):
    from sabueso.core.errors import LibraryNotFoundError

    monkeypatch.delattr(recorda_calls, "call")
    assert sabueso.get_card("P52270", resolver=resolver).id.endswith(":P52270")
    with pytest.raises(LibraryNotFoundError, match="per-call recording API"):
        sabueso.get_card("P52270", resolver=resolver, return_recorda=True)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    "query, error, status",
    [
        ("TcTIM", ResolverError, "unsupported"),
        ("TbTIM", ResolverError, "unsupported"),
        ("P99999", RecordNotFoundError, "not_found"),
        ("P52270", ConnectorError, "error"),
    ],
)
def test_get_card_keeps_unsupported_missing_and_failed_lookups_distinct(
    query, error, status
):
    resolver = EntityResolver(FixtureUniProtClient("temp_data", failing={"P52270"}))
    with pytest.raises(error) as raised:
        sabueso.get_card(query, resolver=resolver)
    assert raised.value.extra["resolution"]["status"] == status


def test_get_card_routes_molecules_and_defers_nonmolecular_records(resolver):
    assert sabueso.get_card("pdb.ligand:BTS", **_molecule_clients()).id == BTS
    with pytest.raises(ResolverError, match=r"get_tile\(\)") as pdb:
        sabueso.get_card("pdb_id:1TCD", resolver=resolver)
    assert pdb.value.extra["resolution"]["entity_ref"] == "pdb:1TCD"
    with pytest.raises(ResolverError, match=r"get_tile\(\)"):
        sabueso.get_card("mondo:0014221")


@pytest.mark.parametrize(
    "arguments",
    [
        {},
        {"query": " "},
        {"name": "TIM"},
        {"organism": 5693},
        {"name": "TIM", "organism": False},
        {"query": "P52270", "name": "TIM", "organism": 5693},
        {"name": "TIM", "organism": 5693, "entity_type": "small_molecule"},
    ],
)
def test_get_card_validates_the_number_and_kind_of_search_inputs(arguments):
    with pytest.raises(ArgumentError):
        sabueso.get_card(**arguments)


def test_get_card_refuses_an_unknown_option(resolver):
    with pytest.raises(argdigest.UnknownArgumentError):
        sabueso.get_card("P52270", resolvr=resolver)


@pytest.mark.parametrize("prefix", ["pdb_id", "pdb", "pdbid"])
def test_a_pdb_entry_query_preserves_the_structure_reference(resolver, prefix):
    card, resolution = sabueso.resolve(f"{prefix}:1TCD", resolver=resolver)
    assert card is None
    assert (resolution.status, resolution.entity_ref) == ("resolved", "pdb:1TCD")


@pytest.mark.parametrize("prefix", ["pdb_id", "pdb", "pdbid"])
def test_a_malformed_pdb_entry_query_preserves_its_namespace(resolver, prefix):
    card, resolution = sabueso.resolve(f"{prefix}:MONDO:0014221", resolver=resolver)
    assert card is None
    assert resolution.status == "unsupported"
    assert resolution.decision["sources"] == []


@pytest.mark.parametrize(
    "query, basis",
    [
        ("pdb.ligand:BTS", "namespace:pdb.ligand"),
        ("chembl:CHEMBL1161789", "namespace:chembl"),
        ("CHEMBL1161789", "namespace:chembl"),
        (BTS_KEY, "namespace:inchikey"),
    ],
)
def test_a_small_molecule_identifier_resolves_to_its_molecule_card(query, basis):
    card, resolution = sabueso.resolve(query, **_molecule_clients())
    assert card.id == BTS
    assert resolution.decision["route"]["tool"] == "resolve_molecule_card"
    assert resolution.decision["route"]["basis"] == basis


def test_a_name_and_organism_go_to_the_protein_resolver(resolver):
    # The protein resolver keeps its own rules: here, a name without an organism is too
    # broad to resolve, and that is the answer, not a silent choice.
    card, resolution = sabueso.resolve(
        EntityQuery(name="triosephosphate isomerase"), resolver=resolver
    )
    assert card is None
    assert "name_without_organism" in resolution.decision["rules"]
    assert resolution.decision["route"]["basis"] == "name_and_organism"


def test_entity_type_overrides_the_namespace():
    card, resolution = sabueso.resolve(
        "P52270", entity_type="small_molecule", unichem=False
    )
    assert card is None and resolution.status == "unsupported"
    assert resolution.decision["route"]["basis"] == "entity_type"


def test_a_small_molecule_needs_an_identifier():
    card, resolution = sabueso.resolve(
        EntityQuery(name="aspirin", entity_type="small_molecule")
    )
    assert card is None and resolution.status == "unsupported"
    assert resolution.decision["rules"] == ["small_molecule_needs_an_identifier"]


def test_an_option_of_the_other_tool_is_refused_not_ignored(resolver):
    with pytest.raises(argdigest.UnknownArgumentError):
        sabueso.resolve("P52270", resolver=resolver, unichem=False)
    with pytest.raises(argdigest.UnknownArgumentError):
        sabueso.resolve("pdb.ligand:BTS", structures="all", **_molecule_clients())


def test_an_unknown_option_is_refused(resolver):
    with pytest.raises(argdigest.UnknownArgumentError):
        sabueso.resolve("P52270", resolvr=resolver)


@pytest.mark.parametrize(
    "call",
    [
        lambda: sabueso.resolve("P52270", entity_type="dna"),
        lambda: sabueso.resolve("   "),
        lambda: sabueso.resolve("P52270", structures="not-a-pdb-id"),
    ],
)
def test_wrong_values_are_refused(call):
    with pytest.raises(ArgumentError):
        call()


def test_the_admitted_options_are_those_of_the_card_tools():
    from sabueso._private.argdigest.domain.card_options import domain

    members = set(domain.members())
    assert {"resolver", "structures", "chembl", "unichem", "ccd_client"} <= members
    assert not members & {"query", "identifier", "skip_digestion"}


# --- enrichment profiles (#45) ---------------------------------------------------------


def test_a_profile_expands_to_its_options_and_is_recorded(resolver):
    from sabueso.tools.db.interpro import FixtureInterProClient
    from sabueso.tools.db.pdbe_kb import FixturePDBeKBClient

    card, resolution = sabueso.resolve(
        "P52270",
        resolver=resolver,
        profile="structural_baseline@1",
        chembl_client=FixtureChEMBLClient("temp_data"),
        pdbe_kb_client=FixturePDBeKBClient("temp_data"),
        interpro_client=FixtureInterProClient("temp_data"),
    )
    sources = {(e["source"], e.get("data")) for e in card.quality["enrichments"]}
    assert {
        ("ChEMBL", None),
        ("InterPro", None),
        ("PDBe-KB", "interface_residues"),
        ("PDBe-KB", "ligand_sites"),
    } <= sources
    assert len([e for e in card.quality["enrichments"] if "structure" in e]) == 7
    profile = resolution.decision["profile"]
    assert profile["name"] == "structural_baseline@1"
    assert profile["overridden"] == []
    # The card itself says how it was built, also after storage.
    import json

    from sabueso.core.card import Card

    again = Card.from_dict(json.loads(json.dumps(card.to_dict())))
    assert again.quality["entity_resolution"]["decision"]["profile"] == profile


def test_explicit_options_override_a_profile_and_are_recorded(resolver):
    card, resolution = sabueso.resolve(
        "P52270",
        resolver=resolver,
        profile="structural_baseline@1",
        structures=["1SUX"],
        chembl=None,
        interfaces=False,
        ligand_sites=False,
        family_sites=False,
    )
    assert resolution.decision["profile"]["overridden"] == [
        "chembl",
        "family_sites",
        "interfaces",
        "ligand_sites",
        "structures",
    ]
    assert [e["structure"] for e in card.quality["enrichments"]] == ["1SUX"]


def test_a_profile_applies_the_options_of_the_routed_entity_type():
    card, resolution = sabueso.resolve(
        "pdb.ligand:BTS", profile="structural_baseline@1", **_molecule_clients()
    )
    assert card.id == BTS
    assert resolution.decision["profile"]["options"] == {"unichem": True}


@pytest.mark.parametrize("profile", ["structural_baseline", "nonexistent@1", 1])
def test_an_unknown_profile_is_refused(resolver, profile):
    with pytest.raises(ArgumentError):
        sabueso.resolve("P52270", resolver=resolver, profile=profile)


def test_published_profiles_are_versioned_and_use_real_options():
    from sabueso._private.argdigest.domain.card_options import domain
    from sabueso.resolver.loader import load_enrichment_profiles

    options = set(domain.members())
    for name, profile in load_enrichment_profiles().items():
        assert re.fullmatch(r"[a-z_]+@[1-9][0-9]*", name)
        assert profile["description"]
        for kind in ("protein", "small_molecule"):
            assert set(profile[kind]) <= options, (name, kind)
