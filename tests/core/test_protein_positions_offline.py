"""Public TIM controls for reading a canonical position and finding each observed copy."""

import socket
from copy import deepcopy
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.resolver import EntityResolver
from sabueso.tools.db import pdbe_kb, rcsb, uniprot

DATA = Path("temp_data")
ARCHIVE = DATA / "rcsb_structural_context"
MODEL = ARCHIVE / "coordinates/1tcd.bcif.gz"
ASSIGNMENT = {
    0: {
        "identifier": "uniprot:P52270",
        "source": "test",
        "record": "1TCD",
        "locator": "entity[0]",
    }
}


@pytest.fixture(scope="module", autouse=True)
def offline():
    with pytest.MonkeyPatch.context() as m:
        m.setattr(socket.socket, "connect", lambda *_: pytest.fail("Network access"))
        yield


@pytest.fixture(scope="module")
def panel(offline):
    deck = sab.get_deck(
        "1TCD",
        rcsb_client=rcsb.FixtureRCSBClient(ARCHIVE),
        uniprot_client=uniprot.FixtureUniProtClient(DATA),
    )
    return deck.enrich(
        card_type="protein",
        interfaces=True,
        ligand_sites=True,
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA),
    )


@pytest.fixture(scope="module")
def human(offline):
    return sab.get_card(
        "P60174",
        resolver=EntityResolver(uniprot.FixtureUniProtClient(DATA)),
        ligand_sites=True,
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA),
    )


@pytest.fixture(scope="module")
def model():
    return pytest.importorskip("molsysmt").convert(str(MODEL))


def items(row, key):
    return [obs for obs in row["observations"] if obs["property"] == key]


def test_one_based_positions_on_mixed_deck_and_repeated_members(panel, human):
    import numpy as np

    tc = panel.cards[0]
    deck = Deck([human, panel.cards[-1], tc, human])
    rows = deck.proteins.at_positions(np.array([96, 168, 96], dtype=np.int32))
    assert [r["member_indices"] for r in rows] == [(0,)] * 3 + [(2,)] * 3 + [(3,)] * 3
    assert [r["reference_position"] for r in rows] == [96, 168, 96] * 3
    assert all(r["status"] == "reference_only" for r in rows)
    assert rows[3]["residue"] == "H" and rows[4]["residue"] == "E"
    assert rows[3] == rows[5] and rows[3] is not rows[5]
    assert rows.group_indices() == []
    assert rows.explain()["matched"] == 9 and len(rows.summary()) == 9
    assert "4 more rows" in repr(rows) and "<table" in rows._repr_html_()
    rows[3]["observations"].clear()
    assert rows[5]["observations"]
    assert [r["reference_position"] for r in human.proteins.at_positions("active")] == [
        96,
        166,
    ]
    assert [r["reference_position"] for r in tc.proteins.at_positions("active")] == [
        96,
        168,
    ]


@pytest.mark.parametrize(
    "bad", [0, -1, 1.0, True, None, "96", "all", [], [96, False], [[96]], {"a": 1}]
)
def test_position_validation_precedes_reading(panel, bad):
    with pytest.raises(ArgumentError):
        panel.proteins.at_positions(bad)


def test_incompatible_scopes_are_not_silent_empty_answers(panel):
    query = panel.query()
    with pytest.raises(ArgumentError):
        query.proteins.at_positions(12, selection=[0])
    with pytest.raises(ArgumentError):
        panel.query(ligand="pdb.ligand:BTS").proteins.at_positions(71)
    with pytest.raises(ArgumentError):
        panel.cards[-1].proteins.at_positions(71)
    assert not Deck([]).proteins.at_positions(71)


def test_verified_reference_and_independent_site_support(panel):
    card = Card.from_dict(panel.cards[0].to_dict())
    a, b, c = card.proteins.at_positions([71, 96, 252])
    assert a["site_ligands"] == ("pdb.ligand:BTS",)
    (site,) = items(a, "reported_sites")
    assert site["value"]["structures"] == ["pdb:1SUX"]
    assert site["value"]["positions"] == [71, 75, 102]
    assert b["sites"] == ("active",)
    assert len(items(b, "interfaces")) == 2
    for obs in b["observations"]:
        assert obs["sources"] and all(
            obs["item_index"] in s.item_indices for s in obs["sources"]
        )
    assert (
        c["status"] == "out_of_range" and not c["observations"] and c["residue"] is None
    )
    assert a["coverage"]["interface_mutations"]["status"] == "not_queried"
    assert a["coverage"]["site_mutations"]["status"] == "not_stated"
    card.source_assertion_store.find_by_field("sequence.primary")[0]["source_metadata"][
        "sequence_version"
    ] = "bad"
    (invalid,) = card.proteins.at_positions(96)
    assert invalid["status"] == "unverified_reference" and invalid["residue"] is None
    assert not invalid["observations"] and invalid["group_index"] is None


