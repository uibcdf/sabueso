"""RCSB entry/component annotations are distinct from assay and site claims."""

import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import pytest

import sabueso as sab
from sabueso._private.smonitor.warnings import EnrichmentFailedWarning
from sabueso.core.deck import Deck
from sabueso.core.knowledge_store import KnowledgeStore
from sabueso.core.migration import SCHEMA_CHANGES
from sabueso.core.tile import Tile
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import bindingdb, pdb_ccd, rcsb, unichem
from sabueso.tools.db._archive import RetrievalArchive

DATA = Path("temp_data")
GRAPH = DATA / "rcsb_affinity"
CONTEXT = DATA / "rcsb_structural_context"
KEY = "deposited_ligand_measurements"
FIELD = "rcsb_binding_affinity"
FLAGS = {KEY: True, "output": "both"}


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected connection for a deposited measurement")

    monkeypatch.setattr("socket.socket.connect", forbidden)


def entry(name="1SUX"):
    return json.loads((GRAPH / "rcsb" / f"{name}.json").read_bytes())


class Captured(rcsb.FixtureRCSBClient):
    """Use the public 1.4 header and coordinates with the new 1.4 projection."""

    def __init__(self, record=None):
        super().__init__(CONTEXT)
        self.record = record

    def fetch_structure(self, pdb_id):
        if self.record is not None:
            return self.record, "fixture"
        return rcsb.FixtureRCSBClient(GRAPH).fetch_structure(pdb_id)


def resolver(client=None):
    return EntityResolver(FixtureUniProtClient(DATA), rcsb_client=client or Captured())


def protein(record=None, **options):
    return sab.get_card(
        "P52270", structures=["1SUX"], resolver=resolver(Captured(record)), **options
    )


def test_real_component_and_contacts_share_one_entry_and_no_assay_assignment(tmp_path):
    card = sab.get_card("P52270", structures=["1SUX", "1TCD"], resolver=resolver())
    answer = card.get(**FLAGS)
    assert answer.status == "known" and answer.selection_rule == KEY + "@1"
    assert answer.explain()["coverage_by_state"] == {
        "known": ["pdb:1SUX"],
        "not_stated": ["pdb:1TCD"],
    }
    assert [(s.record_id, s.item_indices) for s in answer.sources] == [
        ("1SUX", (0,)),
        ("1TCD", ()),
    ]
    assert answer.sources[0].revision == [1, 4, "2023-08-23"]
    assert answer.sources[0].locator == [FIELD]
    (row,) = answer.value
    assert row["source_assertion_ids"] == [answer.sources[0].assertion_id]
    original = card.source_assertion_store.get(answer.sources[0].assertion_id)[
        "asserted_value"
    ]
    assert original[FIELD] == entry()[FIELD]
    assert row["structure_ref"] == "pdb:1SUX"
    assert row["provider"] == "BindingDB"
    assert row["link"] == entry()[FIELD][0]["link"]
    assert row["measurement_scope"] == "entry_component"
    assert row["reference_sequence_identity"] == 100
    assert row["source_index"] == 0
    assert row["ligand_ref"] == "pdb.ligand:BTS"
    assert row["endpoint"] == "IC50" and row["relation"] is None
    assert row["quantity"].to("micromolar").magnitude == pytest.approx(33)
    assert row["contact_status"] == "reported"
    (site,) = row["contact_instances"]
    assert site["asym_id"] == "J"
    assert [(c["chain"], c["position"]) for c in site["contacts"]] == [
        ("A", 71),
        ("A", 75),
        ("B", 102),
    ]
    assert site["contacts"][0]["min_distance"].to("angstrom").magnitude > 0
    assert card.proteins.deposited_ligand_measurements() == answer.value
    assert Deck([card]).proteins.deposited_ligand_measurements() == [answer.value]
    assert card.get(ligand_measurements=True) is None
    assert not card.get(binding_affinities=True)
    assert not card.get(inhibitors=True)
    assert not card.relationships("has_bioactivity")
    assert not any(r["ligand_measurements"] for r in card.get(binding_sites=True))
    store = KnowledgeStore(tmp_path / "evidence.db")
    store.save(card)
    site["contacts"].clear()
    assert store.load(card.pinned_ref()).get(**FLAGS) == card.get(**FLAGS)
    assert len(card.get(**FLAGS).value[0]["contact_instances"][0]["contacts"]) == 3


