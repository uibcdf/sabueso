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


@pytest.fixture(scope="module")
def protein():
    return sab.create_protein_card("P52270", data_dir=Path("temp_data"))


class Numbering:
    """Synthetic EPPIC serials unrelated to the PISA labels or author numbers."""

    def __init__(self, interface, protein):
        self.annotation = annotations(row(7), row(8), row(11, operatorType="XT"))
        self.rows = []
        infos = {}
        for m in interface.fields["report"]["value"]["molecules"]:
            for i, name in enumerate(m["residue_label_comp_ids"]):
                label = int(m["residue_label_seq_ids"][i])
                position = label + 2
                serial = 1000 + label
                infos[serial] = {
                    "residueNumber": serial,
                    "uniProtNumber": position,
                    "pdbResidueNumber": str(position) if position != 3 else None,
                    "residueType": name,
                    "mismatchToRef": False,
                }
                self.rows.append(
                    {
                        "side": m["chain_id"] == "A",
                        "residueNumber": serial,
                        "residueType": name,
                        "region": -1,
                        "asa": 4.0,
                        "bsa": float(m["buried_surface_areas"][i] > 0),
                        "burialFraction": "NaN",
                        "entropyScore": -1.0,
                    }
                )
        self.rows.reverse()
        sequence = protein.get(canonical_sequence=True)
        self.clusters = [
            {
                "pdbCode": "1tcd",
                "memberChains": "A,B",
                "numMembers": 2,
                "repChain": "A",
                "protein": True,
                "hasUniProtRef": True,
                "refUniProtId": "P52270",
                "refAlignedSeq": sequence,
                "pdbAlignedSeq": "--" + sequence[2:],
                "residueInfos": list(infos.values()),
            }
        ]

    def component(self, key, component):
        assert key == "1tcd"
        raw = (
            self.clusters
            if component == "sequences"
            else self.annotation["record"][component]
        )
        return {"record": raw, "retrieved_at": "test"}

    def interface_residues(self, key, selected):
        return {"record": self.rows, "retrieved_at": "test"}

    def inputs(self, selected=7):
        return (
            self.annotation,
            eppic.get_interface_residues("1TCD", selected, client=self),
            eppic.get_sequences("1TCD", client=self),
        )


def test_residue_join_by_copy_and_reference_after_reopening(interface, entry, protein):
    source = Numbering(interface, protein)
    a, r, s = source.inputs()
    original = deepcopy((a, r, s))
    reopened = sab.Tile.from_dict(interface.to_dict())
    with puw.context(standard_units=["nanometer", "ps", "K", "mole", "dalton"]):
        result = reopened.compare_eppic_residues(
            a, r, s, pdb_entry=entry, protein_card=protein
        )
    assert (a, r, s) == original
    assert result["status"] == "complete"
    assert result["rule"] == "pisa_eppic_reference_residues@1"
    assert result["revision_agreement"] == "unverified"
    assert result["candidate"]["interface_id"] == 7
    assert result["reference"]["accession"] == "P52270"
    assert (
        result["card_ref"] == protein.pinned_ref()
        and result["entry_ref"] == entry.pinned_ref()
    )
    left, right = result["chains"]
    assert [x["chain_id"] for x in result["chains"]] == ["A", "B"]
    assert [len(x["matched"]) for x in [left, right]] == [248, 249]
    assert [x["positive_burial"]["both"] for x in [left, right]] == [40, 37]
    assert left["matched"][0]["position"] == 4 and right["matched"][0]["position"] == 3
    assert right["matched"][0]["eppic"]["side"] is False
    first = left["matched"][0]
    assert (
        first["pisa"]["label_seq_id"] == "2"
        and first["pisa"]["author_residue_id"] == "4"
    )
    assert (
        first["eppic"]["native_residue_number"] == 1002
        and first["eppic"]["burial_fraction"] == "NaN"
    )
    assert (
        first["eppic"]["source_assertion_id"]
        == mapping.map_interface_residues(r)[first["eppic"]["row_index"]]["id"]
    )
    assert left["sequence_assertion_id"] == mapping.map_sequences(s)[0]["id"]
    assert puw.get_value(
        first["eppic"]["accessible_surface_area"], to_unit="angstrom ** 2"
    ) == pytest.approx(4)
    assert puw.get_value(
        first["pisa"]["accessible_surface_area"], to_unit="angstrom ** 2"
    ) == pytest.approx(131.47)
    assert left["construct_assertion_ids"] and result["reference_assertion_ids"]


def test_unmatched_rows_are_never_zero_burial(interface, entry, protein):
    source = Numbering(interface, protein)
    subset = [r for r in source.rows if r["side"]]
    by_serial = {r["residueNumber"]: r for r in subset}
    by_serial[1002]["bsa"] = 2.0
    by_serial[1010]["bsa"] = 0.0
    source.rows.remove(by_serial[1012])
    source.rows.append(dict(by_serial[1014]))
    by_serial[1015]["residueNumber"] = -1
    result = interface.compare_eppic_residues(
        *source.inputs(), pdb_entry=entry, protein_card=protein
    )
    left, right = result["chains"]
    assert result["status"] == "partial"
    assert (
        left["positive_burial"]["pisa_only"],
        left["positive_burial"]["eppic_only"],
    ) == (1, 1)
    assert len(left["matched"]) == 245 and len(left["unmatched"]) == 6
    assert {x["reason"] for x in left["unmatched"]} == {
        "duplicate_position",
        "no_verified_counterpart",
        "missing_or_ambiguous_serial",
    }
    assert all(row["position"] not in (14, 16, 17) for row in left["matched"])
    assert not right["unmatched"]


