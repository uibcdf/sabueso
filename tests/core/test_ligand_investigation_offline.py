"""The opt-in flag rule retains exact declarations and treats ordering consistently."""

import json
import socket
from itertools import product
from pathlib import Path

import pytest
from test_ligand_explanation_offline import ANCHOR, relationship, synthetic
from test_rcsb_nonpolymer_inputs_offline import (
    DATA,
    _mixed_investigation_flags,
    forbidden,
)

import sabueso
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError
from sabueso.core.ligand_investigation import INSTANCE_RULE, RULE
from sabueso.core.relationship_store import make_relationship
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.resolver import EntityResolver, FixtureRCSBClient, FixtureUniProtClient
from sabueso.tools.db.pdbe_kb import FixturePDBeKBClient

OPTIONS = {"investigation_flag_rule": RULE}
INSTANCE_OPTIONS = {"investigation_flag_rule": INSTANCE_RULE}
STRUCTURE = "pdb:1SUX"
BTS = "pdb.ligand:BTS"
INSTANCES = "nonpolymer_entity_instances"
SCORES = "rcsb_nonpolymer_instance_validation_score"
FLAG = "is_subject_of_investigation"


def captures():
    card, molecule, deck = synthetic(bioactivity=False)
    (old,) = card.relationships("has_structure")
    del card.relationship_store.store[old["id"]]
    for source in old["source_assertion_ids"]:
        del card.source_assertion_store.store[source]
    return card, molecule, deck


def declare(card, rows, *, source="RCSB PDB", subject="uniprot:P52270"):
    return relationship(
        card,
        "has_structure",
        STRUCTURE,
        {"ligands": rows},
        source,
        subject=subject,
        record="1SUX",
    )


@pytest.mark.parametrize(
    "flags",
    [
        flags
        for length in (1, 2, 3)
        for flags in product((True, False, None), repeat=length)
    ],
)
def test_new_grouping_agrees_across_crossing_and_site_for_all_orders(flags):
    card, molecule, deck = captures()
    rows = [{"comp_id": "BTS", "subject_of_investigation": flag} for flag in flags]
    structure = declare(card, rows)
    before = card.to_dict()
    sites = card.ligand_sites()
    site = sites["items"][0]
    crossing = card.explain_ligand(molecule.id, deck)
    item = crossing["items"][0]
    group = site["investigation_flags"][STRUCTURE]

    expected = True if True in flags else None if None in flags else False
    assert group["value"] is expected
    assert group["conflict"] == (True in flags and False in flags)
    assert group["unknown_count"] == flags.count(None)
    assert [row["value"] for row in group["declarations"]] == list(flags)
    assert item["item"]["investigation_flags"] == site["investigation_flags"]
    assert item["crossing_inputs"]["structure_flags"] == {STRUCTURE: expected}
    assert site["subject_of_investigation"] == {STRUCTURE: expected}
    assert all(
        row["source_assertion_id"] in structure["source_assertion_ids"]
        for row in group["declarations"]
    )
    assert crossing["rule"]["rule"] == "ligand_deck_explanation@6"
    assert sites["investigation_flag_aggregation"]["rule"] == RULE
    assert card.to_dict() == before


def test_alias_groups_keep_both_original_sources_and_site_scope():
    card, molecule, deck = captures()
    positive = {"comp_id": "BTS", "subject_of_investigation": True}
    negative = {"comp_id": "SO4", "subject_of_investigation": False}
    declare(card, [positive, negative])
    merged = declare(card, [{**positive, "subject_of_investigation": None}])
    relationship(
        molecule,
        "same_as",
        ANCHOR,
        {},
        "PDB CCD",
        subject="pdb.ligand:SO4",
        record="SO4",
    )
    # The Deck retains its original Card. Use a new explicit Deck for this crossing.
    deck = Deck([molecule])
    selected = card.ligands(deck)["items"][0]
    group = selected["investigation_flags"][STRUCTURE]
    assert selected["structures_of_interest"] == [STRUCTURE]
    assert group["value"] is True and group["conflict"]
    assert group["unknown_count"] == 1
    assert {row["source_assertion_id"] for row in group["declarations"]} == set(
        merged["source_assertion_ids"]
    )
    access = card.access()
    for row in group["declarations"]:
        literal, _ = access._resolve(row["location"])
        assert literal["subject_of_investigation"] is row["value"]
        assert row["component_ref"] == f"pdb.ligand:{literal['comp_id']}"

    comparison = card.compare_ligands(deck, card, deck)
    assert (
        comparison["shared"][0]["self"]["investigation_flags"]
        == selected["investigation_flags"]
    )
    site = card.ligand_sites(**OPTIONS)["items"][0]
    assert set(
        row["component_ref"]
        for row in site["investigation_flags"][STRUCTURE]["declarations"]
    ) == {BTS}
    explanation = card.explain_ligand_site(site["relationship_id"], **OPTIONS)
    assert explanation["item"] == site
    assert explanation["rule"]["rule"] == "ligand_site_explanation@2"