def test_direct_and_entry_tile_share_scope_not_copy_or_target(tmp_path):
    pytest.importorskip("molsysmt")
    tile = sab.get_tile("1SUX", rcsb_client=Captured())
    answer = tile.get(**FLAGS)
    assert answer.status == "known"
    assert answer.sources[0].capture_ref == tile.pinned_ref()
    assert answer.sources[0].revision == [1, 4, "2023-08-23"]
    row = answer.value[0]
    assert (
        row["contact_instances"] == protein().get(**FLAGS).value[0]["contact_instances"]
    )
    store = KnowledgeStore(tmp_path / "tiles.db")
    store.save_tile(tile)
    assert store.load_tile(tile.pinned_ref()).get(**FLAGS) == answer
    assert (
        sab.get_tile("1TCD", rcsb_client=Captured()).get(**FLAGS).status == "not_stated"
    )
    results = sab.get("1SUX", selection=[1, 0, 1, 9], rcsb_client=Captured(), **FLAGS)
    assert [r.status for r in results] == ["known"] * 3 + ["not_applicable"]
    assert all(
        r.value == answer.value and r.sources == answer.sources for r in results[:3]
    )
    (bare,) = sab.get("P52270", **FLAGS)
    assert (
        bare.status == "not_queried"
        and bare.reason == "explicit_pdb_entry_context_required"
    )
    assert sab.describe_property(KEY, card_type="protein")["direct_sources"] == [
        "RCSB PDB"
    ]


def test_entry_deck_reopens_both_protein_and_deposit_scope(tmp_path):
    deck = sab.get_deck(
        "1SUX",
        rcsb_client=Captured(),
        ccd_client=pdb_ccd.FixtureCCDClient(DATA),
        uniprot_client=FixtureUniProtClient(DATA),
    )
    path = tmp_path / "entry.jsonl"
    deck.to_jsonl(path)
    saved = Deck.from_jsonl(path)
    answers = saved.proteins.deposited_ligand_measurements(output="both")
    assert answers == deck.proteins.deposited_ligand_measurements(output="both")
    (answer,) = answers
    assert answer.status == "known"
    assert answer.value[0]["contact_instances"][0]["asym_id"] == "J"
    assert saved.tile().get(**FLAGS) == deck.tile().get(**FLAGS)


def test_legacy_absent_unavailable_and_pruning_are_distinct():
    base = sab.get_card("P52270", resolver=resolver())
    assert base.get(**FLAGS).status == "not_queried"
    legacy = sab.get_card(
        "P52270",
        structures=["1SUX"],
        resolver=resolver(rcsb.FixtureRCSBClient(CONTEXT)),
    )
    assert legacy.get(**FLAGS).status == "not_queried"
    assert not legacy.get(**FLAGS).sources
    assert (
        sab.get_tile("1SUX", rcsb_client=rcsb.FixtureRCSBClient(CONTEXT))
        .get(**FLAGS)
        .status
        == "not_queried"
    )
    assert any(
        r["path"].endswith("." + FIELD) and r["explicit_only"]
        for r in SCHEMA_CHANGES["0.3.15"]
    )
    added = base.enrich(structures=["1SUX"], rcsb_client=Captured())
    assert added.get(**FLAGS).status == "known"
    assert added.prune(structures=["1SUX"]).get(**FLAGS).status == "not_queried"
    assert base.get(**FLAGS).status == "not_queried"
    failed = rcsb.FixtureRCSBClient(GRAPH, failing={"1TCD"})
    for ids, status in [(["1TCD"], "unavailable"), (["1SUX", "1TCD"], "partial")]:
        with pytest.warns(EnrichmentFailedWarning):
            result = sab.get_card(
                "P52270", structures=ids, resolver=resolver(failed)
            ).get(**FLAGS)
        assert result.status == status
    with pytest.warns(EnrichmentFailedWarning):
        assert protein(entry("1TCD")).get(**FLAGS).status == "unavailable"


def test_checked_empty_entry_and_missing_capture_do_not_establish_absence():
    failed = rcsb.FixtureRCSBClient(GRAPH, failing={"1SUX"})
    with pytest.warns(EnrichmentFailedWarning):
        card = sab.get_card(
            "P52270", structures=["1TCD", "1SUX"], resolver=resolver(failed)
        )
    answer = card.get(**FLAGS)
    assert answer.status == "partial" and answer.value is None
    assert answer.explain()["coverage_by_state"] == {
        "not_stated": ["pdb:1TCD"],
        "unavailable": ["pdb:1SUX"],
    }
    assert [s.record_id for s in answer.sources] == ["1TCD"]


