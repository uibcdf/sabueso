"""Read reported protein sites without merging observations or residue axes."""

from collections import Counter
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from runpy import run_path
from unittest.mock import Mock

import pytest

import sabueso as sab
from sabueso._private.smonitor.warnings import EnrichmentFailedWarning
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, ConnectorError
from sabueso.resolver import EntityResolver, FixtureRCSBClient, FixtureUniProtClient
from sabueso.tools.db import interpro, pdbe_kb

DATA = Path("temp_data")
BTS = "pdb.ligand:BTS"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def refuse(*args, **kwargs):
        pytest.fail("Unexpected network access")

    monkeypatch.setattr("socket.socket.connect", refuse)


def protein(accession="P52270", **options):
    return sab.get_card(
        accession,
        resolver=EntityResolver(
            FixtureUniProtClient(DATA), rcsb_client=FixtureRCSBClient(DATA)
        ),
        **options,
    )


def test_reopen_public_site_to_assay_walkthrough(tmp_path):
    journey = run_path("examples/user_journeys/reported_sites.py")
    active, sites, rows = journey["walkthrough"](DATA, tmp_path)
    assert len(rows) == 4
    assert {r["affinity_status"] for r in rows} == {"not_stated"}
    assert {r["site_effect_status"] for r in rows} == {"not_curated"}
    assert {r["category"] for r in rows} == {"assay", "deposit", "role"}
    measurements = [r for r in rows if r["category"] == "assay"]
    assert [r["residue_labels"] for r in active] == ["H96", "E168"]
    assert [r["source"] for r in sites] == ["PDBe-KB", "RCSB PDB"]
    assert {r["residue_labels"] for r in sites} == {"R71; F75; Y102"}
    assert len(measurements) == 2
    assert {r["molecule_ref"]: r["role"] for r in measurements} == {
        "chembl:CHEMBL1161789": "inhibitor",
        "bindingdb:50597989": None,
    }
    assert (
        len({(r["protein_ref"], r["ligand_deck_snapshot"]) for r in sites + rows}) == 1
    )
    for row in measurements:
        assert row["endpoint"] == "IC50" and row["value"].to(
            "micromolar"
        ).magnitude == pytest.approx(33)
        assert row["source_assertion_ids"] and row["identity_assertion_ids"]
        assert row["link_scope"] == "ligand_only"


def test_tc_reuses_original_observations_and_keeps_independent_site_definitions(
    tmp_path,
):
    base = protein()
    assert base.describe_property("reported_sites")["direct_sources"] == [
        "UniProt",
        "PDBe-KB",
    ]
    assert base.plan_enrichment(reported_sites=True)["sources"] == ["PDBe-KB"]
    basic = base.get(reported_sites=True, output="both")
    assert "PDBe-KB" in basic.explain()["unchecked_in_enrichment"]
    assert [row["residue_labels"] for row in sab.site_table(basic)] == [
        "N12",
        "K14",
        "H96",
        "E168",
    ]
    card = base.enrich(
        reported_sites=True,
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA),
        structures=["1SUX"],
        rcsb_client=FixtureRCSBClient(DATA),
        family_sites=True,
        interpro_client=interpro.FixtureInterProClient(DATA),
    )
    answer = card.proteins.reported_sites(output="both")
    assert (
        answer.status == "known" and answer.selection_rule == "protein_reported_sites@1"
    )
    assert answer.sources == card.get(reported_sites=True, output="source")
    original = deepcopy(answer)
    rows = sab.site_table(answer)
    assert not rows.placements()
    assert rows.placements().explain()["reason"] == "no_native_placements"
    assert "molecular_system" in repr(rows.placements())
    assert not sab.site_table([]).placements()
    assert rows == card.site_table() == card.to_deck().proteins.site_table()
    assert len(rows) == len(answer.value) == 21
    assert Counter(r["site"] for r in rows) == {"binding": 16, "active": 2, "family": 3}
    assert len({tuple(r) for r in rows}) == 1
    assert len(card.proteins.binding_sites()) == 16
    for index, row in enumerate(rows):
        assert row["site_index"] == index and row["support_status"] == "supported"
        assert (
            row["rule"] == "protein_site_table@1"
            and row["protein_ref"] == card.pinned_ref()
        )
        assert all(
            v is None or isinstance(v, (str, int, float, bool)) for v in row.values()
        )
        site = answer.value[index]
        ids = {s.assertion_id for s in answer.sources if index in s.item_indices}
        assert (
            set(site["source_assertion_ids"] + site["reference_assertion_ids"]) <= ids
        )
        assert all(o["source_assertion_id"] in ids for o in site["overlaps"])
    active = card.table("reported_sites", site="active")
    assert [(r["residue_labels"], r["description"]) for r in active] == [
        ("H96", "Electrophile"),
        ("E168", "Proton acceptor"),
    ]
    binding = sab.site_table(answer, position=14, site="binding")
    assert [r["ligand_ref"] for r in binding] == [
        None,
        "pdb.ligand:SO4",
        "pdb.ligand:SO4",
    ]
    assert binding[0]["ligand_name"] == "substrate"
    assert not card.site_table(position=14, site="active")
    family = card.proteins.site_table(position=14, site="family")
    assert {r["signature"] for r in family} == {"cd00311"}
    assert (
        next(r for r in family if r["description"] == "catalytic triad")["positions"]
        == "14; 96; 168"
    )
    bts = card.table("reported_sites", position=71, ligand_ref=BTS)
    assert [(r["kind"], r["asym_id"]) for r in bts] == [
        ("aggregate", None),
        ("instance", "J"),
    ]
    assert all(
        r["residue_labels"] == "R71; F75; Y102" and r["structures"] == "pdb:1SUX"
        for r in bts
    )
    assert not card.site_table(position=14, ligand_ref=BTS)
    assert answer == original
    store = sab.KnowledgeStore(tmp_path / "sites.sqlite")
    reopened = store.load(store.save(card))
    assert reopened.proteins.reported_sites(output="both") == answer
    assert reopened.site_table() == rows
    aggregate, instance = reopened.site_table(ligand_ref=BTS)
    assert aggregate["source_ref"] is None
    assert (
        instance["source_ref"]
        == f"{card.pinned_ref()}#{instance['source_assertion_ids']}"
    )
    fact = store.source_assertion(instance["source_ref"])
    assert fact["source"]["record_id"] == "1SUX"
    assert instance["publication"] == "pubmed:15321726"
    assert instance["doi"] == "10.1016/j.jmb.2004.06.056"
    assert aggregate["publication"] is None
    assert "pubmed:15321726" in repr(reopened.site_table(ligand_ref=BTS))
    assert (
        answer.value[instance["site_index"]]["primary_citation"]
        == (fact["asserted_value"]["primary_citation"])
    )
    assert (
        instance["relationship_id"]
        == answer.value[instance["site_index"]]["relationship_id"]
    )
    assert (
        reopened.prune(
            reported_sites=True, structures=True, family_sites=True
        ).pinned_ref()
        == base.pinned_ref()
    )


