"""Explicit sources for native ions and lipids, with no changes to their local charge."""

from copy import deepcopy
from pathlib import Path
from unittest.mock import Mock

import pytest

import sabueso as sab
from sabueso.core.deck import Deck
from sabueso.tools.db import pdb_ccd, rcsb, uniprot

DATA = Path("temp_data/rcsb_ligand_limits")
ENTRY = Path("temp_data/rcsb_structural_context")
MODEL = ENTRY / "coordinates/1sux.bcif.gz"
SULFATE = "QAOWNCQODCNURD-UHFFFAOYSA-L"
POV = "WTJKGGKOPKCXLL-PFDVCBLKSA-N"
RULE = "deposited_component_charged_definition@1"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("The native compound check opened the network")

    monkeypatch.setattr("socket.socket.connect", forbidden)


@pytest.fixture(scope="module")
def msm():
    pytest.importorskip("rdkit")
    return pytest.importorskip("molsysmt")


@pytest.fixture(scope="module")
def system(msm):
    return msm.convert(str(MODEL), get_missing_bonds=False)


def assignment(entity, code):
    return {
        entity: dict(
            identifier="pdb.ligand:" + code,
            source="input",
            record="example",
            locator=f"entity {entity}",
        )
    }


@pytest.mark.parametrize(
    "kind,code,expected", [("ion", "SO4", SULFATE), ("lipid", "POV", POV)]
)
def test_assignment_reaches_each_native_getter(msm, system, kind, code, expected):
    source = system if kind == "ion" else msm.convert(msm.systems["POPC"]["popc.psf"])
    indices = [8, 2, 8] if kind == "ion" else [0, 0]
    entity = 1 if kind == "ion" else 0
    given = assignment(entity, code)
    ccd = pdb_ccd.FixtureCCDClient(DATA)
    card = sab.get_card("pdb.ligand:" + code, ccd_client=ccd, unichem=False)
    deck = sab.get_deck(source, entity_assignments=given, ccd_client=ccd)
    inventory = deck.meta["entity_inventory"]["rows"][entity]
    assert inventory["kind"] == kind and inventory["resolution"]["status"] == "resolved"
    args = dict(molecular_system=source, selection=indices, output="both")
    assert all(a.status == "not_applicable" for a in sab.get(**args, inchikey=True))
    assert card.get(**args, inchikey=True)[0].status == "not_applicable"
    selected, answers = deck.small_molecules.inchikey(**args, return_indices=True)
    assert selected == indices
    for results in (
        answers,
        deck.get(**args, inchikey=True),
        sab.get(**args, entity_assignments=given, ccd_client=ccd, inchikey=True),
        card.get(**args, entity_assignments=given, inchikey=True),
    ):
        for i, answer in zip(indices, results, strict=True):
            assert answer.value == expected
            b = answer.binding
            assert b["molecule_index"] == i and b["molecule_type"] == kind
            assert b["recognition_basis"] == "explicit_assignment"
            assert (
                b["assignment"] == given[entity]
                and b["assignment_source_assertion_ids"]
            )
            assert b["chemical_check"] == "insufficient_chemical_state"
            assert "rule" not in b and "deposited_component" not in b


def test_sulfate_charge_is_only_a_reference_property(msm, system, tmp_path):
    client = rcsb.FixtureRCSBClient(ENTRY)
    ccd = pdb_ccd.FixtureCCDClient(DATA, definitions=["SO4"])
    opts = dict(rcsb_client=client, ccd_client=ccd)
    deck = sab.get_deck(
        "1SUX", **opts, uniprot_client=uniprot.FixtureUniProtClient(tmp_path)
    )
    path = tmp_path / "ions.jsonl"
    deck.to_jsonl(path)
    saved = Deck.from_jsonl(path)
    indices = [8, 2, 5, 2]
    flags = dict(selection=indices, output="both", inchikey=True)
    local = dict(molecular_system=system, **flags)
    assert saved.get(**local)[0].value is None
    for results in (
        sab.get("pdb_id:1SUX", **flags, **opts),
        sab.get(**local, coordinate_source=MODEL, **opts),
        deck.get(**local),
        saved.get(**local, coordinate_source=MODEL),
    ):
        for i, answer in zip(indices, results, strict=True):
            assert answer.value == SULFATE and answer.sources[0].record_id == "SO4"
            binding = answer.binding
            assert binding["molecule_type"] == "ion" and binding["molecule_index"] == i
            assert binding["recognition_basis"] == "deposited_component"
            assert binding["chemical_check"] == "insufficient_chemical_state"
            assert binding["chemistry"]["field_status"]["formal_charge"] == "missing"
            match = binding["deposited_component"]
            assert match["rule"] == binding["rule"] == RULE
            assert match["formula"] == "O4 S -2" and match["ccd_formula"] == "O4 S"
            assert (
                match["entry_charge_token"] == "-2"
                and match["projection_agrees"] is False
            )
            assert match["identity_scope"] == "deposited_component"
    (atoms,) = msm.get(system, element="molecule", selection=[2], atom_index=True)
    report = msm.physchem.get_chemical_readiness(system, selection=atoms)
    assert report["fields"]["formal_charge"]["status"] == "missing"


