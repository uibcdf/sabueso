"""Acceptance of deferred acquisition, exact Tile origins and native inputs."""

import json
import shutil
import socket
from collections import Counter
from copy import deepcopy
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.errors import StorageError
from sabueso.core.snapshot import parse_ref
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import rcsb

DATA = Path("temp_data").resolve()
STRUCTURAL = DATA / "rcsb_structural_context"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("The transition acceptance uses frozen originals.")

    monkeypatch.setattr(socket.socket, "connect", forbidden)


def test_list_protein_entries_then_acquire_only_the_requested_tile(
    monkeypatch, tmp_path
):
    from sabueso.tools import tile as tiles

    class Observed(rcsb.FixtureRCSBClient):
        calls = []

        def fetch_structure(self, pdb_id):
            self.calls.append(pdb_id)
            return super().fetch_structure(pdb_id)

    client = Observed(STRUCTURAL)
    direct = tiles.pdb_tile
    built = []

    def observe(entry):
        built.append(entry.accession)
        return direct(entry)

    monkeypatch.setattr(tiles, "pdb_tile", observe)
    card, _ = sab.resolve(
        "P52270",
        resolver=EntityResolver(FixtureUniProtClient(DATA), rcsb_client=client),
    )
    links = card.pdb_entries()
    assert len(links) == 7 and client.calls == built == []
    selected = next(link for link in links if link["entry_ref"] == "pdb:1TCD")
    first = sab.get_tile(selected["entry_ref"], rcsb_client=client)
    assert sab.get_tile(first).fields["resolution"] == first.fields["resolution"]
    assert client.calls == built == ["1TCD"]
    linked = card.pdb_entries(related_tiles=[first])
    assert [row["tile_ref"] for row in linked if "tile_ref" in row] == [
        first.pinned_ref()
    ]
    store = sab.KnowledgeStore(tmp_path / "captures.sqlite")
    store.save(card)
    pin = store.save_tile(first)
    r = store.relationships(subject_ref="uniprot:P52270", object_ref="pdb:1TCD")
    assert r[0]["relationship"] == selected["relationship"]
    assert store.load(pin).pinned_ref() == first.pinned_ref()
    assert store.load(card.pinned_ref()).pdb_entries() == links
    for wrong in (pin, "sabueso:tile:pdb:1TCD"):
        with pytest.raises(StorageError):
            parse_ref(wrong)


def test_source_name_and_construct_keep_separate_scopes():
    client = rcsb.FixtureRCSBClient(STRUCTURAL)
    captured = rcsb.explore_entry("1TCD", scope="deposited", client=client)
    graph, header = captured.sources
    polymer = graph["record"]["polymer_entities"][0]
    polymer["rcsb_polymer_entity"]["pdbx_description"] = "Synthetic construct label"
    polymer["uniprots"] = [
        {
            "rcsb_uniprot_container_identifiers": {"uniprot_id": "P52270"},
            "rcsb_uniprot_protein": {"name": {"value": "Synthetic reference name"}},
        }
    ]
    deck = sab.get_deck(
        rcsb.EntryResult(graph, header), uniprot_client=FixtureUniProtClient(DATA)
    )
    card = deck.cards[0]
    names = card.get("names.synonyms")
    assert {"name": "Synthetic reference name", "kind": "alternative_name"} in names[
        "value"
    ]
    assert "Synthetic construct label" not in json.dumps(names)
    assertion = next(
        card.source_assertion_store.get(ref)
        for ref in names["source_assertion_ids"]
        if card.source_assertion_store.get(ref)["source"]["name"] == "RCSB PDB"
    )
    assert assertion["source_metadata"]["record_path"] == [
        "polymer_entities",
        0,
        "uniprots",
        0,
        "rcsb_uniprot_protein",
        "name",
    ]
    polymer["rcsb_polymer_entity_container_identifiers"]["uniprot_ids"] = []
    polymer["rcsb_polymer_entity_align"] = []
    tile = sab.get_tile(rcsb.EntryResult(graph, header))
    assert tile.fields["resolution"]["value"]
    assert not any(row["predicate"] == "has_structure" for row in tile.relationships())


