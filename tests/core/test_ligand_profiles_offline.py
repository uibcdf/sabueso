"""The exact forms of TcTIM ligands, including missing and relayed observations."""

import socket
from collections import Counter
from copy import deepcopy
from pathlib import Path
from unittest.mock import Mock

import pytest

import sabueso as sab
from sabueso.core.deck import Deck
from sabueso.core.errors import ConnectorError
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import bindingdb, brenda, chembl, pdb_ccd, pdbe_kb, rcsb, unichem

DATA = Path("temp_data")
CCD = "pdb.ligand:BTS"
CHEMBL = "chembl:CHEMBL1161789"
BDB = "bindingdb:50597989"
KEY = "ligand_profiles"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def blocked(*args, **kwargs):
        pytest.fail("Unexpected network acquisition")

    monkeypatch.setattr(socket.socket, "connect", blocked)


class SingleAssay(chembl.FixtureChEMBLClient):
    def bioactivities(self, target, **options):
        result = super().bioactivities(target, **options)
        result["activities"] = [
            a for a in result["activities"] if a["activity_id"] == 24815542
        ]
        result["total_count"] = len(result["activities"])
        return result


def clients(*, full=False):
    return dict(
        chembl_client=(chembl.FixtureChEMBLClient if full else SingleAssay)(DATA),
        bindingdb_client=bindingdb.FixtureBindingDBClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA),
        brenda_client=brenda.FixtureBrendaClient(),
    )


def protein(**options):
    return sab.get_card(
        "P52270",
        resolver=EntityResolver(
            FixtureUniProtClient(DATA),
            rcsb_client=rcsb.FixtureRCSBClient(DATA / "rcsb_affinity"),
        ),
        **options,
    )


@pytest.fixture(scope="module")
def tc():
    return protein(
        chembl={},
        bindingdb={},
        ligand_sites=True,
        structures=["1SUX", "1TCD"],
        **clients(full=True),
    )


@pytest.fixture(scope="module")
def chosen(tc):
    return sab.ligand_deck(
        tc,
        ligand_refs=[CCD, CHEMBL, BDB],
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        ccd_client=pdb_ccd.FixtureCCDClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
    )


def select(rows, ref=CCD):
    (row,) = [r for r in rows if ref in r["records"]]
    return row


def test_one_identified_ligand_keeps_every_uniprot_site_and_label():
    card = sab.get_card("P52789", resolver=EntityResolver(FixtureUniProtClient(DATA)))
    answer = card.proteins.ligand_profiles(output="both")
    assert answer.status == "known"
    atp = select(answer.value, "chebi:30616")
    assert atp["names"] == ["ATP"]
    assert Counter(s["ligand"]["label"] for s in atp["binding_sites"]) == {
        "1": 3,
        "2": 5,
    }
    assert atp["status"]["ligand_measurements"] == "not_queried"
    index = answer.value.index(atp)
    refs = {s.assertion_id for s in answer.sources if index in s.item_indices}
    assert all(set(s["source_assertion_ids"]) <= refs for s in atp["binding_sites"])


@pytest.fixture(scope="module")
def reading(tc, chosen):
    return tc.get(ligand_profiles=True, ligand_deck=chosen, output="both")


def test_one_profile_per_exact_form_includes_sites_without_assays(reading, chosen):
    assert (
        reading.status == "partial" and reading.reason == "unresolved_ligand_profiles"
    )
    assert "card.plan_ligand_deck()" in reading.explain()["summary"]
    assert reading.selection_rule == "protein_ligand_profiles@1"
    assert reading.binding["ligand_deck_snapshot"] == chosen.snapshot_id()
    assert reading.binding["gaps"]["unidentified_sites"] == 2
    assert not reading.binding["gaps"]["unverified_sites"]
    assert len(reading.value) == 276
    sources = Counter(
        m["source"] for row in reading.value for m in row["ligand_measurements"]
    )
    assert sources == {"ChEMBL": 493, "BindingDB": 17}
    assert sum(len(r["binding_sites"]) for r in reading.value) == 14
    assert sum(len(r["ligand_effects"]) for r in reading.value) == 9
    assert sum(len(r["binding_affinities"]) for r in reading.value) == 1
    sulfate = select(reading.value, "pdb.ligand:SO4")
    assert sulfate["binding_sites"] and not sulfate["ligand_measurements"]
    assert sulfate["status"]["ligand_measurements"] == "unresolved_identity"
    assert reading.explain()["coverage_by_state"]["not_stated"] == ["pdb:1TCD"]


