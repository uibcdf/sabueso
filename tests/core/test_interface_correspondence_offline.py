"""Retained PISA 1TCD report and synthetic, independently numbered EPPIC rows."""

from copy import deepcopy
from pathlib import Path

import pytest
import pyunitwizard as puw

import sabueso as sab
from sabueso.core.errors import ArgumentError, ConnectorError
from sabueso.mappings import eppic as mapping
from sabueso.tools.db import eppic, pdbe_pisa, rcsb


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("An interface comparison attempted network access.")

    monkeypatch.setattr("socket.socket.connect", forbidden)


@pytest.fixture
def entry():
    return sab.get_tile(
        "1TCD",
        rcsb_client=rcsb.FixtureRCSBClient(Path("temp_data/rcsb_structural_context")),
    )


@pytest.fixture
def interface(entry):
    return entry.assembly(
        "1", pisa=True, pisa_client=pdbe_pisa.FixturePDBePISAClient()
    ).interface(1)


def row(number, *, chains=("B", "A"), call="xtal", **changes):
    return {
        "pdbCode": "1tcd",
        "interfaceId": number,
        "clusterId": 12,
        "chain1": chains[0],
        "chain2": chains[1],
        "area": 13.0,
        "operator": "X,Y,Z",
        "operatorType": "AU",
        "operatorId": 0,
        "xtalTrans_x": 0,
        "xtalTrans_y": 0,
        "xtalTrans_z": 0,
        "prot1": True,
        "prot2": True,
        "infinite": False,
        "isologous": True,
        "interfaceScores": [
            {
                "method": "eppic",
                "interfaceId": number,
                "callName": call,
                "score": 0.3,
                "confidence": -1.0,
            }
        ],
        **changes,
    }


def annotations(*interfaces, identifier="1tcd", ncs=False):
    class Source:
        def component(self, key, component):
            assert key == identifier
            clusters = [{"clusterId": 12, "pdbCode": key}] if interfaces else []
            data = {
                "entry": {
                    "pdbCode": key,
                    "entryId": key,
                    "runParameters": {"eppicVersion": "test"},
                    "ncsOpsPresent": ncs,
                    "exhaustiveAssemblyEnumeration": False,
                },
                "interfaces": list(interfaces),
                "assemblies": [
                    {
                        "id": index,
                        "unitCellAssembly": index == 0,
                        "topologicallyValid": index != 0,
                        "assemblyContents": None if index == 0 else [],
                        "interfaceClusters": clusters if index != 1 else [],
                        "assemblyScores": [],
                    }
                    for index in [0, 1, 5, 8]
                ],
            }
            return {
                "record": data[component],
                "version": None,
                "retrieved_at": "2026-12-14",
            }

    return eppic.get_annotations(identifier, client=Source())


def test_candidates_are_local_independent_and_do_not_use_rank_area_or_call(interface):
    bundle = annotations(
        row(
            1,
            call="bio",
            area=1482.22,
            operator="X-1,Y,Z",
            operatorType="XT",
            xtalTrans_x=-1,
        ),
        row(7),
        row(9, chains=("B", "B")),
    )
    original = deepcopy(bundle)
    retained = interface.to_dict()
    result = sab.Tile.from_dict(retained).eppic_candidates(bundle)
    assert result["rule"] == "pisa_eppic_asymmetric_unit_candidates@1"
    assert result["status"] == "candidate"
    assert result["revision_agreement"] == "unverified"
    assert result["residue_correspondence"] == "not_assessed"
    assert result["pisa"]["tile_ref"] == interface.pinned_ref()
    assert result["pisa"]["source_assertion_ids"] == [
        s["id"] for s in interface.source_assertions
    ]
    assert result["pisa"]["chains"] == ["A", "B"]
    assert puw.get_value(
        result["pisa"]["area"], to_unit="angstrom ** 2"
    ) == pytest.approx(1482.22)
    assert result["eppic"]["component_metadata"] == bundle["component_metadata"]
    assert result["eppic"]["exhaustive_assembly_enumeration"] is False
    (hit,) = result["candidates"]
    assert hit["interface_id"] == 7 and hit["cluster_id"] == 12
    assert hit["chains"] == ["B", "A"] and hit["pisa_sides"] == [1, 0]
    assert puw.get_value(hit["area"], to_unit="angstrom ** 2") == 13
    assert hit["scores"][0]["callName"] == "xtal"
    assert hit["scores"][0]["confidence"] == -1
    assert hit["source_assertion_id"] == mapping.map_interfaces(bundle)[1]["id"]
    assert [a["assembly_id"] for a in hit["cluster_assemblies"]] == [5, 8]
    assert [a["source_assertion_id"] for a in hit["cluster_assemblies"]] == [
        s["id"] for s in mapping.map_assemblies(bundle)[2:]
    ]
    assert [r["interface_id"] for r in result["excluded"]] == [1, 9]
    hit["scores"].clear()
    result["eppic"]["component_metadata"].clear()
    assert bundle == original and interface.to_dict() == retained


