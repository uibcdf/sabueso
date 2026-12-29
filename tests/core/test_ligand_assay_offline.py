"""Trace measured forms and shared publication values without pooling experiments."""

import runpy
import socket
from collections import Counter
from copy import deepcopy
from dataclasses import replace

import pytest

import sabueso as sab
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import chembl


@pytest.fixture(scope="module", autouse=True)
def offline():
    def forbidden(*args, **kwargs):
        pytest.fail("A captured assay review must not query the network.")

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(socket.socket, "connect", forbidden)
        yield


@pytest.fixture(scope="module")
def panel():
    example = runpy.run_path("examples/user_journeys/tctim_ligands.py")
    return example["assay_capture"]("temp_data")


def test_the_two_projections_keep_all_assays_and_independent_origins(panel):
    card, deck, reading = panel
    profiles = card.get(ligand_profiles=True, ligand_deck=deck, output="both")
    for table, answer in (
        (sab.ligand_table, reading),
        (sab.ligand_profile_table, profiles),
    ):
        rows = table(answer, endpoint="IC50")
        info = rows.explain()["assay_context"]
        assert "different chemical keys" in repr(rows)
        assert "different chemical keys" in rows._repr_html_()
        frame = sab.to_dataframe(rows, units={"activity_time": "minute"})
        assert list(frame["activity_time [minute]"].dropna()) == [120] * 4
        assert info["rule"] == "ligand_assay_overlap@1"
        assert info["measurements"] == len(rows) == 38
        assert info["supported_pmids"] == 4
        assert info["with_description"] == 21
        assert info["activity_time_statuses"] == {
            "not_supplied": 17,
            "not_stated": 17,
            "reported": 4,
        }
        assert len({r["group"] for r in rows}) == 38
        assert sum(r["relation"] == ">" for r in rows) == 1
        groups = info["shared_values"]
        assert Counter(g["identity"] for g in groups) == {
            "same_anchor": 15,
            "different_anchors": 2,
        }
        differences = set()
        for group in groups:
            a, b = [rows[i] for i in group["row_indices"]]
            assert group["relationship_ids"] == [
                a["relationship_id"],
                b["relationship_id"],
            ]
            assert a["relation"] == b["relation"] == "="
            assert a["pubmed"] == b["pubmed"] == group["pubmed"]
            assert {a["source"], b["source"]} == {"ChEMBL", "BindingDB"}
            if group["identity"] == "different_anchors":
                assert a["anchors"] != b["anchors"]
                differences.add(tuple(sorted([a["molecule_ref"], b["molecule_ref"]])))
            else:
                assert a["anchors"] == b["anchors"]
        assert differences == {
            ("bindingdb:50597994", "chembl:CHEMBL5172018"),
            ("bindingdb:50597991", "chembl:CHEMBL5198783"),
        }
        by_id = {row["activity_id"]: row for row in rows}
        iodide, other = by_id[24815547], by_id[24815544]
        assert iodide["parent_ref"] == "chembl:CHEMBL5221269"
        assert iodide["assay_description"] != other["assay_description"]
        assert iodide["activity_time"].to("minute").magnitude == 120
        assert (
            other["activity_property_count"] == 1
            and other["assay_parameter_count"] == 0
        )
        assert by_id[5108671]["activity_time"] is None
        assert by_id[5108671]["activity_property_count"] == 0
        assert all(
            r["activity_time"] is None for r in rows if r["source"] == "BindingDB"
        )
        assert all(
            r["activity_assertion_id"] in r["source_assertion_ids"] for r in rows
        )
        iodide["activity_time"].ito("minute")
        groups.clear()
        original = rows.explain()["assay_context"]
        assert len(original["shared_values"]) == 17
        assert (
            table([answer, answer], endpoint="IC50").explain()["assay_context"]
            == original
        )
        assert "assay_context" not in table(answer, endpoint="Ki").explain()
        kd = table(answer, endpoint="Kd").explain()["assay_context"]
        assert kd["measurements"] == 1 and not kd["shared_values"]


def test_scope_and_unknown_identity(panel):
    _, _, reading = panel
    other = replace(
        reading,
        value=deepcopy(reading.value),
        subject_ref=reading.subject_ref + "#different",
    )
    combined = sab.ligand_table([reading, other], endpoint="IC50")
    assert "assay_context" not in combined.explain()
    for form in other.value:
        form["identity"].update(status="unresolved", anchors=[])
    info = sab.ligand_table(other, endpoint="IC50").explain()["assay_context"]
    assert {entry["identity"] for entry in info["shared_values"]} == {"unresolved"}


