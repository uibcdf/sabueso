"""Synthetic comparisons, with no automatic pairing of co-published measurements."""

import pytest
import pyunitwizard as puw

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from tools.sabio_rk_example import entry, write


def protein(tmp_path, change=None, *, endpoint=None, unit=None):
    reference, variant = entry(), entry(2)
    if endpoint is not None:
        for row in (reference, variant):
            p = row["kineticlaw"]["parameter"][0]
            p.update(
                name="synthetic readout",
                parameter_type={"name": endpoint},
                unit={"name": unit},
                comment="isolated protein",
            )
    variant["enzyme_description"].update(
        wildtype="Mutant", mutant_spec="Synthetic combined changes"
    )
    if change:
        change(variant)
    return sab.get_card(
        "P52270",
        resolver=EntityResolver(FixtureUniProtClient()),
        sabio_rk=True,
        sabio_rk_client=write(tmp_path, reference, variant),
    )


def curate(card, **kwargs):
    args = dict(
        reference_parameter=(1, 0),
        variant_parameter=(2, 0),
        text="No difference was reported in this experiment.",
        publication="pubmed:123",
        curator="example",
        locator="Synthetic table, row 2",
    )
    return card.add_catalytic_comparison(**{**args, **kwargs})


def test_matching_values_do_not_supply_a_pair_and_curated_pairs_keep_all_three_sources(
    tmp_path,
):
    c = protein(tmp_path)
    before = c.get(catalytic_comparisons=True, output="both")
    assert before.value == [] and before.reason == "no_explicit_pair"
    record = curate(c)
    again = Card.from_dict(c.to_dict())
    answer = again.get(catalytic_comparisons=True, output="both")
    assert answer.status == "known" and len(answer.sources) == 3
    (row,) = answer.value
    assert row["status"] == "curated" and row["comparison_scope"] == "whole_construct"
    assert row["claim"]["source_assertion_id"] == record["source_assertion_id"]
    assert row["variant"]["construct"]["description"] == "Synthetic combined changes"
    assert set(row["source_assertion_ids"]) == {s.assertion_id for s in answer.sources}
    assert all(
        s.item_indices == (0,) and s.capture_ref == again.pinned_ref()
        for s in answer.sources
    )
    assert puw.is_quantity(row["reference"]["parameter"]["start"])
    combined = again.proteins.enzyme_activity(output="both")
    (pair,) = sab.enzyme_activity_table(combined, category="comparison")
    assert pair["status"] == "curated" and pair["effect_scope"] == "whole_construct"
    assert pair["reference_entry_id"] == 1 and pair["entry_id"] == 2
    assert pair["reference_value"] == row["reference"]["parameter"]["start"]
    assert pair["variant_value"] == row["variant"]["parameter"]["start"]
    assert pair["value"] is None and pair["description"] == row["claim"]["text"]
    assert pair["ratio_status"] == "computed"
    assert puw.get_value(pair["variant_reference_ratio"]) == pytest.approx(
        puw.get_value(pair["variant_value"]) / puw.get_value(pair["reference_value"])
    )
    assert pair["locator"] == "Synthetic table, row 2"
    assert set(row["source_assertion_ids"]) == {
        s.assertion_id
        for s in combined.sources
        if pair["activity_index"] in s.item_indices
    }
    assert Deck([again]).proteins.catalytic_comparisons() == [answer.value]
    with pytest.raises(StorageError):
        again.prune(sabio_rk=True)
    key = row["variant"]["source_assertion_ids"][0]
    again.source_assertion_store.get(key)["asserted_value"]["id"] = 7
    assert again.get(catalytic_comparisons=True)[0]["status"] == "unresolved"
    stale = again.proteins.enzyme_activity(output="both")
    assert stale.status == "partial"
    (pair,) = sab.enzyme_activity_table(stale, category="comparison")
    assert pair["effect_scope"] == "unresolved"
    assert pair["reference_value"] is None and pair["variant_value"] is None
    unsupported = next(r for r in stale.value if r.get("entry_id") == 2)
    assert (
        unsupported["record_status"] == "unsupported_record"
        and "parameters" not in unsupported
    )