def test_unknown_states_and_unavailable_source_are_kept_explicit():
    card, _, _ = captures()
    declare(
        card,
        [
            {"comp_id": "BTS"},
            {"comp_id": "BTS", "subject_of_investigation": None},
            {"comp_id": "BTS", "subject_of_investigation": 0},
            {"comp_id": "BTS", "subject_of_investigation": False},
        ],
    )
    declare(
        card,
        [{"comp_id": "BTS", "subject_of_investigation": True}],
        source="Synthetic unsupported source",
    )
    declare(
        card,
        [{"comp_id": "BTS", "subject_of_investigation": True}],
        subject="uniprot:P60174",
    )
    group = card.ligand_sites(**OPTIONS)["items"][0]["investigation_flags"][STRUCTURE]
    assert group["value"] is None and not group["conflict"]
    assert group["unknown_count"] == 4
    assert [(row["state"], row["value"]) for row in group["declarations"]] == [
        ("not_stated", None),
        ("stated_null", None),
        ("unrecognized", 0),
        ("declared", False),
        ("support_unavailable", True),
    ]


def test_default_reads_retained_public_rcsb_rows_and_legacy_remains_available():
    data = (
        Path(__file__).resolve().parents[2]
        / "temp_data/frozen_cards/schema_0.3.9__P52270.json"
    )
    card = Card.from_dict(json.loads(data.read_text(encoding="utf-8")))
    original = card.ligand_sites(investigation_flag_rule=None)
    assert "investigation_flag_aggregation" not in original
    derived = card.ligand_sites(**OPTIONS)
    bt = next(item for item in derived["items"] if item["ligand_ref"] == BTS)
    group = bt["investigation_flags"][STRUCTURE]
    assert group["value"] is True
    assert any(
        row["state"] == "declared"
        and row["location"]["segments"][3]["value"] == "nonpolymer_entities"
        for row in group["declarations"]
    )
    assert card.ligand_sites() == derived
    assert card.ligand_sites(skip_digestion=True) == derived


@pytest.mark.parametrize("skip_digestion", (False, True))
def test_rule_selector_refuses_unsupported_values(skip_digestion):
    card, molecule, deck = captures()
    wrong = {
        "investigation_flag_rule": "ligand_investigation_flag@999",
        "skip_digestion": skip_digestion,
    }
    with pytest.raises(ArgumentError, match="investigation_flag_rule"):
        card.ligand_sites(**wrong)
    with pytest.raises(ArgumentError, match="investigation_flag_rule"):
        card.explain_ligand(molecule.id, deck, **wrong)


def native_entity(component, instances):
    return {
        "rcsb_nonpolymer_entity_container_identifiers": {
            "nonpolymer_comp_id": component
        },
        INSTANCES: instances,
    }


def declare_native(card, entities, projected, *, source_record="1SUX"):
    original = make_source_assertion(
        "relationships.has_structure",
        {
            "object_ref": STRUCTURE,
            "nonpolymer_entities": projected,
            "ligand_investigation_inputs": {"nonpolymer_entities": entities},
        },
        "RCSB PDB",
        source_record,
        "synthetic validation scores",
    )
    key = card.source_assertion_store.add(original)
    card.relationship_store.add(
        make_relationship(
            "uniprot:P52270", "has_structure", STRUCTURE, {"ligands": projected}, [key]
        )
    )
    return key


