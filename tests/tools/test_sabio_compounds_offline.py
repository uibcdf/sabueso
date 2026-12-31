"""Synthetic SABIO-RK participants. No provider compound responses in Git."""

import io
import json
import socket
from copy import deepcopy
from email.message import Message
from hashlib import sha256
from pathlib import Path
from unittest.mock import Mock
from urllib.error import HTTPError

import pytest

import sabueso as sab
from sabueso._private.smonitor.warnings import (
    EnrichmentFailedWarning,
    UnanchoredRecordsWarning,
)
from sabueso.core.deck import Deck
from sabueso.core.errors import (
    ArgumentError,
    ConnectorError,
    NotArchivedError,
    RecordNotFoundError,
    StorageError,
)
from sabueso.mappings import sabio_compounds as mapping
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import _http, pdb_ccd, rcsb, sabio_rk
from tools.sabio_rk_example import entry, write

DATA = Path("temp_data")
DESCRIPTORS = json.loads((DATA / "pdb_ccd/BTS.json").read_text())[
    "rcsb_chem_comp_descriptor"
]
INCHI = DESCRIPTORS["InChI"]
KEY = DESCRIPTORS["InChIKey"]
REF = "sabio_rk.compound:10"
PRODUCT = "sabio_rk.compound:11"
CCD = "pdb.ligand:BTS"
LINK = {"ext_name": "pubchem_compound", "ext_id": "123"}


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def block(*args, **kwargs):
        pytest.fail("Unexpected network access")

    monkeypatch.setattr(socket.socket, "connect", block)
    monkeypatch.setattr(sabio_rk._PACE, "wait", lambda: None)


def compound(**changes):
    return {
        "id": 10,
        "name": "Synthetic compound",
        "synonyms": [],
        "inchi": [INCHI],
        "inchi_key": [],
        "smiles": [],
        "external_links": [LINK],
        "date_created": "2025-01-01T00:00:00Z",
        "date_modified": "2025-11-01T00:00:00Z",
        **changes,
    }


def cited(**changes):
    return {
        "PropertyTable": {
            "Properties": [{"CID": 123, "InChI": INCHI, "InChIKey": KEY, **changes}]
        }
    }


def client(tmp_path, **changes):
    (tmp_path / "compound-10.json").write_text(json.dumps(compound(**changes)))
    return sabio_rk.FixtureSabioRKClient(tmp_path, retrieved_at="2026-01-01")


def pubchem(record):
    provider = Mock()
    provider.compound.return_value = {"retrieved_at": "2026-01-01", "record": record}
    return provider


def example(tmp_path, *, sites=False):
    row = entry()
    row["reaction"]["species"].append(
        {
            "compound": {"id": 12, "name": "Enzyme"},
            "role": "Catalyst",
            "stoch_value": "1",
        }
    )
    other = entry(2)
    other["reaction"]["species"][0]["role"] = "Inhibitor"
    for e, role, endpoint in ((row, "Substrate", "Km"), (other, "Inhibitor", "Ki")):
        params = e["kineticlaw"]["parameter"]
        params[1]["species"].update(
            species_key=f"1 | A | {role}", species_ref_type="Species"
        )
        params.append(
            {
                **deepcopy(params[1]),
                "role": "Constant",
                "name": "constant",
                "parameter_type": {"name": endpoint},
                "start_value": e["id"],
                "end_value": None,
            }
        )
    return sab.get_card(
        "P52270",
        resolver=EntityResolver(
            FixtureUniProtClient(DATA),
            rcsb_client=rcsb.FixtureRCSBClient(DATA / "rcsb_affinity"),
        ),
        sabio_rk=True,
        sabio_rk_client=write(tmp_path, row, other),
        **({"structures": ["1SUX"]} if sites else {}),
    )


@pytest.mark.parametrize(
    "bad", [0, True, None, "0", "01", "-3", "３", "10/2", str(2**63)]
)
def test_only_exact_ids_before_transport(bad):
    provider = Mock()
    with pytest.raises(ConnectorError):
        sabio_rk.get_compound(bad, client=provider, skip_digestion=True)
    provider.fetch_compound.assert_not_called()


