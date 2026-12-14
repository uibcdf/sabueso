"""Exact offline selection of one molecular interface and its native rows."""

from collections import Counter
from pathlib import Path

import pytest
import pyunitwizard as puw

import sabueso as sab
from sabueso.core.errors import (
    ArgumentError,
    RecordNotFoundError,
    ResolverError,
    StorageError,
)
from sabueso.core.snapshot import canonical_json, digest
from sabueso.explorer._service import _Service
from sabueso.tools.db import eppic, pdbe_pisa, rcsb


@pytest.fixture(scope="module")
def entry():
    client = rcsb.FixtureRCSBClient(Path("temp_data/rcsb_structural_context"))
    return sab.get_tile("1TCD", rcsb_client=client)


@pytest.fixture(scope="module")
def assembly(entry):
    return entry.assembly("1", pisa=True, pisa_client=pdbe_pisa.FixturePDBePISAClient())


def test_native_interface_selection_and_original_citations(
    assembly, monkeypatch, tmp_path
):
    def forbidden(*args, **kwargs):
        pytest.fail("An interface selection must reuse the retained report.")

    monkeypatch.setattr(pdbe_pisa, "get_interface", forbidden)
    monkeypatch.setattr(pdbe_pisa, "get_assembly", forbidden)
    original = assembly.pinned_ref()
    parent = assembly.get(interfaces=True, output="both")
    (row,) = parent.value
    interface = assembly.interface(row["interface_id"])
    assert interface.kind == "interface"
    assert interface.subject_ref == "pdbe_pisa:1TCD:1:1"
    assert assembly.interface(1).pinned_ref() == interface.pinned_ref()
    assert interface.revision == assembly.revision
    assert interface.list_properties() == sab.list_properties(tile_type="interface")
    assert interface.source_assertions == assembly.source_assertions
    (relationship,) = interface.relationships()
    assert relationship["predicate"] == "interface_of"
    assert relationship["object_ref"] == assembly.subject_ref
    assert relationship["qualifiers"]["assembly_tile_ref"] == original

    store = sab.KnowledgeStore(tmp_path / "independent.sqlite")
    pin = store.save_tile(interface)
    reopened = sab.get_tile(pin, store=store)
    assert reopened.to_dict() == interface.to_dict()
    fields = {key: True for key in reopened.list_properties()}
    result = reopened.query().get(**fields, output="both")
    assert result["interface_context"].value == {
        "source": "PDBePISA",
        "pisa_version": "2.0",
        "entry_revision": assembly.revision,
        "pdb_id": "1TCD",
        "assembly_id": "1",
        "interface_id": "1",
        "assembly_tile_ref": original,
    }
    assert [s.record_id for s in result["interface_context"].sources] == [
        "1TCD",
        "1TCD:1",
        "1TCD:1:1",
    ]
    assert result["interface_participants"].value == [
        {"molecule_id": index, "chain_id": chain, "molecule_class": "Protein"}
        for index, chain in (("1", "A"), ("2", "B"))
    ]
    assert puw.get_value(
        result["interface_area"].value, to_unit="angstrom ** 2"
    ) == pytest.approx(1482.22)
    assert result["contact_counts"].value == row["contact_counts"]
    assert result["contact_counts"].value["covalent_bonds"] == 0
    assert result["contacts"].value == row["contacts"]
    assert len(result["contacts"].value["salt_bridges"]) == 4
    assert len(result["contacts"].value["hydrogen_bonds"]) == 19
    for name in fields.keys() - {"interface_context"}:
        (citation,) = result[name].sources
        assert citation.capture_ref == pin
        assert citation.assertion_id == parent.sources[0].assertion_id
    assert (
        store.source_assertion(pin + "#" + citation.assertion_id)["asserted_value"]
        == row["reported"]
    )
    assert assembly.pinned_ref() == original


def test_residue_axes_and_positive_burial_are_distinct(assembly):
    interface = assembly.interface(1)
    rows = interface.get(residue_surfaces=True)
    assert Counter(r["chain_id"] for r in rows) == {"A": 248, "B": 249}
    assert rows[0]["author_residue_id"] == "4"
    assert rows[0]["label_seq_id"] == "2"
    assert rows[0]["insertion_code"] is None
    assert puw.get_value(rows[0]["buried_surface_area"], to_unit="angstrom ** 2") == 0
    assert puw.get_value(
        rows[0]["accessible_surface_area"], to_unit="angstrom ** 2"
    ) == pytest.approx(131.47)
    selected = interface.get(buried_residues=True, output="both")
    assert selected.selection_rule == "positive_pisa_residue_burial@1"
    assert Counter(r["chain_id"] for r in selected.value) == {"A": 40, "B": 37}
    assert selected.value == [
        r for r in rows if puw.get_value(r["buried_surface_area"]) > 0
    ]


def test_scope_and_native_number(entry, assembly):
    with pytest.raises(ArgumentError, match="assembly"):
        entry.interface(1)
    with pytest.raises(ResolverError, match="pisa=True"):
        entry.assembly("1").interface(1)
    with pytest.raises(RecordNotFoundError):
        assembly.interface(2)
    for invalid in (0, -1, False, 1.0, "01", "1.0", "A", None):
        with pytest.raises(ArgumentError):
            assembly.interface(invalid, skip_digestion=True)
    with pytest.raises(ArgumentError):
        assembly.interface("01")
    with pytest.raises(ArgumentError):
        assembly.interface(1).get(pisa_summary=True)


