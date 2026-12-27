"""One scientific decision per native molecule, with or without a saved Card."""

from pathlib import Path

import pytest

import sabueso as sab
from examples.user_journeys.molecular_system_query import ligand_query_inputs
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError
from sabueso.core.relationship_store import RelationshipStore
from sabueso.tools.db import bigsoldb, pdb_ccd, pubchem, rcsb, uniprot

DATA = Path("temp_data")
ARCHIVE = DATA / "rcsb_structural_context"
COORDINATES = ARCHIVE / "coordinates/1tcd.bcif.gz"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Recognition attempted network access")

    monkeypatch.setattr("socket.socket.connect", forbidden)


@pytest.fixture
def msm():
    return pytest.importorskip("molsysmt")


def test_provider_normalization_preserves_nonordinary_hydrogen_and_ignores_atom_maps(
    msm,
):
    pytest.importorskip("rdkit")
    from sabueso.core.compound_recognition import normalized_smiles

    for original, mapped in [
        ("CO", "[OH:8][CH3:3]"),
        ("CO", "[H:4][O:8][CH3:3]"),
        ("C[C@H](F)O", "[CH3:5][C@H:4]([F:2])[OH:1]"),
    ]:
        assert normalized_smiles(original) == normalized_smiles(mapped)
    assert normalized_smiles("[H-][Li+]") == "[H-][Li+]"
    assert normalized_smiles("[H][H]") == "[H][H]"
    assert normalized_smiles("[2H]OC") == "[2H]OC"
    assert normalized_smiles("[2H:9]OC") == "[2H]OC"
    assert normalized_smiles(r"[H:4]/N=C(/N)c1ccccc1") == normalized_smiles(
        r"[H]/N=C(/N)c1ccccc1"
    )
    assert normalized_smiles("CC(") is None
    assert normalized_smiles("") is None


@pytest.fixture
def caffeine(msm):
    pytest.importorskip("rdkit.Chem")
    model = msm.convert(msm.systems["caffeine"]["caffeine.sdf"])
    client = pubchem.FixturePubChemClient(DATA, retrieved_at="2026-12-08")
    card = sab.create_compound_card_from_file(
        DATA / "pubchem/2519.json", client.retrieved_at
    )
    return model, client, card


@pytest.fixture
def other(msm, tmp_path):
    chem = pytest.importorskip("rdkit.Chem")
    path = tmp_path / "other.sdf"
    with chem.SDWriter(str(path)) as writer:
        writer.write(chem.AddHs(chem.MolFromSmiles("CCO")))
    return msm.convert(str(path))


def assignment(identifier):
    return {
        0: dict(
            identifier=identifier, source="fixture", record="input", locator="entity 0"
        )
    }


def readings(system, card, deck, clients, **properties):
    options = dict(molecular_system=system, output="both", **properties)
    return (
        sab.get(**options, **clients),
        card.get(**options),
        deck.get(**options),
    )