@pytest.mark.parametrize(
    "change",
    [
        lambda r: r["experimental_conditions"].update(buffer=None),
        lambda r: r["experimental_conditions"]["envvar_ph"].update(start_value=5),
        lambda r: r["reaction"].update(id=72),
        lambda r: r["kineticlaw"]["parameter"][0]["parameter_type"].update(name="Km"),
        lambda r: r["kineticlaw"]["parameter"][0].update(comment="different sample"),
        lambda r: r["kineticlaw"]["parameter"][0].update(name="other rate"),
        lambda r: r["enzyme_description"].update(mutant_spec=None),
        lambda r: r["publication"].update(pubmed_id="234"),
    ],
)
def test_refuse_unmatched_or_unknown_scope_without_modification(tmp_path, change):
    c = protein(tmp_path, change)
    pin = c.pinned_ref()
    with pytest.raises(ArgumentError):
        curate(c)
    assert c.pinned_ref() == pin


@pytest.mark.parametrize(
    "options",
    [
        dict(locator=""),
        dict(reference_parameter=(True, 0)),
        dict(variant_parameter=(2, 9)),
        dict(variant_parameter=(1, 0)),
    ],
)
def test_require_exact_pair_and_locator(tmp_path, options):
    with pytest.raises(ArgumentError):
        curate(protein(tmp_path), **options)


@pytest.mark.parametrize(
    "endpoint, unit",
    [
        ("specific enz. activity", "U/mg"),
        ("specific enz. activity", "U/g"),
        ("specific enz. activity", "µmol/(min*mg)"),
        ("Vmax", "µmol/(min*mg)"),
        ("kcat", "s^(-1)"),
        ("kcat/Km", "µM^(-1)*min^(-1)"),
    ],
)
def test_supported_dimensions_and_source_context_survive_reopening(
    tmp_path, endpoint, unit
):
    c = protein(tmp_path, endpoint=endpoint, unit=unit)
    curate(c)
    reopened = Card.from_dict(c.to_dict())
    answer = reopened.proteins.catalytic_comparisons(output="both")
    assert answer.selection_rule == "curated_catalytic_comparison@2"
    assert answer.status == "known"
    (row,) = answer.value
    assert row["conditions_scope"] == "sabio_rk_entry"
    assert all(s.startswith("sabio-rk:comparison@1:") for s in row["claim"]["about"])
    for role in ("reference", "variant"):
        parameter = row[role]["parameter"]
        assert parameter["type"] == endpoint
        assert parameter["reported_unit"] == unit
        assert parameter["comment"] == "isolated protein"
        assert puw.is_quantity(parameter["start"])


@pytest.mark.parametrize(
    "endpoint, unit",
    [
        ("kcat", "mM"),
        ("kcat", "U/mg"),
        ("kcat/Km", "min^(-1)"),
        ("Vmax", "mM"),
        ("specific enz. activity", "s^(-1)"),
        ("specific enz. activity", "mg"),
        ("Km", "mM"),
    ],
)
def test_equal_units_cannot_validate_a_wrong_or_unknown_dimension(
    tmp_path, endpoint, unit
):
    c = protein(tmp_path, endpoint=endpoint, unit=unit)
    before = c.pinned_ref()
    with pytest.raises(ArgumentError):
        curate(c)
    assert c.pinned_ref() == before


def test_legacy_links_to_dimensionally_incompatible_measurements_stay_readable(
    tmp_path,
):
    c = protein(tmp_path, endpoint="kcat", unit="mM")
    experiments = c.proteins.kinetic_participants()
    refs = [
        f"sabio-rk:comparison@1:{role}:{r['entry_id']}:0:{r['source_assertion_ids'][0]}"
        for role, r in zip(("reference", "variant"), experiments, strict=True)
    ]
    claim = c.add_literature_claim(
        "mechanism",
        "Synthetic historical comparison.",
        "pubmed:123",
        "example",
        locator="Synthetic table",
        about=refs,
    )
    answer = Card.from_dict(c.to_dict()).get(catalytic_comparisons=True, output="both")
    assert answer.status == "partial"
    (row,) = answer.value
    assert row["status"] == "unresolved"
    assert row["claim"]["about"] == refs
    assert row["source_assertion_ids"] == [claim["source_assertion_id"]]
    assert "reference" not in row and "variant" not in row


def test_ratio_refuses_bounds_limits_and_zero_reference():
    from sabueso.core.enzyme_activity_table import _comparison_columns

    def sample(value, **fields):
        return {"parameter": {"start": puw.quantity(value, "second"), **fields}}

    assert _comparison_columns(sample(0), sample(2))["ratio_status"] == "invalid_values"
    for fields in (dict(relation=">"), dict(end=puw.quantity(4, "second"))):
        result = _comparison_columns(sample(1), sample(2, **fields))
        assert result["ratio_status"] == "not_point_values"
        assert result["variant_reference_ratio"] is None