def test_no_site_transfer_from_an_adjacent_variant(human):
    rows = human.proteins.at_positions([105, 171, 172])
    (change,) = items(rows[0], "site_mutations")
    (activity,) = items(rows[0], "enzyme_activity")
    assert change["value"]["kind"] == "natural_variant"
    assert change["value"]["annotation"] == activity["value"]["annotation"]
    assert change["value"]["annotation"]["description"]
    assert (
        len(items(rows[1], "site_mutations")) == 1
        and len(items(rows[1], "reported_sites")) == 4
    )
    assert not items(rows[2], "site_mutations")


def test_active_sites_native_round_trip_in_both_copies(panel, model):
    msm = pytest.importorskip("molsysmt")
    query = panel.query(molecular_system=model, coordinate_source=MODEL)
    rows = query.proteins.at_positions("active")
    assert rows.group_indices() == [92, 164, 341, 413]
    assert [r["reference_position"] for r in rows] == [96, 168, 96, 168]
    names, copies = msm.get(
        model,
        element="group",
        selection=rows.group_indices(),
        group_name=True,
        molecule_index=True,
    )
    assert names == ["HIS", "GLU"] * 2 and copies == [0, 0, 1, 1]
    groups = query.proteins.at_groups(rows.group_indices())
    for point, group in zip(rows, groups, strict=True):
        for key in (
            "reference",
            "protein_ref",
            "molecule_index",
            "chain_index",
            "reference_position",
            "group_index",
        ):
            assert point[key] == group[key]
        assert [item["value"] for item in items(point, "reported_sites")] == group[
            "reported_sites"
        ].value
    rows[0]["observations"].clear()
    assert query.proteins.at_positions(96)[0]["observations"]


def test_selection_fragment_and_source_gaps_are_independent(panel, model):
    msm = pytest.importorskip("molsysmt")
    native = dict(molecular_system=model, coordinate_source=MODEL)
    repeated = panel.proteins.at_positions([96, 96], **native, selection=[1, 0, 1])
    assert repeated.group_indices() == [341, 341, 92, 92, 341, 341]
    outside = panel.proteins.at_positions(
        "active", **native, selection="group_index == 92"
    )
    assert outside.group_indices() == [92]
    assert outside[1]["status"] == "outside_selection" and outside[1]["observations"]
    first = panel.proteins.at_positions(1, **native)
    assert {r["status"] for r in first} == {"unrepresented"}
    assert {r["reason"] for r in first} == {"outside_declared_mapping"}
    fragment = msm.extract(model, element="group", selection=list(range(254, 259)))
    rows = panel.proteins.at_positions(
        [12, 14], molecular_system=fragment, coordinate_source=MODEL
    )
    assert rows.group_indices() == [3]
    assert rows[0]["coordinate"]["parent_molecule_index"] == 1
    assert rows[1]["status"] == "outside_fragment" and rows[1]["residue"] == "K"
    assert rows[1]["group_index"] is None


def test_identity_alone_never_places_a_residue(panel, model):
    protein = panel.cards[0]
    unassigned = protein.proteins.at_positions("active", molecular_system=model)
    assert len(unassigned) == 2 and {r["status"] for r in unassigned} == {"unassigned"}
    assert not unassigned.group_indices()
    native = dict(molecular_system=model, entity_assignments=ASSIGNMENT)
    rows = protein.proteins.at_positions(96, **native)
    assert [r["status"] for r in rows] == ["unmapped"] * 2
    assert all(r["residue"] == "H" and r["observations"] for r in rows)
    assert not rows.group_indices()
    alternative = Card.from_dict(protein.to_dict())
    alternative.meta["revision_test"] = 2
    ambiguous = Deck([protein, alternative]).proteins.at_positions(96, **native)
    assert {r["status"] for r in ambiguous} == {"ambiguous"}
    assert all(
        len(r["candidate_refs"]) == 2 and not r["observations"] for r in ambiguous
    )