def test_equal_card_pins_keep_distinct_entity_occurrences_after_save(tmp_path):
    client = rcsb.FixtureRCSBClient(STRUCTURAL)
    graph, _ = rcsb.explore_entry("1TCD", scope="deposited", client=client).sources
    first = graph["record"]["polymer_entities"][0]
    second = deepcopy(first)
    key = "rcsb_polymer_entity_container_identifiers"
    first[key].update(auth_asym_ids=["A"], asym_ids=["A"])
    second[key].update(entity_id="2", auth_asym_ids=["B"], asym_ids=["B"])
    key_instance = "rcsb_polymer_entity_instance_container_identifiers"
    by_chain = {
        row[key_instance]["asym_id"]: row for row in first["polymer_entity_instances"]
    }
    first["polymer_entity_instances"] = [by_chain["A"]]
    second["polymer_entity_instances"] = [by_chain["B"]]
    graph["record"]["polymer_entities"] = [first, second]
    captured = rcsb.EntryResult(graph)
    deck = sab.get_deck(captured, uniprot_client=FixtureUniProtClient(DATA))
    assert (
        len(deck.cards) == 2
        and deck.cards[0].pinned_ref() == deck.cards[1].pinned_ref()
    )
    original = deck.explore().overview()
    first_row, second_row = original.items()
    assert first_row.member_ref != second_row.member_ref
    selected = original.select([second_row.member_ref])
    path = tmp_path / "second.json.gz"
    selected.save(path, compression="gzip")
    (row,) = sab.read_deck_exploration(path).items()
    assert row.member_ref == second_row.member_ref
    occurrence = row.context["entity_occurrence"]
    assert occurrence["entity_id"] == "2"
    assert [chain["asym_id"] for chain in occurrence["instances"]] == ["B"]


def test_failed_jsonl_replacement_preserves_the_original_deck(monkeypatch, tmp_path):
    from sabueso.tools.deck import storage

    deck = sab.get_deck(
        "1TCD",
        rcsb_client=rcsb.FixtureRCSBClient(STRUCTURAL),
        uniprot_client=FixtureUniProtClient(DATA),
    )
    original = tmp_path / "inventory.jsonl"
    deck.to_jsonl(original)
    original_bytes = original.read_bytes()
    derived = deck.filter(lambda card: card.id == deck.cards[1].id)

    def interrupted(source, destination):
        staged = type(deck).from_jsonl(source)
        assert staged.snapshot_id() == derived.snapshot_id()
        assert destination == original
        raise OSError("Simulated interruption at replacement")

    with monkeypatch.context() as patch:
        patch.setattr(storage.os, "replace", interrupted)
        with pytest.raises(OSError, match="interruption"):
            derived.to_jsonl(original)
    assert original.read_bytes() == original_bytes
    assert list(tmp_path.iterdir()) == [original]
    derived.to_jsonl(original)
    assert type(deck).from_jsonl(original).snapshot_id() == derived.snapshot_id()


def test_an_existing_deck_opens_only_the_requested_second_deposit():
    class Observed(rcsb.FixtureRCSBClient):
        calls = []

        def fetch_structure(self, pdb_id):
            self.calls.append(pdb_id)
            if pdb_id == "1SUX":
                return rcsb.FixtureRCSBClient(DATA).fetch_structure(pdb_id)
            return super().fetch_structure(pdb_id)

    client = Observed(STRUCTURAL)
    deck = sab.get_deck(
        "1TCD", rcsb_client=client, uniprot_client=FixtureUniProtClient(DATA)
    )
    before = deck.snapshot_id()
    links = deck.cards[0].pdb_entries(related_tiles=[deck.tile()])
    assert client.calls == ["1TCD"] and len(links) == 7
    link = next(row for row in links if row["entry_ref"] == "pdb:1SUX")
    other = sab.get_tile(link["entry_ref"], rcsb_client=client)
    assert other.subject_ref == "pdb:1SUX"
    assert client.calls == ["1TCD", "1SUX"]
    assert deck.snapshot_id() == before