def test_component_cannot_borrow_contacts_from_another_deposit():
    class Crossed(Captured):
        def fetch_structure(self, pdb_id):
            record, time = super().fetch_structure(pdb_id)
            if pdb_id == "1TCD":
                # A synthetic unverified BTS on a different entry of this protein.
                record[FIELD] = entry()[FIELD]
            return record, time

    card = sab.get_card(
        "P52270", structures=["1TCD", "1SUX"], resolver=resolver(Crossed())
    )
    answer = card.get(**FLAGS)
    assert answer.status == "partial"
    rows = {row["structure_ref"]: row for row in answer.value}
    assert len(rows["pdb:1SUX"]["contact_instances"]) == 1
    assert rows["pdb:1TCD"]["contact_instances"] == []
    assert rows["pdb:1TCD"]["contact_status"] == "unverified_component"
    profiles = card.proteins.ligand_profiles(output="both")
    assert profiles.binding["gaps"]["unverified_components"] == [("pdb:1TCD", 0)]
    assert profiles.status == "partial"
    relays = [d for r in profiles.value for d in r["deposited_ligand_measurements"]]
    assert relays == [rows["pdb:1SUX"]]
    (flat,) = sab.ligand_profile_table(profiles, category="deposit")
    assert flat["structure_ref"] == "pdb:1SUX" and flat["reading_status"] == "partial"
    assert all(s.record_id != "1TCD" for s in profiles.sources if s.item_indices)
    for source in answer.sources:
        (index,) = source.item_indices
        assert answer.value[index]["structure_ref"] == "pdb:" + source.record_id


@pytest.mark.parametrize(
    "raw,status",
    [
        (None, "not_stated"),
        ([], "not_stated"),
        ({}, "unavailable"),
        ([None], "unavailable"),
    ],
)
def test_explicit_negative_and_unsupported_shapes(raw, status):
    result = protein({**entry(), FIELD: raw}).get(**FLAGS)
    assert result.status == status
    assert result.value == ([] if status == "not_stated" else None)
    assert result.sources[0].record_id == "1SUX"


@pytest.mark.parametrize(
    "change",
    [
        {"type": "Kd", "unit": "nm"},
        {"value": True},
        {"value": -10},
        {"value": None},
        {"symbol": []},
        {"unit": "kcal/mol"},
        {"comp_id": ""},
        {"comp_id": "bts"},
        {"reference_sequence_identity": True},
        {"provenance_code": None},
        {"link": None},
    ],
)
def test_partial_bad_row_is_reported_and_never_normalized(change):
    record = entry()
    record[FIELD].insert(0, {**record[FIELD][0], **change})
    answer = protein(record).get(**FLAGS)
    assert answer.status == "partial" and answer.coverage[0]["unsupported_indices"] == [
        0
    ]
    assert [row["source_index"] for row in answer.value] == [1]
    assert answer.sources[0].item_indices == (0,)


@pytest.mark.parametrize(
    "endpoint,symbol,value,unit,target",
    [
        ("Kd", "<", 5, "uM", "micromolar"),
        ("Ki", "~", 9, "nM", "nanomolar"),
        ("Ka", ">", 123, "M-1", "1/molar"),
        ("&Delta;H", None, -4, "kcal/mol", "kcal/mol"),
        ("EC50", "=", 10, "mM", "millimolar"),
    ],
)
def test_native_symbols_and_dimensions(endpoint, symbol, value, unit, target):
    record = entry()
    record[FIELD][0].update(type=endpoint, symbol=symbol, value=value, unit=unit)
    (row,) = protein(record).get(**FLAGS).value
    assert row["quantity"].to(target).magnitude == pytest.approx(value)
    assert row["endpoint"] == endpoint and row["relation"] == symbol