def test_direct_shared_requests_per_copy_and_complete_selective_rows():
    client = pdbe_kb.FixturePDBeKBClient(DATA)
    client.ligand_sites = Mock(wraps=client.ligand_sites)
    indices, columns = sab.get(
        "1TCD",
        selection=[1, 0, 1],
        return_indices=True,
        reported_sites=True,
        binding_sites=True,
        annotated_active_sites=True,
        output="both",
        uniprot_client=FixtureUniProtClient(),
        pdbe_kb_client=client,
        rcsb_client=FixtureRCSBClient(DATA / "rcsb_structural_context"),
    )
    client.ligand_sites.assert_called_once()
    assert indices == [1, 0, 1]
    answers = columns["reported_sites"]
    assert answers[0] == answers[2] and answers[0] != answers[1]
    rows = sab.site_table(answers)
    assert len(rows) == 10
    assert all(r["protein_indices"] == "1; 0" for r in rows)
    assert all(
        r["placed_protein_indices"] == "1; 0" for r in rows if r["site"] == "active"
    )
    for i, answer in enumerate(answers):
        active = [s for s in answer.value if s["site"] == "active"]
        assert [s["placements"] for s in active] == [
            s["placements"] for s in columns["annotated_active_sites"][i].value
        ]
        assert len(columns["binding_sites"][i].value) == 8
    (row,) = sab.site_table(answers, ligand_ref=BTS)
    assert row["entry"] == "pdb:1TCD" and row["structures"] == "pdb:1SUX"
    assert not row["contact_groups"] and not row["ligand_indices"]
    # Keep the whole reported site on each input, including repeated copies.
    selected = sab.site_table(answers, position=71, ligand_ref=BTS)
    locations = selected.placements()
    assert len(selected) == 1 and len(locations) == 9
    assert [p["molecule_index"] for p in locations] == [1] * 3 + [0] * 3 + [1] * 3
    assert [p["input_index"] for p in locations] == [0] * 3 + [1] * 3 + [2] * 3
    assert [p["reference_position"] for p in locations] == [71, 75, 102] * 3
    assert [p["group_index"] for p in locations] == [
        316,
        320,
        347,
        67,
        71,
        98,
        316,
        320,
        347,
    ]
    assert locations.explain()["filters"] == {"position": 71, "ligand_ref": BTS}
    assert locations.explain()["matched"] == 9 and selected.explain()["matched"] == 1
    assert "group_index" in locations._repr_html_()
    assert "input_index" in locations.summary()[0]
    for p in locations:
        original = answers[p["input_index"]].value[p["site_index"]]
        assert p["source_assertion_ids"] == "; ".join(original["source_assertion_ids"])
        assert p["reference"] == "uniprot:P52270"
        assert "contact_groups" not in p
        assert all(
            v is None or isinstance(v, (str, int, float, bool)) for v in p.values()
        )
    locations[0]["residue_label"] = "<b>changed</b>"
    assert "&lt;b&gt;" in locations._repr_html_()
    assert selected.placements()[0]["residue_label"] == "R71"
    edited = deepcopy(answers[0])
    edited.value[row["site_index"]]["placements"][0]["molecule_index"] = 0
    with pytest.raises(ArgumentError, match="another molecule"):
        sab.site_table(edited, ligand_ref=BTS)
    edited.value[row["site_index"]]["placements"][0]["molecule_index"] = 1
    edited.value[row["site_index"]]["placements"][0]["reference_position"] = 42
    with pytest.raises(ArgumentError, match="disagrees with the reference"):
        sab.site_table(edited, ligand_ref=BTS)
    answers[0].value[0]["positions"].clear()
    assert answers[2].value[0]["positions"] == [12]
    assert columns["binding_sites"][0].value[0]["positions"] == [12]