def test_labels_beyond_the_preview_stay_visible_in_both_tables(panel):
    card, deck, links = panel
    profiles = card.get(ligand_profiles=True, ligand_deck=deck, output="both")
    for table, answer in (
        (sab.ligand_table, links),
        (sab.ligand_profile_table, profiles),
    ):
        # Synthetic projection with a variant outside the first five rows.
        rows = table(answer, endpoint="IC50")
        target = next(r for r in rows[5:] if r["source"] == "ChEMBL")
        sample = replace(answer, value=deepcopy(answer.value))
        (measurement,) = [
            m
            for group in sample.value
            for m in group["ligand_measurements"]
            if m["relationship_id"] == target["relationship_id"]
        ]
        measurement["assay_record"]["variant_mutation"] = "V50M"
        mixed = table(sample, endpoint="IC50")
        assert all(r["assay_variant"] is None for r in mixed[:5])
        assert "assay_variant" not in rows.summary()[0]
        assert "Variant labels" not in repr(rows)
        assert "Variant labels on 1 of 38 assay rows" in repr(mixed)
        assert "<br>Variant labels" in mixed._repr_html_()
        assert "Check descriptions for rows without labels" in mixed._repr_html_()
        summary = mixed.summary()
        assert [r["assay_variant"] for r in summary if r["assay_variant"]] == ["V50M"]
        assert [(r["pubmed"], r["assay"]) for r in summary] == [
            (r["pubmed"], r["assay"]) for r in rows
        ]
        context = mixed.explain()["assay_context"]
        assert context["variant_labels"] == {"V50M": 1}
        assert context["without_variant_label"] == 37
        assert (
            context["shared_values"] == rows.explain()["assay_context"]["shared_values"]
        )
        assert "Variant labels" not in repr(table(sample, endpoint="Kd"))


def test_ineligible_values_and_ambiguous_forms_remain_individual_rows(panel):
    _, _, reading = panel
    # Four rows from the same article have IC50 = 3 µM. A coincidence
    # on the number cannot turn these two forms into four source pairs.
    selected = []
    for form in reading.value:
        values = [
            m
            for m in form["ligand_measurements"]
            if m["type"] == "IC50" and m["value"] == 3000
        ]
        if values:
            selected.append(deepcopy(dict(form, ligand_measurements=values)))
    subset = replace(reading, value=selected)

    def shared():
        rows = sab.ligand_table(subset)
        assert len(rows) == 4
        return rows.explain()["assay_context"]["shared_values"]

    assert len(shared()) == 2
    for i, form in enumerate(selected):
        form["identity"]["anchors"] = [f"synthetic:{i}"]
    (ambiguous,) = shared()
    assert ambiguous["identity"] == "multiple_candidates"
    assert ambiguous["row_indices"] == list(range(4))
    first, second = [
        m
        for form in selected
        for m in form["ligand_measurements"]
        if m["source"] == "ChEMBL"
    ]
    first["copy"] = True
    second["normalized_upper"] = second["normalized"]
    assert not shared()
    second["normalized_upper"] = None
    second["relation"] = ">"
    assert not shared()
    second["relation"] = "="
    second["assay_context"]["pubmed_supported"] = False
    assert not shared()


TIME = {
    "standard_type": "TIME",
    "standard_value": "2.0",
    "standard_units": "hr",
    "standard_relation": "=",
    "result_flag": 0,
}


def _one(props):
    class Sample(chembl.FixtureChEMBLClient):
        def bioactivities(self, target, **options):
            result = super().bioactivities(target, **options)
            a = next(r for r in result["activities"] if r["activity_id"] == 24815544)
            a.update(props)
            return dict(result, activities=[a], total_count=1)

    return sab.get_card(
        "P52270",
        resolver=EntityResolver(FixtureUniProtClient("temp_data")),
        chembl={},
        chembl_client=Sample(),
    )


@pytest.mark.parametrize(
    "props,status",
    [
        ({}, "not_retained"),
        ({"activity_properties": None}, "stated_null"),
        ({"activity_properties": []}, "not_stated"),
        ({"activity_properties": [TIME, TIME]}, "ambiguous"),
        ({"activity_properties": [None]}, "unsupported"),
        *[
            ({"activity_properties": [dict(TIME, **kw)]}, "unsupported")
            for kw in [
                {"standard_value": "nan"},
                {"standard_value": True},
                {"standard_value": "-1"},
                {"standard_relation": ">"},
                {"result_flag": 1},
                {"result_flag": False},
                {"standard_units": "nM"},
            ]
        ],
    ],
)
def test_no_inference_from_description_or_unsupported_time(props, status):
    (r,) = _one(props).ligand_table()
    assert "2 hrs" in r["assay_description"]
    assert r["activity_time"] is None and r["activity_time_status"] == status


def test_assertions_reopening_and_untrusted_citations(tmp_path):
    card = _one({"activity_properties": [TIME]})
    pin = card.pinned_ref()
    store = sab.KnowledgeStore(tmp_path / "study.sqlite")
    fresh = store.load(store.save(card))
    (m,) = fresh.get(ligand_measurements=True)
    (r,) = fresh.ligand_table()
    assert r["activity_time"].to("hour").magnitude == 2
    assert r["assay_context_rule"] == "ligand_assay_context@1"
    assert r["pubmed_supported"] is True
    assert r["assay_assertion_id"] in m["source_assertion_ids"]
    assert m["assay_context"]["activity_time"] == r["activity_time"]
    source = fresh.source_assertion_store.get(r["activity_assertion_id"])
    assert fresh.pinned_ref() == pin
    source["source_metadata"].pop("chembl_document")
    (r,) = fresh.ligand_table()
    assert not r["pubmed_supported"] and r["pubmed"] == "35189560"
    assert fresh.ligand_table().summary()[0]["pubmed_supported"] is False
    assert fresh.ligand_table().explain()["assay_context"]["supported_pmids"] == 0
    source["asserted_value"]["activity"]["activity_properties"][0]["standard_value"] = (
        "10"
    )
    assert not fresh.ligand_table()
    (m,) = fresh.proteins.ligand_measurements()
    assert m["assay_context"]["activity_time_status"] == "unverified"
    assert m["assay_context"]["activity_time"] is None
