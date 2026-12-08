"""Check the public offline molecular-system query example against its sources."""

from pathlib import Path

import pytest

import sabueso as sab
from examples.user_journeys.molecular_system_query import (
    ligand_query_inputs,
    ligand_readings,
    protein_readings,
)

DATA = Path("temp_data")


@pytest.fixture(autouse=True)
def offline_molecular_system(monkeypatch):
    pytest.importorskip("molsysmt")

    def forbidden(*args, **kwargs):
        pytest.fail("The example attempted network access.")

    monkeypatch.setattr("socket.socket.connect", forbidden)


def test_1tcd_aligns_two_proteins_sites_and_sources_by_native_index():
    (indices, unassigned), (matched_indices, matched) = protein_readings(DATA)
    assert indices == matched_indices == [0, 1]
    assert all(
        answer.status == "unassigned" and answer.value is None and not answer.sources
        for column in unassigned.values()
        for answer in column
    )
    a, b = matched["canonical_sequence"]
    assert a.value == b.value and len(a.value) == 251
    for answer in (a, b):
        assert [(s.name, s.record_id) for s in answer.sources] == [
            ("UniProt", "P52270")
        ]
    for answer, groups in zip(
        matched["annotated_binding_sites"], ([8, 10], [257, 259]), strict=True
    ):
        assert [site["positions"] for site in answer.value] == [[12], [14]]
        assert [site["placements"][0]["group_index"] for site in answer.value] == groups
        assert [(s.record_id, s.item_indices) for s in answer.sources] == [
            ("P52270", (0,)),
            ("P52270", (1,)),
        ]


def test_1sux_projects_bts_properties_from_the_explicit_assignment():
    import pyunitwizard as puw

    (indices, unassigned), (matched_indices, matched) = ligand_readings(DATA)
    assert indices == matched_indices == [9]
    assert unassigned["molecular_formula"][0].status == "unassigned"
    assert matched["molecular_formula"][0].value == "C10H11NO3S3"
    assert matched["inchikey"][0].value == "XBNHRNFODJOFRU-UHFFFAOYSA-N"
    (mass,) = matched["molecular_weight"]
    assert puw.get_value(mass.value, to_unit="dalton") == pytest.approx(289.394)
    assert mass.sources[0].locator == ["chem_comp", "formula_weight"]
    for (answer,) in matched.values():
        assert answer.binding["assignment"]["identifier"] == "pdb.ligand:BTS"
        assert [(s.name, s.record_id) for s in answer.sources] == [("PDB CCD", "BTS")]


def test_ccd_assignment_requires_source_support_and_keeps_distinct_pins_ambiguous():
    from sabueso.core.relationship_store import RelationshipStore, make_relationship

    deck, scope, assignments = ligand_query_inputs(DATA)
    (entity_index,) = assignments
    opts = dict(entity_assignments=assignments, output="both", inchikey=True, **scope)
    (ccd,) = deck.get(**opts)
    (card,) = [card for card in deck.cards if card.pinned_ref() == ccd.subject_ref]
    (support,) = ccd.binding["assignment_source_assertion_ids"]
    statement = card.source_assertion_store.get(support)
    assert statement["subject_ref"] == "pdb.ligand:BTS"
    assert statement["field_path"] == "relationships.same_as"

    anchor = f"inchikey:{ccd.value}"
    assignments_by_key = {
        entity_index: {**assignments[entity_index], "identifier": anchor}
    }
    (by_key,) = deck.get(**{**opts, "entity_assignments": assignments_by_key})
    assert by_key.subject_ref == ccd.subject_ref and by_key.sources == ccd.sources

    second = type(card).from_dict(card.to_dict())
    second.quality["independent_capture"] = True
    (ambiguous,) = sab.query(
        cards=[card, second], **scope, entity_assignments=assignments
    ).get(inchikey=True, output="both")
    assert ambiguous.status == "ambiguous" and ambiguous.value is None
    assert ambiguous.binding["candidate_refs"] == (
        card.pinned_ref(),
        second.pinned_ref(),
    )

    # A relationship citing the former Card's property assertion supplies no identity.
    unsupported = type(card).from_dict(card.to_dict())
    unsupported.relationship_store = RelationshipStore(
        [
            make_relationship(
                "pdb.ligand:BTS",
                "same_as",
                anchor,
                source_assertion_ids=[ccd.sources[0].assertion_id],
            )
        ]
    )
    (refused,) = sab.query(
        cards=[unsupported], **scope, entity_assignments=assignments
    ).get(inchikey=True, output="both")
    assert refused.status == "no_eligible_card" and refused.value is None
