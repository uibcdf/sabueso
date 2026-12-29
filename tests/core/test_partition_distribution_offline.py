"""Native octanol/water observations, source-bound identity and optional filters."""

import io
import json
import socket
from collections import Counter
from email.message import Message
from pathlib import Path
from urllib.parse import parse_qs

import ackredit
import pytest
import pyunitwizard as puw

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, ConnectorError
from sabueso.mappings import partition_distribution as table
from sabueso.tools.db import _http, bigsoldb, pubchem
from sabueso.tools.db import partition_distribution as pd

DATA = Path("temp_data/partition_distribution")
CSV = DATA / table.FILENAME
IBUPROFEN = "CC(C)CC1=CC=C(C=C1)C(C)C(=O)O"
SMILES = "smiles:CC(C)Cc1ccc(C(C)C(=O)O)cc1"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args):
        pytest.fail("Attempted a network connection.")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    with ackredit.session("Octanol/water property tests"):
        yield


@pytest.fixture
def pc():
    return pubchem.FixturePubChemClient(DATA, retrieved_at="2026-12-28")


@pytest.fixture
def client(pc):
    return pd.SnapshotPartitionClient(CSV, pubchem_client=pc, retrieved_at="2026-12-28")


@pytest.fixture
def card(pc):
    return sab.get_card("pubchem:3672", pubchem_client=pc, unichem=False)


def test_native_smiles_multiplicity_supports_the_same_reading(
    card, pc, client, tmp_path
):
    msm = pytest.importorskip("molsysmt")
    model = msm.convert(SMILES)
    field = msm.physchem.get_chemical_readiness(model)["fields"][
        "covalent_multiplicity"
    ]
    if "basis" not in field:
        (answer,) = sab.get(model, pubchem_client=pc, pubchem_cid=True, output="both")
        assert answer.reason == "insufficient_chemical_state"
        return
    expected = card.get(pka=True, partition_client=client, output="both")
    deck = sab.get_deck(model, pubchem_client=pc)
    # CID and SMILES lookups reach the same identity by distinct recorded routes.
    assert deck.cards[0].id == card.id
    pin = deck.cards[0].pinned_ref()
    saved = tmp_path / "smiles.jsonl"
    deck.to_jsonl(saved)
    deck = Deck.from_jsonl(saved)
    assert deck.cards[0].pinned_ref() == pin
    inventory = deck.meta["entity_inventory"]["rows"][0]["resolution"]
    assert inventory["status"] == "resolved"
    state = inventory["chemistry"]
    assert state["bond_evidence_rule"] == "native_bond_evidence@1"
    assert state["bond_evidence"] == "covalent_multiplicity"
    assert state["readiness_rule_version"] == 2
    assert state["bond_indices"] == state["covalent_multiplicity_indices"]
    assert state["bond_orders"].count(None) == 6
    assert state["covalent_multiplicity_origins"] == ["explicit"] * 15
    assert Counter(state["covalent_multiplicity_basis"]) == {
        "smiles_default": 8,
        "smiles_explicit": 1,
        "smiles_aromatic": 6,
    }
    opts = dict(selection=[0, 0], pka=True, partition_client=client, output="both")
    for results in (
        sab.get(model, pubchem_client=pc, **opts),
        card.get(molecular_system=model, **opts),
        deck.get(molecular_system=model, **opts),
    ):
        assert len(results) == 2
        for answer in results:
            assert answer.value == expected.value and answer.sources == expected.sources
            assert answer.binding["chemistry"] == state
    assert sab.find_molecules(model, card) == [0]


def test_perceived_aromaticity_and_unattributed_rdkit_remain_candidates(card, pc):
    msm = pytest.importorskip("molsysmt")
    chem = pytest.importorskip("rdkit.Chem")
    for source, origin in [
        ("smiles:" + IBUPROFEN, "inferred"),
        (chem.MolFromSmiles(SMILES.removeprefix("smiles:")), "unassessed"),
    ]:
        model = msm.convert(source, to_form="molsysmt.MolSys")
        (a,) = sab.get(model, pubchem_client=pc, pubchem_cid=True, output="both")
        assert a.status == "unassigned" and a.reason == "insufficient_chemical_state"
        assert not a.value and not a.sources
        deck = sab.get_deck(model, pubchem_client=pc)
        resolution = deck.meta["entity_inventory"]["rows"][0]["resolution"]
        assert (
            resolution["status"] == "local"
            and resolution["chemical_comparison"]["status"] == "equal"
        )
        state = resolution["chemistry"]
        assert state["bond_evidence"] is None
        if state["readiness_rule_version"] == 2:
            assert origin in state["covalent_multiplicity_origins"]
            if origin == "inferred":
                assert resolution["reason"] == "covalent_multiplicity_inferred"
        assert deck.candidate_card(resolution["candidate_card_ref"]).id == card.id
        assert sab.find_molecules(model, card, output="both").status == "unresolved"


