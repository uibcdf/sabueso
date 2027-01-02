"""Follow each assay on a typed, saved TIM comparison without a source call."""

import socket
from copy import deepcopy
from pathlib import Path

import pytest
import pyunitwizard as puw

import sabueso as sab
from examples.user_journeys.paired_assays import FORM, capture
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.core.molecular_query import MolecularQuery


@pytest.fixture(scope="module", autouse=True)
def offline():
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(socket.socket, "connect", lambda *_: pytest.fail("network"))
        yield


@pytest.fixture(scope="module")
def saved(tmp_path_factory):
    before, after = capture(Path("temp_data"))
    store = sab.KnowledgeStore(tmp_path_factory.mktemp("assays") / "tim.sqlite")
    first = before.save(store, "tim")
    second = after.save(store, "tim")
    return store.load_reading(first), store.load_reading(second)


def test_reading_owns_its_inputs_and_reuses_the_verified_snapshot(saved, monkeypatch):
    from sabueso.core.deck import Deck
    from sabueso.core.protein_reading import ProteinReading

    original = saved[1]
    deck = deepcopy(original._deck)
    packet = original.packet
    reading = ProteinReading(deck, packet)
    pin = deck.snapshot_id()
    assert reading.snapshot_id() == pin
    deck.meta["answers"].clear()
    deck.cards[0].meta.clear()
    packet.entities.clear()
    rows = reading.assays(ligand_ref=FORM, endpoint="IC50")
    assert len(rows) == 5 and rows.explain()["snapshot"] == pin
    rows[0]["measurement"].clear()
    rows[0]["identity"].clear()
    rows[0]["sources"].clear()
    reading.proteins["subject"].meta.clear()
    reading.ligand_deck.meta.clear()
    reading.packet.entities.clear()
    reading.answers.clear()
    reading.comparison.clear()
    assert reading._deck.snapshot_id() == pin

    def unexpected(*args, **kwargs):
        pytest.fail("A view rehashed the entire reading.")

    monkeypatch.setattr(Deck, "snapshot_id", unexpected)
    monkeypatch.setattr("sabueso.core.protein_reading.deck_snapshot_id", unexpected)
    assert reading.snapshot_id() == pin
    assert reading.assays(ligand_ref=FORM, endpoint="IC50") == original.assays(
        ligand_ref=FORM, endpoint="IC50"
    )
    assert reading.plan_ligand_deck(limit=1)["reading_snapshot"] == pin


def test_compare_one_form_in_either_direction(saved, monkeypatch):
    initial, reading = saved
    monkeypatch.setattr(MolecularQuery, "_read", lambda *_: pytest.fail("new query"))
    old = initial.assays(ligand_ref=FORM, endpoint="IC50")
    assert len(old) == 2 and all(row["other_role"] is None for row in old)
    rows = reading.assays(ligand_ref=FORM, endpoint="IC50")
    assert [r["role"] for r in rows] == ["subject"] * 4 + ["comparator"]
    assert [r["other_count"] for r in rows] == [1, 1, 1, 1, 4]
    assert [r["pubmed"] for r in rows] == ["20889239", "35189560"] * 2 + ["23406473"]
    assert [
        puw.get_value(r["normalized"], to_unit="micromolar") for r in rows
    ] == pytest.approx([3.5] * 4 + [100])
    assert all(r["site_status"] == "unresolved_identity" for r in rows)
    for ref in ("bindingdb:246596", "bindingdb:50332795", rows[0]["anchors"]):
        assert (
            reading.assays(ligand_ref=ref, endpoint="IC50").summary() == rows.summary()
        )
    assert "other_count" in repr(rows) and "<table" in rows._repr_html_()
    assert rows.explain()["snapshot"] == reading.snapshot_id()
    assert len(reading.assays(ligand_ref=FORM, endpoint="inhibition_assays")) == 7
    assert [
        r["other_role"] for r in reading.assays(ligand_ref=FORM, endpoint="Inhibition")
    ] == [[], []]


def test_measurements_and_citations_round_trip_on_their_original_axes(saved):
    reading = saved[1]
    rows = reading.assays()
    answers = {
        role: reading.get(role=role, ligand_profiles=True, output="both")
        for role in ("subject", "comparator")
    }
    assert (
        len(rows) == 533
        and len({(r["role"], r["relationship_id"]) for r in rows}) == 533
    )
    for row in rows:
        answer = answers[row["role"]]
        profile = answer.value[row["profile_index"]]
        assert (
            row["measurement"]
            == profile["ligand_measurements"][row["measurement_index"]]
        )
        assert {c.assertion_id for c in row["sources"]} == set(
            row["measurement"]["source_assertion_ids"]
        )
        assert all(
            c in answer.sources and row["profile_index"] in c.item_indices
            for c in row["sources"]
        )
        for pointer in row["other_role"] or ():
            peer = answers[pointer["role"]].value[pointer["profile_index"]]
            assert peer["identity"]["anchors"] == profile["identity"]["anchors"]
            assert (
                peer["ligand_measurements"][pointer["measurement_index"]]["type"]
                == row["type"]
            )
    assert len(reading.assays(endpoint="affinity")) == 11
    assert (
        sum(
            r["result_status"] == "not_determined"
            for r in rows
            if r["role"] == "subject"
        )
        == 185
    )
    assert any(r["relation"] == ">" for r in rows)
    assert any(r["other_role"] is None for r in rows)