@pytest.mark.parametrize(
    "flags",
    [
        flags
        for length in (1, 2, 3)
        for flags in product(("Y", "N", None), repeat=length)
    ],
)
def test_instance_grouping_preserves_ordered_sources_and_resolves_boolean_value(flags):
    card, _, _ = captures()
    declare_native(
        card,
        [native_entity("BTS", [{SCORES: [{FLAG: flag} for flag in flags]}])],
        [
            {
                "comp_id": "BTS",
                "subject_of_investigation": (
                    True if "Y" in flags else False if "N" in flags else None
                ),
            }
        ],
    )
    before = card.to_dict()
    result = card.ligand_sites(**INSTANCE_OPTIONS)
    assert result["investigation_flag_aggregation"]["rule"] == INSTANCE_RULE
    (site,) = result["items"]
    group = site["investigation_flags"][STRUCTURE]
    expected = True if "Y" in flags else None if None in flags else False
    assert group["value"] is expected
    assert group["conflict"] == ("Y" in flags and "N" in flags)
    assert group["unknown_count"] == flags.count(None)
    assert [row["reported_value"] for row in group["declarations"]] == list(flags)
    access = card.access()
    assert [
        access._resolve(row["location"])[0] for row in group["declarations"]
    ] == list(flags)
    assert card.to_dict() == before


@pytest.mark.parametrize("skip_digestion", (False, True))
def test_instance_aliases_cross_only_through_source_stated_identity(skip_digestion):
    card, molecule, _ = captures()
    declare_native(
        card,
        [
            native_entity("BTS", [{SCORES: [{FLAG: "N"}]}]),
            native_entity("SO4", [{SCORES: [{FLAG: "Y"}, {FLAG: "Y"}]}]),
            native_entity("ATP", [{SCORES: [{FLAG: "N"}]}]),
        ],
        [
            {"comp_id": "BTS", "subject_of_investigation": False},
            {"comp_id": "SO4", "subject_of_investigation": True},
            {"comp_id": "ATP", "subject_of_investigation": False},
        ],
    )
    relationship(
        molecule,
        "same_as",
        ANCHOR,
        {},
        "PDB CCD",
        subject="pdb.ligand:SO4",
        record="SO4",
    )
    deck = Deck([molecule])
    options = {**INSTANCE_OPTIONS, "skip_digestion": skip_digestion}
    (item,) = card.ligands(deck, **options)["items"]
    group = item["investigation_flags"][STRUCTURE]
    assert group["value"] is True and group["conflict"]
    assert item["structures_of_interest"] == [STRUCTURE]
    assert [row["component_ref"] for row in group["declarations"]] == [
        BTS,
        "pdb.ligand:SO4",
        "pdb.ligand:SO4",
    ]
    explanation = card.explain_ligand(molecule.id, deck, **options)
    assert explanation["rule"]["rule"] == "ligand_deck_explanation@7"
    assert explanation["items"][0]["crossing_inputs"]["structure_flags"] == {
        STRUCTURE: True
    }
    (site,) = card.ligand_sites(**options)["items"]
    assert site["investigation_flags"][STRUCTURE]["value"] is False
    explained = card.explain_ligand_site(site["relationship_id"], **options)
    assert explained["rule"]["rule"] == "ligand_site_explanation@3"
    shared = card.compare_ligands(deck, card, deck, **options)["shared"][0]
    assert shared["self"]["investigation_flags"] == item["investigation_flags"]


def test_empty_missing_null_and_unknown_native_inputs_have_exact_locations():
    card, _, _ = captures()
    declare_native(
        card,
        [
            native_entity(
                "BTS",
                [
                    {SCORES: [{FLAG: "N"}, {}, {FLAG: None}, {FLAG: False}]},
                    {SCORES: []},
                    {SCORES: None},
                    {},
                ],
            ),
            native_entity("BTS", []),
        ],
        [{"comp_id": "BTS", "subject_of_investigation": False}],
    )
    group = card.ligand_sites(**INSTANCE_OPTIONS)["items"][0]["investigation_flags"][
        STRUCTURE
    ]
    assert group["value"] is None and not group["conflict"]
    assert group["unknown_count"] == 7
    declarations = group["declarations"]
    assert [(row["state"], row["field"]) for row in declarations] == [
        ("declared", FLAG),
        ("not_stated", FLAG),
        ("stated_null", FLAG),
        ("unrecognized", FLAG),
        ("empty", SCORES),
        ("stated_null", SCORES),
        ("not_stated", SCORES),
        ("empty", INSTANCES),
    ]
    access = card.access()
    assert [access._resolve(row["location"])[0] for row in declarations] == [
        "N",
        {},
        None,
        False,
        [],
        None,
        {},
        [],
    ]