def test_two_assays_and_one_relay_never_imply_affinity_or_causal_site(
    reading, tc, chosen
):
    row = select(reading.value)
    assert set(row["records"]) == {CCD, CHEMBL, BDB}
    assert row["ligand_ref"] == "inchikey:XBNHRNFODJOFRU-UHFFFAOYSA-N"
    assert row["link_scope"] == "ligand_only"
    assert row["status"] == {
        "binding_sites": "reported",
        "ligand_measurements": "reported",
        "binding_affinities": "not_stated",
        "ligand_effects": "reported",
        "deposited_ligand_measurements": "reported",
        "site_effects": "not_curated",
    }
    assert not row["binding_affinities"] and not row["site_effects"]
    aggregate, instance = row["binding_sites"]
    assert [aggregate["source"], instance["source"]] == ["PDBe-KB", "RCSB PDB"]
    assert instance["ligand"]["asym_id"] == "J"
    assert instance["residue_labels"] == ["R71", "F75", "Y102"]
    assert "ligand_measurements" not in instance
    assays = row["ligand_measurements"]
    assert len(assays) == 2
    assert {a["source"] for a in assays} == {"ChEMBL", "BindingDB"}
    assert all(
        a["type"] == "IC50" and a["normalized"].to("uM").magnitude == pytest.approx(33)
        for a in assays
    )
    (relay,) = row["deposited_ligand_measurements"]
    assert relay["provider"] == "BindingDB" and relay["structure_ref"] == "pdb:1SUX"
    assert relay["quantity"].to("uM").magnitude == pytest.approx(33)
    assert relay["measurement_scope"] == "entry_component" and relay["relation"] is None
    (action,) = row["ligand_effects"]
    assert action["role"] == "inhibitor" and action["ligand_ref"] == CHEMBL
    assert action["activity_id"] == 24815542 and "binding_sites" not in action
    index = reading.value.index(row)
    sources = [s for s in reading.sources if index in s.item_indices]
    assert {s.capture_ref for s in sources} == {
        tc.pinned_ref(),
        chosen.cards[0].pinned_ref(),
    }
    assert {s.name for s in sources} == {
        "UniProt",
        "ChEMBL",
        "BindingDB",
        "PDBe-KB",
        "RCSB PDB",
        "UniChem",
        "PDB CCD",
    }
    (citation,) = [s for s in sources if s.locator == ["rcsb_binding_affinity"]]
    assert citation.item_indices == (index,) and citation.revision == [
        1,
        4,
        "2023-08-23",
    ]
    assert citation.assertion_id == relay["source_assertion_ids"][0]


def test_affinity_subset_retains_its_exact_assay_and_no_inferred_role(reading):
    row = select(reading.value, "chembl:CHEMBL567076")
    assert row["names"] == ["METHYLBREVIFOLIN CARBOXYLATE"]
    (kd,) = row["binding_affinities"]
    assert kd["type"] == "Kd" and kd["normalized"].to("uM").magnitude == pytest.approx(
        10.4
    )
    (ic,) = [m for m in row["ligand_measurements"] if m != kd]
    assert ic["type"] == "IC50" and ic["assay"] != kd["assay"]
    assert not row["ligand_effects"] and not row["binding_sites"]
    assert row["status"]["binding_sites"] == "unresolved_identity"


