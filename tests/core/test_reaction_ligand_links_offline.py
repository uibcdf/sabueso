"""Native reaction/site controls and synthetic cross-database experiment links."""

import json
import socket
from copy import deepcopy
from pathlib import Path
from unittest.mock import Mock

import pytest

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, ConnectorError
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.card.small_molecule import single_molecule_card
from sabueso.tools.db import (
    bindingdb,
    chebi,
    chembl,
    pdb_ccd,
    pdbe_kb,
    rcsb,
    rhea,
    unichem,
)

DATA = Path("temp_data")
KEY = "LXJXRIRHZLFYRP-VKHMYHEASA-L"
OTHER = "GNGACRATGGDKBX-UHFFFAOYSA-L"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def fail(*args, **kwargs):
        pytest.fail("Unexpected network access")

    monkeypatch.setattr(socket.socket, "connect", fail)


def protein(code="P52270", **options):
    return sab.get_card(
        code, resolver=EntityResolver(FixtureUniProtClient()), **options
    )


def test_tctim_site_label_alone_cannot_identify_either_participant():
    base = protein()
    assert base.proteins.reaction_ligand_links(output="both").status == "not_queried"
    assert base.plan_enrichment(reaction_ligand_links=True)["acquire"] == {
        "rhea": True,
        "ligand_sites": True,
        "chembl": {},
        "bindingdb": {},
    }
    rich = base.enrich(
        reaction_ligand_links=True,
        rhea_client=rhea.FixtureRheaClient(),
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        bindingdb_client=bindingdb.FixtureBindingDBClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA),
    )
    assert [
        s["ligand"]["name"]
        for s in rich.proteins.binding_sites()
        if s["source"] == "UniProt"
    ] == ["substrate", "substrate"]
    assert rich.proteins.ligand_measurements()
    answer = rich.get(reaction_ligand_links=True, output="both")
    assert answer.status == "known"
    assert {s.name for s in answer.sources} == {"UniProt", "Rhea"}
    assert [p["molecule_ref"] for p in answer.value] == ["chebi:59776", "chebi:57642"]
    for p in answer.value:
        assert p["site_status"] == p["measurement_status"] == "not_linked"
        assert not p["binding_sites"] and not p["ligand_measurements"]
        assert p["link_scope"] is None
    observed = sab.ligand_deck(
        rich,
        structure_ligands="all",
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        ccd_client=pdb_ccd.FixtureCCDClient(DATA),
    )
    assert all(not s["missing"] for s in observed.meta["sources"])
    identities = Deck([chebi_card("59776"), chebi_card("57642"), *observed.cards])
    checked = rich.proteins.reaction_ligand_links(ligand_deck=identities, output="both")
    assert [s.item_indices for s in checked.sources if s.name == "ChEBI"] == [
        (0,),
        (1,),
    ]
    for row in checked.value:
        assert row["site_status"] == row["measurement_status"] == "not_linked"
        assert row["identity"]["support"]
    assert rich.prune(reaction_ligand_links=True).pinned_ref() == base.pinned_ref()
    _check_tctim_forms(rich, observed)


