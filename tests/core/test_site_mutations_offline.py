"""Overlap is a statement about positions, independent of assay interpretation."""

from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

import sabueso as sab
from sabueso._private.smonitor.warnings import EnrichmentFailedWarning
from sabueso.core.card import Card
from sabueso.core.errors import ArgumentError
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import (
    bindingdb,
    chembl,
    interpro,
    pdb_ccd,
    pdbe_kb,
    rcsb,
    unichem,
)

DATA = Path("temp_data")


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def block(*args, **kwargs):
        pytest.fail("Unexpected network acquisition")

    monkeypatch.setattr("socket.socket.connect", block)


def protein(accession, client=None):
    return sab.get_card(
        accession, resolver=EntityResolver(client or FixtureUniProtClient())
    )


def test_table_has_one_row_per_feature_across_sites_and_public_entry_points():
    card = protein("P52789")
    reading = card.proteins.site_mutations(output="both")
    original = deepcopy(reading)
    rows = sab.mutation_table(reading)
    assert len(rows) == 16
    assert rows == card.mutation_table() == card.to_deck().proteins.mutation_table()
    assert all(row["change_index"] == i for i, row in enumerate(rows))
    assert all(row["rule"] == "protein_mutation_table@1" for row in rows)
    assert all(
        not isinstance(v, (dict, list, tuple)) for row in rows for v in row.values()
    )
    selected = card.mutation_table(site="binding", effect="activity")
    assert selected == card.table("site_mutations", site="binding", effect="activity")
    assert selected == card.proteins.mutation_table(site="binding")
    assert selected == sab.mutation_table([reading, reading], site="binding")
    assert [r["positions"] for r in selected] == ["209", "657"]
    assert len(card.mutation_table(effect="activity")) == 3
    for row in selected:
        change = reading.value[row["change_index"]]
        assert row["binding_positions"] == row["positions"]
        assert row["matched_site_count"] == 2
        assert set(row["ligand_refs"].split("; ")) == {"chebi:4167", "chebi:61548"}
        assert row["description"] == "Decreased hexokinase activity."
        assert row["comparison_status"] == "computed"
        assert row["protein_ref"] == card.pinned_ref()
        assert row["source_assertion_ids"] == change["source_assertion_ids"][0]
        assert set(row["site_assertion_ids"].split("; ")) == {
            key for s in change["binding_sites"] for key in s["source_assertion_ids"]
        }
    assert reading == original
    assert Card.from_dict(card.to_dict()).mutation_table() == rows


def test_activity_filter_keeps_negation_temperature_and_feature_level_references():
    card = protein("P60174")
    (row,) = card.mutation_table(effect="activity")
    assert row["feature_id"] == "VAR_007536"
    assert row["cross_references"] == "dbSNP:rs121964845"
    assert (row["original"], row["positions"], row["alternatives"]) == ("E", "105", "D")
    assert row["topic_rule"] == "mutation_description_topics@1"
    assert "no effect on triose-phosphate isomerase activity" in row["description"]
    assert "temperature-dependent" in row["description"]
    assert (
        row["description"]
        == card.proteins.mutation_effects()[row["change_index"]]["annotation"][
            "description"
        ]
    )
    assert "18562316" in row["pubmed"] and row["eco_codes"] == "ECO:0000269"
    assert row in card.mutation_table(effect="oligomerization")
    assert row in card.mutation_table(effect="stability")
    assert card.mutation_table(position=105) == [row]
    assert card.table("site_mutations", position=105, effect="activity") == [row]
    assert card.to_deck().proteins.mutation_table(position=105) == [row]
    assert not card.mutation_table(position=106, effect="activity")
    assert "no effect" in row["activity_text"]
    assert "changed protein homodimerization" in row["oligomerization_text"]
    assert "temperature-dependent" in row["stability_text"]
    assert row["stability_text"] in row["activity_text"]
    assert not card.mutation_table(site="binding", effect="activity")
    assert not protein("P52270").mutation_table()