def test_reopened_reading_reuses_only_captured_properties(
    panel, human, tmp_path, monkeypatch
):
    question = sab.KnowledgeQuery("P52270", "P60174", aspects=["identity"])
    tc = panel.cards[0]
    original = question.capture(
        deck=Deck([human, tc, tc]),
        residue_map={168: 166, 96: 96},
        canonical_sequence=True,
        reported_sites=True,
        interfaces=True,
        site_mutations=True,
        enzyme_activity=True,
    )
    store = sab.KnowledgeStore(tmp_path / "source.sqlite")
    reading = store.load_reading(original.save(store, "positions"))
    assert reading.snapshot_id() == original.snapshot_id()

    def unexpected(*args, **kwargs):
        pytest.fail("Recomputed a protein answer")

    from sabueso.core.molecular_query import MolecularQuery

    monkeypatch.setattr(MolecularQuery, "_read", unexpected)
    pairs = reading.paired_positions()
    assert [(r["subject_label"], r["comparator_label"]) for r in pairs] == [
        ("H96", "H96"),
        ("E168", "E166"),
    ]
    assert all(not r["scientific_correspondence_validated"] for r in pairs)
    assert "caller_supplied_position_pairs" in repr(pairs)
    first = pairs[0]["subject"]
    assert first["member_indices"] == (1, 2) and first["captured_groups"] is None
    assert first["coverage"]["interface_mutations"]["status"] == "not_captured"
    assert len(items(first, "interfaces")) == 2
    for obs in first["observations"]:
        answer = reading.get(**{obs["property"]: True}, output="both")
        assert answer.value[obs["item_index"]] == obs["value"]
        for source in obs["sources"]:
            assert source in answer.sources
            assert reading.source_assertion(source)["id"] == source.assertion_id
    for source in first["reference_sources"]:
        assert reading.source_assertion(source)["asserted_value"][95] == "H"
    (change,) = items(reading.at_positions(105, role="comparator")[0], "site_mutations")
    assert change["value"]["kind"] == "natural_variant"
    pairs[0]["subject"]["observations"].clear()
    assert reading.paired_positions()[0]["subject"]["observations"]
    corrupted = deepcopy(reading)
    corrupted._deck.meta["comparison"]["position_pairs"][0]["subject"]["position"] = 95
    with pytest.raises(StorageError):
        corrupted.paired_positions()


def test_missing_positions_and_maps_are_never_filled_by_equal_number(panel, human):
    question = sab.KnowledgeQuery("P52270", "P60174", aspects=["identity"])
    tc = panel.cards[0]
    with pytest.raises(ArgumentError, match="canonical_sequence"):
        question.capture(tc, human, reported_sites=True).at_positions(96)
    minimal = question.capture(tc, human, canonical_sequence=True)
    with pytest.raises(ArgumentError, match="reported_sites"):
        minimal.at_positions("active")
    with pytest.raises(ArgumentError, match="residue_map"):
        minimal.paired_positions()
    assert minimal.at_positions(96)[0]["observations"] == []
    specific = question.capture(
        tc,
        human,
        canonical_sequence=True,
        annotated_active_sites=True,
        sequence_changes=True,
        mutation_effects=True,
    )
    assert [r["reference_position"] for r in specific.at_positions("active")] == [
        96,
        168,
    ]
    change = specific.at_positions(105, role="comparator")[0]
    assert set(change["annotations"]) == {"sequence_changes", "mutation_effects"}


def test_saved_native_groups_are_pointers_with_their_original_multiplicity(
    panel, model, tmp_path
):
    query = sab.KnowledgeQuery("P52270", aspects=["identity"])
    reading = query.capture(
        deck=panel,
        canonical_sequence=True,
        reported_sites=True,
        group_indices=[341, 92, 341, 99999],
        molecular_system=model,
        coordinate_source=MODEL,
    )
    store = sab.KnowledgeStore(tmp_path / "native.sqlite")
    restored = store.load_reading(reading.save(store, "local"))
    active = restored.at_positions("active")
    assert active.group_indices() == [341, 92, 341]
    assert "original model" in repr(active)
    first, second = active
    assert [r["group_index"] for r in first["captured_groups"]] == [341, 92, 341]
    for match in first["captured_groups"]:
        assert restored.groups[match["item_index"]]["reference_position"] == 96
    assert second["captured_groups"] == []
    with pytest.raises(ArgumentError):
        restored.at_positions(96, role="comparator")


def test_untrusted_group_reference_is_never_assigned_by_equal_position(panel, model):
    query = sab.KnowledgeQuery("P52270", aspects=["identity"])
    reading = query.capture(
        deck=panel,
        canonical_sequence=True,
        group_indices=[92],
        molecular_system=model,
        coordinate_source=MODEL,
    )
    reading._deck.meta["groups"][0]["reference"] = "uniprot:P60174"
    with pytest.raises(StorageError, match="protein axis"):
        reading.at_positions(96)


def test_absent_active_annotation_never_implies_an_inactive_protein(human):
    other = sab.get_card(
        "P52789", resolver=EntityResolver(uniprot.FixtureUniProtClient(DATA))
    )
    rows = Deck([other, human]).proteins.at_positions("active")
    gap, first, second = rows
    assert gap["status"] == "no_active_position"
    assert gap["reference_position"] is None and gap["observations"] == []
    assert gap["coverage"]["reported_sites"]["total"] > 0
    assert first["reference_position"] == 96 and second["reference_position"] == 166
    assert rows.explain()["matched"] == 2