def test_smiles_evidence_needs_each_incident_bond_in_order(pc, monkeypatch):
    msm = pytest.importorskip("molsysmt")
    model = msm.convert(SMILES)
    original = msm.physchem.get_chemical_readiness
    for gap in ("version", "indices", "origin", "basis", "order"):

        def incomplete(*args, **kwargs):
            report = original(*args, **kwargs)
            field = report["fields"]["covalent_multiplicity"]
            if gap == "version":
                report.pop("rule_version", None)
            elif gap == "indices":
                field["indices"] = field["indices"][::-1]
            elif gap == "origin":
                field["origin"][0] = "unassessed"
            elif gap == "order":
                report["fields"]["bond_order"]["origin"][0] = "unassessed"
            else:
                field.pop("basis", None)
            return report

        monkeypatch.setattr(msm.physchem, "get_chemical_readiness", incomplete)
        (answer,) = sab.get(model, pubchem_client=pc, pubchem_cid=True, output="both")
        assert answer.reason == "insufficient_chemical_state"


def test_native_rows_own_their_endpoints_and_their_literal_references(client):
    record = pd.get_records(client=client)
    assert record["release_sha256"] == table.SHA256 and not record["truncated"]
    rows = record["record"]
    assert len(rows) == 297 and len({r["SMILES"] for r in rows}) == 112
    assert rows[50]["ref logD"] == "1,13.26"
    assert rows[0]["pH"] == rows[0]["logD"] == "7.40"
    assert rows[29]["pKa"] == "4.91" and rows[29]["ref pKa"] == "1,6,16"
    fact = table.map_reading(record, 30, "logD")
    assert fact["source_metadata"]["original"] == rows[29]
    assert fact["subject_ref"] == f"doi:{table.DOI}/row/30"
    assert fact["asserted_value"]["method"] is None
    assert fact["asserted_value"]["value"] == {"value": 1.44, "unit": "dimensionless"}
    (observed,) = record["acquisition_trace"]["records"]
    assert observed["count"] == 297 and observed["network_attempts"] == 0
    assert observed["response_identity"]["hash"] == "sha256:" + table.SHA256
    refs = ackredit.Attribution.from_dict(observed["provider"]["attribution"]).report(
        format="text"
    )
    assert "Critical Assessment" in refs and "Experimental n-octanol" in refs


def test_card_conditions_keep_both_observations_and_independent_partition_values(
    card, client
):
    before = card.to_dict()
    query = card.query(partition_client=client)
    result = query.get(
        logd=True, partition_coefficients=True, logp=True, ph=7.40, output="both"
    )
    d, p = result["logd"], result["partition_coefficients"]
    assert d.status == p.status == "known"
    assert d.coverage[0]["candidate_rows"] == [30, 139, 140, 141]
    assert not d.coverage[0]["unchecked_rows"]
    assert d.coverage[0]["selection"]["selected_rows"] == 2
    assert d.coverage[0]["selection"]["missing_ph_rows"] == 0
    assert d.coverage[0]["source_rows"][0]["original"]["ref pKa"] == "1,6,16"
    assert len(d.coverage[0]["source_rows"]) == 4
    assert "selection" not in p.coverage[0]
    assert [
        (
            r["row"],
            puw.get_value(r["value"], to_unit="dimensionless"),
            r["method"],
            r["reference_codes"],
        )
        for r in d.value
    ] == [(30, 1.44, None, "1"), (141, 1.07, "Shake flask", "2")]
    assert all(
        r["reported_ph"] == "7.40" and puw.get_value(r["ph"]) == 7.4 for r in d.value
    )
    assert all(
        r[k] is None for r in d.value for k in ("form", "temperature", "uncertainty")
    )
    assert [s.locator for s in d.sources] == [
        [table.FILENAME, n, "logD"] for n in (30, 141)
    ]
    assert [s.item_indices for s in d.sources] == [(0,), (1,)]
    assert d.sources == query.small_molecules.logd(
        ph=puw.quantity(7.4, "dimensionless"), output="source"
    )
    assert len(p.value) == len({s.assertion_id for s in p.sources}) == 8
    assert [
        (r["endpoint"], r["species"], r["reported_value"], r["reference_codes"])
        for r in p.value[:2]
    ] == [("logPN", "neutral", "4.13", "1,16"), ("logPI", "ionized", "-0.41", "1,16")]
    assert all("ph" not in r for r in p.value)
    assert p.value == query.small_molecules.partition_coefficients()
    assert result["logp"].value == card.get(logp=True)
    assert [r["row"] for r in query.small_molecules.logd(ph=(2, 4.5))] == [139, 140]
    assert len(query.small_molecules.logd()) == 4
    empty = query.get(logd=True, ph=7.41, output="both")
    assert (
        empty.status == "not_stated"
        and empty.value == []
        and empty.reason == "no_matching_conditions"
    )
    assert card.to_dict() == before