@pytest.mark.parametrize("assigned", [False, True])
def test_unknown_copies_use_the_same_source_graph_and_keep_order(
    msm, caffeine, assigned, tmp_path
):
    model, client, card = caffeine
    pair = msm.merge([model, model], keep_ids=False)
    assert msm.get(pair, element="molecule", molecule_type=True) == [
        "unknown",
        "unknown",
    ]
    deck = sab.get_deck(model, pubchem_client=client)
    row = deck.meta["entity_inventory"]["rows"][0]
    assert row["resolution"]["reason"] == "verified_source_chemical_representation"
    path = tmp_path / "caffeine.jsonl"
    deck.to_jsonl(path)
    reopened = Deck.from_jsonl(path)
    given = assignment("pubchem:2519") if assigned else {}
    options = dict(selection=[0, 1, 0], entity_assignments=given or None)
    outputs = readings(
        pair,
        card,
        reopened,
        {"pubchem_client": client},
        pubchem_cid=True,
        return_indices=True,
        **options,
    )
    reference = outputs[0][1][0]
    for indices, answers in outputs:
        assert indices == [0, 1, 0]
        assert [a.value for a in answers] == ["2519"] * 3
        for i, answer in zip(indices, answers, strict=True):
            binding = answer.binding
            assert answer.status == "known" and binding["molecule_type"] == "unknown"
            assert binding["assignment"] == given.get(i)
            assert binding["molecule_index"] == i
            assert binding["rule"] == "pubchem_isomeric_graph_ordinary_hydrogen@1"
            assert binding["recognition_basis"] == "native_graph"
            for key in (
                "normalized_smiles",
                "identity_assertion_ids",
                "source_assertion_ids",
            ):
                assert binding[key] == reference.binding[key]
            if i in given:
                assert (
                    binding["assignment_source_assertion_ids"]
                    == reference.binding["assignment_source_assertion_ids"]
                )
    query = reopened.query(
        molecular_system=pair,
        bigsoldb_client=bigsoldb.FixtureBigSolDBClient(
            DATA / "bigsoldb/caffeine_2_0.json"
        ),
        **options,
    )
    indices, values = query.small_molecules.solubility(return_indices=True)
    assert indices == [0, 1, 0] and [len(rows) for rows in values] == [103] * 3


def test_incomplete_copy_requires_an_independent_assignment(msm, caffeine):
    model, client, card = caffeine
    captured = sab.get_deck(model, pubchem_client=client)
    msm.set(model, element="bond", selection=[0], bond_order=None)
    inputs = model, card, captured, {"pubchem_client": client}
    for (answer,) in readings(*inputs, pubchem_cid=True):
        assert answer.value is None and answer.status == "unassigned"
        assert answer.reason == "insufficient_chemical_state"
    for (answer,) in readings(
        *inputs, pubchem_cid=True, entity_assignments=assignment("pubchem:2519")
    ):
        assert (
            answer.value == "2519"
            and answer.binding["chemical_check"] == "insufficient_chemical_state"
        )
        assert answer.binding["assignment_source_assertion_ids"]
        assert answer.binding["recognition_basis"] == "explicit_assignment"
        assert "rule" not in answer.binding


def test_conflicting_assignment_does_not_replace_the_native_graph(caffeine, other):
    _, client, card = caffeine
    declared = assignment("pubchem:2519")
    for (answer,) in readings(
        other,
        card,
        Deck([card]),
        {"pubchem_client": client},
        entity_assignments=declared,
        pubchem_cid=True,
    ):
        assert answer.value is None and answer.status == "unassigned"
        assert answer.reason == "source_chemical_representation_not_verified"
    deck = sab.get_deck(other, entity_assignments=declared, pubchem_client=client)
    result = deck.meta["entity_inventory"]["rows"][0]["resolution"]
    assert result["status"] == "local" and ":local:" in deck.cards[0].id
    assert result["reason"] == "source_chemical_representation_not_verified"
    assert (
        deck.candidate_card(result["candidate_card_ref"]).get(pubchem_cid=True)
        == "2519"
    )


def test_ambiguous_pins_and_unverified_identity_never_autoselect(caffeine):
    model, _, card = caffeine
    second = type(card).from_dict(card.to_dict())
    second.quality["independent_capture"] = True
    for given in (None, assignment("pubchem:2519")):
        opts = dict(molecular_system=model, entity_assignments=given)
        (ambiguous,) = sab.query(cards=[card, second], **opts).get(
            pubchem_cid=True, output="both"
        )
        assert ambiguous.value is None and ambiguous.status == "ambiguous"
        assert ambiguous.binding["candidate_refs"] == (
            card.pinned_ref(),
            second.pinned_ref(),
        )
        assert sab.query(cards=[card, card], **opts).get(pubchem_cid=True) == ["2519"]
    second.relationship_store = RelationshipStore([])
    for given in (None, assignment("pubchem:2519")):
        (unsupported,) = second.get(
            pubchem_cid=True,
            molecular_system=model,
            entity_assignments=given,
            output="both",
        )
        assert unsupported.value is None and not unsupported.sources
    card.quality["conflicts"] = [{"field": "identifiers.smiles.value"}]
    assert card.get(pubchem_cid=True, molecular_system=model) == [None]


