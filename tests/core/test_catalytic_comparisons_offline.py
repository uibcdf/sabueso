"""Synthetic comparisons, with no automatic pairing of co-published measurements."""

import pytest
import pyunitwizard as puw

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from tools.sabio_rk_example import entry, write


def protein(tmp_path, change=None):
    variant = entry(2)
    variant["enzyme_description"].update(
        wildtype="Mutant", mutant_spec="Synthetic combined changes"
    )
    if change:
        change(variant)
    return sab.get_card(
        "P52270",
        resolver=EntityResolver(FixtureUniProtClient()),
        sabio_rk=True,
        sabio_rk_client=write(tmp_path, entry(), variant),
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
    assert Deck([again]).proteins.catalytic_comparisons() == [answer.value]
    with pytest.raises(StorageError):
        again.prune(sabio_rk=True)
    key = row["variant"]["source_assertion_ids"][0]
    again.source_assertion_store.get(key)["asserted_value"]["id"] = 7
    assert again.get(catalytic_comparisons=True)[0]["status"] == "unresolved"


@pytest.mark.parametrize(
    "change",
    [
        lambda r: r["experimental_conditions"].update(buffer=None),
        lambda r: r["experimental_conditions"]["envvar_ph"].update(start_value=5),
        lambda r: r["reaction"].update(id=72),
        lambda r: r["kineticlaw"]["parameter"][0]["parameter_type"].update(name="Km"),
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