def test_deck_shares_one_release_and_only_asks_for_matching_source_strings(card, pc):
    calls = []

    class Count(pubchem.FixturePubChemClient):
        def structure(self, notation, structure):
            calls.append(structure)
            return super().structure(notation, structure)

    class Snapshot(pd.SnapshotPartitionClient):
        def fetch_release(self):
            calls.append("release")
            return super().fetch_release()

    other = sab.get_card("pubchem:243", pubchem_client=pc, unichem=False)
    q = Deck([card, other, card]).query(
        partition_client=Snapshot(CSV, pubchem_client=Count(DATA))
    )
    a, b, c = q.small_molecules.logd(ph=7.4, output="both")
    assert a.value == c.value and a.sources == c.sources
    assert [(r["row"], r["reported_value"]) for r in b.value] == [(242, "-1.21")]
    assert b.binding["partition_identity"]["checks"][0]["record"]["cids"] == ["243"]
    a.value.clear()
    assert len(c.value) == 2 and len(q.get(logd=True)[0]) == 4
    assert [len(rows) for rows in q.small_molecules.partition_coefficients()] == [
        8,
        10,
        8,
    ]
    first, second, third = q.small_molecules.pka(output="both")
    assert first.value == third.value and first.sources == third.sources
    assert [r["row"] for r in second.value] == [239, 240, 241, 242, 243]
    assert {r["reported_value"] for r in second.value} == {"4.2"}
    assert len(second.coverage[0]["reporting"]["groups"]) == 1
    assert calls == ["release", IBUPROFEN, "C1=CC=C(C=C1)C(=O)O"]


def test_pka_is_independent_of_logd_and_partition_conditions(card, client):
    original = card.to_dict()
    q = card.query(partition_client=client)
    result = q.get(
        pka=True, logd=True, partition_coefficients=True, ph=7.4, output="both"
    )
    answer = result["pka"]
    assert answer.status == "known" and answer.value == q.small_molecules.pka()
    assert answer.sources == card.small_molecules.pka(
        partition_client=client, output="source"
    )
    assert len(result["logd"].value) == 2
    assert "selection" not in answer.coverage[0]
    assert [r["row"] for r in answer.value] == [30, 139, 140, 141]
    assert [
        puw.get_value(r["value"], to_unit="dimensionless") for r in answer.value
    ] == [4.91, 5.2, 5.2, 5.2]
    assert all(
        r["type"] == "Acid" and r["reference_codes"] == "1,6,16" for r in answer.value
    )
    for r in answer.value:
        assert r["endpoint"] == "pKa" and not {
            "phases",
            "ph",
            "reported_ph",
        }.intersection(r)
        for k in (
            "species",
            "step",
            "site",
            "method",
            "solvent",
            "ionic_strength",
            "temperature",
            "uncertainty",
            "form",
            "relation",
        ):
            assert r[k] is None
    assert len({s.assertion_id for s in answer.sources}) == 4
    assert {s.assertion_id for s in answer.sources}.isdisjoint(
        s.assertion_id
        for k in ("logd", "partition_coefficients")
        for s in result[k].sources
    )
    for i, s in enumerate(answer.sources):
        assert s.locator == [table.FILENAME, answer.value[i]["row"], "pKa"]
        assert s.item_indices == (i,) and table.SHA256 in s.capture_ref
    report = answer.coverage[0]["reporting"]
    assert report["rule"] == "partition_pka_reporting@1"
    assert [g["item_indices"] for g in report["groups"]] == [[0], [1, 2, 3]]
    assert report["groups"][1]["rows"] == [139, 140, 141]
    assert "4.91, 5.2" in answer.explain()["summary"]
    assert "Repeated" in answer.explain()["summary"]
    assert q.get(logd=True, pka=True, ph=12, output="both")["pka"] == answer
    report["groups"].clear()
    assert len(q.get(pka=True, output="both").coverage[0]["reporting"]["groups"]) == 2
    assert card.to_dict() == original