def test_explicit_ccd_component_matches_the_same_assertion(msm):
    deck, scope, given = ligand_query_inputs(DATA)
    code = "XBNHRNFODJOFRU-UHFFFAOYSA-N"
    card = next(c for c in deck.cards if c.id.endswith(code))
    clients = {"ccd_client": pdb_ccd.FixtureCCDClient(DATA)}
    outputs = readings(
        scope["molecular_system"],
        card,
        deck,
        clients,
        selection=scope["selection"],
        entity_assignments=given,
        inchikey=True,
    )
    for (answer,) in outputs:
        assert answer.value == code and answer.status == "known"
        assert (
            answer.binding["assignment_source_assertion_ids"]
            == outputs[0][0].binding["assignment_source_assertion_ids"]
        )
        assert answer.binding["molecule_index"] == 9
        assert answer.sources[0].name == "PDB CCD"


def test_primary_accession_and_coordinate_conflicts_use_the_same_rule(msm):
    clients = dict(
        rcsb_client=rcsb.FixtureRCSBClient(ARCHIVE),
        uniprot_client=uniprot.FixtureUniProtClient(DATA),
    )
    model = msm.convert(str(COORDINATES), get_missing_bonds=False)
    deck = sab.get_deck("1TCD", **clients)
    card = deck.cards[0]
    given = assignment("uniprot_id:p52270")
    native = sab.get_deck(
        model, entity_assignments=given, uniprot_client=clients["uniprot_client"]
    )
    assert native.cards[0].id == card.id
    copies = sab.find_molecules(
        model,
        native.cards[0],
        structure_ref="pdb_id:1TCD",
        rcsb_client=clients["rcsb_client"],
    )
    assert copies == [0, 1]
    inputs = model, card, deck, clients
    for answers in readings(
        *inputs,
        selection=[1, 0, 1],
        canonical_sequence=True,
        entity_assignments=given,
    ):
        assert [a.value for a in answers] == [card.get(canonical_sequence=True)] * 3
    # The entry Tile supplies a verified coordinate assignment even though
    # the conflicting accession is absent from this Deck.
    options = dict(
        molecular_system=model,
        selection=[0],
        coordinate_source=COORDINATES,
        entity_assignments=assignment("uniprot:P60174"),
        canonical_sequence=True,
        output="both",
    )
    for (reply,) in (sab.get(**options, **clients), deck.get(**options)):
        assert reply.status == "ambiguous" and reply.reason == "conflicting_assignments"
        assert (
            reply.value is None
            and reply.binding["coordinate"]["identifier"] == "uniprot:P52270"
        )


@pytest.mark.parametrize("entity", [1, 0], ids=["water-only", "matching-protein"])
def test_captured_coordinates_keep_independent_copy_placements(msm, entity):
    model = msm.convert(str(COORDINATES), get_missing_bonds=False)
    deck = sab.get_deck(
        "1TCD",
        rcsb_client=rcsb.FixtureRCSBClient(ARCHIVE),
        uniprot_client=uniprot.FixtureUniProtClient(DATA),
    )
    declared = assignment("pdb.ligand:HOH" if entity else "uniprot_id:p52270")[0]
    declared["locator"] = f"entity {entity}"
    result = deck.get(
        molecular_system=model,
        selection=[1, 0, 1],
        entity_assignments={entity: declared},
        canonical_sequence=True,
        annotated_binding_sites=True,
        output="both",
    )
    for answer in result["canonical_sequence"]:
        assert answer.status == "known" and len(answer.value) == 251
        assert answer.binding["coordinate"]["identifier"] == "uniprot:P52270"
        assert answer.binding["assignment"] == (None if entity else declared)
    assert [
        [site["placements"][0]["group_index"] for site in answer.value]
        for answer in result["annotated_binding_sites"]
    ] == [[257, 259], [8, 10], [257, 259]]