def test_all_candidates_survive_and_empty_is_an_observed_scope(interface):
    bundle = annotations(row(4), row(1, chains=("A", "B"), call="bio"))
    result = interface.eppic_candidates(bundle)
    assert result["status"] == "ambiguous"
    assert [h["interface_id"] for h in result["candidates"]] == [4, 1]
    assert result["candidates"][1]["pisa_sides"] == [0, 1]
    empty = interface.eppic_candidates(annotations())
    assert empty["status"] == "no_candidate"
    assert empty["candidates"] == empty["excluded"] == []


@pytest.mark.parametrize(
    "change",
    [
        {"operator": "-X,Y,-Z"},
        {"operatorType": "2S"},
        {"operatorId": 1},
        {"xtalTrans_z": 1},
        {"xtalTrans_x": False},
        {"prot2": 1},
    ],
)
def test_same_chain_pair_requires_explicit_consistent_au_markers(interface, change):
    result = interface.eppic_candidates(annotations(row(1, **change)))
    assert result["status"] == "no_candidate" and not result["candidates"]
    assert result["excluded"][0]["reason"].endswith("_unverified")


@pytest.mark.parametrize("ncs", [True, None])
def test_unverified_ncs_context_is_not_negative_evidence(interface, ncs):
    result = interface.eppic_candidates(annotations(row(2), ncs=ncs))
    assert result["status"] == "unavailable"
    assert result["reason"] == "eppic_ncs_context_unverified"
    assert not result["excluded"]


@pytest.mark.parametrize("problem", ["missing", "different", "repeated"])
def test_pisa_cannot_infer_copy_identity_from_participant_names(entry, problem):
    class Changed(pdbe_pisa.FixturePDBePISAClient):
        def interface(self, pdb_id, assembly_id, interface_id):
            data, stamp = super().interface(pdb_id, assembly_id, interface_id)
            contacts = data["hydrogen_bonds"]
            if problem == "missing":
                del contacts["atom_site_1_orig_label_asym_ids"]
            elif problem == "different":
                contacts["atom_site_1_orig_label_asym_ids"][0] = "B"
            else:
                data["molecules"][0]["chain_id"] = "B"
            return data, stamp

    tile = entry.assembly("1", pisa=True, pisa_client=Changed()).interface(1)
    result = tile.eppic_candidates(annotations(row(1)))
    assert result["status"] == "unavailable" and not result["candidates"]


@pytest.mark.parametrize("skip", [True, False])
def test_unrelated_or_modified_reports_are_refused(interface, entry, skip):
    with pytest.raises(ArgumentError):
        entry.eppic_candidates(annotations(), skip_digestion=skip)
    with pytest.raises(ArgumentError):
        interface.eppic_candidates(annotations(identifier="1hti"), skip_digestion=skip)
    with pytest.raises((ArgumentError, ConnectorError)):
        interface.eppic_candidates({}, skip_digestion=skip)
    bundle = annotations(row(7))
    bundle["record"]["interfaces"][0]["area"] += 1
    with pytest.raises(ConnectorError):
        interface.eppic_candidates(bundle, skip_digestion=skip)


@pytest.mark.parametrize(
    "problem", ["operator", "generator", "repeated", "missing", "translation"]
)
def test_pisa_needs_a_single_declared_identity_copy(problem):
    class Changed(rcsb.FixtureRCSBClient):
        def fetch_structure(self, pdb_id):
            data, stamp = super().fetch_structure(pdb_id)
            assembly = data["assemblies"][0]
            generator = assembly["pdbx_struct_assembly_gen"][0]
            if problem == "operator":
                assembly["pdbx_struct_oper_list"][0]["symmetry_operation"] = "x-1,y,z"
            elif problem == "generator":
                generator["oper_expression"] = "1,2"
            elif problem == "repeated":
                generator["asym_id_list"].append("A")
            elif problem == "translation":
                operator = assembly["pdbx_struct_oper_list"][0]
                operator.update(
                    {
                        f"matrix_{i}_{j}": int(i == j)
                        for i in (1, 2, 3)
                        for j in (1, 2, 3)
                    }
                )
                operator.update(vector_1=0, vector_2=1, vector_3=0)
            else:
                del assembly["pdbx_struct_oper_list"]
            return data, stamp

    entry = sab.get_tile(
        "1TCD", rcsb_client=Changed(Path("temp_data/rcsb_structural_context"))
    )
    tile = entry.assembly(
        "1", pisa=True, pisa_client=pdbe_pisa.FixturePDBePISAClient()
    ).interface(1)
    result = tile.eppic_candidates(annotations(row(1)))
    assert result["status"] == "unavailable"
    assert result["reason"] == "assembly_identity_operation_unverified"
    assert not result["candidates"]
