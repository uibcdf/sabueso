"""Check the public offline molecular-system query example against its sources."""

from pathlib import Path

import pytest

from examples.user_journeys.molecular_system_query import (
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
    (indices, unassigned), (matched_indices, matched), component = ligand_readings(DATA)
    assert indices == matched_indices == [9]
    assert unassigned["molecular_formula"][0].status == "unassigned"
    assert matched["molecular_formula"][0].value == "C10H11NO3S3"
    key = component["rcsb_chem_comp_descriptor"]["InChIKey"]
    assert matched["inchikey"][0].value == key == "XBNHRNFODJOFRU-UHFFFAOYSA-N"
    for name in ("molecular_formula", "inchikey"):
        (answer,) = matched[name]
        assert answer.binding["assignment"]["identifier"] == f"inchikey:{key}"
        assert [(s.name, s.record_id) for s in answer.sources] == [("PDB CCD", "BTS")]