def test_captured_coordinates_reject_conflicting_card_even_when_present(msm):
    from sabueso.resolver import EntityResolver, FixtureUniProtClient

    model = msm.convert(str(COORDINATES), get_missing_bonds=False)
    deck = sab.get_deck(
        "1TCD",
        rcsb_client=rcsb.FixtureRCSBClient(ARCHIVE),
        uniprot_client=uniprot.FixtureUniProtClient(DATA),
    )
    human = sab.get_card("P60174", resolver=EntityResolver(FixtureUniProtClient(DATA)))
    deck.add(human)
    options = dict(
        molecular_system=model,
        selection=[0, 1],
        entity_assignments=assignment("uniprot:P60174"),
    )
    for answers in (
        deck.get(**options, canonical_sequence=True, output="both"),
        deck.proteins.canonical_sequence(**options, output="both"),
        deck.query(**options).get(canonical_sequence=True, output="both"),
    ):
        assert len(answers) == 2
        for answer in answers:
            assert answer.status == "ambiguous"
            assert answer.reason == "conflicting_assignments"
            assert answer.value is None and not answer.sources
            assert answer.binding["coordinate"]["identifier"] == "uniprot:P52270"
            assert answer.binding["assignment"]["identifier"] == "uniprot:P60174"


def test_two_copies_of_one_entity_do_not_form_a_new_compound(msm, caffeine):
    model, client, _ = caffeine
    system = msm.merge([model, model, model], keep_ids=False)
    msm.set(system, element="molecule", selection=[1], entity_index=[0])
    deck = sab.get_deck(system, pubchem_client=client)
    rows = deck.meta["entity_inventory"]["rows"]
    assert [[m["index"] for m in row["molecule_instances"]] for row in rows] == [
        [0, 1],
        [],
        [2],
    ]
    checks = rows[0]["resolution"]["chemical_checks"]
    assert [check["molecule_index"] for check in checks] == [0, 1]
    assert checks[0]["normalized_smiles"] == checks[1]["normalized_smiles"]
    assert deck.get(pubchem_cid=True) == ["2519", None, "2519"]
    vacancy = sab.get_deck(
        system,
        pubchem_client=client,
        entity_assignments={1: assignment("pubchem:2519")[0]},
    )
    assert vacancy.get(pubchem_cid=True) == ["2519", None, "2519"]
    missing = vacancy.meta["entity_inventory"]["rows"][1]["resolution"]
    assert missing["reason"] == "missing_molecule_membership"
    assert (
        deck.get(pubchem_cid=True, molecular_system=system, selection=[1, 2, 0, 1])
        == ["2519"] * 4
    )
    msm.set(system, element="bond", selection=[0], bond_order=None)
    incomplete = sab.get_deck(system, pubchem_client=client)
    assert (
        incomplete.meta["entity_inventory"]["rows"][0]["resolution"]["reason"]
        == "insufficient_chemical_state"
    )
    assert incomplete.get(pubchem_cid=True) == [None, None, "2519"]
    bad, intact, separate = incomplete.get(
        molecular_system=system, pubchem_cid=True, output="both"
    )
    assert bad.reason == bad.binding["chemical_check"] == "insufficient_chemical_state"
    assert intact.reason == "other_copy_unverified"
    assert intact.binding["chemical_check"] is None
    assert intact.binding["inventory_reason"] == bad.reason
    assert (
        separate.value == "2519"
        and separate.binding["recognition_basis"] == "native_graph"
    )


