"""One scientific decision per native molecule, with or without a saved Card."""

from pathlib import Path

import pytest

import sabueso as sab
from examples.user_journeys.molecular_system_query import ligand_query_inputs
from sabueso.core.deck import Deck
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
    inputs = model, card, deck, clients
    for answers in readings(
        *inputs,
        selection=[1, 0, 1],
        canonical_sequence=True,
        entity_assignments=assignment("uniprot_id:p52270"),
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


def test_a_failed_assignment_is_not_a_request_for_a_structure_search(caffeine):
    model, client, card = caffeine
    for (answer,) in readings(
        model,
        card,
        Deck([card]),
        {"pubchem_client": client},
        entity_assignments=assignment("pubchem:0"),
        pubchem_cid=True,
    ):
        assert answer.value is None and not answer.sources
        assert answer.binding["assignment"]["identifier"] == "pubchem:0"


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
