"""Public PISA-lite controls with independently numbered assemblies (Forgejo #176)."""

from pathlib import Path

import pytest
import pyunitwizard as puw

import sabueso as sab
from sabueso.core.errors import ConnectorError, StorageError
from sabueso.core.snapshot import canonical_json, digest
from sabueso.tools.db import pdbe_pisa, rcsb

GRAPH = Path("temp_data/rcsb_structural_context")
RULE = "pisa_identity_dimer_binding@1"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected network access.")

    monkeypatch.setattr("socket.socket.connect", forbidden)


@pytest.fixture
def entry():
    return sab.get_tile("5ZFX", rcsb_client=rcsb.FixtureRCSBClient(GRAPH))


@pytest.mark.parametrize(
    "number,composition,chains,area",
    [("1", "AB[MG](2)", ["A", "B"], 1612.98), ("2", "CD", ["C", "D"], 1646.17)],
)
def test_5zfx_distinct_assemblies_reopen(
    entry, tmp_path, number, composition, chains, area
):
    client = pdbe_pisa.FixturePDBePISAClient()
    summary = pdbe_pisa.get_assembly("5ZFX", number, client=client)
    detail = pdbe_pisa.get_interface("5ZFX", number, 1, client=client)
    assert summary["query"]["assembly_id"] == number
    assert summary["record"]["5zfx"]["assembly"]["id"] == "1"
    assembly = entry.assembly(number, pisa=True, pisa_client=client)
    answer = assembly.get(pisa_summary=True, output="both")
    assert answer.value["assembly_id"] == number
    assert answer.value["reported_assembly_id"] == "1"
    assert answer.value["composition"] == composition
    assert answer.sources[0].record_id == f"5ZFX:{number}"
    interface = assembly.interface(1)
    context = interface.get(interface_context=True, output="both")
    assert context.value["assembly_id"] == number
    assert context.value["assembly_tile_ref"] == assembly.pinned_ref()
    if number == "2":
        assert context.value["reported_assembly_id"] == "1"
        assert context.value["binding_rule"] == RULE
    assert [s.record_id for s in context.sources] == [
        "5ZFX",
        f"5ZFX:{number}",
        f"5ZFX:{number}:1",
    ]
    assert interface.source_assertions[1]["asserted_value"] == summary["record"]
    assert interface.source_assertions[2]["asserted_value"] == detail["record"]
    assert [p["chain_id"] for p in interface.get(interface_participants=True)] == chains
    assert puw.get_value(
        interface.get(interface_area=True), to_unit="angstrom ** 2"
    ) == pytest.approx(area)
    store = sab.KnowledgeStore(tmp_path / "pisa.sqlite")
    for tile in (assembly, interface):
        restored = sab.get_tile(store.save_tile(tile), store=store)
        assert restored.to_dict() == tile.to_dict()
    assert restored.get(interface_context=True) == context.value


@pytest.mark.parametrize("number,other", [("1", "2"), ("2", "1")])
def test_swapped_native_reports_are_refused(entry, number, other):
    class Swapped(pdbe_pisa.FixturePDBePISAClient):
        def interface(self, pdb_id, assembly_id, interface_id):
            return super().interface(pdb_id, other, interface_id)

    with pytest.raises(ConnectorError):
        entry.assembly(number, pisa=True, pisa_client=Swapped())


def test_1tpd_unresolved_numbering_retains_standalone_observation():
    client = pdbe_pisa.FixturePDBePISAClient()
    summary = pdbe_pisa.get_assembly("1TPD", "2", client=client)["record"]["1tpd"]
    assert summary["assembly_id"] == "2"
    assert summary["assembly"]["id"] == "1"
    assert summary["assembly"]["composition"] == "B"
    assert summary["assembly"]["interface_count"] == 0
    entry = sab.get_tile("1TPD", rcsb_client=rcsb.FixtureRCSBClient(GRAPH))
    with pytest.raises(ConnectorError) as caught:
        entry.assembly("2", pisa=True, pisa_client=client)
    assert (
        caught.value.extra.items()
        >= {
            "assembly_id": "2",
            "reported_assembly_id": "1",
            "reason": "single_dimer_interface_required",
            "rule": RULE,
        }.items()
    )