def _check_tctim_forms(rich, observed):
    """Complete the tested-form inventory independently of the parent-based Deck."""
    from sabueso.core.reaction_ligands import _identity_index

    measurements = rich.proteins.ligand_measurements()
    assert len(measurements) == 510
    tested = {m["molecule_ref"] for m in measurements}
    codes = {
        s["ligand"]["record"]
        for s in rich.proteins.binding_sites()
        if s["source"] == "PDBe-KB"
    }
    assert len(tested) == 272 and len(codes) == 6
    _, known = _identity_index(rich, observed)
    missing = sorted((tested | codes) - known.keys())
    assert len(missing) == 17
    assert [r for r in missing if r.startswith("chembl:")] == ["chembl:CHEMBL5172018"]
    supplement = sab.ligand_deck(
        rich,
        ligand_refs=missing,
        chembl_client=chembl.FixtureChEMBLClient(DATA / "rhea"),
        unichem_client=unichem.FixtureUniChemClient(DATA),
    )
    assert not supplement.meta["unanchored"]
    assert [s["found"] for s in supplement.meta["sources"]] == [1, 16]
    combined = [*observed.cards, *supplement.cards]
    _, anchors = _identity_index(rich, Deck(combined))
    assert all(len(anchors[r]) == 1 for r in tested | codes)
    assert anchors["chembl:CHEMBL5172018"] != anchors["bindingdb:50597994"]
    keys = {k.removeprefix("inchikey:") for r in tested | codes for k in anchors[r]}
    assert len(keys) == 262
    participants = []
    acids = chebi.FixtureChEBIClient(DATA / "rhea")
    for base, acid in (("59776", "29052"), ("57642", "16108")):
        participant = chebi_card(base)
        participants.append(participant)
        acid_record = acids.compounds([acid])["compounds"]["CHEBI:" + acid]["data"]
        # Only an explicit ChEBI relation identifies the conjugate acid.
        assert any(
            r["init_id"] == int(acid)
            and r["final_id"] == int(base)
            and r["relation_type"] == "is conjugate acid of"
            for r in acid_record["ontology_relations"]["outgoing_relations"]
        )
        acid_card = sab.get_card("chebi:" + acid, chebi_client=acids, unichem=False)
        charged = participant.get(inchikey=True)
        neutral = acid_card.get(inchikey=True)
        assert charged != neutral and charged[:-1] == neutral[:-1]
        assert keys.isdisjoint({charged, neutral})
        # A first-block match would be a diagnostic only.
        assert not any(k[:14] == charged[:14] for k in keys)
    checked = rich.proteins.reaction_ligand_links(
        ligand_deck=Deck(participants + combined)
    )
    assert len(checked) == 2
    assert all(
        p["site_status"] == p["measurement_status"] == "not_linked" for p in checked
    )


def chebi_card(code):
    entry = json.loads((DATA / "rhea" / f"chebi-{code}.json").read_bytes())
    return single_molecule_card(chebi=dict(compounds=entry, retrieved_at="fixture"))


def test_real_uniprot_binding_annotations_share_the_exact_chebi_record():
    # The public fixture supplies 17989. The two other Rhea records are absent.
    c = protein("O75716", rhea=True, rhea_client=rhea.FixtureRheaClient())
    a = c.proteins.reaction_ligand_links(output="both")
    assert a.status == "partial" and a.selection_rule == "reaction_ligand_links@1"
    assert len(a.value) == 5
    atp, *others = a.value
    assert atp["molecule_ref"] == "chebi:30616" and atp["rhea_id"] == "RHEA:17989"
    assert atp["site_status"] == "linked" and atp["measurement_status"] == "not_queried"
    assert [s["positions"] for s in atp["binding_sites"]] == [list(range(26, 35)), [49]]
    for s in atp["binding_sites"]:
        assert (
            s["link_basis"] == "same_chebi_record" and s["ligand_ref"] == "chebi:30616"
        )
        assert any(
            citation.assertion_id in s["source_assertion_ids"]
            and citation.item_indices == (0,)
            for citation in a.sources
        )
    assert all(not p["binding_sites"] for p in others)
    assert [p["site_status"] for p in others if not p["molecule_ref"]] == [
        "no_molecule_ref"
    ] * 2


class Synthetic:
    """Invented assay, monomer and CCD IDs for identity and endpoint tests only."""

    def bioactivities(self, target):
        return dict(
            retrieved_at="synthetic",
            total_count=1,
            activities=[
                dict(
                    target_chembl_id=target,
                    molecule_chembl_id="CHEMBL99999001",
                    parent_molecule_chembl_id="CHEMBL99999002",
                    activity_id=90000001,
                    assay_chembl_id="CHEMBL99999003",
                    standard_value="45",
                    standard_relation="<",
                    standard_type="IC50",
                    standard_units="nM",
                )
            ],
            assays={
                "CHEMBL99999003": {
                    "assay_chembl_id": "CHEMBL99999003",
                    "relationship_type": "D",
                }
            },
        )

    def molecules(self, identifiers):
        return {"molecules": {}}

    def ligands(self, accession):
        return dict(
            retrieved_at="synthetic",
            total_count=1,
            record=[dict(monomerid="99999004", affinity_type="Kd", affinity="7")],
        )

    def compound_by_source(self, source, identifier):
        return {"compound": {"standardInchiKey": KEY, "sources": []}}

    def ligand_sites(self, accession):
        return dict(
            accession=accession,
            retrieved_at="synthetic",
            record={
                "data": [
                    {
                        "accession": "TST",
                        "name": "synthetic",
                        "residues": [
                            dict(startIndex=19, endIndex=19, indexType="UNIPROT")
                        ],
                    }
                ]
            },
        )