def test_explicit_ccd_rejects_a_complete_but_different_graph(caffeine):
    model, _, _ = caffeine
    client = pdb_ccd.FixtureCCDClient(DATA)
    bts = sab.get_card("pdb.ligand:BTS", ccd_client=client, unichem=False)
    given = assignment("pdb.ligand:BTS")
    for (result,) in readings(
        model,
        bts,
        Deck([bts]),
        {"ccd_client": client},
        entity_assignments=given,
        inchikey=True,
    ):
        assert result.status == "unassigned" and result.value is None
        assert result.reason == "source_chemical_representation_not_verified"
    deck = sab.get_deck(model, ccd_client=client, entity_assignments=given)
    resolution = deck.meta["entity_inventory"]["rows"][0]["resolution"]
    assert resolution["status"] == "local"
    assert (
        resolution["chemical_reference"]["rule"]
        == "ccd_stereo_graph_ordinary_hydrogen@1"
    )


@pytest.mark.parametrize(
    "identifier", ["pubchem:0", "uniprot:P52270", "chembl:CHEMBL113"]
)
def test_a_failed_assignment_is_not_a_request_for_a_structure_search(
    caffeine, identifier
):
    model, client, card = caffeine
    given = assignment(identifier)
    deck = sab.get_deck(model, pubchem_client=client, entity_assignments=given)
    resolution = deck.meta["entity_inventory"]["rows"][0]["resolution"]
    assert resolution["status"] == "local"
    assert resolution["assignment"] == given[0]
    assert resolution["reason"] == "unsupported_compound_assignment"
    for (answer,) in readings(
        model,
        card,
        Deck([card]),
        {"pubchem_client": client},
        entity_assignments=given,
        pubchem_cid=True,
    ):
        assert answer.value is None and not answer.sources
        assert answer.binding["assignment"] == given[0]
        assert answer.status == "unassigned" and answer.reason == resolution["reason"]


def test_protein_cannot_be_assigned_a_compound_even_when_captured(msm, caffeine):
    _, _, card = caffeine
    model = msm.convert(str(COORDINATES), get_missing_bonds=False)
    given = assignment("pubchem:2519")
    deck = sab.get_deck(model, entity_assignments=given)
    resolution = deck.meta["entity_inventory"]["rows"][0]["resolution"]
    assert resolution["status"] == "local"
    assert resolution["reason"] == "unsupported_protein_assignment"
    protein = sab.get_card(
        "P52270",
        resolver=sab.resolver.EntityResolver(uniprot.FixtureUniProtClient(DATA)),
    )
    for (answer,) in readings(
        model,
        protein,
        Deck([protein, card]),
        {},
        selection=[0],
        entity_assignments=given,
        canonical_sequence=True,
    ):
        assert answer.status == "unassigned" and answer.reason == resolution["reason"]
        assert not answer.binding.get("candidate_refs")


