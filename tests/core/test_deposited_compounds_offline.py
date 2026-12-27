"""A deposited component declaration identifies one intact copy on a checked axis."""

from hashlib import sha256
from pathlib import Path
from unittest.mock import Mock

import pytest

import sabueso as sab
from sabueso.core.deck import Deck
from sabueso.tools.db import pdb_ccd, pubchem, rcsb, uniprot

DATA = Path("temp_data")
ARCHIVE = DATA / "rcsb_structural_context"
MODEL = ARCHIVE / "coordinates/1sux.bcif.gz"
KEY = "XBNHRNFODJOFRU-UHFFFAOYSA-N"
RULE = "deposited_component_correspondence@1"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected network access")

    monkeypatch.setattr("socket.socket.connect", forbidden)


@pytest.fixture(scope="module")
def msm():
    pytest.importorskip("rdkit")
    return pytest.importorskip("molsysmt")


@pytest.fixture(scope="module")
def system(msm):
    return msm.convert(str(MODEL))


@pytest.fixture(scope="module")
def bts(msm):
    return sab.get_card(
        "pdb.ligand:BTS", ccd_client=pdb_ccd.FixtureCCDClient(DATA), unichem=False
    )


@pytest.fixture
def options():
    return dict(
        structure_ref="pdb_id:1SUX", rcsb_client=rcsb.FixtureRCSBClient(ARCHIVE)
    )


def check_declaration(row):
    assert row["rule"] == RULE
    assert row["entry"] == "pdb:1SUX"
    assert tuple(row["entry_revision"]) == (1, 4, "2023-08-23")
    assert row["file_sha256"] == sha256(MODEL.read_bytes()).hexdigest()
    assert row["component_id"] == "BTS" and row["entity_id"] == "3"
    assert row["label_asym_id"] == "J"
    assert (row["auth_asym_id"], row["auth_seq_id"]) == ("B", "401")
    assert len(row["atom_ids"]) == 17 and row["bond_count"] == 18


def test_only_an_explicit_reference_licenses_a_coordinate_read(system, bts, options):
    client = options["rcsb_client"]
    client.fetch_coordinate_reference = Mock(wraps=client.fetch_coordinate_reference)
    local = sab.find_molecules(system, bts, output="both", rcsb_client=client)
    assert local.value == [] and local.reason == "insufficient_chemical_state"
    client.fetch_coordinate_reference.assert_not_called()
    found = sab.find_molecules(system, [bts, bts], output="both", **options)
    client.fetch_coordinate_reference.assert_called_once_with("1SUX")
    assert found.status == "found" and found.value == [9]
    assert found.selection_rule == "whole_molecule_lookup@3"
    for row in found.binding["selectors"]:
        assert row["card_ref"] == bts.pinned_ref()
        (match,) = row["deposited_matches"]
        check_declaration(match)
        assert match["molecule_index"] == 9
        assert match["chemical_check"] == "insufficient_chemical_state"
        ccd, pdb = (found.sources[i] for i in row["source_indices"])
        assert ccd.record_id == "BTS" and pdb.record_id == "1SUX"
        assert row["tile_ref"] == match["tile_ref"] == pdb.capture_ref
        assert match["tile_source_assertion_ids"] == [pdb.assertion_id]