def test_without_bridge_equal_values_and_names_do_not_connect_records(chosen):
    card = protein(
        chembl={}, bindingdb={}, brenda=True, structures=["1SUX"], **clients()
    )
    rows = card.proteins.ligand_profiles()
    for ref in (CCD, CHEMBL, BDB):
        assert select(rows, ref)["records"] == [ref]
    assert not select(rows)["ligand_measurements"]
    assert not select(rows, CHEMBL)["binding_sites"]
    joined = card.proteins.ligand_profiles(ligand_deck=chosen)
    assert len(select(joined)["records"]) == 3
    enzyme = select(joined, "brenda.compound:80996")
    assert enzyme["records"] == ["brenda.compound:80996"]
    assert enzyme["names"][0].casefold() == select(joined)["names"][0].casefold()
    assert not enzyme["binding_sites"] and not enzyme["ligand_measurements"]
    assert (
        enzyme["ligand_effects"][0]["shared_references"][0]["pubmed_id"] == "15321726"
    )


def test_enrichment_is_explicit_reversible_and_local_in_saved_queries(chosen, tmp_path):
    card = protein()
    bare = card.get(ligand_profiles=True, output="both")
    assert not bare.value and bare.binding["gaps"]["unidentified_sites"] == 2
    assert bare.reason == "binding_annotations_without_ligand_identity"
    info = card.describe_property(KEY)
    assert (
        info["direct"]
        and info["positional"]
        and "ligand_deck" in info["optional_inputs"]
    )
    assert info["enrichment"] == {KEY: True}
    assert card.plan_enrichment(ligand_profiles=True)["acquire"] == {
        "chembl": {},
        "bindingdb": {},
        "ligand_sites": True,
        "brenda": True,
    }
    rich = card.enrich(ligand_profiles=True, **clients())
    assert rich.prune(ligand_profiles=True).pinned_ref() == card.pinned_ref()
    query = Deck([rich, rich]).query(ligand_deck=chosen)
    first, second = query.proteins.ligand_profiles(output="both")
    assert (
        select(first.value)["status"]["deposited_ligand_measurements"] == "not_queried"
    )
    select(first.value)["binding_sites"].clear()
    assert select(second.value)["binding_sites"]
    assert query.get(ligand_profiles=True)[0] == second.value
    store = sab.KnowledgeStore(tmp_path / "profiles.sqlite")
    restored = store.load(store.save(rich))
    assert restored.proteins.ligand_profiles(ligand_deck=chosen) == second.value
    assert (
        restored.get(ligand_profiles=True, ligand_deck=chosen, output="source")
        == second.sources
    )


def test_failure_and_unverified_assay_cannot_create_negative_finding(chosen):
    class Broken(pdbe_kb.FixturePDBeKBClient):
        def ligand_sites(self, *args, **kwargs):
            raise ConnectorError("Test outage")

    card = protein(
        chembl={},
        bindingdb={},
        ligand_sites=True,
        **{**clients(), "pdbe_kb_client": Broken(DATA)},
    )
    answer = card.proteins.ligand_profiles(output="both", ligand_deck=chosen)
    assert answer.status == "partial"
    assert select(answer.value, CHEMBL)["status"]["binding_sites"] == "unavailable"
    changed = deepcopy(card)
    fact = next(
        f
        for f in changed.source_assertion_store.to_list()
        if f["source"]["name"] == "ChEMBL"
        and f["field_path"] == "relationships.has_bioactivity"
    )
    fact["asserted_value"]["changed"] = True
    rejected = changed.get(ligand_profiles=True, output="both", ligand_deck=chosen)
    assert (
        rejected.status == "partial"
        and rejected.reason == "unverified_ligand_observations"
    )
    assert len(rejected.binding["gaps"]["unverified_relationship_ids"]) == 1
    assert all(s.assertion_id != fact["id"] for s in rejected.sources)
    assert all(CHEMBL not in r["records"] for r in rejected.value)
    assert not any(r["ligand_effects"] for r in rejected.value)