def test_unavailable_native_inputs_keep_legacy_summary_visible_as_unknown():
    path = Path("temp_data/frozen_cards/schema_0.3.9__P52270.json")
    card = Card.from_dict(json.loads(path.read_bytes()))
    (entity,) = (
        row for row in card.ligand_sites(**OPTIONS)["items"] if row["ligand_ref"] == BTS
    )
    (native,) = (
        row
        for row in card.ligand_sites(**INSTANCE_OPTIONS)["items"]
        if row["ligand_ref"] == BTS
    )
    assert entity["investigation_flags"][STRUCTURE]["value"] is True
    group = native["investigation_flags"][STRUCTURE]
    assert group["value"] is None
    assert group["unknown_count"] == 1 and not group["conflict"]
    (row,) = group["declarations"]
    assert row["state"] == "native_inputs_not_retained"
    assert row["reported_value"] is True and row["value"] is None
    assert (
        card.access()._resolve(row["location"])[0]["subject_of_investigation"] is True
    )


def test_unbound_native_scores_cannot_make_a_structure_positive():
    card, _, _ = captures()
    declare_native(
        card,
        [native_entity("BTS", [{SCORES: [{FLAG: "Y"}]}])],
        [{"comp_id": "BTS", "subject_of_investigation": True}],
        source_record="1HTI",
    )
    group = card.ligand_sites(**INSTANCE_OPTIONS)["items"][0]["investigation_flags"][
        STRUCTURE
    ]
    assert group["value"] is None and not group["conflict"]
    (row,) = group["declarations"]
    assert row["state"] == "support_unavailable" and row["source_assertion_id"] is None


def test_native_negative_and_historic_projection_cannot_imply_unanimity():
    card, _, _ = captures()
    declare_native(
        card,
        [native_entity("BTS", [{SCORES: [{FLAG: "N"}]}])],
        [{"comp_id": "BTS", "subject_of_investigation": False}],
    )
    declare(card, [{"comp_id": "BTS", "subject_of_investigation": True}])
    group = card.ligand_sites(**INSTANCE_OPTIONS)["items"][0]["investigation_flags"][
        STRUCTURE
    ]
    assert group["value"] is None and not group["conflict"]
    assert group["unknown_count"] == 1
    assert [row["state"] for row in group["declarations"]] == [
        "declared",
        "native_inputs_not_retained",
    ]
    assert [row["reported_value"] for row in group["declarations"]] == ["N", True]


@pytest.mark.parametrize("mixed", [False, True], ids=["public", "synthetic-conflict"])
def test_instance_rule_on_the_normal_rcsb_capture_path(mixed, monkeypatch):
    class ScoreFixture(FixtureRCSBClient):
        def fetch_structure(self, pdb_id):
            native, retrieved_at = super().fetch_structure(pdb_id)
            return (
                _mixed_investigation_flags(native) if mixed else native,
                retrieved_at,
            )

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    card, _ = sabueso.resolve_protein_card(
        "P52270",
        resolver=EntityResolver(
            FixtureUniProtClient("temp_data"), rcsb_client=ScoreFixture(DATA)
        ),
        structures=["1SUX"],
        ligand_sites=True,
        pdbe_kb_client=FixturePDBeKBClient("temp_data"),
    )
    (site,) = (
        item
        for item in card.ligand_sites(**INSTANCE_OPTIONS)["items"]
        if item["ligand_ref"] == BTS
    )
    result = site["investigation_flags"][STRUCTURE]
    assert result["value"] is True and result["conflict"] is mixed
    (previous,) = (
        item
        for item in card.ligand_sites(**OPTIONS)["items"]
        if item["ligand_ref"] == BTS
    )
    assert previous["investigation_flags"][STRUCTURE]["value"] is True
    assert not previous["investigation_flags"][STRUCTURE]["conflict"]
    assert result["declarations"][0]["reported_value"] == "Y"
    if mixed:
        assert [row["reported_value"] for row in result["declarations"][:3]] == [
            "Y",
            "N",
            "N",
        ]