def test_listing_partners_does_not_load_them_and_expansion_opens_one(tmp_path):
    from sabueso.core.relationship_store import make_relationship
    from sabueso.core.source_assertion_store import make_source_assertion
    from sabueso.tools.db.pdb_ccd import FixtureCCDClient

    class Observed(FixtureCCDClient):
        requests = []

        def components(self, comp_ids):
            requested = list(comp_ids)
            self.requests.extend(requested)
            return super().components(requested)

    client = Observed(DATA)
    card, _ = sab.resolve("P52270", resolver=EntityResolver(FixtureUniProtClient(DATA)))
    for ligand in ("BTS", "HEM"):
        subject = f"pdb.ligand:{ligand}"
        assertion = make_source_assertion(
            "test.ligand",
            subject,
            "Synthetic fixture",
            ligand,
            "fixture",
            subject_ref="uniprot:P52270",
        )
        card.source_assertion_store.add(assertion)
        card.relationship_store.add(
            make_relationship(
                "uniprot:P52270",
                "has_ligand_site",
                subject,
                source_assertion_ids=[assertion["id"]],
            )
        )
    partners = card.relationships("has_ligand_site")
    assert {row["object_ref"] for row in partners} == {
        "pdb.ligand:BTS",
        "pdb.ligand:HEM",
    }
    assert client.requests == []
    result = sab.expand_associations(
        card,
        "has_ligand_site",
        limit=1,
        options={"small_molecule": {"ccd_client": client, "unichem": False}},
    )
    assert client.requests == ["BTS"]
    assert len(result["deck"].cards) == 1 and result["tiles"] == []
    assert [item["candidate"] for item in result["excluded"]] == ["pdb.ligand:HEM"]
    store = sab.KnowledgeStore(tmp_path / "partners.sqlite")
    store.save(card)
    pin = store.save_deck(result["deck"], "one-partner")
    assert store.load(card.pinned_ref()).relationships("has_ligand_site") == partners
    assert store.load_deck(pin).ids() == result["deck"].ids()
    assert client.requests == ["BTS"]


def test_native_public_pdb_id_conversion_does_not_carry_a_deposit_origin(monkeypatch):
    msm = pytest.importorskip("molsysmt")
    calls = []

    def frozen_download(pdb_id, output_filename):
        assert pdb_id.upper() == "1TCD"
        calls.append(pdb_id)
        shutil.copyfile(STRUCTURAL / "coordinates/1tcd.bcif.gz", output_filename)
        return output_filename

    with monkeypatch.context() as patch:
        patch.setattr(msm.form.file_bcif_gz, "download", frozen_download)
        native = msm.convert("1TCD")
    assert len(calls) == 1
    deck = sab.get_deck(native)
    inventory = deck.meta["entity_inventory"]
    assert inventory["input"] == "molsys" and inventory["origin"] is None
    assert [row["kind"] for row in inventory["rows"]] == ["protein", "water"]
    assert [
        len(chain["observed_sequence"]) for chain in inventory["rows"][0]["instances"]
    ] == [248, 249]


def test_native_compound_comparison_respects_bond_order_provenance(tmp_path):
    from sabueso.tools.db.pubchem import FixturePubChemClient

    msm = pytest.importorskip("molsysmt")
    chem = pytest.importorskip("rdkit.Chem")
    fixtures = json.loads((DATA / "pubchem/structures.json").read_text())
    (original,) = (
        row
        for row in fixtures["lookups"]
        if row["kind"] == "smiles"
        and row["response"].get("IdentifierList", {}).get("CID") == [5978]
    )
    # An arbitrary RDKit object carries no producer evidence about the input text.
    native = msm.convert(
        chem.MolFromSmiles(original["query"]), to_form="molsysmt.MolSys"
    )

    class EquivalentFixture(FixturePubChemClient):
        def structure(self, notation, structure):
            assert notation == "smiles"
            assert (
                msm.convert(
                    msm.convert("smiles:" + original["query"], to_form="rdkit.Mol"),
                    to_form="string:smiles",
                )
                == "smiles:" + structure
            )
            return super().structure(notation, original["query"])

    client = EquivalentFixture(DATA)
    candidate = sab.get_deck(native, pubchem_client=client)
    (occurrence,) = candidate.meta["entity_inventory"]["rows"]
    resolution = occurrence["resolution"]
    assert resolution["reason"] == "bond_order_origin_unassessed"
    assert set(resolution["chemistry"]["bond_order_origins"]) == {"unassessed"}
    assert resolution["candidate"]["structure_match"]["cids"] == ["5978"]
    assert resolution["chemical_comparison"]["status"] == "equal"
    assert "aromatic" in resolution["chemistry"]["covalent_multiplicity"]
    assert ":local:" in candidate.cards[0].id
    saved = tmp_path / "native.jsonl"
    candidate.to_jsonl(saved)
    reopened = type(candidate).from_jsonl(saved)
    assert reopened.meta["entity_inventory"]["rows"][0] == occurrence
    pin = resolution["candidate_card_ref"]
    reference = reopened.candidate_card(pin)
    assert reference.pinned_ref() == pin and ":local:" in reopened.cards[0].id
    for ref in resolution["chemical_comparison"]["source_assertions"]:
        assert reference.source_assertion_store.get(ref.split("#", 1)[1])
    store = sab.KnowledgeStore(tmp_path / "candidate.sqlite")
    deck_ref = store.save_deck(reopened, "native")
    assert store.load_deck(deck_ref).candidate_card(pin).pinned_ref() == pin
    reopened.meta["candidate_cards"].clear()
    with pytest.raises(StorageError, match="candidate Cards"):
        reopened.to_jsonl(saved)
    assert type(candidate).from_jsonl(saved).candidate_card(pin).pinned_ref() == pin

    sdf = tmp_path / "pubchem-5978.sdf"
    with chem.SDWriter(str(sdf)) as writer:
        writer.write(chem.MolFromSmiles(original["query"]))
    declared = msm.convert(str(sdf), stereo_engine="rdkit")
    verified = sab.get_deck(declared, pubchem_client=client)
    (row,) = verified.meta["entity_inventory"]["rows"]
    result = row["resolution"]
    assert set(result["chemistry"]["bond_order_origins"]) == {"explicit"}
    assert result["reason"] == "verified_source_chemical_representation"
    assert result["status"] == "resolved"
    assert result["chemical_comparison"] == resolution["chemical_comparison"]
    assert verified.cards[0].pinned_ref() == pin
    assert verified.meta["entity_inventory"]["origin"] is None

    supported = sab.get_deck(
        native,
        pubchem_client=client,
        entity_assignments={
            0: {
                "identifier": "pubchem:5978",
                "source": "PubChem",
                "record": "5978",
                "locator": "Original structure lookup used to prepare this input",
            }
        },
    )
    assert supported.cards[0].id == resolution["candidate_card_ref"].split("@")[0]
    assert supported.meta["entity_inventory"]["origin"] is None

    class AmbiguousFixture(EquivalentFixture):
        def structure(self, notation, structure):
            same_capture = super().structure(notation, structure)
            return {**same_capture, "cids": ["5978", "3717450"]}

    unresolved = sab.get_deck(declared, pubchem_client=AmbiguousFixture(DATA))
    report = unresolved.meta["entity_inventory"]["rows"][0]["resolution"]
    assert report["candidate"]["candidates"] == ["pubchem:5978", "pubchem:3717450"]
    assert ":local:" in unresolved.cards[0].id