@pytest.mark.parametrize(
    "changes",
    [
        {"id": 11},
        {"id": True},
        {"inchi": None},
        {"inchi_key": "x"},
        {"name": ""},
        {"external_links": [{"ext_name": "pubchem_compound", "ext_id": 123}]},
    ],
)
def test_malformed_or_foreign_record(tmp_path, changes):
    with pytest.raises(ConnectorError):
        sabio_rk.get_compound("10", client=client(tmp_path, **changes))


def test_native_response_and_full_descriptor_checks(tmp_path):
    response = sabio_rk.get_compound("10", client=client(tmp_path, inchi_key=[KEY]))
    assert response["query"] == {"compound_id": "10"}
    assert (
        response["sha256"]
        == sha256((tmp_path / "compound-10.json").read_bytes()).hexdigest()
    )
    assert mapping.linked_cid(response) is None
    assert mapping.map_compound_identity(response)[1:] == (KEY, None)
    response["record"]["inchi_key"].clear()
    with pytest.raises(ConnectorError):
        mapping.map_compound_identity(response)
    (tmp_path / "compound-10.json").write_bytes(b'{"id":10,"id":11}')
    with pytest.raises(ConnectorError, match="Unreadable"):
        sabio_rk.get_compound("10", client=sabio_rk.FixtureSabioRKClient(tmp_path))


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"inchi": []}, "no_standard_inchi"),
        ({"inchi": ["InChI=1/example"]}, "nonstandard_descriptors"),
        ({"inchi": [INCHI, INCHI + "/p-1"]}, "conflicting_descriptors"),
        ({"inchi_key": [KEY, "other"]}, "conflicting_descriptors"),
        ({"inchi_key": ["invalid"]}, "nonstandard_descriptors"),
        (
            {"external_links": [dict(LINK, ext_name="pubchem_substance")]},
            "no_standard_inchikey",
        ),
        ({"external_links": [dict(LINK, ext_id="123/1")]}, "invalid_pubchem_link"),
        (
            {"external_links": [LINK, dict(LINK, ext_id="321")]},
            "conflicting_pubchem_links",
        ),
    ],
)
def test_no_fallback_on_conflict_or_unrelated_ids(tmp_path, changes, reason):
    response = sabio_rk.get_compound("10", client=client(tmp_path, **changes))
    assert mapping.linked_cid(response) is None
    assert mapping.map_compound_identity(response) == (None, None, reason)


def test_native_query_and_public_cid_replay(tmp_path, monkeypatch):
    card = example(tmp_path)
    calls = []

    def wire(request, **kwargs):
        url = request.full_url if hasattr(request, "full_url") else request
        calls.append(url)
        payload = compound() if url == sabio_rk.COMPOUND_URL + "10" else cited()
        result = io.BytesIO(json.dumps(payload).encode())
        result.headers = Message()
        result.headers["Content-Type"] = "application/json"
        result.status = 200
        return result

    monkeypatch.setattr(_http, "_urlopen", wire)
    archive = sab.RetrievalArchive(tmp_path / "participants.sqlite")
    with archive.recording():
        first = sab.ligand_deck(card, ligand_refs=REF, pubchem=True)
    with archive.replaying():
        second = sab.ligand_deck(card, ligand_refs=REF, pubchem=True)
    assert first.snapshot_id() == second.snapshot_id() and len(first.cards) == 1
    assert [r["network_attempts"] for r in second.acquisition_trace["records"]] == [
        0,
        0,
    ]
    assert len(calls) == 2 and calls[0] == sabio_rk.COMPOUND_URL + "10"
    assert "/cid/123/property/" in calls[1]
    assert all("InChI=" not in u for u in calls)
    for code, error in [(404, RecordNotFoundError), (400, ConnectorError)]:

        def fail(*args, **kwargs):
            raise HTTPError(calls[0], code, "", {}, None)

        monkeypatch.setattr(_http, "_urlopen", fail)
        with pytest.raises(error):
            sabio_rk.get_compound("10")


