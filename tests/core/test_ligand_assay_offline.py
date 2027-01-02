"""Trace measured forms and shared publication values without pooling experiments."""

import runpy
import socket
from collections import Counter
from copy import deepcopy
from dataclasses import replace

import pytest

import sabueso as sab
from sabueso.core.errors import ArgumentError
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
        assert all(g["source_dependence"] == "unresolved" for g in groups)
        for group in groups:
            a, b = [rows[i] for i in group["row_indices"]]
            assert group["relationship_ids"] == [
                a["relationship_id"],
                b["relationship_id"],
            ]
            assert a["relation"] == b["relation"] == "="
            assert a["pubmed"] == b["pubmed"] == group["pubmed"]
            assert {a["source"], b["source"]} == {"ChEMBL", "BindingDB"}
            assert not group["shared_group"] and not group["declared_copy"]
            assert group["independence"] == "unresolved"
            assert [r["molecule_ref"] for r in group["records"]] == [
                a["molecule_ref"],
                b["molecule_ref"],
            ]
            assert all(r["activity_assertion_id"] for r in group["records"])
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


def test_saved_assays_preserve_time_and_publication_context(panel, tmp_path):
    card, deck, _ = panel
    reading = sab.KnowledgeQuery("P52270", aspects=["identity"]).capture(
        card, ligand_deck=deck, ligand_profiles=True
    )
    store = sab.KnowledgeStore(tmp_path / "assays.sqlite")
    saved = store.load_reading(reading.save(store, "tc"))
    rows = saved.assays(endpoint="IC50")
    original = sab.ligand_profile_table(
        saved.get(ligand_profiles=True, output="both"), endpoint="IC50"
    )
    context = rows.explain()["inputs"][0]["assay_context"]
    assert context == original.explain()["assay_context"]
    assert context["activity_time_statuses"]["reported"] == 4
    assert len(context["shared_values"]) == 17
    assert len(rows) == len(original) == 38
    for row, item in zip(rows, original, strict=True):
        for field in (
            "relationship_id",
            "molecule_ref",
            "relation",
            "activity_time",
            "pubmed",
            "assay_description",
            "source_assertion_ids",
        ):
            assert row[field] == item[field]


def test_publication_review_keeps_the_two_13_micromolar_forms_separate(panel, tmp_path):
    card, deck, _ = panel
    reading = sab.KnowledgeQuery("P52270", aspects=["identity"]).capture(
        card, ligand_deck=deck, ligand_profiles=True
    )
    store = sab.KnowledgeStore(tmp_path / "tc.sqlite")
    saved = store.load_reading(reading.save(store, "tc"))
    focused = saved.assays(ligand_ref="chembl:CHEMBL5198783", endpoint="IC50")
    assert [row["activity_id"] for row in focused] == [24815544]
    (step,) = focused.explain()["next_steps"]
    assert step["method"] == "assays"
    assert step["options"] == {
        "role": "subject",
        "pubmed": "35189560",
        "endpoint": "IC50",
    }
    rows = saved.assays(**step["options"])
    assert not rows.explain()["next_steps"]
    groups = rows.explain()["inputs"][0]["assay_context"]["shared_values"]
    group = next(
        g for g in groups if any(r["activity_id"] == 24815544 for r in g["records"])
    )
    assert (
        group["identity"] == "different_anchors"
        and group["independence"] == "unresolved"
    )
    assert not group["declared_copy"]
    binding, chembl = (rows[index] for index in group["row_indices"])
    assert binding["anchors"] == "inchikey:IAFAANQPDPWPHK-UHFFFAOYSA-N"
    assert chembl["anchors"] == "inchikey:XMRUGIFDPFFCIV-UHFFFAOYSA-N"
    assert binding["molecule_ref"] == "bindingdb:50597991"
    assert binding["activity_time"] is None
    assert chembl["activity_time"].to("minute").magnitude == 120
    for row in (binding, chembl):
        assert row["normalized"].to("uM").magnitude == 13
        source = next(
            c for c in row["sources"] if c.assertion_id == row["activity_assertion_id"]
        )
        native = saved.source_assertion(source)["asserted_value"]
        assert native["object_ref"] == row["molecule_ref"]
        if row["source"] == "BindingDB":
            assert native["record"]["affinity"] == "13000"
        else:
            assert native["activity"]["standard_value"] == "13000.0"
            assert native["activity"]["standard_units"] == "nM"
    earlier = saved.assays(
        ligand_ref=binding["molecule_ref"], pubmed="20889239", endpoint="IC50"
    )
    assert {row["molecule_ref"] for row in earlier} == {
        "chembl:CHEMBL1630897",
        "bindingdb:50332793",
    }
    assert all(row["anchors"] == binding["anchors"] for row in earlier)
    assert saved.snapshot_id() == reading.snapshot_id()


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