def test_table_requires_detailed_consistent_readings_and_keeps_different_snapshots():
    card = protein("P60174")
    reading = card.proteins.site_mutations(output="both")
    enriched = card.enrich(
        site_mutations=True, pdbe_kb_client=pdbe_kb.FixturePDBeKBClient()
    )
    updated = enriched.proteins.site_mutations(output="both")
    assert len(sab.mutation_table((reading, updated))) == 16
    direct = sab.get(
        "P60174",
        site_mutations=True,
        output="both",
        uniprot_client=FixtureUniProtClient(),
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(),
    )
    rows = sab.mutation_table(direct, site="binding")
    assert [r["positions"] for r in rows] == ["171", "232"]
    assert [r["matched_site_count"] for r in rows] == [4, 1]
    assert all(r["site_sources"] == "PDBe-KB" for r in rows)
    assert not sab.mutation_table([])
    for invalid in (
        None,
        reading.value,
        card.proteins.mutation_effects(output="both"),
        replace(reading, selection_rule="unknown"),
        replace(reading, subject_ref=None),
    ):
        with pytest.raises(ArgumentError, match="site_mutations"):
            sab.mutation_table(invalid)
    edited = deepcopy(reading)
    edited.value[0]["annotation"]["description"] = "Different source statement"
    with pytest.raises(ArgumentError, match="copies disagree"):
        sab.mutation_table([reading, edited])
    with pytest.raises(ArgumentError, match="copies disagree"):
        sab.mutation_table([reading, replace(reading, status="conflicting")])
    with pytest.raises(ArgumentError, match="copies disagree"):
        sab.mutation_table([reading, replace(reading, value=reading.value[1:])])


@pytest.mark.parametrize(
    "bad",
    [
        {"site": "linked"},
        {"site": "binidng"},
        {"site": False},
        {"effect": "inhibition"},
        {"effect": "increased"},
        {"effect": ["activity"]},
        {"position": 0},
        {"position": True},
    ],
)
def test_mutation_table_filters_are_scoped_and_checked_before_reading(bad, monkeypatch):
    card = protein("P52270")
    family = card.proteins
    monkeypatch.setattr(family, "site_mutations", lambda **kw: pytest.fail("queried"))
    with pytest.raises(ArgumentError):
        family.mutation_table(**bad)
    with pytest.raises(ArgumentError):
        card.table("site_mutations", **bad)
    with pytest.raises(ArgumentError):
        card.mutation_table(**bad)
    with pytest.raises(ArgumentError):
        sab.mutation_table([], **bad)


def test_table_options_do_not_change_the_ligand_or_curation_vocabularies():
    from sabueso._private.argdigest.argument.effect import digest_effect

    card = protein("P52270")
    for option in ({"output": "both"}, {"return_indices": True}):
        with pytest.raises(ArgumentError):
            card.proteins.mutation_table(**option)
    with pytest.raises(ArgumentError):
        card.table("ligand_site_links", site="binding")
    with pytest.raises(ArgumentError):
        digest_effect("activity")
    assert digest_effect("inhibition") == "inhibition"


def test_two_ligands_per_position_preserve_the_original_effect_and_its_scope():
    card = protein("P52789")
    answers = card.get(site_mutations=True, mutation_effects=True, output="both")
    answer = answers["site_mutations"]
    assert answer.status == "known"
    assert answer.selection_rule == "protein_site_mutations@1"
    assert len(answer.value) == 16
    for row, original in zip(
        answer.value, answers["mutation_effects"].value, strict=True
    ):
        assert {k: row[k] for k in original} == original
        assert row["site_comparison"]["status"] == "computed"
        assert row["site_comparison"]["compared_site_count"] == 30
    hits = [r for r in answer.value if r["binding_sites"]]
    assert [r["positions"] for r in hits] == [[209], [657]]
    for row in hits:
        assert row["kind"] == "mutagenesis"
        assert row["annotation"]["description"] == "Decreased hexokinase activity."
        assert row["description_topics"]["part_indices"]["activity"] == [0]
        assert {s["ligand_ref"] for s in row["binding_sites"]} == {
            "chebi:4167",
            "chebi:61548",
        }
        assert all(s["matched"] == row["positions"] for s in row["binding_sites"])
        assert not any(s["ligand_measurements"] for s in row["binding_sites"])
    assert card.proteins.site_mutations(output="source") == answer.sources
    assert (
        Card.from_dict(card.to_dict()).get(site_mutations=True, output="both") == answer
    )