def test_selection_and_pubchem_are_independent_and_opt_in(tmp_path):
    card = example(tmp_path)
    native, external = client(tmp_path), pubchem(cited())
    native.fetch_compound = Mock(wraps=native.fetch_compound)
    options = dict(sabio_rk_client=native, pubchem_client=external)
    assert not sab.ligand_deck(card, **options).cards
    for refs in (None, [REF, "sabio_rk.compound:12"], [REF, "sabio_rk.compound:42"]):
        with pytest.raises(ArgumentError):
            sab.ligand_deck(card, ligand_refs=refs, pubchem=True, **options)
    native.fetch_compound.assert_not_called()
    with pytest.warns(UnanchoredRecordsWarning):
        deck = sab.ligand_deck(card, ligand_refs=REF, **options)
    assert deck.meta["unanchored"][0]["reason"] == "pubchem_not_queried"
    external.compound.assert_not_called()
    assert not deck.cards
    client(tmp_path, inchi_key=[KEY])
    direct = sab.ligand_deck(card, ligand_refs=REF, pubchem=True, **options)
    external.compound.assert_not_called()
    (member,) = direct.cards
    assert member.get(inchikey=True) == KEY
    assert "SABIO-RK" in member.terms("redistribution")["restricted"]
    assert direct.meta["selection"]["rule"] == "selected_ligand_records@4"
    source = card.get("annotations.enzyme_kinetics")["source_assertion_ids"]
    for ref in source:
        card.source_assertion_store.get(ref)["asserted_value"]["id"] = 43
    with pytest.raises(ArgumentError):
        sab.ligand_deck(card, ligand_refs=REF, **options)
    assert native.fetch_compound.call_count == 2


def test_cited_structure_requires_exact_inchi_and_unique_cid(tmp_path):
    card = example(tmp_path)
    for data, reason in (
        (cited(InChI=None), "pubchem_inchi_missing"),
        (cited(InChI=INCHI + "/p-1"), "pubchem_inchi_mismatch"),
        (cited(InChIKey="bad"), "no_standard_inchikey"),
        (cited(CID=321), "pubchem_error"),
        ({"PropertyTable": {"Properties": [{}] * 2}}, "pubchem_error"),
        (RecordNotFoundError("absent"), "pubchem_not_found"),
        (ConnectorError("outage"), "pubchem_error"),
    ):
        provider = pubchem(data)
        if isinstance(data, Exception):
            provider.compound.side_effect = data
        with pytest.warns((EnrichmentFailedWarning, UnanchoredRecordsWarning)):
            deck = sab.ligand_deck(
                card,
                ligand_refs=REF,
                pubchem=True,
                sabio_rk_client=client(tmp_path),
                pubchem_client=provider,
            )
        assert not deck.cards and deck.meta["unanchored"][0]["reason"] == reason
        assert "record" not in deck.meta["unanchored"][0]
        provider.compound.assert_called_once_with("123")


def test_missing_replay_and_native_absence_remain_distinct(tmp_path):
    card = example(tmp_path)
    provider = Mock()
    provider.fetch_compound.side_effect = [
        RecordNotFoundError("absent"),
        NotArchivedError("missing replay"),
    ]
    deck = sab.ligand_deck(card, ligand_refs=[REF, PRODUCT], sabio_rk_client=provider)
    assert [s["status"] for s in deck.meta["sources"]] == ["not_found", "not_queried"]
    assert not deck.cards
    assert {
        r["ligand_ref"] for r in card.proteins.ligand_profiles(ligand_deck=deck)
    } == {REF, PRODUCT}


