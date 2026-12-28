"""Assignments between stated roles, their measurements and independent sites."""

import socket
from collections import Counter
from copy import deepcopy
from pathlib import Path
from unittest.mock import Mock

import pytest
import pyunitwizard as puw

import sabueso as sab
from sabueso._private.smonitor.warnings import EnrichmentFailedWarning
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ConnectorError
from sabueso.resolver import EntityResolver, FixtureRCSBClient, FixtureUniProtClient
from sabueso.tools.db import bindingdb, brenda, chembl, pdb_ccd, pdbe_kb, rcsb, unichem
from tools.sabio_rk_example import entry, write

DATA = Path("temp_data")
BTS = "chembl:CHEMBL1161789"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("Unexpected network acquisition")

    monkeypatch.setattr(socket.socket, "connect", deny)


def clients():
    return dict(
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA),
        brenda_client=brenda.FixtureBrendaClient(),
    )


def protein(**options):
    return sab.get_card(
        "P52270",
        resolver=EntityResolver(
            FixtureUniProtClient(), rcsb_client=FixtureRCSBClient(DATA)
        ),
        **options,
    )


@pytest.fixture(scope="module")
def tc():
    return protein(
        chembl={},
        ligand_sites=True,
        brenda=True,
        **clients(),
        structures=["1SUX"],
        bindingdb={},
        bindingdb_client=bindingdb.FixtureBindingDBClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
    )


@pytest.fixture(scope="module")
def ligands(tc):
    return sab.ligand_deck(
        tc,
        ligand_refs=["pdb.ligand:BTS", BTS],
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        ccd_client=pdb_ccd.FixtureCCDClient(DATA),
    )


def bts(rows):
    (row,) = [r for r in rows if r.get("molecule_ref") == BTS]
    return row


def test_one_experiment_per_role_and_separate_site_support(tc, ligands, tmp_path):
    original = tc.pinned_ref()
    plain = tc.proteins.ligand_effects()
    assert bts(plain)["site_status"] == "not_linked"
    answer = tc.get(ligand_effects=True, ligand_deck=ligands, output="both")
    assert answer.status == "known"
    assert answer.selection_rule == "protein_ligand_effects@1"
    assert Counter((r["source"], r["role"]) for r in answer.value) == {
        ("ChEMBL", "inhibitor"): 9,
        ("BRENDA", "inhibitor"): 4,
    }
    row = bts(answer.value)
    index = answer.value.index(row)
    assert row["assay"] == "CHEMBL5138431"
    assert row["activity_id"] == 24815542
    assert row["conditions"]["id"] == row["assay"]
    assert "substrate" in row["conditions"]["description"]
    assert row["document"]["id"] == "CHEMBL5137001"
    assert row["document"]["pubmed"] == "35189560"
    assert row["assay_parameter_count"] == 0
    assert row["site_scope"] == "ligand_only"
    assert row["measurement_status"] == "linked"
    (readout,) = row["measurements"]
    assert readout["type"] == "IC50" and readout["relation"] == "="
    assert puw.is_quantity(readout["value"])
    assert readout["value"].to("micromolar").magnitude == pytest.approx(33)
    assert [(s["source"], s["positions"]) for s in row["binding_sites"]] == [
        ("PDBe-KB", [71, 75, 102]),
        ("RCSB PDB", [71, 75, 102]),
    ]
    assert all("ligand_measurements" not in s for s in row["binding_sites"])
    members = [s for s in answer.sources if index in s.item_indices]
    assert {s.name for s in members if s.capture_ref == original} == {
        "ChEMBL",
        "PDBe-KB",
        "RCSB PDB",
        "UniProt",
    }
    assert {
        s.name for s in members if s.capture_ref == ligands.cards[0].pinned_ref()
    } == {"ChEMBL", "PDB CCD"}
    assert len([s for s in members if s.assertion_id == row["role_assertion_id"]]) == 1
    assert not any(s.name == "BindingDB" for s in members)
    assert {s["source"] for s in answer.coverage}.isdisjoint(
        {"BindingDB", "PubChem BioAssay"}
    )
    (enzyme,) = [r for r in answer.value if r.get("compound_id") == "80996"]
    assert enzyme["shared_references"][0]["pubmed_id"] == "15321726"
    assert (
        enzyme["measurements"] == [] and enzyme["measurement_status"] == "not_supplied"
    )
    assert enzyme["site_status"] == "no_identity_link" and enzyme["binding_sites"] == []
    assert tc.pinned_ref() == original
    store = sab.KnowledgeStore(tmp_path / "reopen.sqlite")
    again = store.load(store.save(tc))
    assert again.proteins.ligand_effects(ligand_deck=ligands, output="both") == answer
    assert (
        again.get(ligand_effects=True, ligand_deck=ligands, output="source")
        == answer.sources
    )


