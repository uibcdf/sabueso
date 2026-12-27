"""Check each deposited copy against an independently captured CCD file."""

from hashlib import sha256
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.deck import Deck
from sabueso.tools.db import pdb_ccd, rcsb, uniprot

DATA = Path("temp_data")
ARCHIVE = DATA / "rcsb_structural_context"
RULE = "deposited_component_definition@1"
CASES = {
    "4HHB": (DATA, "HEM", "RNQMHXMGXVQRMV-RGGAHWMASA-L", [4, 6, 7, 9]),
    "6TIM": (ARCHIVE, "G3P", "AWUCVROLDVIAJX-GSVOUGTGSA-N", [2]),
}


@pytest.fixture(autouse=True, scope="module")
def offline():
    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected network access")

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("socket.socket.connect", forbidden)
        yield


@pytest.fixture(scope="module")
def msm():
    pytest.importorskip("rdkit")
    return pytest.importorskip("molsysmt")


def model(entry):
    return CASES[entry][0] / "coordinates" / f"{entry.lower()}.bcif.gz"


def component(code, client):
    return sab.get_card("pdb.ligand:" + code, ccd_client=client, unichem=False)


def check_copy(match, entry, i):
    _, code, _, indices = CASES[entry]
    assert match["rule"] == RULE and match["identity_scope"] == "deposited_component"
    assert match["entry"] == "pdb:" + entry
    assert match["file_sha256"] == sha256(model(entry).read_bytes()).hexdigest()
    assert match["component_id"] == code
    original = DATA / "pdb_ccd" / f"{code}.cif"
    assert match["ccd_definition_sha256"] == sha256(original.read_bytes()).hexdigest()
    assert match["projection_agrees"] is False
    if code == "HEM":
        pos = indices.index(i)
        assert match["label_asym_id"] == "EGHJ"[pos]
        assert match["auth_asym_id"] == "ABCD"[pos]
        assert match["auth_seq_id"] == ("142", "148")[pos % 2]
        assert len(match["atom_ids"]) == 43 and match["bond_count"] == 50
        assert match["unknown_ccd_charges"] == ["FE"]
        (connection,) = match["external_connections"]
        assert connection["conn_type_id"] == "metalc"
        assert connection["ptnr1_label_asym_id"] == "ABCD"[pos]
        assert connection["ptnr2_label_asym_id"] == match["label_asym_id"]
        assert connection["ptnr2_label_atom_id"] == "FE"
        for diff in match["aromaticity_differences"].values():
            assert len(diff["entry_only"]) == 5 and diff["ccd_only"] == []
        assert set(match["aromaticity_differences"]) == {
            "aromatic_atoms",
            "aromatic_bonds",
        }
    else:
        assert match["label_asym_id"] == "C"
        assert match["auth_asym_id"] == "B" and match["auth_seq_id"] == "300"
        assert len(match["atom_ids"]) == 10 and match["bond_count"] == 9
        assert match["template"]["atom_stereo"] == {"C2": "R"}
        assert match["aromaticity_differences"] == {}


@pytest.mark.parametrize("entry", CASES)
def test_same_copy_and_source_scope_across_readers(msm, entry, tmp_path):
    directory, code, key, indices = CASES[entry]
    system = msm.convert(str(model(entry)))
    client = rcsb.FixtureRCSBClient(directory)
    ccd = pdb_ccd.FixtureCCDClient(DATA, definitions=[code])
    card = component(code, ccd)
    options = dict(structure_ref="pdb_id:" + entry, rcsb_client=client, output="both")
    bare = component(code, pdb_ccd.FixtureCCDClient(DATA))
    assert card.id == bare.id and card.pinned_ref() != bare.pinned_ref()
    assert sab.find_molecules(system, card, output="both").value == []
    rejected = sab.find_molecules(system, bare, **options)
    assert (
        rejected.value == []
        and rejected.reason == "deposited_component_structure_unverified"
    )
    found = sab.find_molecules(system, card, **options)
    assert found.status == "found" and found.value == indices
    (selector,) = found.binding["selectors"]
    for i, match in zip(indices, selector["deposited_matches"], strict=True):
        assert match["chemical_check"] == "insufficient_chemical_state"
        assert (
            match["molecule_index"] == i and match["tile_ref"] == selector["tile_ref"]
        )
        check_copy(match, entry, i)
    # There is deliberately no UniProt record in this directory.
    clients = dict(rcsb_client=client, ccd_client=ccd)
    deck = sab.get_deck(
        entry, **clients, uniprot_client=uniprot.FixtureUniProtClient(tmp_path)
    )
    path = tmp_path / "deck.jsonl"
    deck.to_jsonl(path)
    saved = Deck.from_jsonl(path)
    selected = [*reversed(indices), indices[0]]
    flags = dict(selection=selected, output="both", inchikey=True)
    local = dict(molecular_system=system, **flags)
    assert [a.value for a in saved.get(**local)] == [None] * len(selected)
    for answers in (
        deck.get(**local),
        saved.get(**local, coordinate_source=model(entry)),
        sab.get(entry, **clients, **flags),
        sab.get(**local, coordinate_source=model(entry), **clients),
    ):
        for i, answer in zip(selected, answers, strict=True):
            assert answer.value == key and answer.status == "known"
            assert answer.sources[0].record_id == code
            assert answer.binding["chemical_check"] == "insufficient_chemical_state"
            assert answer.binding["input_smiles"] is None
            assert answer.binding["rule"] == RULE
            check_copy(answer.binding["deposited_component"], entry, i)