def test_pdbe_matches_are_traceable_across_direct_enrichment_and_projection(tmp_path):
    original = protein("P60174")
    before = original.proteins.site_mutations()
    assert not any(r["binding_sites"] for r in before)
    assert original.plan_enrichment(site_mutations=True)["sources"] == ["PDBe-KB"]
    pdbe = pdbe_kb.FixturePDBeKBClient(DATA)
    path = tmp_path / "reading.db"
    card = original.enrich(site_mutations=True, pdbe_kb_client=pdbe, store=path)
    answer = card.proteins.site_mutations(output="both")
    assert answer.status == "known"
    assert len(answer.value) == 8
    assert {
        r["positions"][0]: [s["ligand_ref"] for s in r["binding_sites"]]
        for r in answer.value
        if r["binding_sites"]
    } == {
        171: ["pdb.ligand:GOL", "pdb.ligand:NA", "pdb.ligand:PGA", "pdb.ligand:PO4"],
        232: ["pdb.ligand:PGA"],
    }
    for index, row in enumerate(answer.value):
        cited = [s for s in answer.sources if index in s.item_indices]
        assert all(s.capture_ref == card.pinned_ref() for s in cited)
        assert set(row["reference_assertion_ids"] + row["source_assertion_ids"]) <= {
            s.assertion_id for s in cited if s.name == "UniProt"
        }
        assert {s.assertion_id for s in cited if s.name == "PDBe-KB"} == {
            key for site in row["binding_sites"] for key in site["source_assertion_ids"]
        }
    pdbe.ligand_sites = Mock(wraps=pdbe.ligand_sites)
    direct = sab.get(
        "P60174",
        site_mutations=True,
        binding_sites=True,
        uniprot_client=FixtureUniProtClient(),
        pdbe_kb_client=pdbe,
    )
    pdbe.ligand_sites.assert_called_once_with("P60174")
    assert direct["site_mutations"] == [answer.value]
    assert len(direct["binding_sites"][0]) == 12
    reopened = sab.KnowledgeStore(path).load(card.pinned_ref())
    assert reopened.get(site_mutations=True, output="both") == answer
    assert reopened.prune(site_mutations=True).pinned_ref() == original.pinned_ref()
    assert original.proteins.site_mutations() == before


def test_missing_change_failed_provider_and_conflicting_input_stay_distinct():
    tc = protein("P52270")
    empty = tc.proteins.site_mutations(output="both")
    assert empty.status == "not_stated" and empty.value == []
    assert any(
        r["source"] == "PDBe-KB" and r["state"] == "not_queried" for r in empty.coverage
    )
    human = protein("P60174")
    with pytest.warns(EnrichmentFailedWarning):
        partial = human.enrich(
            site_mutations=True,
            pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(failing={"P60174"}),
        )
    answer = partial.proteins.site_mutations(output="both")
    assert answer.status == "partial" and len(answer.value) == 8
    assert any(
        r["source"] == "PDBe-KB" and r["state"] == "unavailable"
        for r in answer.coverage
    )
    human.quality["conflicts"] = [{"field": "features_positional.natural_variant"}]
    conflict = human.proteins.site_mutations(output="both")
    assert conflict.status == "conflicting"
    assert all(
        r["positions"] is None and not r["binding_sites"] for r in conflict.value
    )


