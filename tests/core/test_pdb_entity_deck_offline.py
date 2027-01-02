import json
import socket
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.tools.db import rcsb
from sabueso.tools.db.pdb_ccd import FixtureCCDClient
from sabueso.tools.db.uniprot import FixtureUniProtClient

DATA = Path("temp_data")
STRUCTURAL = DATA / "rcsb_structural_context"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Unexpected network request.")

    monkeypatch.setattr(socket.socket, "connect", forbidden)


@pytest.fixture
def client():
    class Observed(rcsb.FixtureRCSBClient):
        requests = []

        def fetch_structure(self, accession):
            self.requests.append(("entry", accession))
            return super().fetch_structure(accession)

        def fetch_entry_header(self, accession):
            self.requests.append(("header", accession))
            return super().fetch_entry_header(accession)

        def fetch_entry_resource(self, accession, kind, member_id=None):
            self.requests.append((kind, accession, member_id))
            return super().fetch_entry_resource(accession, kind, member_id)

    return Observed(STRUCTURAL)


def build(client, query="1TCD"):
    return sab.get_deck(
        query, rcsb_client=client, uniprot_client=FixtureUniProtClient(DATA)
    )


def test_focused_and_hierarchical_read_share_the_deposited_inventory(client):
    focused = rcsb.get_deposited_entities("1TCD", client=client)
    assert client.requests == [("entry", "1TCD"), ("header", "1TCD")]
    full = rcsb.explore_entry("1TCD", client=client)
    calls = list(client.requests)
    acquired = rcsb.get_deposited_entities(full, client=client)
    focused.pop("acquisition_trace")
    acquired.pop("acquisition_trace")
    assert focused == acquired
    assert full.coverage["whole_resource"] == "complete"
    assert {r["kind"] for r in full.section("core_records").records} == {
        "entry",
        "assembly",
        "polymer_entity",
        "polymer_entity_instance",
    }
    assert full.section("pdbml_header").records["entity"][0]["pdbx_ec"]
    assert full.section("entities").by_id("2").instances == [
        {"asym_id": "C", "auth_asym_ids": ["A"]},
        {"asym_id": "D", "auth_asym_ids": ["B"]},
    ]
    assert client.requests == calls


def test_aliases_scope_and_exact_card_revisions(client):
    decks = [
        build(client, query)
        for query in ("1TCD", "pdb_id:1tcd", "pdb:1TCD", "pdbid:1TCD")
    ]
    deck = decks[0]
    assert len({d.snapshot_id() for d in decks}) == 1
    assert client.requests == [("entry", "1TCD"), ("header", "1TCD")] * 4
    protein, water = deck.cards
    base, _ = sab.resolve("P52270", resolver=sabueso_resolver())
    assert base.id == protein.id == "sabueso:protein:uniprot:P52270"
    assert base.pinned_ref() != protein.pinned_ref()
    assert water.meta["entity_type"] == "molecular_entity"
    assert len(protein.pdb_entries()) == 7
    tile = deck.tile()
    assert sab.get_tile("1TCD", rcsb_client=client).pinned_ref() == tile.pinned_ref()
    assert tile.fields["resolution"]["value"] == [{"value": 1.83, "unit": "angstrom"}]
    assert tile.relationships()[0]["qualifiers"]["ranges"] == [[3, 251]]
    assert (
        deck.explore()
        .overview()
        .items()[1]
        .context["entity_occurrence"]["component_id"]
        == "HOH"
    )


def sabueso_resolver():
    from sabueso.resolver import EntityResolver

    return EntityResolver(FixtureUniProtClient(DATA))


def test_partial_inventory_keeps_the_graphql_entity(client, monkeypatch):
    original = client.fetch_entry_header

    def foreign(accession):
        header, retrieved = original(accession)
        header["categories"]["pdbx_audit_revision_history"][-1]["minor_revision"] = "5"
        return header, retrieved

    monkeypatch.setattr(client, "fetch_entry_header", foreign)
    deck = build(client)
    inventory = deck.meta["entity_inventory"]
    assert inventory["status"] == "partial"
    assert "revisions differ" in inventory["reason"]
    assert [row["entity_id"] for row in inventory["rows"]] == ["1"]