def synthetic():
    client = Synthetic()
    return dict(
        rhea_client=rhea.FixtureRheaClient(),
        chembl_client=client,
        bindingdb_client=client,
        unichem_client=client,
        pdbe_kb_client=client,
    )


def bridge(key=KEY, *, parent=False, participant=True, ccd="TST"):
    records = [
        ("bindingdb", "99999004"),
        ("rcsb_pdb", ccd),
        ("chembl", "CHEMBL99999002" if parent else "CHEMBL99999001"),
    ]
    if participant:
        records.append(("chebi", "CHEBI:59776"))
    compound = {
        "uci": "synthetic",
        "standardInchiKey": key,
        "sources": [{"shortName": name, "compoundId": code} for name, code in records],
    }
    return single_molecule_card(
        unichem=[dict(compound=compound, retrieved_at="synthetic")]
    )


@pytest.fixture
def captured():
    return protein().enrich(reaction_ligand_links=True, **synthetic())


def test_deck_support_is_pinned_and_measurements_stay_independent(captured, tmp_path):
    deck = Deck([bridge()])
    pin = captured.pinned_ref()
    answer = captured.get(reaction_ligand_links=True, ligand_deck=deck, output="both")
    assert answer.status == "known"
    first, second = answer.value
    assert (
        first["identity"]["status"] == "linked" and first["link_scope"] == "ligand_only"
    )
    (site,) = first["binding_sites"]
    assert site["positions"] == [19] and "ligand_measurements" not in site
    assert site["link_basis"] == "same_standard_inchikey"
    assert not second["binding_sites"] and not second["ligand_measurements"]
    measurements = {r["source"]: r for r in first["ligand_measurements"]}
    assert set(measurements) == {"ChEMBL", "BindingDB"}
    kd = measurements["BindingDB"]
    assert kd["type"] == "Kd" and kd["normalized"].to("nanomolar").magnitude == 7
    ic = measurements["ChEMBL"]
    assert ic["type"] == "IC50" and ic["relation"] == "<"
    assert ic["normalized"].to("nanomolar").magnitude == 45
    assert not ic["reported_action"]
    assert all(
        m["link_basis"] == "same_standard_inchikey" for m in measurements.values()
    )
    assert {s.name for s in answer.sources} == {
        "Rhea",
        "UniProt",
        "PDBe-KB",
        "ChEMBL",
        "BindingDB",
        "UniChem",
    }
    for s in answer.sources:
        assert s.capture_ref == (
            deck.cards[0].pinned_ref() if s.name == "UniChem" else pin
        )
        if s.name not in ("Rhea", "UniProt"):
            assert s.item_indices == (0,)
    assert captured.pinned_ref() == pin
    path = str(tmp_path / "card.json")
    captured.to_json(path)
    restored = Card.from_json(path, expected_ref=pin)
    assert (
        restored.proteins.reaction_ligand_links(ligand_deck=deck, output="both")
        == answer
    )
    assert Deck([restored]).query(
        ligand_deck=deck
    ).proteins.reaction_ligand_links() == [answer.value]
    assert not restored.proteins.reaction_ligand_links()[0]["ligand_measurements"]


def test_both_molecular_cards_can_supply_a_bridge_and_parent_cannot(captured):
    participant = chebi_card("59776")
    queried = captured.proteins.reaction_ligand_links
    without = queried(ligand_deck=Deck([bridge(participant=False)]))[0]
    assert not without["binding_sites"] and not without["ligand_measurements"]
    deck = Deck([participant, bridge(participant=False, parent=True)])
    answer = queried(ligand_deck=deck, output="both")
    assert [m["source"] for m in answer.value[0]["ligand_measurements"]] == [
        "BindingDB"
    ]
    assert {
        s.capture_ref for s in answer.sources if s.name in {"ChEBI", "UniChem"}
    } == {card.pinned_ref() for card in deck.cards}


def test_a_conjugate_acid_cannot_supply_the_participants_sites_or_assays():
    acid = sab.get_card(
        "chebi:29052",
        chebi_client=chebi.FixtureChEBIClient(DATA / "rhea"),
        unichem=False,
    )
    c = protein(
        rhea=True,
        rhea_client=rhea.FixtureRheaClient(),
        chembl={},
        chembl_client=Synthetic(),
        ligand_sites=True,
        pdbe_kb_client=Synthetic(),
    )
    participant = chebi_card("59776")
    for key, matched in (
        (acid.get(inchikey=True), False),
        (participant.get(inchikey=True), True),
    ):
        deck = Deck([participant, bridge(key, participant=False)])
        first = c.proteins.reaction_ligand_links(ligand_deck=deck)[0]
        assert bool(first["binding_sites"]) is matched
        assert bool(first["ligand_measurements"]) is matched