def test_scope_read_once_and_reversible():
    base = protein()
    assert base.proteins.ligand_effects(output="both").status == "not_queried"
    assert (
        protein(ligand_sites=True, pdbe_kb_client=clients()["pdbe_kb_client"])
        .proteins.ligand_effects(output="both")
        .status
        == "not_queried"
    )
    assert set(base.plan_enrichment(ligand_effects=True)["sources"]) == {
        "PDBe-KB",
        "ChEMBL",
        "BRENDA",
    }
    rich = base.enrich(ligand_effects=True, **clients())
    assert rich.prune(ligand_effects=True).pinned_ref() == base.pinned_ref()
    reading = Deck([rich, rich]).query()
    first, second = reading.proteins.ligand_effects()
    first[0]["measurements"].clear()
    assert second[0]["measurements"]
    assert rich.proteins.ligand_effects() == second


def test_direct_per_copy_reuses_requests_and_keeps_unrequested_sources_out():
    sources = clients()
    calls = []
    for key, method in (
        ("chembl_client", "bioactivities"),
        ("brenda_client", "modulators"),
        ("pdbe_kb_client", "ligand_sites"),
    ):
        client = sources[key]
        calls.append(Mock(wraps=getattr(client, method)))
        setattr(client, method, calls[-1])
    indices, answers = sab.get(
        "1TCD",
        selection=[1, 0, 1],
        return_indices=True,
        ligand_effects=True,
        inhibitors=True,
        output="both",
        uniprot_client=FixtureUniProtClient(),
        rcsb_client=rcsb.FixtureRCSBClient(DATA / "rcsb_structural_context"),
        **sources,
    )
    assert indices == [1, 0, 1]
    for call in calls:
        call.assert_called_once()
    a, b, c = answers["ligand_effects"]
    assert a.value == b.value == c.value
    assert len(a.value) == len(answers["inhibitors"][0].value) == 13
    assert any(
        r["source"] == "SABIO-RK" and r["state"] == "not_queried" for r in a.coverage
    )
    assert bts(a.value)["site_status"] == "not_linked"


@pytest.mark.parametrize("change", ["normalized", "assay", "support"])
def test_mismatched_context_withholds_the_measurement_and_sites(tc, ligands, change):
    c = Card.from_dict(tc.to_dict())
    row = bts(c.proteins.inhibitors())
    rel = c.relationship_store.get(row["relationship_id"])
    if change == "normalized":
        rel["qualifiers"]["measurement"]["normalized"]["value"] = 1
    elif change == "assay":
        rel["qualifiers"]["assay"]["description"] = "Foreign experiment"
    else:
        key = rel["source_assertion_ids"][-1]
        c.source_assertion_store.get(key)["asserted_value"]["assay_tax_id"] = 0
    answer = c.proteins.ligand_effects(ligand_deck=ligands, output="both")
    assert answer.status == "partial"
    effect = bts(answer.value)
    assert effect["measurement_status"] == "unverified"
    assert not effect["measurements"] and not effect["binding_sites"]