@pytest.mark.parametrize("skip", [False, True])
def test_native_string_id_is_local_to_assembly_selection(skip):
    from sabueso.core.errors import ConnectorError

    class Forbidden:
        def component(self, *args):
            pytest.fail("Invalid EPPIC id reached acquisition.")

        def interface(self, *args):
            pytest.fail("Invalid PISA id reached acquisition.")

    with pytest.raises((ArgumentError, ConnectorError)):
        eppic.get_interface_residues(
            "1HTI", "1", client=Forbidden(), skip_digestion=skip
        )
    with pytest.raises(ArgumentError):
        pdbe_pisa.get_interface(
            "1TCD", "1", "1", client=Forbidden(), skip_digestion=skip
        )


def test_second_report_stays_numbered_and_incomplete_columns_are_not_zipped(entry):
    class Pair(pdbe_pisa.FixturePDBePISAClient):
        def assembly(self, pdb_id, assembly_id):
            report, stamp = super().assembly(pdb_id, assembly_id)
            report["1tcd"]["assembly"]["interface_count"] = 2
            return report, stamp

        def interface(self, pdb_id, assembly_id, interface_id):
            report, stamp = super().interface(pdb_id, assembly_id, "1")
            if interface_id == "2":
                report["interface_id"] = "2"
                report["molecules"][1]["residue_ins_codes"].pop()
            return report, stamp

    assembly = entry.assembly("1", pisa=True, pisa_client=Pair())
    first, second = assembly.interface(1), assembly.interface(2)
    assert first.pinned_ref() != second.pinned_ref()
    restored = sab.Tile.from_dict(second.to_dict())
    assert [a["source"]["record_id"] for a in restored.source_assertions] == [
        "1TCD",
        "1TCD:1",
        "1TCD:1:2",
    ]
    assert restored.get(interface_context=True)["interface_id"] == "2"
    for prop in ("buried_residues", "residue_surfaces"):
        result = restored.get(**{prop: True}, output="both")
        assert result.status == "unavailable" and result.value is None
        assert result.reason == "incomplete_residue_arrays"
        assert result.sources[0].record_id == "1TCD:1:2"
    assert restored.get(contact_counts=True) == first.get(contact_counts=True)


@pytest.mark.parametrize(
    "change",
    [
        "number",
        "field",
        "citation",
        "parent",
        "link",
        "record",
        "declaration",
        "revision",
    ],
)
def test_resealed_substitutions_are_refused(assembly, change):
    stored = assembly.interface(1).to_dict()
    if change == "number":
        stored["pisa_records"][1]["query"]["interface_id"] = "2"
    elif change == "field":
        stored["fields"]["report"]["value"]["interface_area"] = 0.0
    elif change == "citation":
        stored["source_assertions"][1]["id"] = "SA_forged"
    elif change == "parent":
        stored["assembly_tile_ref"] = assembly.id
    elif change == "link":
        stored["relationships"][0]["qualifiers"]["entry_revision"] = None
    elif change == "declaration":
        stored["source_assertions"][0]["source"]["record_id"] = "1TPD"
    elif change == "revision":
        stored["revision"] = [3, 1, "2026-01-03"]
    else:
        stored["pisa_records"][0]["record"]["1tcd"]["assembly"]["interface_count"] = 0
    stored.pop("pin")
    stored["pin"] = stored["id"] + "@" + digest(canonical_json(stored))
    with pytest.raises(StorageError):
        sab.Tile.from_dict(stored)


def test_completed_zero_is_distinct_from_an_unqueried_assembly(entry):
    class Empty(pdbe_pisa.FixturePDBePISAClient):
        def assembly(self, pdb_id, assembly_id):
            report, stamp = super().assembly(pdb_id, assembly_id)
            report["1tcd"]["assembly"]["interface_count"] = 0
            return report, stamp

    assembly = entry.assembly("1", pisa=True, pisa_client=Empty())
    answer = assembly.get(interfaces=True, output="both")
    assert answer.value == [] and answer.coverage[0]["count"] == 0
    with pytest.raises(RecordNotFoundError):
        assembly.interface(1)


def test_explorer_opens_only_exact_parent(assembly, entry, tmp_path):
    tile = assembly.interface(1)
    path = tmp_path / "interface.sabueso"
    other = entry.assembly(
        "1",
        pisa=True,
        pisa_client=pdbe_pisa.FixturePDBePISAClient(retrieved_at="another capture"),
    )
    with pytest.raises(ArgumentError, match="exact assembly"):
        tile.save_reading(path, [other])
    tile.save_reading(path, [assembly])
    service = _Service(tmp_path)
    root = service.load_reading(path.read_bytes())
    assert root["result_ref"] == tile.pinned_ref()
    assert root["items"][0]["open_label"] == "Open assembly 1"
    linked = service.action(
        {
            "name": "open",
            "revision": root["revision"],
            "item_ref": root["items"][0]["ref"],
        }
    )
    assert linked["result_ref"] == assembly.pinned_ref()
    source = service.action(
        {"name": "open", "revision": linked["revision"], "item_ref": "source"}
    )
    assert source["tile_context"]["source_refs"] == [
        tile.pinned_ref() + "#" + claim["id"] for claim in tile.source_assertions
    ]
    linked = service.action({"name": "back", "revision": source["revision"]})
    back = service.action({"name": "back", "revision": linked["revision"]})
    assert back["view_ref"] == root["view_ref"]

    standalone = tmp_path / "standalone.sabueso"
    tile.save_reading(standalone)
    service = _Service(tmp_path)
    panel = service.load_reading(standalone.read_bytes())
    assert panel["items"][0]["open_label"] == "View original interface report"
    evidence = service.action(
        {
            "name": "open",
            "revision": panel["revision"],
            "item_ref": panel["items"][0]["ref"],
        }
    )
    assert (
        evidence["tile_context"]["source_refs"] == source["tile_context"]["source_refs"]
    )