@pytest.mark.parametrize(
    "fault",
    [
        "duplicate_cluster",
        "wrong_accession",
        "reference",
        "construct",
        "no_membership",
        "no_assignment",
        "duplicate_mapping",
        "conflict",
        "missing_table",
    ],
)
def test_unavailable_numbering_retains_every_native_occurrence(
    interface, entry, protein, fault
):
    source = Numbering(interface, protein)
    source.rows = [source.rows[0]]
    cluster = source.clusters[0]
    info = next(
        row
        for row in cluster["residueInfos"]
        if row["residueNumber"] == source.rows[0]["residueNumber"]
    )
    if fault == "duplicate_cluster":
        source.clusters.append(deepcopy(cluster))
    elif fault == "wrong_accession":
        cluster["refUniProtId"] = "P60174"
    elif fault == "reference":
        cluster["refAlignedSeq"] = "A" + cluster["refAlignedSeq"][1:]
    elif fault == "construct":
        cluster["pdbAlignedSeq"] = cluster["refAlignedSeq"]
    elif fault == "no_membership":
        cluster["memberChains"] = "A,C"
    elif fault == "no_assignment":
        info["uniProtNumber"] = 0
    elif fault == "duplicate_mapping":
        cluster["residueInfos"].append(dict(info))
    elif fault == "conflict":
        info["mismatchToRef"] = True
    else:
        cluster["residueInfos"] = None
    result = interface.compare_eppic_residues(
        *source.inputs(), pdb_entry=entry, protein_card=protein
    )
    assert result["status"] == "unavailable"
    assert sum(len(c["unmatched"]) for c in result["chains"]) == 498
    assert all(not c["matched"] for c in result["chains"])


@pytest.mark.parametrize(
    "fault",
    [
        "other_entry",
        "hash",
        "residue_hash",
        "different_context",
        "selection",
        "wrong_operator",
        "other_tile",
    ],
)
def test_residue_comparison_rechecks_inputs_even_without_digestion(
    interface, entry, protein, fault
):
    source = Numbering(interface, protein)
    source.rows = source.rows[:1]
    a, r, s = source.inputs(11 if fault == "wrong_operator" else 7)
    if fault == "other_entry":
        s["query"]["pdb_id"] = "1hti"
    elif fault == "hash":
        s["record"][0]["refUniProtId"] = "P60174"
    elif fault == "residue_hash":
        r["record"]["residues"][0]["bsa"] += 1
    elif fault == "different_context":
        a = annotations(row(7), row(8))
    elif fault == "selection":
        r["query"]["interface_id"] = 8
    elif fault == "other_tile":
        entry = sab.get_tile(
            "1TCD",
            rcsb_client=rcsb.FixtureRCSBClient(
                Path("temp_data/rcsb_structural_context"), retrieved_at="later"
            ),
        )
    with pytest.raises((ConnectorError, ArgumentError)):
        interface.compare_eppic_residues(
            a, r, s, pdb_entry=entry, protein_card=protein, skip_digestion=True
        )


def test_pisa_contact_disagreement_is_local_to_one_copy(entry, protein):
    class Changed(pdbe_pisa.FixturePDBePISAClient):
        def interface(self, *args):
            data, stamp = super().interface(*args)
            data["hydrogen_bonds"]["atom_site_1_unp_nums"][0] = "74"
            return data, stamp

    tile = entry.assembly("1", pisa=True, pisa_client=Changed()).interface(1)
    source = Numbering(tile, protein)
    result = tile.compare_eppic_residues(
        *source.inputs(), pdb_entry=entry, protein_card=protein
    )
    left, right = result["chains"]
    assert len(left["matched"]) == 247 and len(right["matched"]) == 249
    assert "pisa_contact_reference_disagrees" in {
        r["reason"] for r in left["unmatched"]
    }
    assert 73 not in [row["position"] for row in left["matched"]]


def test_alignment_bounds_conflict_and_missing_rows_are_not_zero(
    interface, entry, protein
):
    source = Numbering(interface, protein)
    source.clusters[0]["refUniProtStart"] = 1
    source.rows = source.rows[:2]
    report = interface.compare_eppic_residues(
        *source.inputs(), pdb_entry=entry, protein_card=protein
    )
    assert all(
        c["reason"] == "alignment_bounds_disagree" and c["positive_burial"] is None
        for c in report["chains"]
    )


def test_wrong_representative_number_does_not_renumber_the_second_chain(
    interface, entry, protein
):
    source = Numbering(interface, protein)
    info = next(
        x for x in source.clusters[0]["residueInfos"] if x["uniProtNumber"] == 4
    )
    info["pdbResidueNumber"] = "4A"
    source.rows = [r for r in source.rows if r["residueNumber"] == 1002]
    report = interface.compare_eppic_residues(
        *source.inputs(), pdb_entry=entry, protein_card=protein
    )
    first, second = report["chains"]
    assert not first["matched"]
    assert {r["reason"] for r in first["unmatched"]} == {
        "representative_number_disagrees",
        "no_verified_counterpart",
    }
    assert [m["position"] for m in second["matched"]] == [4]


def test_interface_review_retains_both_axes_and_unqueried_mutations(
    interface, entry, protein
):
    inputs = Numbering(interface, protein).inputs()
    review = interface.review_interface(*inputs, pdb_entry=entry, protein_card=protein)
    assert review["interface_ref"] == interface.pinned_ref()
    assert review["comparison"]["status"] == "complete"
    assert review["scope"] == "reference_position_only"
    assert review["assembly"].value == entry.assembly("1").get(assembly_details=True)
    assert review["observations"]["interface_mutations"].status == "not_queried"
    assert review["overlaps"]
    for hit in review["overlaps"]:
        assert hit["positive_burial"] == "both"
        for item in hit["items"]:
            row = review["observations"][item["property"]].value[item["item_index"]]
            assert hit["position"] in row["positions"]