def test_conflicting_molecular_anchors_cannot_transfer_observations(captured):
    answer = captured.proteins.reaction_ligand_links(
        ligand_deck=Deck([bridge(), bridge(OTHER)]), output="both"
    )
    first = answer.value[0]
    assert answer.status == first["identity"]["status"] == "conflicting"
    assert not first["binding_sites"] and not first["ligand_measurements"]
    assert first["site_status"] == "conflicting_identity"


@pytest.mark.parametrize("source", ["ChEMBL", "BindingDB", "PDBe-KB"])
def test_stale_support_withholds_only_its_own_observation(captured, source):
    c = deepcopy(captured)
    fact = next(
        f for f in c.source_assertion_store.to_list() if f["source"]["name"] == source
    )
    fact["asserted_value"]["changed"] = True
    answer = c.proteins.reaction_ligand_links(
        ligand_deck=Deck([bridge()]), output="both"
    )
    assert answer.status == "partial"
    row = answer.value[0]
    assert {m["source"] for m in row["ligand_measurements"]} == {
        "ChEMBL",
        "BindingDB",
    } - {source}
    assert len(row["binding_sites"]) == (0 if source == "PDBe-KB" else 1)


def test_repeated_copies_share_each_requested_read():
    opts = synthetic()
    clients = opts["chembl_client"]
    clients.bioactivities = Mock(wraps=clients.bioactivities)
    opts["rhea_client"].reaction = Mock(wraps=opts["rhea_client"].reaction)
    indices, answers = sab.get(
        "1TCD",
        selection=[1, 0, 1],
        return_indices=True,
        reaction_ligand_links=True,
        reaction_participants=True,
        output="both",
        ligand_deck=Deck([bridge()]),
        uniprot_client=FixtureUniProtClient(),
        rcsb_client=rcsb.FixtureRCSBClient(DATA / "rcsb_structural_context"),
        **opts,
    )
    assert indices == [1, 0, 1]
    for index, row in zip(indices, answers["reaction_ligand_links"], strict=True):
        assert len(row.value[0]["ligand_measurements"]) == 2
        (site,) = row.value[0]["binding_sites"]
        (location,) = site["placements"]
        assert location["molecule_index"] == index
        assert location["reference_position"] == 19
        assert location["status"] == "placed"
        assert "placements" not in row.value[0]
    for row in answers["reaction_participants"]:
        assert "ligand_measurements" not in row.value[0]
    clients.bioactivities.assert_called_once()
    opts["rhea_client"].reaction.assert_called_once()


def test_native_chebi_anchor_and_a_constructed_literature_statement():
    participant = chebi_card("59776")
    c = protein(rhea=True, rhea_client=rhea.FixtureRheaClient())
    c.add_literature_engagement(
        participant, [15], "non_covalent", "doi:10.0000/constructed-engagement", "test"
    )
    answer = c.proteins.reaction_ligand_links(
        ligand_deck=Deck([participant]), output="both"
    )
    (site,) = answer.value[0]["binding_sites"]
    assert site["positions"] == [15] and site["source"] == "Literature"
    assert {"Literature", "ChEBI"} <= {s.name for s in answer.sources}


def test_linked_assembly_site_keeps_its_own_coordinates(tmp_path):
    from tools.q_biolip_example import row, write

    c = protein(
        rhea=True,
        rhea_client=rhea.FixtureRheaClient(),
        q_biolip=True,
        q_biolip_client=write(tmp_path, row(label="TST")),
    )
    deck = Deck([bridge()])
    linked = c.proteins.reaction_ligand_links(ligand_deck=deck)
    (site,) = linked[0]["binding_sites"]
    assert site["assembly_id"] == "1" and site["positions"] is None
    assert site["source"] == "Q-BioLiP" and site["residues"]
    fact = c.source_assertion_store.get(site["source_assertion_ids"][0])
    fact["asserted_value"]["csv"]["Q-BioLiP ID"] = "wrong"
    changed = c.proteins.reaction_ligand_links(ligand_deck=deck)
    assert changed[0]["site_status"] == "unverified" and not changed[0]["binding_sites"]