def test_direct_measurement_and_site_citations_are_distinct(saved):
    reading = saved[1]
    rows = reading.assays(ligand_ref="pdb.ligand:BTS", pubmed="pubmed:35189560")
    assert len(rows) == 2 and all(r["link_scope"] == "ligand_only" for r in rows)
    for row in rows:
        assert {c.name for c in row["sources"]} == {row["source"]}
        assert {"PDB CCD", "RCSB PDB", "UniChem"} <= {
            c.name for c in row["profile_sources"]
        }
        for citation in row["profile_sources"]:
            assert reading.source_assertion(citation)["id"] == citation.assertion_id
    assert rows[0]["assay_description_status"] == "not_supplied"
    assert rows[1]["assay_description_status"] == "reported"
    assert rows[1]["assay_assertion_id"] in {c.assertion_id for c in rows[1]["sources"]}
    assert rows[1]["site_structures"] == "pdb:1SUX"
    rows[0]["measurement"]["source_assertion_ids"].clear()
    rows[0]["binding_sites"].clear()
    assert reading.assays(ligand_ref="pdb.ligand:BTS")[0]["binding_sites"]


def test_filters_preserve_original_denominators_and_overlap(saved):
    reading = saved[1]
    rows = reading.assays(ligand_ref=FORM, endpoint="IC50", pubmed=20889239)
    assert len(rows) == 2
    tc, human = rows.explain()["inputs"]
    assert (tc["measurements"], tc["candidates"], tc["matched"]) == (510, 6, 2)
    assert tc["candidate_context"]["with_description"] == 4
    assert (human["measurements"], human["candidates"], human["matched"]) == (23, 1, 0)
    (group,) = tc["assay_context"]["shared_values"]
    assert group["row_indices"] == [0, 1] and group["independence"] == "unresolved"
    (term,) = reading.assays(
        ligand_ref=FORM, endpoint="IC50", assay_description="AFTER 2 HRS"
    )
    assert term["assay"] == "CHEMBL1641188" and term["activity_time"] is None
    assert not reading.assays(ligand_ref=FORM, assay_variant="WT")
    assert not reading.assays(ligand_ref=FORM, role="comparator", endpoint="Inhibition")
    assert not reading.assays(ligand_ref="pdb.ligand:GOL")
    assert all(
        i["matching_profiles"]
        for i in reading.assays(ligand_ref="pdb.ligand:GOL").explain()["inputs"]
    )
    assert not any(
        i["matching_profiles"]
        for i in reading.assays(ligand_ref="chembl:CHEMBL999999999").explain()["inputs"]
    )


def test_reject_unsupported_selections_and_inconsistent_pairs(saved):
    reading = saved[1]
    for opts in (
        {"role": "both"},
        {"pubmed": True},
        {"endpoint": "ic50"},
        {"ligand_ref": "BTS"},
        {"assay_description": " "},
        {"assay_variant": False},
    ):
        with pytest.raises(ArgumentError):
            reading.assays(**opts)
    damaged = deepcopy(reading)
    pairs = damaged._deck.meta["comparison"]["ligands"]["profiles"]
    shared = next(
        p for p in pairs if p["subject"] and p["comparator"] and p["endpoints"]
    )
    pointer = shared["endpoints"][0]["subject"][0]
    index = pointer["measurement_index"]
    for invalid in (5, float(index)):
        pointer["measurement_index"] = invalid
        with pytest.raises(StorageError, match="pointers"):
            damaged.assays(ligand_ref=FORM)


def test_single_protein_and_missing_property(saved):
    card = saved[1].proteins["comparator"]
    query = sab.KnowledgeQuery("P60174", aspects=["identity"])
    single = query.capture(card, ligand_profiles=True)
    assert len(single.assays()) == 23 and all(
        r["other_role"] is None for r in single.assays()
    )
    with pytest.raises(ArgumentError, match="comparator"):
        single.assays(role="comparator")
    with pytest.raises(ArgumentError, match="ligand_profiles"):
        query.capture(card, canonical_sequence=True).assays()