def test_one_changed_heme_preserves_the_other_three_and_recorda(
    msm, monkeypatch, tmp_path
):
    recorda = pytest.importorskip("recorda")
    if not hasattr(recorda, "call"):
        pytest.skip("Recorda per-call API required")
    monkeypatch.setenv("RECORDA_JOURNAL_DIR", str(tmp_path))
    system = msm.convert(str(model("4HHB")), get_missing_bonds=False)
    (atoms,) = msm.get(system, element="molecule", selection=[6], atom_index=True)
    msm.set(system, element="atom", selection=atoms[:1], formal_charge=[1])
    card = component("HEM", pdb_ccd.FixtureCCDClient(DATA, definitions="HEM"))
    answer, view = sab.find_molecules(
        system,
        card,
        structure_ref="pdb_id:4HHB",
        rcsb_client=rcsb.FixtureRCSBClient(DATA),
        return_recorda=True,
        output="both",
    )
    assert answer.status == "partial" and answer.value == [4, 7, 9]
    (selector,) = answer.binding["selectors"]
    assert selector["unresolved_indices"] == [6]
    checks = selector["chemical_checks"]
    assert [c["molecule_index"] for c in checks] == [4, 6, 7, 9]
    assert [c["matched"] for c in checks] == [True, None, True, True]
    assert {c["recognition_rule"] for c in checks} == {"compound_copy_recognition@1"}
    (gap,) = selector["gaps"]
    assert gap["reason"] == answer.reason == "deposited_component_chemistry_mismatch"
    assert gap["chemical_check"] == "insufficient_chemical_state"
    assert gap["component_rejection"]["fields"] == ["formal_charge"]
    assert gap["component_rejection"]["label_asym_id"] == "G"
    reopened = recorda.inspect_operation(view.journal_path, view.operation_id)
    (row,) = reopened.operations[0]["outputs"]["molecules"]["selectors"]
    assert row["chemical_checks"]["items"] == checks
    (saved_gap,) = row["gaps"]["items"]
    assert saved_gap == {
        "molecule_index": 6,
        "reason": gap["reason"],
        "recognition_basis": "unresolved",
        "component_id": "HEM",
        "label_asym_id": "G",
        "fields": ["formal_charge"],
        "file_sha256": sha256(model("4HHB").read_bytes()).hexdigest(),
    }
    matches = row["deposited_matches"]["items"]
    assert [m["molecule_index"] for m in matches] == [4, 7, 9]
    for match in matches:
        assert match["identity_scope"] == "deposited_component"
        assert (
            match["ccd_definition_sha256"]
            == sha256((DATA / "pdb_ccd/HEM.cif").read_bytes()).hexdigest()
        )
        assert match["projection_agrees"] is False


@pytest.mark.parametrize(
    "category,reason,field,values",
    [
        (
            "struct_conn",
            "deposited_component_external_connection",
            "connection_types",
            ["covale"],
        ),
        (
            "atom_site",
            "deposited_component_alternate_locations",
            "alternate_ids",
            ["A", "B"],
        ),
    ],
)
def test_disallowed_observation_excludes_only_the_affected_copy(
    msm, monkeypatch, category, reason, field, values
):
    from sabueso.core import molecular_query_native as native

    original = native._rows

    def linked(container, table):
        rows = original(container, table)
        if table == category:
            for row in list(rows):
                if table == "struct_conn" and row["ptnr2_label_asym_id"] == "G":
                    row["conn_type_id"] = "covale"
                if table == "atom_site" and row["label_asym_id"] == "G":
                    row["label_alt_id"] = "A"
                    rows.append({**row, "id": "999999", "label_alt_id": "B"})
                    break
        return rows

    monkeypatch.setattr(native, "_rows", linked)
    answers = sab.get(
        "4HHB",
        selection=[4, 6, 7, 9],
        inchikey=True,
        output="both",
        ccd_client=pdb_ccd.FixtureCCDClient(DATA, definitions="HEM"),
        rcsb_client=rcsb.FixtureRCSBClient(DATA),
    )
    key = CASES["4HHB"][2]
    assert [a.value for a in answers] == [key, None, key, key]
    assert answers[1].reason == reason
    assert answers[1].binding["component_rejection"][field] == values


