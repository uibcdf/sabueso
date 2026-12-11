"""Source-controlled construct and assembly statements for Forgejo #165 and #166."""

import json
from collections import Counter
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.errors import ArgumentError, ConnectorError
from sabueso.explorer._service import _Service
from sabueso.tools.db.rcsb import FixtureRCSBClient

ARCHIVE = Path("temp_data/rcsb_structural_context")
RCSB = FixtureRCSBClient(ARCHIVE)
FIRST, THIRD, STOICHIOMETRY = json.loads(
    Path("examples/user_journeys/assembly_claims.json").read_text(encoding="utf-8")
)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("An archive replay attempted to resolve new source material.")

    monkeypatch.setattr("socket.socket.connect", forbidden)
    monkeypatch.setattr(FixtureRCSBClient, "fetch_coordinate_reference", forbidden)


def test_wwpdb_differences_survive_lack_of_canonical_projection(tmp_path):
    tile = sab.get_tile("1MSS", rcsb_client=RCSB)
    store = sab.KnowledgeStore(tmp_path / "archive.sqlite")
    replayed = store.load_tile(store.save_tile(tile))
    original = replayed.construct_differences()
    assert original == tile.construct_differences()
    assert original["status"] == "acquired"
    assert original["entry_revision"] == [1, 6, "2024-02-14"]
    assert Counter((r["label_asym_id"], r["kind"]) for r in original["items"]) == {
        ("A", "engineered_substitution"): 9,
        ("B", "engineered_substitution"): 9,
        ("A", "deletion"): 6,
        ("B", "deletion"): 6,
    }
    assert all(
        r["reference_accession"] == "P04789"
        and r["reference_position"]
        and r["entity_id"] == "1"
        and r["canonical_position"] is None
        for r in original["items"]
    )
    assert all(
        row["source_metadata"]["record_path"] == ["struct_ref_seq_dif", i]
        for i, row in enumerate(original["sources"])
    )
    card = sab.create_protein_card("P04789", data_dir=ARCHIVE / "uniprot")
    (entry,) = card.assembly_candidates("pdb:1MSS", rcsb_client=RCSB)["entries"]
    assert entry["construct_differences"] == original
    assert (
        sab.get_tile("1TPD", rcsb_client=RCSB).construct_differences()["status"]
        == "not_stated"
    )


def test_missing_header_has_distinct_construct_status(monkeypatch):
    def unavailable(*args):
        raise ConnectorError("Archive header unavailable.")

    monkeypatch.setattr(FixtureRCSBClient, "fetch_entry_header", unavailable)
    report = sab.get_tile("1MSS", rcsb_client=RCSB).construct_differences()
    assert report["status"] == "unavailable"
    assert report["items"] == report["sources"] == []


def test_1tpd_two_reviewed_scopes_are_independent_and_replay_offline(tmp_path):
    swapped = {**THIRD, "occurrences": FIRST["occurrences"]}
    stale = {**THIRD, "entry_revision": [1, 4, "2024-02-14"]}
    card = sab.create_protein_card("P04789", data_dir=ARCHIVE / "uniprot")
    reading = card.assembly_candidates(
        "pdb:1TPD", rcsb_client=RCSB, assembly_claims=[FIRST, THIRD, stale, swapped]
    )
    (row,) = reading["entries"]
    assertions = {a["assembly_id"]: a for a in row["assemblies"]}
    assert reading["unplaced_assembly_claims"] == [stale]
    assert "corroboration" not in assertions["2"]
    assert [x["status"] for x in assertions["1"]["corroboration"]["comparisons"]] == [
        "agrees"
    ]
    assert [x["status"] for x in assertions["3"]["corroboration"]["comparisons"]] == [
        "agrees",
        "conflicts",
    ]
    parent = sab.get_tile("1TPD", rcsb_client=RCSB)
    selected = parent.assembly("3", assembly_claims=[THIRD, swapped])
    assert selected.pinned_ref() == assertions["3"]["assembly_ref"]
    assert selected.fields["declaration"] == parent.assembly("3").fields["declaration"]
    store = sab.KnowledgeStore(tmp_path / "archive.sqlite")
    reopened = store.load_tile(store.save_tile(selected))
    assert reopened.to_dict() == assertions["3"]["assembly_tile"]
    assert reopened.source_assertions[-1]["source"]["record_id"] == "8356028"
    assert reopened.source_assertions[-1]["acquisition"] == {"method": "curation"}
    saved = tmp_path / "review.json.gz"
    parent.save_reading(saved, related_tiles=[reopened])
    service = _Service(tmp_path)
    root = service.load_reading(saved.read_bytes())
    third = next(row for row in root["items"] if row["label"] == "Assembly 3")
    opened = service.action(
        {"name": "open", "item_ref": third["ref"], "revision": service.session.revision}
    )
    assert opened["result_ref"] == reopened.pinned_ref()
    with pytest.raises(ArgumentError, match="another entry, assembly or revision"):
        parent.assembly("3", assembly_claims=[stale])


def test_2jk2_stoichiometry_support_leaves_occurrences_outside_the_claim():
    parent = sab.get_tile("2JK2", rcsb_client=RCSB)
    field = parent.assembly("1", assembly_claims=[STOICHIOMETRY]).fields[
        "assembly_corroboration"
    ]
    (comparison,) = field["value"]["comparisons"]
    assert (
        comparison["status"] == "agrees"
        and comparison["mapping"]["scope"] == "stoichiometry"
    )
    assert "occurrences" not in comparison["mapping"]