def test_duplicates_and_instances_do_not_multiply_rows_or_merge_across_components():
    record = entry()
    original = record[FIELD][0]
    record[FIELD].extend([deepcopy(original), {**original, "comp_id": "ZZZ"}])
    for instance in record["polymer_entities"][0]["polymer_entity_instances"]:
        neighbors = instance["rcsb_ligand_neighbors"]
        neighbors.extend(
            [
                {**n, "ligand_asym_id": "ZZ"}
                for n in neighbors
                if n["ligand_comp_id"] == "BTS"
            ]
        )
    card = protein(record)
    original["value"] = 42
    answer = card.get(**FLAGS)
    assert answer.status == "partial"
    assert [r["source_index"] for r in answer.value] == [0, 1, 2]
    for row in answer.value[:2]:
        assert [s["asym_id"] for s in row["contact_instances"]] == ["J", "ZZ"]
        assert row["quantity"].to("nM").magnitude == 33000
    assert answer.value[2]["contact_instances"] == []
    assert answer.value[2]["contact_status"] == "unverified_component"


def test_unqueried_contacts_do_not_negate_measurement():
    record = entry()
    for i in record["polymer_entities"][0]["polymer_entity_instances"]:
        del i["rcsb_ligand_neighbors"]
    answer = protein(record).get(**FLAGS)
    assert answer.status == "partial"
    assert answer.value[0]["contact_status"] == "not_queried"
    assert answer.value[0]["quantity"].magnitude == 33000


def test_original_and_relays_have_distinct_scopes_and_terms():
    card = protein(
        bindingdb={},
        bindingdb_client=bindingdb.FixtureBindingDBClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
    )
    assert len(card.get(ligand_measurements=True)) == 17
    assert len(card.get(**FLAGS).value) == 1
    assert not card.get(binding_affinities=True)
    assert all(
        site["effect_status"] == "not_curated" for site in card.get(site_effects=True)
    )
    direct = card.terms("redistribution")["sources"]["BindingDB"]
    assert "share_alike" in direct["obligations"]
    assert "CC BY 4.0" in direct["attribution_text"]
    report = protein().terms("redistribution")
    assert "BindingDB" not in report["sources"]
    assert report["sources"]["RCSB PDB"]["licence"] == "CC0-1.0"


def test_provider_is_an_attribution_not_an_independent_request():
    record = entry()
    record[FIELD][0]["provenance_code"] = "PDBBind"
    result = protein(record).get(**FLAGS)
    assert result.value[0]["provider"] == "PDBBind"
    assert [s.name for s in result.sources] == ["RCSB PDB"]


def test_changed_assertion_and_tile_do_not_support_a_value():
    card = protein()
    key = card.get(**FLAGS).sources[0].assertion_id
    card.source_assertion_store.get(key)["asserted_value"][FIELD][0]["value"] = 1
    assert card.get(**FLAGS).status == "unavailable"
    tile = sab.get_tile("1SUX", rcsb_client=Captured()).to_dict()
    tile.pop("pin")
    tile["source_records"][0]["record"][FIELD][0]["value"] = 1
    assert Tile(tile).get(**FLAGS).status == "unavailable"


@pytest.mark.parametrize(
    "query", [rcsb.STRUCTURE_QUERY, rcsb.BATCH_QUERY, rcsb.PARTIAL_QUERY]
)
def test_old_and_new_archive_requests_remain_distinct(tmp_path, query):
    archive = RetrievalArchive(tmp_path / "origin.sqlite")
    assert query.count(FIELD) == 1
    client = rcsb.OnlineRCSBClient()
    old = query.replace(rcsb._AFFINITY_FIELDS, "")
    if query == rcsb.STRUCTURE_QUERY:
        # The exact single-entry document from Sabueso 28a4d938.
        assert (
            sha256(old.encode()).hexdigest()
            == "86d92adf620ee350034c73557b42458d082a1ec653d2ea888d0df5a63798ee88"
        )
    variables = {"ids": ["1SUX"]} if query == rcsb.BATCH_QUERY else {"id": "1SUX"}

    def keep(fields, payload):
        return archive.record(
            "POST",
            rcsb.RCSB_GRAPHQL,
            json.dumps({"query": fields, "variables": variables}).encode(),
            200,
            {},
            json.dumps(payload).encode(),
            source="RCSB PDB",
        )

    previous = keep(old, {"old": True})
    with archive.replaying():
        assert client._post(query, "1SUX", variables) == {"old": True}
    keep(query, {"current": True})
    with archive.replaying():
        assert client._post(query, "1SUX", variables) == {"current": True}
    with archive.replaying(of={"records": [previous]}):
        assert client._post(query, "1SUX", variables) == {"old": True}