def test_deck_native_and_direct_agree_and_recheck_after_reopening(
    system, bts, options, tmp_path
):
    client = options["rcsb_client"]
    ccd = pdb_ccd.FixtureCCDClient(DATA)
    deck = sab.get_deck(
        "1SUX",
        rcsb_client=client,
        ccd_client=ccd,
        uniprot_client=uniprot.FixtureUniProtClient(DATA),
    )
    path = tmp_path / "original.jsonl"
    deck.to_jsonl(path)
    saved = Deck.from_jsonl(path)
    inputs = dict(molecular_system=system, selection=[9, 9])
    assert saved.get(**inputs, inchikey=True) == [None, None]
    assert bts.get(**inputs, inchikey=True) == [None, None]
    flags = dict(inchikey=True, output="both")
    direct = dict(selection=[9, 9], ccd_client=ccd, rcsb_client=client)
    query = sab.query(
        cards=[bts],
        tiles=[sab.get_tile("1SUX", rcsb_client=client)],
        coordinate_source=MODEL,
        **inputs,
    )
    for answers in (
        deck.get(**inputs, **flags),
        saved.get(**inputs, coordinate_source=MODEL, **flags),
        query.get(**flags),
        deck.small_molecules.inchikey(**inputs, output="both"),
        sab.get(system, coordinate_source=MODEL, **direct, **flags),
        sab.get("1SUX", **direct, **flags),
    ):
        assert [a.value for a in answers] == [KEY, KEY]
        for answer in answers:
            assert answer.status == "known"
            assert answer.sources[0].record_id == "BTS"
            binding = answer.binding
            assert binding["chemical_check"] == "insufficient_chemical_state"
            assert binding["input_smiles"] is None
            assert binding["rule"] == RULE
            check_declaration(binding["deposited_component"])
    for key in ("inchi", "inchikey", "molecular_formula", "molecular_weight"):
        expected = query.get(**{key: True})
        assert expected[0] is not None
        assert getattr(query.small_molecules, key)() == expected


def test_deposited_properties_survive_a_missing_pubchem_lookup(system, options):
    ccd = pdb_ccd.FixtureCCDClient(DATA)
    ccd.components = Mock(wraps=ccd.components)
    result = sab.get(
        system,
        coordinate_source=MODEL,
        selection=[9],
        output="both",
        rcsb_client=options["rcsb_client"],
        ccd_client=ccd,
        pubchem_client=pubchem.FixturePubChemClient(DATA),
        molecular_formula=True,
        inchikey=True,
        pubchem_cid=True,
    )
    ccd.components.assert_called_once()
    assert result["molecular_formula"][0].value == "C10H11NO3S3"
    assert result["inchikey"][0].value == KEY
    lookup = result["pubchem_cid"][0]
    assert lookup.status == "unavailable" and lookup.value is None
    assert "No saved PubChem lookup" in lookup.reason


@pytest.mark.parametrize("edit", ["bond", "charge", "position", "atom", "fragment"])
def test_same_label_cannot_rescue_an_edited_input(msm, bts, options, edit):
    model = msm.convert(str(MODEL), get_missing_bonds=False)
    (atoms,) = msm.get(model, element="molecule", selection=[9], atom_index=True)
    if edit == "bond":
        report = msm.physchem.get_chemical_readiness(model, selection=atoms)
        bond = int(report["bond_indices"][0])
        msm.set(model, element="bond", selection=[bond], bond_order=[1])
    elif edit == "charge":
        msm.set(model, element="atom", selection=atoms[:1], formal_charge=[1])
    elif edit == "atom":
        msm.set(model, element="atom", selection=atoms[:1], atom_id=["999999"])
    elif edit == "position":
        coords = msm.get(model, selection=atoms[:1], coordinates=True)
        coords = coords + 0.01 * msm.pyunitwizard.unit("angstrom")
        msm.set(model, element="atom", selection=atoms[:1], coordinates=coords)
    else:
        model = msm.extract(model, selection=atoms)
    assert sab.find_molecules(model, "pdb.ligand:BTS") == [
        0 if edit == "fragment" else 9
    ]
    found = sab.find_molecules(model, bts, output="both", **options)
    assert found.status == "unresolved" and found.value == []
    (row,) = found.binding["selectors"]
    assert "deposited_matches" not in row
    if edit == "position":
        assert row["coordinate_status"] == "coordinate_positions_mismatch"


def test_wrong_entry_and_missing_reference_are_not_negative_matches(
    system, bts, options
):
    client = options["rcsb_client"]
    result = sab.find_molecules(
        system, bts, structure_ref="pdb_id:1TCD", rcsb_client=client, output="both"
    )
    assert result.status == "unresolved"
    assert result.binding["selectors"][0]["coordinate_status"]
    client.fetch_coordinate_reference = None
    result = sab.find_molecules(system, bts, output="both", **options)
    assert result.status == "unresolved"
    assert (
        result.binding["selectors"][0]["coordinate_status"]
        == "coordinate_reference_unavailable"
    )