@pytest.mark.parametrize(
    "key,value",
    [
        ("outer", "1"),
        ("inner", None),
        ("inner", 1),
        ("inner", "01"),
        ("inner", ""),
        ("inner", "0"),
        ("inner", "A"),
    ],
)
def test_source_refuses_wrong_outer_or_malformed_internal_id(key, value):
    class Changed(pdbe_pisa.FixturePDBePISAClient):
        def assembly(self, pdb_id, assembly_id):
            raw, stamp = super().assembly(pdb_id, assembly_id)
            if key == "outer":
                raw["5zfx"]["assembly_id"] = value
            else:
                raw["5zfx"]["assembly"]["id"] = value
            return raw, stamp

    with pytest.raises(ConnectorError):
        pdbe_pisa.get_assembly("5ZFX", "2", client=Changed())


@pytest.mark.parametrize(
    "problem",
    [
        "pair",
        "participants",
        "composition",
        "interface_id",
        "contact",
        "original",
        "missing",
        "other_numbering",
        "method",
        "repeated",
        "other_version",
    ],
)
def test_equal_area_or_number_cannot_rescue_a_wrong_pair(entry, problem):
    class Changed(pdbe_pisa.FixturePDBePISAClient):
        def assembly(self, pdb_id, assembly_id):
            raw, stamp = super().assembly(pdb_id, assembly_id)
            header = raw["5zfx"]
            if problem == "composition":
                header["assembly"]["composition"] = "AB"
            elif problem == "other_numbering":
                header["assembly"]["id"] = "9"
            elif problem == "other_version":
                header["pisa_version"] = "3.0"
            return raw, stamp

        def interface(self, pdb_id, assembly_id, interface_id):
            raw, stamp = super().interface(pdb_id, assembly_id, interface_id)
            if problem == "pair":
                raw, stamp = super().interface(pdb_id, "1", "1")
                raw["interface_area"] = 1646.17
            elif problem == "participants":
                raw["molecules"][0]["chain_id"] = "A"
            elif problem == "repeated":
                raw["molecules"][0]["chain_id"] = "D"
            elif problem == "method":
                raw["molecules"][0]["molecule_class"] = "RNA"
            elif problem == "interface_id":
                raw["interface_id"] = "2"
            elif problem == "contact":
                raw["other_bonds"]["atom_site_1_chains"][0] = "A"
            elif problem == "original":
                raw["other_bonds"]["atom_site_1_orig_label_asym_ids"][0] = "A"
            elif problem == "missing":
                del raw["other_bonds"]["atom_site_1_label_asym_ids"]
            return raw, stamp

    with pytest.raises(ConnectorError):
        entry.assembly("2", pisa=True, pisa_client=Changed())


@pytest.mark.parametrize(
    "problem", ["generator", "translation", "repeated", "operator", "wrong_id"]
)
def test_deposited_occurrences_are_required(problem):
    class Changed(rcsb.FixtureRCSBClient):
        def fetch_structure(self, pdb_id):
            data, stamp = super().fetch_structure(pdb_id)
            dimer = data["assemblies"][1]
            generator = dimer["pdbx_struct_assembly_gen"][0]
            operator = dimer["pdbx_struct_oper_list"][0]
            if problem == "generator":
                generator["oper_expression"] = "1,2"
            elif problem == "translation":
                operator["vector_1"] = 1
            elif problem == "operator":
                operator["symmetry_operation"] = "-x,-y,z"
            elif problem == "wrong_id":
                generator["assembly_id"] = "1"
            else:
                generator["asym_id_list"].append("D")
            return data, stamp

    entry = sab.get_tile("5ZFX", rcsb_client=Changed(GRAPH))
    with pytest.raises(ConnectorError, match="assembly_identity_operation_unverified"):
        entry.assembly("2", pisa=True, pisa_client=pdbe_pisa.FixturePDBePISAClient())


@pytest.mark.parametrize("detached", [True, False])
def test_resealed_pisa_records_recheck_scope(entry, detached):
    assembly = entry.assembly(
        "2", pisa=True, pisa_client=pdbe_pisa.FixturePDBePISAClient()
    )
    stored = (assembly.interface(1) if detached else assembly).to_dict()
    stored["pisa_records"][1]["record"]["molecules"][0]["chain_id"] = "A"
    stored.pop("pin")
    stored["pin"] = stored["id"] + "@" + digest(canonical_json(stored))
    with pytest.raises(StorageError) as caught:
        sab.Tile.from_dict(stored)
    assert isinstance(caught.value.__cause__, ConnectorError)
    assert (
        caught.value.__cause__.extra["reason"]
        == "assembly_identity_operation_unverified"
    )