def test_review_keeps_measured_forms_and_rows_without_descriptions(panel):
    card, deck, links = panel
    profiles = card.get(ligand_profiles=True, ligand_deck=deck, output="both")
    for rows in (
        sab.ligand_profile_table(profiles, endpoint="IC50"),
        sab.ligand_table(links, endpoint="IC50"),
    ):
        context = rows.explain()["assay_context"]
        assert context["description_statuses"] == {"reported": 21, "not_supplied": 17}
        assert "review_assays(" in repr(rows)
        rows.reverse()
        review = rows.review_assays()
        assert len(review) == 38
        assert "Descriptions for 21 of 38" in repr(review)
        assert {r["row_index"] for r in review} == set(range(len(rows)))
        for r in review:
            original = rows[r["row_index"]]
            assert r["relationship_id"] == original["relationship_id"]
            assert r["assay_description"] == original["assay_description"]
            assert r["activity_assertion_id"] in original["source_assertion_ids"]
            if r["source"] == "BindingDB":
                assert r["assay_description"] is r["compared_assay"] is None
                assert r["assay_target_ref"] == "uniprot:P52270"
                assert r["source_readout"].endswith(" nM")
        selected = rows.review_assays(pubmed=35189560)
        assert selected == rows.review_assays(pubmed=" pubmed:35189560 ")
        assert all(
            r["pubmed"] == "35189560" and r["pubmed_supported"] for r in selected
        )
        assert all(r["compared_assay"] is None for r in selected)
        assert {r["source"] for r in selected} == {"ChEMBL", "BindingDB"}
        assert not rows.review_assays(pubmed="1")
        assert not sab.ligand_table([]).review_assays()
        observed = next(r for r in selected if r["activity_id"] == 24815544)
        assert observed["assay_target_ref"] == "chembl:CHEMBL5834"
        assert observed["assay_type"] == "B"
        assert observed["activity_time"].to("hour").magnitude == 2
        observed["value"].ito("micromolar")
        original = rows[observed["row_index"]]
        assert str(original.get("normalized", original["value"]).units) == "nanomolar"
    assert len(sab.ligand_profile_table(profiles).review_assays()) == 510


@pytest.mark.parametrize(
    "bad", [True, 0, -1, 1.0, "", "001", "pubmed:0", "doi:10.1234/a", "３"]
)
def test_review_requires_one_exact_pmid(bad):
    with pytest.raises(ArgumentError, match="pubmed"):
        sab.ligand_table([]).review_assays(pubmed=bad)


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
        (variant,) = mixed.review_assays(assay_variant="V50M")
        assert variant["relationship_id"] == target["relationship_id"]
        assert not mixed.review_assays(assay_variant="V30M")
        assert "structured variant labels for 1" in repr(
            mixed.review_assays(assay_variant="V30M")
        )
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