def test_stale_ccd_statement_and_ambiguous_pins_are_not_identifications(
    system, bts, options
):
    second = type(bts).from_dict(bts.to_dict())
    second.quality["another_revision"] = True
    tile = sab.get_tile("1SUX", rcsb_client=options["rcsb_client"])
    inputs = dict(
        tiles=[tile], molecular_system=system, coordinate_source=MODEL, selection=[9]
    )
    (ambiguous,) = sab.query(cards=[bts, second], **inputs).get(
        inchikey=True, output="both"
    )
    assert ambiguous.value is None and ambiguous.status == "ambiguous"
    (ref,) = second.relationships("same_as")[0]["source_assertion_ids"]
    second.source_assertion_store.get(ref)["asserted_value"]["chem_comp"]["name"] = (
        "edited"
    )
    found = sab.find_molecules(system, second, output="both", **options)
    assert (
        found.value == [] and found.reason == "deposited_component_structure_unverified"
    )
    (answer,) = sab.query(cards=[second], **inputs).get(inchikey=True, output="both")
    assert answer.value is None and answer.reason == found.reason


def test_explicit_assignment_cannot_erase_the_deposited_code(system, bts, options):
    client = options["rcsb_client"]
    assigned = {
        2: dict(
            identifier="pdb.ligand:PGA", source="control", record="input", locator="2"
        )
    }
    context = dict(
        molecular_system=system,
        selection=[9],
        coordinate_source=MODEL,
        entity_assignments=assigned,
    )
    query = sab.query(
        cards=[bts], tiles=[sab.get_tile("1SUX", rcsb_client=client)], **context
    )
    for answers in (
        query.get(inchikey=True, output="both"),
        sab.get(**context, inchikey=True, output="both", rcsb_client=client),
    ):
        (answer,) = answers
        assert answer.status == "ambiguous" and answer.value is None
        assert answer.reason == "conflicting_assignments"
        assert answer.binding["deposited_component"]["component_id"] == "BTS"


def test_recorda_keeps_both_pins_and_the_scope_of_the_match(
    system, bts, options, tmp_path, monkeypatch
):
    recorda = pytest.importorskip("recorda")
    if not hasattr(recorda, "call"):
        pytest.skip("Recorda per-call API required")
    monkeypatch.setenv("RECORDA_JOURNAL_DIR", str(tmp_path))
    indices, view = sab.find_molecules(system, bts, return_recorda=True, **options)
    assert indices == [9]
    reopened = recorda.inspect_operation(view.journal_path, view.operation_id)
    summary = reopened.operations[0]["outputs"]["molecules"]
    (selector,) = summary["selectors"]
    ccd, pdb = summary["sources"]["items"]
    assert selector["card_ref"] == ccd["capture_ref"] == bts.pinned_ref()
    assert selector["tile_ref"] == pdb["capture_ref"]
    (match,) = selector["deposited_matches"]["items"]
    assert match == dict(
        molecule_index=9,
        rule=RULE,
        file_sha256=sha256(MODEL.read_bytes()).hexdigest(),
        component_id="BTS",
        label_asym_id="J",
        chemical_check="insufficient_chemical_state",
    )


@pytest.mark.parametrize("change", ["formula", "graph", "missing"])
def test_deposited_record_must_agree_with_the_actual_ccd(system, options, change):
    class Changed(pdb_ccd.FixtureCCDClient):
        def components(self, comp_ids):
            result = super().components(comp_ids)
            bts = result["components"]["BTS"]
            if change == "graph":
                bts["rcsb_chem_comp_descriptor"]["SMILES_stereo"] = "CCO"
            elif change == "formula":
                bts["chem_comp"]["formula"] = "C2 H6 O"
            else:
                result["components"].pop("BTS")
            return result

    (answer,) = sab.get(
        system,
        coordinate_source=MODEL,
        selection=[9],
        inchikey=True,
        output="both",
        ccd_client=Changed(DATA),
        rcsb_client=options["rcsb_client"],
    )
    assert answer.value is None
    assert answer.reason == (
        "ccd_component_not_found"
        if change == "missing"
        else "deposited_component_structure_unverified"
    )