def test_stale_site_withholds_only_the_unsupported_observation(tc, ligands):
    c = Card.from_dict(tc.to_dict())
    site = bts(c.proteins.ligand_effects(ligand_deck=ligands))["binding_sites"][0]
    assert site["source"] == "PDBe-KB"
    c.relationship_store.get(site["relationship_id"])["qualifiers"]["structures"] = [
        "pdb:1TCD"
    ]
    answer = c.get(ligand_effects=True, ligand_deck=ligands, output="both")
    row = bts(answer.value)
    assert answer.status == "partial" and row["site_status"] == "partial"
    assert [s["source"] for s in row["binding_sites"]] == ["RCSB PDB"]
    assert row["measurement_status"] == "linked"
    assert not any(
        c.assertion_id in site["source_assertion_ids"] for c in answer.sources
    )


class OneActivity(chembl.FixtureChEMBLClient):
    def __init__(self, **changes):
        super().__init__(DATA)
        self.changes = changes

    def bioactivities(self, *args, **kwargs):
        response = super().bioactivities(*args, **kwargs)
        row = next(a for a in response["activities"] if a["activity_id"] == 24815542)
        row.update(self.changes)
        return dict(response, activities=[row], total_count=1)


def test_endpoint_and_zero_do_not_create_a_role():
    client = OneActivity(
        action_type=None,
        standard_type="Inhibition",
        standard_value="0",
        standard_units="%",
    )
    c = protein(chembl={}, chembl_client=client)
    answer = c.get(ligand_effects=True, ligand_measurements=True, output="both")
    assert (
        answer["ligand_effects"].status == "not_stated"
        and answer["ligand_effects"].value == []
    )
    (measurement,) = answer["ligand_measurements"].value
    assert measurement["type"] == "Inhibition" and measurement["value"] == 0
    assert not c.enzyme_activity_table()
    (row,) = c.table("ligand_site_links", endpoint="inhibition_assays")
    assert row["result_status"] == "quantified" and row["reported_action"] is None
    assert row["normalized"].to("percent").magnitude == 0
    (flat,) = c.ligand_profile_table(endpoint="Inhibition")
    assert flat["value"].to("percent").magnitude == 0
    assert flat["result_status"] == "quantified" and flat["role"] is None


def test_ligand_table_separates_protein_pins_and_keeps_each_endpoint():
    ki, ec, other = [
        protein(
            chembl={}, chembl_client=OneActivity(action_type=None, standard_type=kind)
        )
        for kind in ("Ki", "EC50", "Potency")
    ]
    reading = Deck([ki, ec, ki, other]).proteins.ligand_site_links(output="both")
    rows = sab.ligand_table(reading)
    assert [r["type"] for r in rows] == ["Ki", "EC50", "Potency"]
    assert [r["member_indices"] for r in rows] == ["0; 2", "1", "3"]
    assert len({r["protein_ref"] for r in rows}) == 3
    assert sab.ligand_table(reading, endpoint="affinity") == [rows[0]]
    assert sab.ligand_table(reading, endpoint="EC50") == [rows[1]]
    assert sab.ligand_table(reading, endpoint="other") == [rows[2]]
    assert sab.ligand_table(reading, endpoint="inhibition_assays") == []
    assert all(row["reported_action"] is None for row in rows)
    profiles = Deck([ki, ec, ki, other]).proteins.ligand_profiles(output="both")
    flat = sab.ligand_profile_table(profiles)
    assert [(r["protein_ref"], r["member_indices"]) for r in flat] == [
        (r["protein_ref"], r["member_indices"]) for r in rows
    ]
    assert sab.ligand_profile_table(profiles, endpoint="other") == [flat[2]]
    assert sab.ligand_profile_table(profiles, endpoint="Potency") == [flat[2]]
    assert sab.ligand_profile_table(profiles, endpoint="Ki") == [flat[0]]


def test_bound_keeps_its_relation_and_corrupt_action_is_unavailable():
    c = protein(chembl={}, chembl_client=OneActivity(standard_relation="<"))
    (row,) = c.proteins.ligand_effects()
    assert row["measurements"][0]["relation"] == "<"
    assert c.enzyme_activity_table()[0]["relation"] == "<"
    fact = c.source_assertion_store.get(row["role_assertion_id"])
    fact["asserted_value"]["activity"]["action_type"] = None
    answer = c.get(ligand_effects=True, output="both")
    assert (
        answer.status == "unavailable" and answer.value is None and not answer.sources
    )
    missing = c.proteins.enzyme_activity(output="both")
    assert missing.status == "unavailable" and not missing.value and not missing.sources