def test_direct_profiles_reuse_the_entry_without_widening_other_columns(chosen):
    pytest.importorskip("molsysmt")

    class Captured(rcsb.FixtureRCSBClient):
        def fetch_structure(self, pdb_id):
            return rcsb.FixtureRCSBClient(DATA / "rcsb_affinity").fetch_structure(
                pdb_id
            )

    client = Captured(DATA / "rcsb_structural_context")
    client.fetch_structure = Mock(wraps=client.fetch_structure)
    options = clients()
    cl = options["chembl_client"]
    cl.bioactivities = Mock(wraps=cl.bioactivities)
    result = sab.get(
        "1SUX",
        selection=[1, 0, 1, 9],
        ligand_profiles=True,
        ligand_site_links=True,
        deposited_ligand_measurements=True,
        ligand_deck=chosen,
        output="both",
        uniprot_client=FixtureUniProtClient(DATA),
        rcsb_client=client,
        **options,
    )
    assert client.fetch_structure.call_count == cl.bioactivities.call_count == 1
    first, second, third, other = result[KEY]
    assert first == third and other.status == "not_applicable"
    for answer, expected in ((first, [350]), (second, [69, 73])):
        row = select(answer.value)
        # The profile cites the protein's has_structure assertion. The
        # independent entry column cites the same input on the PDB Tile.
        (relay,) = row["deposited_ligand_measurements"]
        entry = result["deposited_ligand_measurements"][0]
        (original,) = entry.value
        assert relay == dict(
            original, source_assertion_ids=relay["source_assertion_ids"]
        )
        (receipt,) = [
            s for s in answer.sources if s.locator == ["rcsb_binding_affinity"]
        ]
        assert receipt.assertion_id == relay["source_assertion_ids"][0]
        assert receipt.capture_ref == answer.subject_ref
        assert receipt.revision == entry.sources[0].revision
        assert entry.sources[0].capture_ref.startswith("sabueso:tile/pdb_entry/")
        assert entry.sources[0].assertion_id == original["source_assertion_ids"][0]
        instance = next(s for s in row["binding_sites"] if s["kind"] == "instance")
        assert [
            p["group_index"]
            for p in instance["contact_placements"]
            if p["status"] == "placed"
        ] == expected
        assert instance["ligand_copies"]["matches"][0]["molecule_index"] == 9
    assert all(
        s["kind"] != "instance"
        for r in result["ligand_site_links"][0].value
        for s in r["binding_sites"]
    )
    select(first.value)["binding_sites"].clear()
    assert select(third.value)["binding_sites"]


def test_entry_without_assays_and_a_reviewed_statement_are_independent():
    card = protein(structures=["1SUX"])
    row = select(card.proteins.ligand_profiles())
    assert row["deposited_ligand_measurements"] and not row["ligand_measurements"]
    assert not row["binding_affinities"] and not row["ligand_effects"]
    assert row["status"]["binding_affinities"] == "not_queried"
    assert row["status"]["site_effects"] == "not_curated"
    key = card.add_site_effect(
        pdb_id="1SUX",
        ligand_instance=("BTS", "J"),
        effect="no_effect",
        text="Synthetic test passage only.",
        curator="Test",
        publication="pubmed:15321726",
        locator="Synthetic paragraph A",
    )["source_assertion_id"]
    answer = card.proteins.ligand_profiles(output="both")
    row = select(answer.value)
    assert row["status"]["site_effects"] == "curated"
    (site,) = row["site_effects"]
    assert site["asym_id"] == "J"
    assert site["effects"][0]["effect"] == "no_effect"
    assert not row["ligand_effects"] and not row["ligand_measurements"]
    (citation,) = [c for c in answer.sources if c.assertion_id == key]
    assert citation.locator == "Synthetic paragraph A"
    assert citation.item_indices == (answer.value.index(row),)
    assert not select(answer.value, "pdb.ligand:SO4")["site_effects"]


def test_accession_uses_no_deposit_and_separate_roles(chosen):
    (answer,) = sab.get(
        "P52270",
        ligand_profiles=True,
        ligand_deck=chosen,
        output="both",
        uniprot_client=FixtureUniProtClient(DATA),
        **clients(),
    )
    row = select(answer.value)
    assert row["status"]["deposited_ligand_measurements"] == "not_queried"
    assert row["status"]["site_effects"] == "not_queried"
    assert [r["kind"] for r in row["binding_sites"]] == ["aggregate"]
    assert row["ligand_effects"][0]["role"] == "inhibitor"
    assert (
        select(answer.value, "brenda.compound:80996")["ligand_effects"][0]["source"]
        == "BRENDA"
    )