def test_single_cid_is_read_once_but_checked_for_each_source_record(tmp_path):
    card = example(tmp_path)
    external = pubchem(cited())
    other = compound(id=11, inchi=[INCHI + "/p-1"])
    (tmp_path / "compound-11.json").write_text(json.dumps(other))
    with pytest.warns(UnanchoredRecordsWarning):
        deck = sab.ligand_deck(
            card,
            ligand_refs=[REF, PRODUCT, REF],
            sabio_rk_client=client(tmp_path),
            pubchem=True,
            pubchem_client=external,
        )
    external.compound.assert_called_once_with("123")
    assert len(deck.cards) == 1
    (unresolved,) = deck.meta["unanchored"]
    assert (
        unresolved["ref"] == PRODUCT
        and unresolved["reason"] == "pubchem_inchi_mismatch"
    )
    assert {
        r["identity"]["status"] for r in card.proteins.ligand_profiles(ligand_deck=deck)
    } == {"anchored", "source_record"}


def test_unresolved_participant_and_unassigned_rate_stay_on_the_experiment(tmp_path):
    row = entry()
    row["reaction"]["species"][1]["compound"]["id"] = 0
    card = sab.get_card(
        "P52270",
        resolver=EntityResolver(FixtureUniProtClient(DATA)),
        sabio_rk=True,
        sabio_rk_client=write(tmp_path, row),
    )
    answer = card.proteins.ligand_profiles(output="both")
    assert (
        answer.status == "partial"
        and answer.binding["gaps"]["unidentified_participants"] == 1
    )
    (profile,) = answer.value
    assert profile["records"] == [REF]
    (substrate,) = profile["kinetic_participants"]
    assert not substrate["measurements"]
    (experiment,) = card.proteins.kinetic_participants()
    assert experiment["parameters"][0]["type"] == "kcat"
    assert experiment["reaction"]["participants"][1]["compound_id"] == 0


def test_reopened_supplement_preserves_chemical_and_kinetic_scope(tmp_path):
    card = example(tmp_path, sites=True)
    base = sab.ligand_deck(
        card, ligand_refs=CCD, ccd_client=pdb_ccd.FixtureCCDClient(DATA)
    )
    native, external = client(tmp_path), pubchem(cited())
    native.fetch_compound = Mock(wraps=native.fetch_compound)
    options = dict(
        ligand_refs=REF, pubchem=True, sabio_rk_client=native, pubchem_client=external
    )
    for other in (dict(endpoint="Ki"), dict(ligand_refs=[REF, CCD])):
        with pytest.raises(ArgumentError):
            card.enrich_ligand_deck(base, **(options | other))
    native.fetch_compound.assert_not_called()
    before = base.snapshot_id()
    joined = card.enrich_ligand_deck(base, **options)
    assert base.snapshot_id() == before and base.ids() == joined.ids()
    (member,) = joined.cards
    assert {s.name for s in member.get(inchikey=True, output="both").sources} == {
        "PubChem",
        "PDB CCD",
    }
    store = sab.KnowledgeStore(tmp_path / "profiles.sqlite")
    reopened = store.load_deck(store.save_deck(joined, "participants"))
    assert reopened.snapshot_id() == joined.snapshot_id()
    assert (
        card.enrich_ligand_deck(reopened, **options).snapshot_id()
        == reopened.snapshot_id()
    )
    native.fetch_compound.assert_called_once_with("10")
    external.compound.assert_called_once_with("123")
    answer = card.proteins.ligand_profiles(ligand_deck=reopened, output="both")
    assert answer == card.get(ligand_profiles=True, ligand_deck=joined, output="both")
    assert answer.selection_rule == "protein_ligand_profiles@2"
    (row,) = [r for r in answer.value if REF in r["records"]]
    assert set(row["records"]) == {CCD, REF} and row["binding_sites"]
    assert not row["binding_affinities"] and not row["ligand_measurements"]
    substrate, inhibitor = row["kinetic_participants"]
    assert [p["role"] for p in (substrate, inhibitor)] == ["Substrate", "Inhibitor"]
    for i, p in enumerate((substrate, inhibitor)):
        (m,) = p["measurements"]
        assert (
            m["type"] == ["Km", "Ki"][i]
            and m["value"].to("micromolar").magnitude == i + 1
        )
        assert p["conditions"]["participant_variables"][0]["type"] == "concentration"
        assert p["entry_id"] == i + 1 and p["participant_index"] == 0
    answer_refs = {
        s.name for s in answer.sources if s.capture_ref == member.pinned_ref()
    }
    assert answer_refs == {"SABIO-RK", "PubChem", "PDB CCD"}
    effects = card.get(ligand_deck=reopened, ligand_effects=True, output="both")
    assert effects.selection_rule == "protein_ligand_effects@3"
    (role,) = effects.value
    assert role["site_scope"] == "ligand_only" and role["binding_sites"]
    assert role["measurements"] == inhibitor["measurements"]
    assert not any(
        p["measurements"]
        for r in answer.value
        if PRODUCT in r["records"]
        for p in r["kinetic_participants"]
    )
    assert "SABIO-RK" in member.terms("commercial_product")["restricted"]