def test_atp_labels_do_not_merge_and_repeated_deck_members_share_a_reading():
    card = protein("P52789")
    answers = Deck([card, protein(), card]).proteins.reported_sites(output="both")
    rows = sab.site_table(answers, ligand_ref="chebi:30616")
    assert Counter(r["ligand_label"] for r in rows) == {"1": 3, "2": 5}
    assert all(
        r["ligand_name"] == "ATP" and r["member_indices"] == "0; 2" for r in rows
    )
    (span,) = sab.site_table(answers, position=85, ligand_ref="chebi:30616")
    assert span["source_start"] == 84 and span["source_end"] == 89
    assert span["positions"] == "84; 85; 86; 87; 88; 89"
    assert span["positions"] == rows[1]["positions"]


def test_failed_lookup_keeps_annotations_and_a_partial_answer():
    client = pdbe_kb.FixturePDBeKBClient(DATA)
    client.ligand_sites = Mock(side_effect=ConnectorError("Synthetic outage"))
    with pytest.warns(EnrichmentFailedWarning):
        (answer,) = sab.get(
            "P52270",
            reported_sites=True,
            output="both",
            pdbe_kb_client=client,
            uniprot_client=FixtureUniProtClient(DATA),
        )
    assert answer.status == "partial"
    assert "PDBe-KB" in answer.explain()["coverage_by_state"]["unavailable"]
    assert {row["source"] for row in sab.site_table(answer)} == {"UniProt"}
    assert len(sab.site_table(answer, site="active")) == 2
    assert all(r["reading_status"] == "partial" for r in sab.site_table(answer))


def test_unsupported_annotation_and_aggregate_keep_the_original_without_placement():
    card = protein(ligand_sites=True, pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA))
    node = card.sections["features_positional"]["active_site"]
    node["value"][0]["location"]["sequence"]["start"] = 14
    (bts,) = card.site_table(ligand_ref=BTS)
    card.source_assertion_store.get(bts["source_assertion_ids"])["asserted_value"][
        "object_ref"
    ] = "pdb.ligand:SO4"
    answer = card.get(reported_sites=True, output="both")
    assert answer.status == "partial"
    unknown = [r for r in sab.site_table(answer) if r["support_status"] == "unverified"]
    assert len(unknown) == 2
    assert all(not r["source_assertion_ids"] for r in unknown)
    assert any(
        r["unverified_assertion_ids"] == bts["source_assertion_ids"] for r in unknown
    )
    assert bts["source_assertion_ids"] not in {s.assertion_id for s in answer.sources}
    assert all(r["positions"] is None and r["residue_labels"] is None for r in unknown)
    assert any(r["source_start"] == 14 for r in unknown)
    assert not sab.site_table(answer, position=14, site="active")
    assert not sab.site_table(answer, ligand_ref=BTS)
    assert any(r["residue_labels"] == "E168" for r in sab.site_table(answer))


def test_site_filters_validate_before_reading_and_reject_inconsistent_copies(
    monkeypatch,
):
    card = protein()
    family = card.proteins
    answer = family.reported_sites(output="both")
    monkeypatch.setattr(
        family, "reported_sites", lambda **kw: pytest.fail("read before validation")
    )
    for options in (
        {"site": "linked"},
        {"position": 0},
        {"position": True},
        {"ligand_ref": "BTS"},
        {"ligand_ref": ["chebi:30616"]},
        {"output": "both"},
        {"return_indices": True},
    ):
        with pytest.raises(ArgumentError):
            family.site_table(**options)
    for invalid in (
        None,
        answer.value,
        replace(answer, selection_rule="old"),
        replace(answer, subject_ref=None),
        card.get(binding_sites=True, output="both"),
    ):
        with pytest.raises(ArgumentError, match="reported_sites"):
            sab.site_table(invalid)
    with pytest.raises(ArgumentError):
        card.get_residue(None)
    with pytest.raises(ArgumentError):
        card.table("reported_sites", site="linked")
    with pytest.raises(ArgumentError):
        card.table("ligand_site_links", site="family")
    edited = deepcopy(answer)
    edited.value[0]["positions"] = [1]
    with pytest.raises(ArgumentError, match="copies disagree"):
        sab.site_table([answer, edited], site="family")
    with pytest.raises(ArgumentError, match="copies disagree"):
        sab.site_table([answer, replace(answer, value=answer.value[:1])])
    assert sab.site_table([]) == []