def test_public_complex_retains_one_occurrence_per_entity():
    deck = sab.get_deck(
        "4HHB",
        rcsb_client=rcsb.FixtureRCSBClient(DATA),
        uniprot_client=FixtureUniProtClient(DATA / "rcsb_headers/uniprot"),
        ccd_client=FixtureCCDClient(DATA),
    )
    rows = deck.meta["entity_inventory"]["rows"]
    assert len(deck.cards) == 5
    assert [card.id.rsplit(":", 1)[-1] for card in deck.cards[:2]] == [
        "P69905",
        "P68871",
    ]
    assert deck.cards[2].meta["entity_type"] == "small_molecule"
    assert [row["component_id"] for row in rows[2:]] == ["HEM", "PO4", "HOH"]
    assert [chain["asym_id"] for chain in rows[2]["instances"]] == list("EGHJ")
    assert rows[-2]["resolution"]["status"] == "not_found"
    root = deck.explore().overview()
    assert {member.pdb_entry().pinned_ref() for member in root.items()} == {
        deck.tile().pinned_ref()
    }


def test_deck_and_tile_reopen_offline_and_keep_original_occurrence(client, tmp_path):
    deck = build(client)
    store = sab.KnowledgeStore(tmp_path / "knowledge.sqlite")
    pin = store.save_deck(deck, "deposit")
    assert (
        sab.get_tile(deck.tile().pinned_ref(), store=store).to_dict()
        == deck.tile().to_dict()
    )
    restored = store.load_deck(pin)
    water_only = restored.filter(lambda card: card.id == deck.cards[1].id)
    jsonl = tmp_path / "deck.jsonl"
    sab.save_deck_jsonl(water_only, jsonl)
    assert Deck.from_jsonl(jsonl).snapshot_id() == water_only.snapshot_id()
    sqlite = tmp_path / "deck.sqlite"
    sab.save_deck_sqlite(water_only, sqlite)
    assert Deck.from_sqlite(sqlite).snapshot_id() == water_only.snapshot_id()
    reading = tmp_path / "reading.gz"
    water_only.explore().overview().save(reading, compression="gzip")
    reopened = sab.read_deck_exploration(reading)
    member = reopened.items()[0]
    assert member.context["entity_occurrence"]["occurrence"] == 1
    visit = member.open()
    assert visit.back() is reopened
    assert (
        member.pdb_entry().pinned_ref()
        == visit.pdb_entry().pinned_ref()
        == deck.tile().pinned_ref()
    )
    with pytest.raises(StorageError):
        restored.extend([restored.cards[0], deck.tile()])
    assert len(restored.cards) == 2
    restored.meta["entity_inventory"]["member_occurrences"] = [1, 0]
    with pytest.raises(StorageError, match="does not match"):
        sab.save_deck_jsonl(restored, jsonl)
    assert Deck.from_jsonl(jsonl).snapshot_id() == water_only.snapshot_id()


def test_malformed_accession_never_acquires_a_source(client):
    with pytest.raises(ArgumentError):
        build(client, "uniprot:1TCD")
    assert client.requests == []


def test_native_reads_observed_chains_and_ranks_candidates_offline():
    msm = pytest.importorskip("molsysmt")
    model = msm.convert(str(STRUCTURAL / "coordinates/1tcd.bcif.gz"))
    references = {}
    for accession in ("P52270", "Q4DV43"):
        uniprot = json.loads((DATA / f"{accession}.json").read_text())
        references[accession] = {
            "source": "UniProt",
            "record": accession,
            "version": uniprot["entryAudit"]["sequenceVersion"],
            "sequence": uniprot["sequence"]["value"],
        }
    deck = sab.get_deck(model, sequence_references=references)
    inventory = deck.meta["entity_inventory"]
    assert inventory["origin"] is None
    assert len(deck.cards) == 2 and ":local:" in deck.cards[0].id
    protein = inventory["rows"][0]
    assert [len(i["observed_sequence"]) for i in protein["instances"]] == [248, 249]
    assert [
        row["candidates"][0]["accession"]
        for row in protein["resolution"]["alignment_candidates"]
    ] == ["P52270", "P52270"]
    first, second = protein["resolution"]["alignment_candidates"]
    assert first["catalogue"] == second["catalogue"]
    assert first["catalogue"]["entries"] == 2
    assert first["candidates"][0]["record"] == "P52270"
    assert first["candidates"][0]["version"] == references["P52270"]["version"]
    extracted = msm.extract(model, selection="chain_id == 'B'")
    assert len(sab.get_deck(extracted).cards) == 1