def _paired_descriptions():
    """Synthetic assays sharing the exact target, form, endpoint and document."""

    class Sample(chembl.FixtureChEMBLClient):
        def bioactivities(self, target, **options):
            result = super().bioactivities(target, **options)
            items = {a["activity_id"]: a for a in result["activities"]}
            first, second = items[24815544], items[24815547]
            for activity, word, tag in ((first, "first", "X"), (second, "second", "Y")):
                activity.update(
                    molecule_chembl_id=first["molecule_chembl_id"],
                    parent_molecule_chembl_id=first["parent_molecule_chembl_id"],
                    assay_description=f"Binding at the {word} site with <{tag}> & no additive",
                    standard_type="Kd",
                )
            return dict(result, activities=[first, second], total_count=2)

    return sab.get_card(
        "P52270",
        resolver=EntityResolver(FixtureUniProtClient("temp_data")),
        chembl={},
        chembl_client=Sample(),
    )


def test_review_marks_words_without_assigning_an_interaction_or_site(tmp_path):
    card = _paired_descriptions()
    before = card.pinned_ref()
    store = sab.KnowledgeStore(tmp_path / "paired.sqlite")
    fresh = store.load(store.save(card))
    projected = []
    for subject in (card, fresh):
        for rows in (
            subject.ligand_table(),
            subject.ligand_profile_table(category="assay"),
        ):
            review = rows.review_assays(pubmed="35189560")
            assert len(review) == 2
            (first,) = rows.review_assays(assay_description="FIRST")
            assert "first" in first["assay_description"]
            assert not rows.review_assays(
                assay_description="first", assay_variant="V50M"
            )
            a, b = sorted(review, key=lambda r: r["activity_id"])
            assert a["rule"] == "assay_description_review@1"
            assert (
                a["compared_assay"] == b["assay"] and b["compared_assay"] == a["assay"]
            )
            assert "⟦first⟧" in a["marked_description"]
            assert "⟦second⟧" in b["marked_description"]
            for item in review:
                assert (
                    item["marked_description"].replace("⟦", "").replace("⟧", "")
                    == item["assay_description"]
                )
                assert "no additive" in item["marked_description"]
                assert item["value"].to("nM").magnitude in (11000, 13000)
            assert "<X>" not in review._repr_html_() and "&lt;" in review._repr_html_()
            projected.append(review)
    assert all(r == projected[0] for r in projected)
    assert card.pinned_ref() == fresh.pinned_ref() == before


def test_review_never_joins_unrelated_records():
    card = _paired_descriptions()
    rows = card.ligand_table()
    for key, value in {
        "assay_target_ref": "chembl:CHEMBL1",
        "molecule_ref": "chembl:CHEMBL1",
        "type": "Ki",
        "pubmed": "2",
        "pubmed_supported": False,
        "activity_assertion_id": None,
        "assay_assertion_id": None,
        "copy": True,
        "assay_description_status": "unverified",
        "assay": rows[1]["assay"],
        "assay_description": rows[1]["assay_description"],
    }.items():
        original = rows[0][key]
        rows[0][key] = value
        assert all(r["marked_description"] is None for r in rows.review_assays()), key
        rows[0][key] = original
    for text in ("⟦source⟧ wording", "x " * 513, "y" * 4097):
        original = rows[0]["assay_description"]
        rows[0]["assay_description"] = text
        result = rows.review_assays()
        assert not any(r["marked_description"] for r in result)
        assert text in [r["assay_description"] for r in result]
        rows[0]["assay_description"] = original
    rows.append(dict(rows[0], assay="CHEMBL4"))
    assert not any(r["compared_assay"] for r in rows.review_assays())
    links = card.get(ligand_site_links=True, output="both")
    mixed = sab.ligand_table(
        [links, replace(links, subject_ref=links.subject_ref + "#other")]
    )
    assert len(mixed.review_assays()) == 4
    assert not any(r["compared_assay"] for r in mixed.review_assays())