def test_both_providers_must_remain_intact_and_unambiguous(tmp_path):
    card = example(tmp_path)
    deck = sab.ligand_deck(
        card,
        ligand_refs=REF,
        sabio_rk_client=client(tmp_path),
        pubchem=True,
        pubchem_client=pubchem(cited()),
    )
    (member,) = deck.cards
    (link,) = [r for r in member.relationships("same_as") if r["subject_ref"] == REF]
    assert link["derivation"]["rule"] == mapping.RULE
    assert len(link["source_assertion_ids"]) == 3
    foreign = sab.ligand_deck(
        card,
        ligand_refs=REF,
        sabio_rk_client=client(tmp_path, inchi_key=["AAAAAAAAAAAAAA-BBBBBBBBSA-N"]),
    )
    conflict = Deck([member, foreign.cards[0]])
    read = card.proteins.ligand_profiles(ligand_deck=conflict, output="both")
    assert read.binding["conflicting_refs"] == [REF]
    with pytest.raises(ArgumentError):
        card.enrich_ligand_deck(Deck(conflict.cards, meta=deck.meta), ligand_refs=REF)
    for key in link["source_assertion_ids"]:
        fact = member.source_assertion_store.get(key)
        value = fact["asserted_value"]
        fact["asserted_value"] = "changed"
        rows = card.proteins.ligand_profiles(ligand_deck=deck)
        assert (
            next(r for r in rows if REF in r["records"])["identity"]["status"]
            == "source_record"
        )
        with pytest.raises(StorageError):
            member.plan_enrichment(pubchem=True)
        fact["asserted_value"] = value


def test_reading_selects_native_compound_without_pubchem_fallback(tmp_path):
    card = example(tmp_path)
    reading = sab.KnowledgeQuery("P52270", aspects=["identity"]).capture(
        card, ligand_profiles=True
    )
    assert REF not in reading.plan_ligand_deck()["records"]
    selection = dict(ligand_scope="enzyme", ligand_refs=REF)
    plan = reading.plan_ligand_deck(**selection)
    assert plan["records_by_source"] == {"SABIO-RK": 1}
    assert plan["coverage"]["subject"]["kinetic_participants"]["observations"] >= 1
    with pytest.warns(UnanchoredRecordsWarning):
        support = reading.enrich_ligand_deck(
            plan=plan, sabio_rk_client=client(tmp_path)
        )
    first = reading.with_ligand_deck(support)
    unresolved = first.plan_ligand_deck(**selection)
    assert unresolved["acquire"] is None
    assert (
        unresolved["records"][REF]["previous_attempt"]["detail"]
        == "pubchem_not_queried"
    )
    retry = first.plan_ligand_deck(**selection, retry=True)
    second = first.with_ligand_deck(
        first.enrich_ligand_deck(
            plan=retry, sabio_rk_client=client(tmp_path, inchi_key=[KEY])
        )
    )
    assert second.plan_ligand_deck(**selection)["counts"] == {"anchored": 1}