def test_explorer_reopens_a_pdb_source_and_returns_to_the_original_card(
    client, tmp_path
):
    from sabueso.explorer._deck_session import _DeckSession

    session = _DeckSession(build(client), tmp_path)

    def action(target, name, **fields):
        return target.dispatch({"name": name, "revision": target.revision, **fields})

    first = session.panel()["items"][0]["ref"]
    action(session, "open", item_ref=first)
    assert session.panel()["pdb_entry"] == "pdb:1TCD"
    action(session, "pdb_entry")
    action(session, "pdb_source")
    assert "rcsb_entry_info" in session.panel()["text"]
    action(session, "save")
    reopened = _DeckSession.from_saved(session.saved[0], tmp_path, session.saved[1])
    assert reopened.panel()["title"].endswith("Sources")
    action(reopened, "back")
    assert reopened.panel()["pdb_entry_sources"]
    second = reopened.panel()["items"][1]["ref"]
    action(reopened, "open", item_ref=second)
    assert reopened.panel()["deck_context"]["entry_position"] == 1
    action(reopened, "back")
    assert reopened.panel()["title"].endswith("PDB entry")
    action(reopened, "back")
    assert reopened.panel()["deck_context"]["entry_position"] == 0
    assert client.requests == [("entry", "1TCD"), ("header", "1TCD")]


def test_disease_tile_can_be_read_by_equivalent_id_and_drive_a_deck(tmp_path):
    from sabueso.tools.db.mondo import FixtureMONDOClient
    from sabueso.tools.db.open_targets import FixtureOpenTargetsClient
    from sabueso.tools.db.orphadata import FixtureOrphadataClient

    mondo = FixtureMONDOClient(DATA)
    tile = sab.get_tile("ORPHA:868", mondo_client=mondo)
    same = sab.get_tile(tile.subject_ref, mondo_client=mondo)
    assert same.pinned_ref() == tile.pinned_ref()
    assert tile.kind == "disease"
    with pytest.warns(Warning):
        deck = sab.disease_targets(
            tile,
            limit=3,
            resolver=sabueso_resolver(),
            open_targets_client=FixtureOpenTargetsClient(DATA),
            orphadata_client=FixtureOrphadataClient(DATA),
        )
    assert deck.tile().pinned_ref() == tile.pinned_ref()
    store = sab.KnowledgeStore(tmp_path / "diseases.sqlite")
    ref = store.save_deck(deck, "disease")
    assert store.load_deck(ref).tile().pinned_ref() == tile.pinned_ref()
    assert sab.get_tile(tile.pinned_ref(), store=store).to_dict() == tile.to_dict()
    assert store.load_deck(ref).terms("internal_research") == deck.terms(
        "internal_research"
    )