def test_road_site_keeps_its_own_numbering():
    from tools.card_shape import _synthetic_road_card

    c = _synthetic_road_card(EntityResolver(FixtureUniProtClient())).enrich(
        reaction_participants=True, rhea_client=rhea.FixtureRheaClient()
    )
    answer = c.proteins.reaction_ligand_links(ligand_deck=Deck([bridge(ccd="XYZ")]))
    (site,) = answer[0]["binding_sites"]
    assert site["source"] == "ROAD" and site["positions"] is None
    assert site["record"]["numbering"] == "road_pdb" and site["residues"]


def test_pruning_preserves_an_independent_participant_request():
    base = protein().enrich(
        reaction_participants=True, rhea_client=rhea.FixtureRheaClient()
    )
    rich = base.enrich(reaction_ligand_links=True, **synthetic())
    assert rich.prune(reaction_ligand_links=True).pinned_ref() == base.pinned_ref()


def test_altered_identity_assertion_cannot_supply_a_bridge(captured):
    card = bridge()
    (fact,) = card.source_assertion_store.find_by_field("relationships.same_as")
    fact["asserted_value"]["sources"].pop()
    first = captured.proteins.reaction_ligand_links(ligand_deck=Deck([card]))[0]
    assert not first["binding_sites"] and not first["ligand_measurements"]


def test_unavailable_assays_do_not_turn_into_empty_results():
    opts = synthetic()
    client = opts["chembl_client"]
    client.bioactivities = Mock(side_effect=ConnectorError("Synthetic failure"))
    client.ligands = Mock(side_effect=ConnectorError("Synthetic failure"))
    c = protein().enrich(reaction_ligand_links=True, **opts)
    result = c.proteins.reaction_ligand_links(output="both")
    assert result.status == "partial"
    assert result.value[0]["measurement_status"] == "unavailable"
    unavailable = c.proteins.ligand_site_links(output="both")
    assert unavailable.status == "unavailable" and unavailable.value is None
    assert sab.ligand_table(unavailable) == []
    plan = sab.plan_ligand_deck(unavailable)
    assert plan["reading_status"] == "unavailable" and plan["acquire"] is None
    assert plan["request_gaps"]


def test_plan_scopes_and_arguments_do_not_expand_a_chemical_request(captured):
    reading = captured.proteins.ligand_site_links(output="both")
    plan = sab.plan_ligand_deck(reading, endpoint="IC50")
    assert plan["missing_tested_refs"] == ["chembl:CHEMBL99999001"]
    assert plan["missing_site_refs"] == ["pdb.ligand:TST"]
    assert plan["acquire"]["ligand_refs"] == ["chembl:CHEMBL99999001", "pdb.ligand:TST"]
    assert plan["records_by_source"] == {"ChEMBL": 1, "PDB CCD": 1}
    plan["site_record_assertions"].clear()
    plan["coverage"].clear()
    assert reading.binding["site_record_assertions"] and reading.coverage
    assert sab.plan_ligand_deck(reading, endpoint="EC50")["acquire"] is None
    for bad in ([], "pdb.ligand:TST", "chembl:CHEMBL99999002", "bindingdb:123"):
        with pytest.raises(ArgumentError):
            sab.plan_ligand_deck(reading, ligand_refs=bad)
    for invalid in (
        reading.value,
        None,
        captured.get(ligand_measurements=True, output="both"),
    ):
        with pytest.raises(ArgumentError):
            sab.plan_ligand_deck(invalid)
    for options in (
        {"output": "both"},
        {"return_indices": False},
        {"endpoint": "ld50"},
    ):
        with pytest.raises(ArgumentError):
            captured.proteins.plan_ligand_deck(**options)
    untouched = protein().plan_ligand_deck()
    assert untouched["reading_status"] == "not_queried" and untouched["acquire"] is None