def test_canonical_revision_and_site_support_are_independent():
    card = protein("P52789")
    row = next(r for r in card.proteins.site_mutations() if r["positions"] == [209])
    first, second = row["binding_sites"]
    store = card.source_assertion_store
    bad_site = store.get(first["source_assertion_ids"][0])
    bad_site["source_metadata"]["sequence_version"] = 999
    partial = card.proteins.site_mutations(output="both")
    assert partial.status == "partial"
    updated = next(r for r in partial.value if r["positions"] == [209])
    assert updated["site_comparison"]["status"] == "partial"
    assert updated["site_comparison"]["unplaced_site_count"] == 1
    assert updated["binding_sites"] == [second]
    assert not any(c.assertion_id == bad_site["id"] for c in partial.sources)

    store.find_by_field("sequence.primary")[0]["source_metadata"][
        "sequence_version"
    ] = "invalid"
    refused = card.proteins.site_mutations(output="both")
    assert refused.status == "conflicting"
    assert all(r["site_comparison"]["status"] == "not_computed" for r in refused.value)
    assert all(r["positions"] is None and not r["binding_sites"] for r in refused.value)


class SyntheticChanges(FixtureUniProtClient):
    """Attach artificial coordinate probes only inside this test."""

    def __init__(self, *features):
        super().__init__()
        self.features = features

    def fetch_entry(self, accession):
        record, date = super().fetch_entry(accession)
        record["features"].extend(self.features)
        return record, date


def feature(start, end=None, *, original=None, modifier="EXACT"):
    item = {
        "type": "Mutagenesis",
        "description": "Synthetic coordinate control.",
        "location": {
            "start": {"modifier": modifier, "value": start},
            "end": {"modifier": "EXACT", "value": end or start},
        },
    }
    if original is not None:
        item["alternativeSequence"] = {"originalSequence": original}
    return item


def test_unverified_changes_cannot_match_an_equal_number_or_reach_a_native_copy():
    indices, copies = sab.get(
        "1TCD",
        selection=[1, 0, 1],
        return_indices=True,
        site_mutations=True,
        uniprot_client=SyntheticChanges(
            feature(14), feature(14, original="X"), feature(14, modifier="UNCERTAIN")
        ),
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(),
        rcsb_client=rcsb.FixtureRCSBClient(DATA / "rcsb_structural_context"),
        output="both",
    )
    assert indices == [1, 0, 1]
    valid_row, wrong_row, uncertain_row = sab.mutation_table(copies)
    assert valid_row["protein_indices"] == valid_row["placed_protein_indices"] == "1; 0"
    assert valid_row["placement_status"] == "placed"
    assert valid_row["binding_positions"] == "14"
    assert valid_row["reading_status"] == "partial"
    assert sab.mutation_table(copies, site="binding") == [valid_row]
    for row in (wrong_row, uncertain_row):
        assert row["comparison_status"] == "not_computed"
        assert row["positions"] is None and row["source_start"] == 14
        assert not row["binding_positions"] and not row["placed_protein_indices"]
        assert row["placement_status"] == "unmapped"
    assert wrong_row["comparison_reason"] == "original_sequence_mismatch"
    assert uncertain_row["start_modifier"] == "UNCERTAIN"
    for i, answer in zip(indices, copies, strict=True):
        assert answer.status == "partial"
        valid, mismatch, uncertain = answer.value
        assert valid["binding_sites"] and valid["placements"][0]["status"] == "placed"
        assert valid["placements"][0]["molecule_index"] == i
        for site in valid["binding_sites"]:
            matched = [p for p in site["placements"] if p["reference_position"] == 14]
            assert matched == valid["placements"]
        assert mismatch["site_comparison"]["reason"] == "original_sequence_mismatch"
        assert (
            uncertain["site_comparison"]["reason"] == "change_not_on_verified_reference"
        )
        for row in (mismatch, uncertain):
            assert row["site_comparison"]["status"] == "not_computed"
            assert not row["binding_sites"] and not row["functional_sites"]
            assert row["placements"] == [{"molecule_index": i, "status": "unmapped"}]
            assert row["annotation"]["location"]["sequence"]["start"] == 14
    copies[0].value[0]["binding_sites"].clear()
    assert copies[2].value[0]["binding_sites"]