def test_assay_publication_and_clinical_citations_keep_original_activity_scope(
    tmp_path,
):
    from sabueso.tools.db import chembl, clinicaltrials, europepmc

    captured = chembl.get_target_assay_records(
        "CHEMBL5834", client=chembl.FixtureChEMBLClient(DATA)
    )
    assay = sab.get_tile("chembl_assay:CHEMBL5138431", source_result=captured)
    paper = sab.get_tile("pubmed:35189560", source_result=captured)
    from_assay = [
        row
        for row in assay.relationships()
        if row["object_ref"] == "pubmed:35189560"
        and row["qualifiers"]["activity_id"] == 24815542
    ]
    assert len(from_assay) == 1
    from_paper = [
        row
        for row in paper.relationships()
        if row["subject_ref"] == assay.subject_ref
        and row["qualifiers"]["activity_id"] == 24815542
    ]
    assert len(from_paper) == 1
    assert from_paper[0]["object_ref"] == paper.subject_ref
    assert from_paper[0]["predicate"] == from_assay[0]["predicate"] == "reported_in"
    source = next(
        a
        for a in assay.source_assertions
        if a["id"] in from_assay[0]["source_assertion_ids"]
    )
    assert source["asserted_value"]["activity"]["molecule_chembl_id"] == "CHEMBL1161789"
    tests_molecule = next(
        row
        for row in assay.relationships()
        if row["predicate"] == "tests_molecule"
        and row["qualifiers"]["activity_id"] == 24815542
    )
    assert tests_molecule["object_ref"] == "chembl:CHEMBL1161789"
    activity_path, document_path = source["source_metadata"]["record_path"]
    activity = captured["record"][activity_path[0]][activity_path[1]]
    document = captured["record"][document_path[0]][document_path[1]]
    assert activity["activity_id"] == 24815542
    assert activity["standard_type"] == "IC50"
    assert (activity["standard_value"], activity["standard_units"]) == ("33000.0", "nM")
    assert document["document_chembl_id"] == "CHEMBL5137001"
    assert document["pubmed_id"] == 35189560
    assert "standard_value" not in source["asserted_value"]["activity"]
    assert "standard_value" not in assay.fields
    assert "standard_value" not in paper.fields
    store = sab.KnowledgeStore(tmp_path / "tiles.sqlite")
    for tile in (paper, assay):
        pin = store.save_tile(tile)
        assert sab.get_tile(pin, store=store).to_dict() == tile.to_dict()
    assert store.source_assertion(assay.pinned_ref() + "#" + source["id"]) == source

    document["document_chembl_id"] = "CHEMBL2"
    foreign_assay = sab.get_tile(assay.subject_ref, source_result=captured)
    assert not any(
        row["predicate"] == "reported_in"
        and row["qualifiers"]["activity_id"] == 24815542
        for row in foreign_assay.relationships()
    )
    other_paper = sab.get_tile(
        "pubmed:40832834", europepmc_client=europepmc.FixtureEuropePMCClient(DATA)
    )
    assert other_paper.fields["pmcid"]["value"] == "PMC12400196"
    trial = sab.get_tile(
        "NCT00123916",
        clinicaltrials_client=clinicaltrials.FixtureClinicalTrialsClient(DATA),
    )
    assert any(row["object_ref"] == "pubmed:18585495" for row in trial.relationships())


def test_uniprot_source_hierarchy_and_focused_read_are_consistent():
    from sabueso.tools.db import uniprot

    fixture = FixtureUniProtClient(DATA)
    entry = uniprot.explore_entry("P52270", client=fixture)
    full = uniprot.get_canonical_sequence(entry)
    focused = uniprot.get_canonical_sequence("P52270", client=fixture)
    assert full["record"] == focused["record"] == entry.section("sequence")
    assert full["record"]["length"] == 251
    assert "uniProtKBCrossReferences" in entry.sections()


def test_mixed_expansion_builds_only_the_molecular_members(client):
    from sabueso.core.relationship_store import make_relationship
    from sabueso.core.source_assertion_store import make_source_assertion

    card = build(client).cards[0]
    statement = make_source_assertion(
        "test.related_protein",
        "P60174",
        "UniProt",
        "synthetic",
        "fixture",
        subject_ref="uniprot:P52270",
    )
    card.source_assertion_store.add(statement)
    card.relationship_store.add(
        make_relationship(
            "uniprot:P52270",
            "interacts_with",
            "uniprot:P60174",
            source_assertion_ids=[statement["id"]],
        )
    )
    result = sab.expand_associations(
        card,
        ["has_structure", "interacts_with"],
        options={
            "protein": {"resolver": sabueso_resolver()},
        },
    )
    assert [member.id for member in result["deck"].cards] == [
        "sabueso:protein:uniprot:P60174"
    ]
    assert len(result["tiles"]) == 7
    assert client.requests == [("entry", "1TCD"), ("header", "1TCD")]
    assert sab.expand_associations(card, "tested_in")["deck"].cards == ()