def test_plan_groups_only_identical_protein_and_ligand_deck_captures(captured):
    empty = protein()
    plans = Deck([captured, empty, captured]).proteins.plan_ligand_deck(endpoint="Kd")
    first, second = plans
    assert first["member_indices"] == [0, 2] and first["measurement_count"] == 1
    assert second["member_indices"] == [1] and second["acquire"] is None
    assert first["protein_ref"] != second["protein_ref"]
    bound = captured.query(ligand_deck=Deck([bridge()]))
    base = captured.proteins.ligand_site_links(output="both")
    checked = bound.proteins.ligand_site_links(output="both")
    pending, complete = sab.plan_ligand_deck([base, checked])
    assert pending["status"] == "needs_records" and complete["status"] == "compared"
    changed = deepcopy(base)
    changed.binding["site_record_assertions"].clear()
    with pytest.raises(ArgumentError, match="copies disagree"):
        sab.plan_ligand_deck([base, changed])


def test_plan_requests_only_site_identity_when_the_tested_form_is_known(captured):
    existing = Deck([bridge(ccd="XYZ")])
    plan = captured.plan_ligand_deck(ligand_deck=existing, endpoint="IC50")
    assert plan["missing_tested_refs"] == []
    assert plan["pending"]["chembl:CHEMBL99999001"]["identity_status"] == "anchored"
    assert plan["acquire"] == {
        "ligand_refs": ["pdb.ligand:TST"],
        "structure_ligands": "all",
    }
    assert plan["records_by_source"] == {"PDB CCD": 1}


def test_tested_records_keep_separate_measurements_pins_and_limits(captured, tmp_path):
    deck = Deck([bridge()])
    answer = captured.get(ligand_site_links=True, ligand_deck=deck, output="both")
    assert answer.status == "known"
    assert answer.selection_rule == "protein_ligand_site_links@1"
    (kd, ic50) = sab.ligand_table(answer, site="linked")
    assert kd["type"] == "Kd" and kd["stated_value"] == "7"
    assert ic50["type"] == "IC50" and ic50["relation"] == "<"
    assert kd["molecule_ref"] != ic50["molecule_ref"]
    assert kd["anchors"] == ic50["anchors"] == "inchikey:" + KEY
    kd["normalized"].ito("micromolar")
    (fresh,) = sab.ligand_table(answer, endpoint="Kd")
    assert fresh["normalized"].magnitude == 7
    assert answer.binding["missing_ligand_refs"] == []
    assert answer.binding["ligand_deck_snapshot"] == deck.snapshot_id()
    assert [row["molecule_ref"] for row in answer.value] == [
        "bindingdb:99999004",
        "chembl:CHEMBL99999001",
    ]
    for index, row in enumerate(answer.value):
        assert row["link_scope"] == "ligand_only" and row["site_status"] == "linked"
        assert row["identity"]["anchors"] == ["inchikey:" + KEY]
        (site,) = row["binding_sites"]
        assert site["positions"] == [19] and site["ligand_ref"] == "pdb.ligand:TST"
        assert site["link_basis"] == "same_standard_inchikey"
        assert "ligand_measurements" not in site
        (m,) = row["ligand_measurements"]
        assert m["molecule_ref"] == row["molecule_ref"]
        assert m["type"] == ("Kd", "IC50")[index]
        assert m["normalized"].to("nanomolar").magnitude == (7, 45)[index]
        if index:
            assert m["relation"] == "<" and m["parent_ref"] == "chembl:CHEMBL99999002"
        sources = [s for s in answer.sources if index in s.item_indices]
        assert {s.name for s in sources} >= {"UniChem", "PDBe-KB", m["source"]}
        assert all(
            s.name == m["source"] for s in sources if s.name in {"BindingDB", "ChEMBL"}
        )
        assert {s.capture_ref for s in sources} == {
            captured.pinned_ref(),
            deck.cards[0].pinned_ref(),
        }
    path = tmp_path / "ligands.jsonl"
    deck.to_jsonl(path)
    restored = Deck.from_jsonl(path)
    query = Deck([captured]).query(ligand_deck=restored)
    assert query.proteins.ligand_site_links() == [answer.value]
    answer.value[0]["binding_sites"][0]["positions"].clear()
    assert answer.value[1]["binding_sites"][0]["positions"] == [19]
    assert query.proteins.ligand_site_links()[0][0]["binding_sites"][0][
        "positions"
    ] == [19]