def test_independent_functional_sites_and_ligand_measurements_with_distinct_pins():
    base = protein("P52270", SyntheticChanges(feature(96), feature(71, 75)))
    chem = chembl.FixtureChEMBLClient(DATA)
    card = base.enrich(
        site_mutations=True,
        ligand_measurements=True,
        family_sites=True,
        structures=["1SUX"],
        rcsb_client=rcsb.FixtureRCSBClient(DATA),
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(),
        interpro_client=interpro.FixtureInterProClient(DATA),
        chembl_client=chem,
        bindingdb_client=bindingdb.FixtureBindingDBClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
    )
    ligands = sab.ligand_deck(
        card,
        ligand_refs=["pdb.ligand:BTS", "chembl:CHEMBL1161789"],
        chembl_client=chem,
        ccd_client=pdb_ccd.FixtureCCDClient(DATA),
    )
    answer = card.proteins.site_mutations(ligand_deck=ligands, output="both")
    active, span = answer.value
    active_row, span_row = sab.mutation_table(answer)
    assert active_row["active_positions"] == active_row["family_positions"] == "96"
    assert [active_row] == card.mutation_table(site="active", ligand_deck=ligands)
    assert active_row in card.proteins.mutation_table(
        site="family", ligand_deck=ligands
    )
    assert span_row["positions"] == "71; 72; 73; 74; 75"
    assert "CHEMBL5138431" not in str(span_row)
    assert span_row["ligand_deck_snapshot"] == ligands.snapshot_id()
    raw = card.proteins.site_mutations(output="both")
    assert len(sab.mutation_table([answer, raw])) == 4
    assert {"ChEMBL", "BindingDB"} <= {
        c["source"]
        for c in answer.coverage
        if c["area"] == "relationships.has_bioactivity" and c["state"] == "known"
    }
    assert not active["binding_sites"]
    assert {s["kind"] for s in active["functional_sites"]} == {
        "active_site",
        "family_site",
    }
    assert all(s["matched"] == [96] for s in active["functional_sites"])
    assert {s["source_assertion_id"] for s in active["functional_sites"]} <= {
        s.assertion_id for s in answer.sources if 0 in s.item_indices
    }
    bts, instance = [
        s for s in span["binding_sites"] if "pdb.ligand:BTS" in s["ligand_records"]
    ]
    assert bts["kind"] == "aggregate" and instance["kind"] == "instance"
    assert bts["positions"] == [71, 75, 102]
    assert bts["matched"] == instance["matched"] == [71, 75]
    assert bts["measurement_scope"] == "ligand_only"
    assert {m["source"] for m in bts["ligand_measurements"]} == {"ChEMBL", "BindingDB"}
    assert any(
        m["assay"] == "CHEMBL5138431" and m["type"] == "IC50"
        for m in bts["ligand_measurements"]
    )
    assert {
        key for m in bts["ligand_measurements"] for key in m["source_assertion_ids"]
    } <= {s.assertion_id for s in answer.sources if s.item_indices == (1,)}
    external = [s for s in answer.sources if s.capture_ref != card.pinned_ref()]
    assert {s.capture_ref for s in external} == {c.pinned_ref() for c in ligands.cards}
    assert all(s.item_indices == (1,) for s in external)
    assert set(span_row["identity_assertion_ids"].split("; ")) == {
        s.assertion_id for s in external
    }
    assert not active_row["identity_assertion_ids"]