def test_native_chemical_graph_without_chains_keeps_bond_order_uncertainty():
    msm = pytest.importorskip("molsysmt")
    chem = pytest.importorskip("rdkit.Chem")
    model = msm.convert(chem.MolFromSmiles("CCO"), to_form="molsysmt.MolSys")
    deck = sab.get_deck(model)
    (row,) = deck.meta["entity_inventory"]["rows"]
    assert row["instances"] == []
    assert len(row["molecule_instances"]) == 1
    assert row["resolution"]["chemistry"]["bond_orders"] == [1, 1]
    assert row["resolution"]["chemistry"]["bond_order_origins"] == [
        "unassessed",
        "unassessed",
    ]
    assert ":local:" in deck.cards[0].id


@pytest.mark.parametrize("missing_page", [False, True])
def test_uniprot_exploration_preserves_every_page_and_coverage(
    monkeypatch, missing_page
):
    from email.message import Message
    from io import BytesIO
    from urllib.error import URLError
    from urllib.parse import parse_qs, urlencode, urlsplit

    from sabueso.tools.db import _http, uniprot

    calls = []

    class Response(BytesIO):
        status = 200

        def __init__(self, rows, link=None):
            super().__init__(json.dumps({"results": rows}).encode())
            self.headers = Message()
            self.headers["X-Total-Results"] = "2"
            self.headers["X-UniProt-Release"] = "fixture"
            if link:
                self.headers["Link"] = link

    def respond(request, timeout):
        calls.append(request.full_url)
        params = {
            key: vals[0]
            for key, vals in parse_qs(urlsplit(request.full_url).query).items()
        }
        if "cursor" in params:
            if missing_page:
                raise URLError("missing continuation fixture")
            return Response([{"primaryAccession": "P52270"}])
        params["cursor"] = "second"
        link = f'<https://rest.uniprot.org/uniprotkb/search?{urlencode(params)}>; rel="next"'
        return Response([{"primaryAccession": "Q4DV43"}], link)

    monkeypatch.setattr(_http, "_urlopen", respond)
    monkeypatch.setattr(_http, "_wait", lambda *_: 0)
    result = uniprot.explore_search("triosephosphate isomerase", 5693)
    assert len(calls) >= 2
    assert result.coverage["status"] == ("partial" if missing_page else "complete")
    assert [
        page["record"]["results"][0]["primaryAccession"]
        for page in result.section("pages")
    ] == (["Q4DV43"] if missing_page else ["Q4DV43", "P52270"])


def test_native_assignment_shares_molecular_id_and_keeps_distinct_origins(client):
    msm = pytest.importorskip("molsysmt")
    model = msm.convert(str(STRUCTURAL / "coordinates/1tcd.bcif.gz"))
    entry = rcsb.explore_entry("1TCD", client=client)
    observed_calls = list(client.requests)
    deposited = sab.get_deck(entry, uniprot_client=FixtureUniProtClient(DATA))
    native = sab.get_deck(
        model,
        uniprot_client=FixtureUniProtClient(DATA),
        entity_assignments={
            0: {
                "identifier": "uniprot:P52270",
                "source": "test preparation record",
                "record": "fixture molecular assignment",
                "locator": "entities[0]",
            }
        },
    )
    assert client.requests == observed_calls
    assert native.cards[0].id == deposited.cards[0].id
    assert native.cards[0].pinned_ref() != deposited.cards[0].pinned_ref()
    assert native.meta["entity_inventory"]["origin"] is None
    assert native.explore().overview().items()[0].open().pdb_entry() is None
    assert len(native.cards[0].pdb_entries()) == 7
    assert deposited.tile().pinned_ref() == sab.get_tile(entry).pinned_ref()