def test_pka_label_disagreement_and_empty_codes_survive_direct_lookup_and_reopening():
    pc = pubchem.FixturePubChemClient("temp_data/ionization", retrieved_at="2026-12-29")
    client = pd.SnapshotPartitionClient(CSV, pubchem_client=pc)
    card = sab.get_card("pubchem:5578", pubchem_client=pc, unichem=False)
    (step,) = card.get(pka=True, output="both").explain()["next_steps"]
    assert step["required_inputs"] == ["partition_client"]
    reopened = Card.from_dict(card.to_dict(), expected_ref=card.pinned_ref())
    answer = reopened.get(**step["options"], partition_client=client)
    (direct,) = sab.get(
        "smiles:COc1cc(Cc2cnc(N)nc2N)cc(OC)c1OC",
        pka=True,
        output="both",
        pubchem_client=pc,
        partition_client=client,
    )
    assert direct.value == answer.value and direct.sources == answer.sources
    assert [r["reported_value"] for r in answer.value] == ["7.12"] * 4
    assert [r["type"] for r in answer.value] == ["Acid", "Base", "Base", "Base"]
    assert [r["reference_codes"] for r in answer.value] == [
        "1,6,7,14",
        None,
        None,
        None,
    ]
    report = answer.coverage[0]["reporting"]
    assert report["missing_reference_rows"] == [67, 68, 69]
    assert [g["rows"] for g in report["groups"]] == [[63], [67, 68, 69]]
    assert all(r["species"] is r["step"] is None for r in answer.value)
    assert len(answer.sources) == 4
    assert "Acid, Base" in answer.explain()["summary"]
    assert "67, 68, 69" in answer.explain()["summary"]
    assert answer.explain() == direct.explain()


def test_pka_matching_source_row_and_census(card, client):
    info = card.describe_property("pka")
    assert info["direct"] and info["client"] == "partition_client"
    assert not info["optional_inputs"]
    assert "pka" in card.small_molecules.list_properties()
    assert card.get(pka=True) is None and sab.get(SMILES, pka=True) == [None]
    record = pd.get_records(client=client)
    for i, row in enumerate(record["record"], 1):
        assertion = table.map_reading(record, i, "pKa")
        r = assertion["asserted_value"]
        assert assertion["field_path"] == "properties.physchem.pka"
        assert assertion["source_metadata"]["original"] == row
        assert r["value"] == {"value": float(row["pKa"]), "unit": "dimensionless"}
        assert r["reference_codes"] == (row["ref pKa"] or None)
        assert r["method"] is None
    bad = CSV.read_bytes().replace(b",4.91,", b",NaN,", 1)
    with pytest.raises(ConnectorError):
        table.parse(bad)


def test_pka_repeated_native_molecule_matches_the_same_supported_card(
    tmp_path, card, pc, client
):
    msm = pytest.importorskip("molsysmt")
    chem = pytest.importorskip("rdkit.Chem")
    path = tmp_path / "ibuprofen.sdf"
    with chem.SDWriter(str(path)) as writer:
        writer.write(chem.AddHs(chem.MolFromSmiles(IBUPROFEN)))
    model = msm.convert(str(path))
    reference = card.get(pka=True, partition_client=client, output="both")
    options = dict(
        selection=[0, 0],
        pka=True,
        partition_client=client,
        output="both",
        return_indices=True,
    )
    for indices, answers in (
        sab.get(model, pubchem_client=pc, **options),
        Deck([card]).get(molecular_system=model, **options),
    ):
        assert indices == [0, 0]
        for answer in answers:
            assert (
                answer.value == reference.value and answer.sources == reference.sources
            )
            assert answer.binding["partition_identity"]["card"]["cid"] == "3672"
            assert answer.binding["molecule_index"] == 0
        answers[0].value.clear()
        assert answers[1].value == reference.value