def test_native_ligand_queries_keep_stereo_and_require_bond_completeness():
    from sabueso.tools.db.pubchem import FixturePubChemClient

    msm = pytest.importorskip("molsysmt")
    chem = pytest.importorskip("rdkit.Chem")
    queries = []

    class Observed(FixturePubChemClient):
        def structure(self, notation, structure):
            queries.append((notation, structure))
            return super().structure(notation, structure)

    client = Observed(DATA)
    for smiles in ("C[C@@H](O)C(=O)O", "C[C@H](O)C(=O)O", "CC(O)C(=O)O"):
        native = msm.convert("smiles:" + smiles, to_form="molsysmt.MolSys")
        deck = sab.get_deck(native, pubchem_client=client)
        assert ":local:" in deck.cards[0].id
    assert [notation for notation, _ in queries] == ["smiles"] * 3
    keys = {chem.MolToInchiKey(chem.MolFromSmiles(query)) for _, query in queries}
    assert len(keys) == 3
    assert {key.split("-")[0] for key in keys} == {"JVTAAEKCZFNVCJ"}

    msm.set(native, element="bond", selection=[0], bond_order=None)
    incomplete = sab.get_deck(native, pubchem_client=client)
    (row,) = incomplete.meta["entity_inventory"]["rows"]
    assert row["resolution"]["reason"] == "insufficient_chemical_state"
    assert row["resolution"]["chemistry"]["bond_orders"][0] is None
    assert len(queries) == 3


def test_caffeine_retains_the_declared_order_and_origin_on_each_bond():
    msm = pytest.importorskip("molsysmt")
    chem = pytest.importorskip("rdkit.Chem")
    path = msm.systems["caffeine"]["caffeine.sdf"]
    original = chem.SDMolSupplier(path, sanitize=False, removeHs=False)[0]
    expected = {
        tuple(sorted((bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()))): (
            bond.GetBondTypeAsDouble(),
            "explicit",
        )
        for bond in original.GetBonds()
    }
    (occurrence,) = sab.get_deck(msm.convert(path)).meta["entity_inventory"]["rows"]
    chemistry = occurrence["resolution"]["chemistry"]
    observed = {
        tuple(sorted(pair)): (order, origin)
        for pair, order, origin in zip(
            chemistry["bonded_atom_pairs"],
            chemistry["bond_orders"],
            chemistry["bond_order_origins"],
            strict=True,
        )
    }
    assert observed == expected
    assert Counter(order for order, _ in observed.values()) == {1: 21, 2: 4}