def test_selector_uses_only_the_requested_definitions(system):
    client = rcsb.FixtureRCSBClient(ENTRY)
    ccd = pdb_ccd.FixtureCCDClient(DATA, definitions=["SO4"])
    sulfate = sab.get_card("pdb.ligand:SO4", ccd_client=ccd, unichem=False)
    bts = sab.get_card(
        "pdb.ligand:BTS", ccd_client=pdb_ccd.FixtureCCDClient(), unichem=False
    )
    client.fetch_coordinate_reference = Mock(wraps=client.fetch_coordinate_reference)
    result = sab.find_molecules(
        system,
        [bts, sulfate],
        structure_ref="pdb_id:1SUX",
        rcsb_client=client,
        output="both",
    )
    client.fetch_coordinate_reference.assert_called_once_with("1SUX")
    assert result.value == list(range(2, 10))
    original, ion = result.binding["selectors"]
    assert original["molecule_indices"] == [9] and original["status"] == "found"
    assert ion["molecule_indices"] == list(range(2, 9)) and ion["status"] == "partial"
    assert ion["unresolved_indices"] == [9]
    assert all(m["rule"] == RULE for m in ion["deposited_matches"])


def test_ion_without_requested_definition_stays_outside_automatic_lookups():
    ccd = pdb_ccd.FixtureCCDClient(DATA, definitions=["PLM"])
    ccd.components = Mock(side_effect=AssertionError("Unrequested CCD code"))
    (answer,) = sab.get(
        "1SUX",
        selection=[2],
        rcsb_client=rcsb.FixtureRCSBClient(ENTRY),
        ccd_client=ccd,
        inchikey=True,
        output="both",
    )
    assert answer.status == "not_applicable" and answer.value is None
    ccd.components.assert_not_called()


def test_original_sulfate_blocks_conflicting_assignment(system):
    client = rcsb.FixtureRCSBClient(ENTRY)
    ccd = pdb_ccd.FixtureCCDClient(DATA, definitions=["SO4"])
    deck = sab.get_deck(
        "1SUX",
        ccd_client=ccd,
        rcsb_client=client,
        uniprot_client=uniprot.FixtureUniProtClient(DATA),
    )
    request = dict(
        molecular_system=system,
        selection=[2],
        entity_assignments=assignment(1, "POV"),
        inchikey=True,
        output="both",
    )
    for (reply,) in (
        deck.get(**request),
        sab.get(**request, coordinate_source=MODEL, rcsb_client=client, ccd_client=ccd),
    ):
        assert reply.value is None and reply.status == "ambiguous"
        assert reply.reason == "conflicting_assignments"
        assert reply.binding["deposited_component"]["component_id"] == "SO4"


def test_single_observed_atom_cannot_establish_phosphate():
    ccd = pdb_ccd.FixtureCCDClient(DATA, definitions=["PO4"])
    ccd.components = Mock(
        side_effect=AssertionError("The deposited atoms are incomplete")
    )
    answers = sab.get(
        "4HHB",
        selection=[5, 8],
        rcsb_client=rcsb.FixtureRCSBClient(),
        ccd_client=ccd,
        inchikey=True,
        output="both",
    )
    for answer in answers:
        assert (
            answer.value is None
            and answer.reason == "deposited_component_missing_heavy_atoms"
        )
        assert answer.binding["component_rejection"]["atoms"] == [
            "O1",
            "O2",
            "O3",
            "O4",
        ]
    ccd.components.assert_not_called()


@pytest.fixture(scope="module")
def sulfate_claim(msm):
    from sabueso.core import compound_recognition as rec
    from sabueso.core import deposited_compounds as dep
    from sabueso.core import molecular_query_native as native
    from sabueso.core.direct_query_model import deposited_model

    client = rcsb.FixtureRCSBClient(ENTRY)
    ccd = pdb_ccd.FixtureCCDClient(DATA, definitions=["SO4"])
    card = sab.get_card("pdb.ligand:SO4", ccd_client=ccd, unichem=False)
    copy, container, digest = deposited_model(msm, client, "1SUX")
    scope = native.NativeScope(copy, [2], capture_groups=False, definitions=["SO4"])
    declaration = dep.original_components(scope, copy, container, digest)[2]
    record = rec.captured_representation(card)
    assert dep.match_component(card, record, declaration)["rule"] == RULE

    (ref,) = rec.identity_support("pdb.ligand:SO4", card)
    return card.source_assertion_store.get(ref)["asserted_value"], declaration


@pytest.mark.parametrize(
    "edit", ["sign", "charge_missing", "record", "atom", "unknown", "formula", "bonds"]
)
def test_charge_exception_requires_agreeing_originals(sulfate_claim, edit):
    from sabueso.core.deposited_definition import match_definition

    claim, declaration = deepcopy(sulfate_claim)
    if edit == "sign":
        declaration["formula"] = "O4 S +2"
    elif edit == "charge_missing":
        claim["chem_comp"].pop("pdbx_formal_charge")
    elif edit == "record":
        claim["chem_comp"]["pdbx_formal_charge"] = -1
    elif edit == "atom":
        claim["ccd_definition"]["chem_comp_atom"][0]["charge"] = "1"
    elif edit == "unknown":
        claim["ccd_definition"]["chem_comp_atom"][0]["charge"] = "?"
    elif edit == "bonds":
        claim["ccd_definition"]["chem_comp_bond"].pop()
    else:
        declaration["formula"] = "O3 S -2"
    assert match_definition(claim, declaration, False) is None