def test_shortcuts_direct_lookup_and_executable_guidance(card, pc, client):
    info = card.describe_property("logd")
    assert info["client"] == "partition_client" and "ph" in info["optional_inputs"]
    assert (
        "ph" not in card.describe_property("partition_coefficients")["optional_inputs"]
    )
    initial = card.small_molecules.logd(ph=7.4, output="both")
    assert initial.value is None and initial.status == "not_queried"
    (step,) = initial.explain()["next_steps"]
    assert step["required_inputs"] == ["partition_client"]
    reopened = Card.from_dict(card.to_dict(), expected_ref=card.pinned_ref())
    guided = reopened.get(**step["options"], partition_client=client)
    direct = sab.get(
        SMILES,
        logd=True,
        partition_coefficients=True,
        ph=7.4,
        partition_client=client,
        pubchem_client=pc,
        output="both",
    )
    (result,) = direct["logd"]
    assert guided.value == result.value and guided.sources == result.sources
    assert len(guided.value) == 2 and not guided.explain()["next_steps"]
    assert len(direct["partition_coefficients"][0].value) == 8
    assert result.binding["partition_identity"]["card"]["cid"] == "3672"
    assert sab.get(SMILES, logd=True, ph=7.4) == [None]


def test_solubility_and_distribution_conditions_do_not_leak(client):
    other = sab.get_card(
        "pubchem:2519",
        pubchem_client=pubchem.FixturePubChemClient("temp_data"),
        unichem=False,
    )
    result = other.get(
        logd=True,
        ph=7.4,
        partition_coefficients=True,
        solubility=True,
        solvent="water",
        temperature="298 K",
        partition_client=client,
        bigsoldb_client=bigsoldb.FixtureBigSolDBClient(
            "temp_data/bigsoldb/caffeine_2_0.json"
        ),
        output="both",
    )
    assert result["logd"].reason == "partition_no_matching_graph"
    assert (
        result["logd"].status == "not_stated"
        and result["partition_coefficients"].value == []
    )
    assert (
        result["solubility"].value
        and "ph_bounds" not in result["solubility"].coverage[0]["selection"]
    )


@pytest.mark.parametrize(
    "ph",
    [True, "7.4", float("nan"), float("inf"), [7.4], (8, 6), puw.quantity(2, "kelvin")],
)
def test_filters_fail_before_any_reads(card, ph):
    with pytest.raises(ArgumentError):
        card.query().small_molecules.logd(ph=ph)
    with pytest.raises(ArgumentError):
        sab.get(SMILES, logd=True, ph=ph)


def test_reject_inapplicable_filters_and_malformed_clients(card):
    for options in (
        {"pka": True, "ph": 7.4},
        {"pka": True, "temperature": "298 K"},
        {"pka": True, "solvent": "water"},
        {"partition_coefficients": True, "ph": 7},
        {"logd": True, "solvent": "water"},
        {"logd": True, "partition_client": object()},
    ):
        with pytest.raises(ArgumentError):
            card.get(**options)
        with pytest.raises(ArgumentError):
            sab.get(SMILES, **options)


@pytest.mark.parametrize(
    "cids,status",
    [
        (None, "not_queried"),
        (["243"], "conflicting"),
        (["243", "3672"], "ambiguous"),
        ([], "unavailable"),
        ("error", "unavailable"),
        ("fault", "unavailable"),
    ],
)
def test_graph_match_alone_never_lends_an_observation(card, cids, status):
    class Lookup:
        def structure(self, *args):
            if cids == "error":
                raise ConnectorError("missing reply")
            if cids == "fault":
                return {"cids": ["3672"], "fault": "bad response"}
            return {"cids": cids}

    client = pd.SnapshotPartitionClient(
        CSV, pubchem_client=Lookup() if cids is not None else None
    )
    results = card.get(
        logd=True, ph=7.4, pka=True, partition_client=client, output="both"
    )
    answer = results["logd"]
    assert answer.status == status and answer.value is None and not answer.sources
    candidates = answer.coverage[0]["unassigned"]
    pka = results["pka"]
    assert pka.status == status and pka.value is None and not pka.sources
    assert pka.coverage[0]["unassigned"] == candidates
    assert "reporting" not in pka.coverage[0]
    assert [r["row"] for r in candidates] == [30, 139, 140, 141]
    assert candidates[0]["original"]["ref logPN"] == "1,16"
    assert not answer.explain()["next_steps"]