def test_ccd_graph_is_checked_even_for_an_exact_card_anchor(msm, caffeine, tmp_path):
    from sabueso.core.compound_recognition import ccd_representation

    chem = pytest.importorskip("rdkit.Chem")
    model, _, _ = caffeine
    bts = sab.get_card(
        "pdb.ligand:BTS", ccd_client=pdb_ccd.FixtureCCDClient(DATA), unichem=False
    )
    reference = ccd_representation(bts, "BTS")
    path = tmp_path / "bts.sdf"
    with chem.SDWriter(str(path)) as writer:
        writer.write(chem.AddHs(chem.MolFromSmiles(reference["source_smiles"])))
    ligand = msm.convert(str(path), stereo_engine="rdkit")
    anchor = bts.id.split(":", 2)[2]
    for given in (assignment(anchor), assignment("pdb.ligand:bts"), None):
        for system, matches in ((model, False), (ligand, True)):
            (answer,) = bts.get(
                molecular_system=system,
                entity_assignments=given,
                inchikey=True,
                output="both",
            )
            if matches:
                assert answer.status == "known" and answer.value == anchor.split(":")[1]
                assert answer.binding["rule"] == reference["rule"]
                assert (
                    answer.binding["source_assertion_ids"]
                    == reference["source_assertion_ids"]
                )
            else:
                assert answer.status == "unassigned" and not answer.sources
                assert answer.reason == "source_chemical_representation_not_verified"
    assert sab.find_molecules(ligand, bts) == [0]
    assert sab.find_molecules(model, bts, output="both").status == "absent"
    options = dict(
        ccd_client=pdb_ccd.FixtureCCDClient(DATA),
        entity_assignments=assignment("pdb.ligand:bts"),
    )
    deck = sab.get_deck(ligand, **options)
    assert deck.cards[0].id == bts.id
    (direct,) = sab.get(ligand, inchikey=True, output="both", **options)
    (captured,) = deck.get(molecular_system=ligand, inchikey=True, output="both")
    assert direct.value == captured.value == anchor.split(":")[1]
    assert direct.binding["rule"] == captured.binding["rule"] == reference["rule"]


def test_find_compound_uses_the_same_graph_per_copy(msm, caffeine, other):
    model, client, card = caffeine
    system = msm.merge([model, other, model], keep_ids=False)
    result = sab.find_molecules(
        system, [card, "pubchem:2519"], pubchem_client=client, output="both"
    )
    assert result.status == "found" and result.value == [0, 2]
    reference = card.get(molecular_system=system, pubchem_cid=True, output="both")
    assert [a.value for a in reference] == ["2519", None, "2519"]
    for row in result.binding["selectors"]:
        assert row["basis"] == "small_molecule_card"
        assert row["molecule_indices"] == [0, 2]
        checks = row["chemical_checks"]
        assert [c["matched"] for c in checks] == [True, False, True]
        for c, answer in zip(checks, reference, strict=True):
            assert (
                c["recognition_basis"]
                == answer.binding["recognition_basis"]
                == "native_graph"
            )
            assert (
                c["recognition_rule"]
                == answer.binding["recognition_rule"]
                == "compound_copy_recognition@1"
            )
        assert row["match"]["rule"] == reference[0].binding["rule"]
        citations = [result.sources[i] for i in row["source_indices"]]
        assert citations and all(c.capture_ref == row["card_ref"] for c in citations)
        assert {c.assertion_id for c in citations} == set(
            row["match"]["source_assertion_ids"]
            + row["match"]["identity_assertion_ids"]
        )
    msm.set(system, element="bond", selection=[0], bond_order=None)
    partial = sab.find_molecules(system, card, output="both")
    assert partial.status == "partial" and partial.value == [2]
    assert partial.reason == "insufficient_chemical_state"
    assert partial.binding["selectors"][0]["unresolved_indices"] == [0]
    assert [
        c["matched"] for c in partial.binding["selectors"][0]["chemical_checks"]
    ] == [None, False, True]
    with pytest.raises(ArgumentError, match="insufficient_chemical_state"):
        sab.find_molecules(system, card)
    card.relationship_store = RelationshipStore([])
    unverified = sab.find_molecules(model, card, output="both")
    assert unverified.status == "unresolved" and not unverified.sources
    assert unverified.reason == "source_chemical_representation_not_verified"


def test_compound_copies_with_different_graphs_remain_local(msm, caffeine, other):
    model, client, card = caffeine
    system = msm.merge([model, other], keep_ids=False)
    msm.set(system, element="molecule", selection=[1], entity_index=[0])
    deck = sab.get_deck(system, pubchem_client=client)
    result = deck.meta["entity_inventory"]["rows"][0]["resolution"]
    assert (
        result["status"] == "local"
        and result["reason"] == "conflicting_copy_representations"
    )
    assert card.get(molecular_system=system, pubchem_cid=True) == ["2519", None]


