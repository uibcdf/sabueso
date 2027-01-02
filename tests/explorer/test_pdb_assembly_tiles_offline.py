"""Verify the native 2V5B assembly declarations and exact Tile navigation."""

import json
from pathlib import Path

import pytest

import sabueso
from sabueso.core.errors import ArgumentError, RecordNotFoundError, ResolverError
from sabueso.explorer._service import _Service
from sabueso.explorer._workspace import save_workspace
from sabueso.tools.db import rcsb

DATA = Path("temp_data/rcsb_assembly_generation")
PDB_ID = "2V5B"
REVISION = [1, 5, "2024-10-23"]


@pytest.fixture
def entry():
    receipt = json.loads((DATA / "capture.json").read_text())
    source = next(row for row in receipt["records"] if row["pdb_id"] == PDB_ID)
    client = rcsb.FixtureRCSBClient(DATA, retrieved_at=source["retrieved_at"])
    return sabueso.get_tile("pdb_id:2V5B", rcsb_client=client)


def action(service, name, **fields):
    return service.action(
        {"name": name, "revision": service.session.revision, **fields}
    )


def test_native_declarations_and_assertions_reopen_under_independent_pins(
    entry, tmp_path, monkeypatch
):
    def forbidden(*args, **kwargs):
        pytest.fail("An assembly Tile must reuse the retained RCSB entry.")

    monkeypatch.setattr(rcsb, "explore_entry", forbidden)
    originals = entry.fields["assemblies"]["value"]
    before = entry.pinned_ref()
    store = sabueso.KnowledgeStore(tmp_path / "assemblies.sqlite")
    assert store.save_tile(entry) == before
    pins = []
    for i, expression in enumerate(("1,2", "1"), start=1):
        tile = entry.assembly(str(i))
        assert tile.kind == "pdb_assembly"
        assert tile.subject_ref == f"pdb_assembly:2V5B:{i}"
        assert tile.revision == REVISION
        assert tile.fields["declaration"]["value"] == originals[i - 1]
        (generator,) = tile.fields["generators"]["value"]
        assert (generator["asym_id_list"], generator["oper_expression"]) == (
            ["A", "B"],
            expression,
        )
        assert (
            tile.fields["operators"]["value"]
            == originals[i - 1]["pdbx_struct_oper_list"]
        )
        (statement,) = tile.source_assertions
        assert statement["asserted_value"] == originals[i - 1]
        assert statement["source_metadata"] == {
            "record_path": ["assemblies", i - 1],
            "entry_revision": REVISION,
            "entry_tile_ref": before,
        }
        pin = store.save_tile(tile)
        pins.append(pin)
        assert sabueso.get_tile(pin, store=store).to_dict() == tile.to_dict()
        assert store.source_assertion(pin + "#" + statement["id"]) == statement
    assert len(set(pins)) == 2
    assert entry.pinned_ref() == before
    with pytest.raises(RecordNotFoundError, match="holds no assembly"):
        entry.assembly("3")


def test_both_assemblies_reopen_in_their_own_view_and_return_to_the_entry(
    entry, tmp_path
):
    first, second = entry.assembly("1"), entry.assembly("2")
    original = tmp_path / "entry.json.gz"
    entry.save_reading(original, [first, second])
    service = _Service(tmp_path)
    root = service.load_reading(original.read_bytes())
    assert [row["label"] for row in root["items"]] == ["Assembly 1", "Assembly 2"]
    opened = action(service, "open", item_ref=root["items"][0]["ref"])
    assert opened["result_ref"] == first.pinned_ref()
    statement = action(service, "open", item_ref="source")
    assert (
        statement["result_ref"]
        == first.pinned_ref() + "#" + first.source_assertions[0]["id"]
    )
    assert action(service, "back")["view_ref"] == opened["view_ref"]
    assert action(service, "back")["view_ref"] == root["view_ref"]
    other = action(service, "open", item_ref=root["items"][1]["ref"])
    assert other["result_ref"] == second.pinned_ref()
    saved = tmp_path / "second.json.gz"
    save_workspace(service, saved)
    reopened = _Service(tmp_path)
    assert reopened.load_reading(saved.read_bytes())["view_ref"] == other["view_ref"]
    assert action(reopened, "back")["view_ref"] == root["view_ref"]
    recovered = action(reopened, "open", item_ref=root["items"][0]["ref"])
    assert recovered["view_ref"] == opened["view_ref"]
    assert (
        recovered["tile_context"]["source_refs"]
        == opened["tile_context"]["source_refs"]
    )


def test_assembly_refuses_a_declaration_that_disagrees_with_the_source(entry):
    from sabueso.core.errors import StorageError
    from sabueso.core.tile import Tile

    data = entry.to_dict()
    original = data["fields"]["assemblies"]["value"]
    data["fields"]["assemblies"]["value"] = [
        {**original[0], "pdbx_struct_assembly_gen": []},
        *original[1:],
    ]
    data.pop("pin")
    changed = Tile(data)
    with pytest.raises(StorageError, match="assembly"):
        changed.assembly("1")


def test_foreign_revision_and_ambiguous_native_id_are_refused(entry, tmp_path):
    captured = entry.source_entry().sources[0]
    captured["record"]["rcsb_accession_info"]["minor_revision"] += 1
    other = sabueso.get_tile(rcsb.EntryResult(captured))
    assert entry.assembly("1").subject_ref == other.assembly("1").subject_ref
    with pytest.raises(ArgumentError, match="different entry capture"):
        entry.save_reading(tmp_path / "other.json.gz", [other.assembly("1")])
    assert not (tmp_path / "other.json.gz").exists()

    captured["record"]["assemblies"].append(captured["record"]["assemblies"][0])
    ambiguous = sabueso.get_tile(rcsb.EntryResult(captured))
    with pytest.raises(ResolverError, match="ambiguous"):
        ambiguous.assembly("1")
    assert [
        row["qualifiers"]["assembly_id"]
        for row in ambiguous.relationships()
        if row["predicate"] == "has_assembly"
    ] == ["2"]