def test_failed_source_preserves_other_declarations():
    class Broken:
        def modulators(self, accession):
            raise ConnectorError("Synthetic outage")

    with pytest.warns(EnrichmentFailedWarning):
        c = protein(
            brenda=True,
            brenda_client=Broken(),
            chembl={},
            chembl_client=clients()["chembl_client"],
        )
    answer = c.proteins.ligand_effects(output="both")
    assert answer.status == "partial"
    combined = c.proteins.enzyme_activity(output="both")
    assert combined.status == "partial" and len(combined.value) == 9
    assert all(r["source"] == "ChEMBL" for r in sab.enzyme_activity_table(combined))
    assert len(answer.value) == 9 and all(
        row["source"] == "ChEMBL" for row in answer.value
    )


def kinetic_entry():
    experiment = entry()
    species = experiment["reaction"]["species"]
    species.append(
        {"compound": {"id": 10, "name": "A"}, "role": "Inhibitor", "stoch_value": "1"}
    )
    params = experiment["kineticlaw"]["parameter"]
    params[1]["species"].update(
        species_ref_type="Species", species_key="1 | A | Inhibitor"
    )
    params.append(
        {
            **deepcopy(params[1]),
            "role": "Constant",
            "name": "inhibition",
            "parameter_type": {"name": "Ki"},
            "start_value": 5,
            "end_value": None,
        }
    )
    return experiment


def test_kinetic_constants_do_not_absorb_concentrations_or_other_participants(tmp_path):
    first = kinetic_entry()
    other = entry(2)
    other["reaction"]["species"][0]["role"] = "Activator"
    other["enzyme_description"].update(
        wildtype="Mutant", mutant_spec="Combined changes"
    )
    client = write(tmp_path, first, other)
    c = protein(sabio_rk=True, sabio_rk_client=client)
    inhibitor, activator = c.proteins.ligand_effects()
    assert inhibitor["role"] == "inhibitor" and activator["role"] == "activator"
    assert inhibitor["entry_id"] == 1 and inhibitor["participant_index"] == 2
    assert inhibitor["construct"]["composition"] == "single_accession"
    assert inhibitor["conditions"]["temperature"]["start"].to(
        "kelvin"
    ).magnitude == pytest.approx(278.15)
    (variable,) = inhibitor["conditions"]["participant_variables"]
    assert variable["type"] == "concentration" and variable["start"].magnitude == 0
    (constant,) = inhibitor["measurements"]
    assert (
        constant["type"] == "Ki" and constant["value"].to("micromolar").magnitude == 5
    )
    assert activator["entry_id"] == 2 and activator["measurements"] == []
    assert activator["measurement_status"] == "no_linked_constant"
    assert activator["construct"]["description"] == "Combined changes"
    assert not activator["binding_sites"]
    assert activator["source_assertion_ids"] != inhibitor["source_assertion_ids"]
    # A shared compound ID keeps the two experiments on their own constructs.
    profile, product = c.proteins.ligand_profiles()
    assert product["records"] == ["sabio_rk.compound:11"]
    assert not product["ligand_effects"]
    assert [p["role"] for p in profile["kinetic_participants"]] == [
        "Substrate",
        "Inhibitor",
        "Activator",
    ]
    assert [p["measurements"] for p in profile["kinetic_participants"]] == [
        [],
        [constant],
        [],
    ]
    assert profile["records"] == ["sabio_rk.compound:10"]
    assert not profile["binding_affinities"] and not profile["ligand_measurements"]
    roles = profile["ligand_effects"]
    assert [r["entry_id"] for r in roles] == [1, 2]
    assert roles[0]["measurements"] == [constant] and not roles[1]["measurements"]
    table = c.enzyme_activity_table()
    assert Counter(r["endpoint"] for r in table) == {"Ki": 1, "kcat": 2, None: 1}
    (linked,) = [r for r in table if r["category"] == "inhibitor"]
    assert linked["endpoint"] == "Ki" and linked["value"] == constant["value"]
    assert linked["participant_index"] == 2 and linked["parameter_index"] == 2
    (empty,) = [r for r in table if r["category"] == "activator"]
    assert empty["result_status"] == "no_linked_constant" and empty["value"] is None
    assert empty["construct_description"] == "Combined changes"