def test_ligand_profiles_retain_exact_forms_even_when_bridges_disagree(captured):
    checked = captured.proteins.ligand_profiles(ligand_deck=Deck([bridge()]))
    (group,) = checked
    assert group["ligand_ref"] == "inchikey:" + KEY
    assert len(group["binding_sites"]) == 1
    assert len(group["ligand_measurements"]) == 2
    (kd,) = group["binding_affinities"]
    assert kd["source"] == "BindingDB" and kd["normalized"].to("nM").magnitude == 7
    assert not group["ligand_effects"]
    parent = captured.proteins.ligand_profiles(ligand_deck=Deck([bridge(parent=True)]))
    child = next(r for r in parent if r["records"] == ["chembl:CHEMBL99999001"])
    assert child["ligand_measurements"][0]["relation"] == "<"
    assert not child["binding_sites"] and not child["binding_affinities"]
    other = KEY[:-1] + "N"
    answer = captured.proteins.ligand_profiles(
        ligand_deck=Deck([bridge(), bridge(other)]), output="both"
    )
    assert answer.status == "conflicting"
    assert len(answer.value) == 3
    assert all(r["identity"]["status"] == "conflicting" for r in answer.value)
    assert all(len(r["records"]) == 1 for r in answer.value)
    assert all(not r["binding_sites"] for r in answer.value if r["ligand_measurements"])


def test_parent_and_protonation_are_never_identity_bridges(captured):
    partial = captured.proteins.ligand_site_links(
        ligand_deck=Deck([bridge(parent=True)]), output="both"
    )
    assert partial.status == "partial"
    assert partial.binding["missing_ligand_refs"] == ["chembl:CHEMBL99999001"]
    plan = sab.plan_ligand_deck(partial)
    assert plan["acquire"]["ligand_refs"] == ["chembl:CHEMBL99999001"]
    assert not plan["missing_site_refs"]
    monomer, child = partial.value
    assert monomer["site_status"] == "linked"
    assert child["site_status"] == "unresolved_identity"
    assert child["ligand_measurements"] and not child["binding_sites"]
    # The two anchors below have the same first 26 characters.
    other = KEY[:-1] + "N"
    deck = Deck([bridge(), bridge(other)])
    conflict = captured.proteins.ligand_site_links(ligand_deck=deck, output="both")
    assert conflict.status == "conflicting"
    plan = sab.plan_ligand_deck(conflict)
    assert plan["status"] == "review" and plan["acquire"] is None
    assert set(plan["conflicting_refs"]) == {
        "chembl:CHEMBL99999001",
        "bindingdb:99999004",
        "pdb.ligand:TST",
    }
    for row in conflict.value:
        assert row["site_status"] == "conflicting_identity"
        assert row["binding_sites"] == [] and row["link_scope"] is None
        assert len(row["ligand_measurements"]) == 1
    changed = bridge(other, ccd="XYZ")
    from sabueso.core.relationship_store import RelationshipStore

    site = bridge()
    site.relationship_store = RelationshipStore(
        [r for r in site.relationships() if r["subject_ref"] == "pdb.ligand:TST"]
    )
    different = captured.proteins.ligand_site_links(ligand_deck=Deck([changed, site]))
    assert all(
        r["site_status"] == "not_linked" and not r["binding_sites"] for r in different
    )


@pytest.mark.parametrize("source", ["ChEMBL", "BindingDB", "PDBe-KB"])
def test_unverified_observation_cannot_carry_a_ligand_site_link(captured, source):
    card = deepcopy(captured)
    fact = next(
        f
        for f in card.source_assertion_store.to_list()
        if f["source"]["name"] == source
    )
    fact["asserted_value"]["changed"] = True
    answer = card.proteins.ligand_site_links(
        ligand_deck=Deck([bridge()]), output="both"
    )
    assert answer.status == "partial"
    assert all(c.assertion_id != fact["id"] for c in answer.sources)
    rows = sab.ligand_table(answer)
    plan = card.plan_ligand_deck()
    if source == "PDBe-KB":
        assert len(rows) == 2 and rows == sab.ligand_table(answer, site="unresolved")
        assert plan["unverified_site_refs"] == ["pdb.ligand:TST"]
        assert not plan["site_record_assertions"] and plan["acquire"] is None
    else:
        assert len(rows) == 1 and rows[0]["source"] != source
        assert plan["missing_tested_refs"] == [rows[0]["molecule_ref"]]
        assert plan["unverified_relationship_ids"]
    for row in answer.value:
        assert bool(row["binding_sites"]) == bool(
            row["ligand_measurements"] and source != "PDBe-KB"
        )
        if not row["binding_sites"]:
            assert row["site_status"] == "unverified"
            assert row["link_scope"] is None