def test_find_requires_the_requested_record_and_shares_failures(caffeine):
    model, _, _ = caffeine
    calls = []

    class Client(pubchem.FixturePubChemClient):
        def compound(self, cid):
            calls.append(cid)
            return super().compound("2519" if cid == "5978" else cid)

        def structure(self, *args):
            pytest.fail("An explicit CID prompted a structure search")

    result = sab.find_molecules(
        model,
        ["pubchem:5978", "pubchem:5978", "pubchem:111", "pubchem:2519", "pubchem:2519"],
        pubchem_client=Client(DATA, failing={"111"}),
        output="both",
    )
    assert calls == ["5978", "111", "2519"]
    assert result.status == "partial" and result.value == [0]
    wrong, repeated, failed, good, _ = result.binding["selectors"]
    assert wrong["status"] == repeated["status"] == failed["status"] == "unavailable"
    assert "requested CID" in wrong["reason"]
    assert not wrong["source_indices"] and good["source_indices"]


def test_find_compound_keeps_the_capture_in_recorda(caffeine, tmp_path, monkeypatch):
    recorda = pytest.importorskip("recorda")
    if not hasattr(recorda, "call"):
        pytest.skip("Recorda per-call API required")
    model, _, card = caffeine
    monkeypatch.setenv("RECORDA_JOURNAL_DIR", str(tmp_path))
    result, view = sab.find_molecules(model, card, output="both", return_recorda=True)
    reopened = recorda.inspect_operation(view.journal_path, view.operation_id)
    summary = reopened.operations[0]["outputs"]["molecules"]
    assert summary["rule"] == result.selection_rule == "whole_molecule_lookup@2"
    assert summary["selectors"][0]["card_ref"] == card.pinned_ref()
    assert summary["sources"]["items"][0]["capture_ref"] == card.pinned_ref()
    assert "match" not in summary["selectors"][0]


@pytest.mark.parametrize("agrees", [True, False])
def test_pinned_descriptors_must_agree_before_automatic_matching(caffeine, agrees):
    from sabueso.tools.card.small_molecule import single_molecule_card

    model, _, _ = caffeine
    compound = pubchem.load_json(DATA / "pubchem/2519.json")
    prop = compound["PropertyTable"]["Properties"][0]
    # Simulate two records for a shared anchor, with a contradictory control.
    component = {
        "chem_comp": {"id": "SYN"},
        "rcsb_chem_comp_descriptor": {
            "InChI": prop["InChI"],
            "InChIKey": prop["InChIKey"],
            "SMILES_stereo": prop["SMILES"] if agrees else "CCO",
        },
    }
    card = single_molecule_card(
        pubchem={"compounds": {"2519": compound}, "retrieved_at": "fixture"},
        ccd={"components": {"SYN": component}, "retrieved_at": "synthetic"},
    )
    result = sab.find_molecules(model, card, output="both")
    row = result.binding["selectors"][0]
    assert {c.name for c in result.sources} == {"PubChem", "PDB CCD"}
    assert len(row["match"]["representations"]) == 2
    for given in (None, assignment(card.id.split(":", 2)[2])):
        (answer,) = card.get(
            molecular_system=model,
            pubchem_cid=True,
            output="both",
            entity_assignments=given,
        )
        if agrees:
            assert result.value == [0] and answer.value == "2519"
            assert (
                row["match"]["rule"]
                == answer.binding["rule"]
                == "agreeing_source_graphs@1"
            )
        else:
            assert result.value == [] and answer.value is None
            assert result.status == "unresolved" and answer.status == "unassigned"
            assert (
                result.reason
                == answer.reason
                == "conflicting_source_chemical_representations"
            )
            assert card.pinned_ref() in answer.binding["chemical_conflicts"]
    assert card.get(
        molecular_system=model,
        pubchem_cid=True,
        entity_assignments=assignment("pubchem:2519"),
    ) == ["2519"]