def test_edited_copy_distinguishes_source_rejection_from_assignment_and_local_gap(
    msm, tmp_path
):
    path = model("4HHB")
    system = msm.convert(str(path), get_missing_bonds=False)
    (atoms,) = msm.get(system, element="molecule", selection=[6], atom_index=True)
    msm.set(system, element="atom", selection=atoms[:1], formal_charge=[1])
    clients = dict(
        ccd_client=pdb_ccd.FixtureCCDClient(DATA, definitions="HEM"),
        rcsb_client=rcsb.FixtureRCSBClient(DATA),
    )
    assignment = {
        2: dict(
            identifier="pdb.ligand:HEM",
            source="input",
            record="test",
            locator="entity 2",
        )
    }
    query = dict(
        molecular_system=system, selection=[6, 4, 6], inchikey=True, output="both"
    )
    local = sab.get_deck(system)
    for answer in local.get(**query):
        assert (
            answer.status == "unassigned"
            and answer.reason == "insufficient_chemical_state"
        )
        assert answer.binding["inventory_reason"] == answer.reason
        assert answer.binding["recognition_rule"] == "compound_copy_recognition@1"
        assert answer.binding["recognition_basis"] == "unresolved"
        assert "component_rejection" not in answer.binding
    declared = sab.get_deck(system, entity_assignments=assignment, **clients)
    for answer in declared.get(**query):
        assert answer.value == CASES["4HHB"][2]
        assert answer.binding["recognition_basis"] == "explicit_assignment"
        assert answer.binding["assignment"] == assignment[2]
        assert answer.binding["assignment_source_assertion_ids"]
        assert "rule" not in answer.binding

    deck = sab.get_deck(
        "4HHB", **clients, uniprot_client=uniprot.FixtureUniProtClient(tmp_path)
    )
    rejection = None
    for given in (None, assignment):
        options = dict(**query, entity_assignments=given)
        for answers in (
            deck.get(**options),
            sab.get(**options, **clients, coordinate_source=path),
        ):
            first, intact, repeated = answers
            assert intact.value == CASES["4HHB"][2]
            assert intact.binding["recognition_basis"] == "deposited_component"
            assert intact.binding["rule"] == RULE
            for answer in (first, repeated):
                assert answer.value is None and answer.status == "unassigned"
                assert answer.reason == "deposited_component_chemistry_mismatch"
                assert (
                    answer.binding["recognition_rule"] == "compound_copy_recognition@1"
                )
                assert answer.binding["chemical_check"] == "insufficient_chemical_state"
                assert answer.binding["recognition_basis"] == "unresolved"
                assert answer.binding["assignment"] == (
                    assignment[2] if given else None
                )
                assert "deposited_component" not in answer.binding
                current = answer.binding["component_rejection"]
                assert current["fields"] == ["formal_charge"]
                assert (
                    current["tile_source_assertion_ids"]
                    and current["label_asym_id"] == "G"
                )
                assert rejection is None or current == rejection
                rejection = current


def test_missing_heavy_atom_is_named_before_any_ccd_read(msm, monkeypatch):
    from sabueso.core import molecular_query_native as native

    original = native._rows

    def incomplete(container, category):
        rows = original(container, category)
        if category == "chem_comp_atom":
            rows.append(dict(comp_id="G3P", atom_id="O_EXTRA", type_symbol="O"))
        return rows

    monkeypatch.setattr(native, "_rows", incomplete)
    (answer,) = sab.get(
        "6TIM",
        selection=[2],
        inchikey=True,
        output="both",
        rcsb_client=rcsb.FixtureRCSBClient(ARCHIVE),
    )
    assert answer.status == "unassigned" and answer.value is None
    assert answer.reason == "deposited_component_missing_heavy_atoms"
    assert answer.binding["component_rejection"]["atoms"] == ["O_EXTRA"]


@pytest.mark.parametrize(
    "change", ["center", "bond", "descriptor", "revision", "charge", "erased"]
)
def test_fresh_card_pin_cannot_license_disagreeing_sources(msm, change):
    class Changed(pdb_ccd.FixtureCCDClient):
        def components(self, comp_ids):
            response = super().components(comp_ids)
            record = response["components"]["G3P"]
            definition = record["ccd_definition"]
            if change == "center":
                center = next(
                    a for a in definition["chem_comp_atom"] if a["atom_id"] == "C2"
                )
                center["pdbx_stereo_config"] = "S"
            elif change == "bond":
                definition["chem_comp_bond"].pop()
            elif change == "descriptor":
                descriptor = record["rcsb_chem_comp_descriptor"]
                descriptor["SMILES_stereo"] = descriptor["SMILES_stereo"].replace(
                    "@H", "@@H"
                )
            elif change == "charge":
                record["chem_comp"]["pdbx_formal_charge"] = 1
            elif change == "erased":
                del record["ccd_definition"]
                descriptor = record["rcsb_chem_comp_descriptor"]
                descriptor["SMILES_stereo"] = descriptor["SMILES"]
            else:
                record["chem_comp"]["pdbx_modified_date"] = "2011-06-04"
            return response

    (answer,) = sab.get(
        "6TIM",
        selection=[2],
        inchikey=True,
        output="both",
        ccd_client=Changed(DATA, definitions="G3P"),
        rcsb_client=rcsb.FixtureRCSBClient(ARCHIVE),
    )
    assert (
        answer.value is None
        and answer.reason == "deposited_component_structure_unverified"
    )