@pytest.mark.parametrize("unit", [None, "kcal/mol"])
def test_review_retains_source_text_for_unsupported_measurements(unit):
    card = _one(
        {"standard_type": "deltaG", "standard_value": "-3.450", "standard_units": unit}
    )
    for rows in (card.ligand_table(), card.ligand_profile_table(category="assay")):
        (row,) = rows
        assert row["result_status"] == "unsupported_unit"
        assert row["reported_value"] == -3.45 and row["reported_unit"] == unit
        assert row["pubmed"] and row["activity_assertion_id"]
        assert row["source_readout"] in repr(rows)
        (reading,) = rows.review_assays()
        assert reading["reported_value"] == row["reported_value"]
        assert reading["reported_unit"] == unit
        assert reading["value"] is None
        assert reading["result_status"] == "unsupported_unit"
        assert reading["source_readout"] == "= -3.450 " + (unit or "(unit unspecified)")
        assert reading["source_readout"] in repr(rows.review_assays())
    rejected = card.ligand_table(site="linked")
    assert not rejected and reading["source_readout"] in repr(rejected)
    assert "unsupported_unit" in repr(rejected)


@pytest.mark.parametrize(
    "description,status", [(None, "retained_null"), ("  ", "not_stated")]
)
def test_missing_description_leaves_a_row_to_review(description, status):
    card = _one({"assay_description": description})
    (reading,) = card.ligand_table().review_assays()
    assert reading["assay_description_status"] == status
    assert reading["assay_description"] == description
    assert reading["marked_description"] is None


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
    assert m["assay_context"]["assay_description_status"] == "reported"
    assert m["assay_context"]["source_readout"] == r["source_readout"]
    source = fresh.source_assertion_store.get(r["activity_assertion_id"])
    assert fresh.pinned_ref() == pin
    source["source_metadata"].pop("chembl_document")
    (r,) = fresh.ligand_table()
    assert not r["pubmed_supported"] and r["pubmed"] == "35189560"
    assert not fresh.ligand_table().review_assays(pubmed="35189560")
    excluded = fresh.ligand_table(site="linked")
    assert not excluded and "PMID unverified or absent" in repr(excluded)
    assert "35189560" not in excluded._repr_html_()
    assert len(fresh.ligand_table().review_assays()) == 1
    assert fresh.ligand_table().summary()[0]["pubmed_supported"] is False
    assert fresh.ligand_table().explain()["assay_context"]["supported_pmids"] == 0
    source["asserted_value"]["activity"]["activity_properties"][0]["standard_value"] = (
        "10"
    )
    assert not fresh.ligand_table()
    (m,) = fresh.proteins.ligand_measurements()
    assert m["assay_context"]["activity_time_status"] == "unverified"
    assert m["assay_context"]["activity_time"] is None
    assert m["assay_context"]["assay_description_status"] == "unverified"
    assert m["assay_context"]["source_readout"] is None


def test_declared_import_is_not_an_experimental_copy(panel):
    from pathlib import Path

    from sabueso.tools.db import bindingdb, unichem

    class Imported(bindingdb.FixtureBindingDBClient):
        def ligands(self, *args, **kwargs):
            result = super().ligands(*args, **kwargs)
            for row in result["record"]:
                row["data_source"] = "ChEMBL"
            return result

    data = Path("temp_data")
    card = sab.get_card(
        "P52270",
        resolver=EntityResolver(FixtureUniProtClient(data)),
        chembl={},
        chembl_client=chembl.FixtureChEMBLClient(data),
        bindingdb={},
        bindingdb_client=Imported(data),
        unichem_client=unichem.FixtureUniChemClient(data),
    )
    rows = card.ligand_table(ligand_deck=panel[1], endpoint="IC50")
    groups = rows.explain()["assay_context"]["shared_values"]
    assert len(groups) == 17
    assert all(
        g["source_dependence"] == "declared_import"
        and g["independence"] == "unresolved"
        and not g["declared_copy"]
        for g in groups
    )