def test_ambiguous_participant_never_inherits_a_constant(tmp_path):
    first = kinetic_entry()
    species = first["reaction"]["species"]
    species.append(deepcopy(species[-1]))
    c = protein(sabio_rk=True, sabio_rk_client=write(tmp_path, first))
    rows = c.proteins.ligand_effects()
    assert len(rows) == 2 and all(not row["measurements"] for row in rows)
    assert all(not row["conditions"]["participant_variables"] for row in rows)
    table = c.enzyme_activity_table()
    assert not any(
        r["value"] is not None for r in table if r["category"] == "inhibitor"
    )
    (ki,) = [r for r in table if r["endpoint"] == "Ki"]
    assert ki["category"] == "kinetics" and ki["participant_status"] == "ambiguous"
    assert ki["role"] is None and ki["participant_index"] is None
    assert not c.ligand_profile_table(endpoint="Ki")


def test_profile_table_keeps_constants_on_their_participant_and_construct(tmp_path):
    single = kinetic_entry()
    params = single["kineticlaw"]["parameter"]
    params[-1]["standard_deviation"] = 0.2
    mixed = deepcopy(single)
    mixed["id"] = 2
    mixed["enzyme_description"]["proteins"] = [
        {"uniprot_id": "((P52270)(P60174))", "stoch_value": None},
        {"uniprot_id": "P60174", "stoch_value": "1"},
        {"uniprot_id": "P52270", "stoch_value": "1"},
    ]
    mutant = deepcopy(single)
    mutant["id"] = 3
    mutant["enzyme_description"].update(
        wildtype="Mutant", mutant_spec="Combined changes"
    )
    params.append(dict(deepcopy(params[-1]), name="second", start_value=6, end_value=8))
    card = protein(
        sabio_rk=True, sabio_rk_client=write(tmp_path, single, mixed, mutant)
    )
    answer = card.proteins.ligand_profiles(output="both")
    rows = sab.ligand_profile_table(answer)
    assert len({tuple(r) for r in rows}) == 1
    assert Counter(r["endpoint"] for r in rows) == {"Ki": 4, None: 6}
    assert all(r["category"] == "kinetics" for r in rows)
    assert all(r["role"] == "Inhibitor" for r in rows if r["endpoint"])
    assert all(
        r["result_status"] == "no_linked_constant" for r in rows if not r["endpoint"]
    )
    assert not sab.ligand_profile_table(answer, endpoint="affinity")
    assert not sab.ligand_profile_table(answer, endpoint="kcat")
    options = dict(
        endpoint="Ki",
        construct="Wildtype",
        composition="single_accession",
        ligand_ref="sabio_rk.compound:10",
    )
    selected = sab.ligand_profile_table(answer, **options)
    assert selected == card.table("ligand_profiles", **options)
    assert selected == card.to_deck().proteins.ligand_profile_table(**options)
    first, second = selected
    assert first["parameter_index"] == 2 and second["parameter_index"] == 3
    assert first["entry_id"] == 1 and first["participant_index"] == 2
    assert first["site"] == "unresolved" and first["identity_status"] == "source_record"
    assert first["pubmed"] == "123" and first["buffer"] == "Example buffer"
    assert first["standard_deviation"].to("micromolar").magnitude == pytest.approx(0.2)
    assert second["upper_value"].to("micromolar").magnitude == pytest.approx(8)
    (other,) = sab.ligand_profile_table(
        answer, endpoint="Ki", composition="mixed_complex"
    )
    assert other["entry_id"] == 2 and other["construct"] == "Wildtype"
    assert other["source_assertion_ids"] != first["source_assertion_ids"]
    (variant,) = sab.ligand_profile_table(answer, endpoint="Ki", construct="Mutant")
    assert (
        variant["entry_id"] == 3
        and variant["construct_description"] == "Combined changes"
    )