def test_missing_local_match_and_empty_archive_are_distinct(tmp_path, card):
    client = pd.SnapshotPartitionClient(
        CSV, pubchem_client=pubchem.FixturePubChemClient(tmp_path)
    )
    missing = card.get(logd=True, partition_client=client, output="both")
    assert (
        missing.status == "unavailable"
        and missing.reason == "partition_identity_unchecked"
    )
    with sab.RetrievalArchive(tmp_path / "empty.db").replaying():
        answer = card.get(
            logd=True,
            partition_coefficients=True,
            partition_client=pd.OnlinePartitionClient(),
            output="both",
        )
    for result in answer.values():
        assert (
            result.status == "not_queried"
            and result.reason == "partition_release_not_queried"
        )


def test_inconsistent_card_never_projects_a_measurement(card, client):
    card.source_assertion_store.get(
        card.get("identifiers.smiles")["source_assertion_ids"][0]
    )["source_metadata"]["representation"] = "connectivity"
    result = card.get(logd=True, partition_client=client, output="both")
    assert result.reason == "partition_card_identity_missing" and result.value is None


def test_stereochemistry_cannot_be_filled_in_by_an_equal_name_or_cid(tmp_path, client):
    # Synthetic conflict control on the same CID. Mark a specified stereocenter
    # in the identity record where the experimental string leaves it unspecified.
    data = json.loads((DATA / "pubchem/3672.json").read_text())
    data["PropertyTable"]["Properties"][0]["SMILES"] = "CC(C)Cc1ccc([C@H](C)C(=O)O)cc1"
    path = tmp_path / "synthetic.json"
    path.write_text(json.dumps(data))
    specific = sab.create_compound_card_from_file(path, "synthetic")
    result = specific.get(logd=True, partition_client=client, output="both")
    assert (
        result.status == "not_stated" and result.reason == "partition_no_matching_graph"
    )
    assert result.binding["partition_identity"]["checks"] == []


def test_fresh_query_checks_exact_release_even_at_equal_size(tmp_path, card, pc):
    path = tmp_path / table.FILENAME
    path.write_bytes(CSV.read_bytes())
    client = pd.SnapshotPartitionClient(path, pubchem_client=pc)
    assert len(card.small_molecules.logd(partition_client=client)) == 4
    path.write_bytes(path.read_bytes().replace(b"1.44", b"1.49", 1))
    with pytest.raises(ConnectorError):
        pd.get_records(client)
    bad = card.get(logd=True, partition_client=client, output="both")
    assert bad.status == "unavailable" and bad.reason == "partition_release_unavailable"
    path.write_bytes(b"")
    with pytest.raises(ConnectorError):
        pd.get_records(client)


def test_retrieval_archive_replays_both_endpoints_without_transport(
    tmp_path, monkeypatch, card
):
    calls = []

    class Response(io.BytesIO):
        status = 200
        headers = Message()

    def transport(request, timeout):
        calls.append(request.full_url)
        if request.full_url == pd.URL:
            return Response(CSV.read_bytes())
        assert request.get_method() == "POST"
        assert parse_qs(request.data.decode()) == {"smiles": [IBUPROFEN]}
        body = json.loads((DATA / "pubchem/structures.json").read_text())["lookups"][0][
            "response"
        ]
        return Response(json.dumps(body).encode())

    monkeypatch.setattr(_http, "_urlopen", transport)
    archive = sab.RetrievalArchive(tmp_path / "responses.db")

    def read():
        return card.get(
            logd=True,
            pka=True,
            partition_client=pd.OnlinePartitionClient(),
            output="both",
        )

    with archive.recording():
        original = read()
    with archive.replaying():
        again = read()
    assert original == again and len(again["logd"].value) == 4
    assert len(again["pka"].value) == 4
    assert len(calls) == 2 and calls[0] == pd.URL