def test_ligand_site_plan_keeps_unsupported_records_out_of_the_request():
    class Unsupported(Synthetic):
        def ligands(self, accession):
            response = super().ligands(accession)
            response["record"][0]["monomerid"] = "invalid"
            return response

    opts = synthetic()
    del opts["rhea_client"]
    opts["bindingdb_client"] = Unsupported()
    card = protein().enrich(ligand_site_links=True, **opts)
    answer = card.proteins.ligand_site_links(output="both")
    assert answer.binding["missing_ligand_refs"] == [
        "chembl:CHEMBL99999001",
        "pdb.ligand:TST",
    ]
    assert answer.binding["other_unresolved_refs"] == ["bindingdb:invalid"]
    plan = sab.plan_ligand_deck(answer, endpoint="Kd")
    assert plan["status"] == "review" and plan["acquire"] is None
    assert plan["other_unresolved_refs"] == ["bindingdb:invalid"]
    assert answer.value[0]["molecule_ref"] == "bindingdb:invalid"
    assert answer.value[0]["ligand_measurements"]


def test_ligand_site_links_enrichment_and_repeated_direct_reads():
    base = protein()
    assert base.get(ligand_site_links=True, output="both").status == "not_queried"
    assert base.plan_enrichment(ligand_site_links=True)["acquire"] == {
        "ligand_sites": True,
        "chembl": {},
        "bindingdb": {},
    }
    opts = synthetic()
    del opts["rhea_client"]
    enriched = base.enrich(ligand_site_links=True, **opts)
    assert enriched.prune(ligand_site_links=True).pinned_ref() == base.pinned_ref()
    client = opts["chembl_client"]
    client.bioactivities = Mock(wraps=client.bioactivities)
    deck = Deck([bridge()])
    answers = sab.get(
        "1TCD",
        selection=[1, 0, 1],
        ligand_site_links=True,
        ligand_deck=deck,
        uniprot_client=FixtureUniProtClient(),
        rcsb_client=rcsb.FixtureRCSBClient(DATA / "rcsb_structural_context"),
        output="both",
        **opts,
    )
    client.bioactivities.assert_called_once()
    expected = enriched.proteins.ligand_site_links(ligand_deck=deck)
    assert len(answers) == 3
    for index, answer in zip([1, 0, 1], answers, strict=True):
        original = deepcopy(answer.value)
        for row in original:
            comparison = row.pop("ligand_copies")
            assert comparison["reason"] == "ccd_card_required"
            assert not comparison["matches"]
            (site,) = row["binding_sites"]
            (location,) = site.pop("placements")
            assert location["molecule_index"] == location["chain_index"] == index
            assert location["reference_position"] == 19
            assert location["status"] == "placed"
        assert original == expected
    answers[0].value[0]["binding_sites"][0]["placements"].clear()
    assert answers[2].value[0]["binding_sites"][0]["placements"]
    assert all(a.binding["missing_ligand_refs"] == [] for a in answers)
    (plan,) = sab.plan_ligand_deck(answers)
    assert plan["protein_indices"] == [1, 0] and plan["measurement_count"] == 2
    assert plan["acquire"] is None


@pytest.mark.parametrize(
    "site_status,status",
    [("not_queried", "partial"), ("not_stated", "known"), ("unavailable", "partial")],
)
def test_measured_form_does_not_turn_a_site_gap_into_a_negative(site_status, status):
    opts = synthetic()
    del opts["rhea_client"]
    if site_status == "not_queried":
        del opts["pdbe_kb_client"]
        card = protein().enrich(ligand_measurements=True, **opts)
    else:
        opts["pdbe_kb_client"].ligand_sites = Mock(
            return_value={
                "record": {"data": []},
                "accession": "P52270",
                "retrieved_at": "synthetic",
            },
            side_effect=ConnectorError("synthetic site failure")
            if site_status == "unavailable"
            else None,
        )
        card = protein().enrich(ligand_site_links=True, **opts)
    answer = card.proteins.ligand_site_links(
        ligand_deck=Deck([bridge()]), output="both"
    )
    assert answer.status == status
    assert {r["site_status"] for r in answer.value} == {site_status}
    plan = card.plan_ligand_deck()
    assert plan["unmatched_site_status"] == site_status
    assert plan["status"] == "review" and plan["acquire"] is None
    assert len(plan["pending"]) == 2 and plan["records_by_source"] == {}
    assert all(
        r["ligand_measurements"] and not r["binding_sites"] for r in answer.value
    )
