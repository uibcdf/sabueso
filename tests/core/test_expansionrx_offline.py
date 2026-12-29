"""Control raw Caco-2 rows and unbound percentages with public source files."""

import socket
from collections import Counter
from pathlib import Path

import ackredit
import pytest
import pyunitwizard as puw

import sabueso as sab
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, ConnectorError
from sabueso.mappings import openadmet as table
from sabueso.tools.db import openadmet, pubchem

DATA = Path("temp_data/solubility")


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*a, **kw):
        pytest.fail("Unexpected network access")

    monkeypatch.setattr(socket.socket, "connect", deny)
    with ackredit.session("ExpansionRx"):
        yield


@pytest.fixture
def pc():
    return pubchem.FixturePubChemClient(DATA, retrieved_at="2026-12-29")


@pytest.fixture
def client(pc):
    return openadmet.SnapshotOpenADMETClient(DATA, pubchem_client=pc)


def test_every_cell_has_one_status_and_its_exact_column(client):
    release = openadmet.get_records(client)
    counts = Counter()
    review = Counter()
    for key, columns in table.ENDPOINTS.items():
        reader = table.READERS[key]
        for number, row in enumerate(release["record"], 1):
            facts, scope, status = reader.read(release, [number], None)
            assert len(facts) + len(scope["missing_cells"]) == len(columns)
            assert (status == "not_stated") == (len(facts) == 0)
            for cell in scope["missing_cells"]:
                assert not row[cell["column"]].strip()
                counts[cell["column"], "blank"] += 1
            for index, fact in enumerate(facts):
                x = fact["asserted_value"]
                col = x["endpoint"]
                assert x["reported_value"] == row[col]
                assert col in columns and fact["source_metadata"]["record_path"] == [
                    table.FILENAME,
                    number,
                    col,
                ]
                assert x["method"] is x["pH"] is x["temperature"] is None
                assert (
                    (x["relation"] is None)
                    == (x["value"] is not None)
                    == (x["limit"] is None)
                )
                counts[col, x["relation"]] += 1
                if index in scope["review_item_indices"]:
                    assert x["limit"]["value"] == 0 and x["relation"] == "<"
                    assert (
                        "review" not in x
                        and reader.reading(fact)["review"]["reason"]
                        == "strict_upper_bound_at_zero"
                    )
                    review[col] += 1
    assert [
        (
            col,
            counts[col, None],
            counts[col, "<"],
            counts[col, ">"],
            counts[col, "blank"],
            review[col],
        )
        for col in table.COLUMNS[7:]
    ] == [
        (table.PAPP, 3773, 33, 0, 3812, 2),
        (table.EFFLUX, 3777, 0, 26, 3815, 0),
        ("MPPB", 1756, 14, 0, 5848, 10),
        ("MBPB", 1426, 4, 0, 6188, 3),
        ("MGMB", 431, 1, 0, 7186, 1),
    ]


def test_units_are_scaled_once_and_binding_is_unbound(client):
    get = openadmet.get_caco2_permeability
    (papp,) = get("E-0014347", client)["readings"]
    assert papp["direction"] == "A>B" and papp["reported_value"] == "25.09"
    assert puw.get_value(papp["value"], to_unit="cm/s") == pytest.approx(25.09e-6)
    (efflux,) = openadmet.get_caco2_efflux_ratio("E-0014347", client)["readings"]
    assert puw.get_value(efflux["value"], to_unit="dimensionless") == 0.72
    assert "direction" not in efflux
    free = openadmet.get_fraction_unbound("E-0014347", client)
    assert free["status"] == "known"
    assert [r["matrix"] for r in free["readings"]] == [
        "plasma",
        "brain",
        "gastrocnemius_muscle",
    ]
    assert [
        puw.get_value(r["value"], to_unit="dimensionless") for r in free["readings"]
    ] == pytest.approx([0.016, 0.0282, 0.033])
    assert all(
        r["basis"] == "unbound" and r["species"] == "mouse" for r in free["readings"]
    )
    for func, code, sign, magnitude, unit in [
        (get, "E-0011933", "<", 26.27e-6, "cm/s"),
        (openadmet.get_caco2_efflux_ratio, "E-0012921", ">", 2.32, "dimensionless"),
        (openadmet.get_fraction_unbound, "E-0011246", "<", 1.5, "percent"),
    ]:
        bound = func(code, client)["readings"][0]
        assert bound["relation"] == sign and bound["value"] is None
        assert puw.get_value(bound["limit"], to_unit=unit) == pytest.approx(magnitude)
    assert get("E-0027111", client)["status"] == "partial"
    assert puw.get_value(get("E-0016461", client)["readings"][0]["value"]) == 0
    with pytest.raises(ArgumentError):
        get(" E-0010600", client)
    raw = openadmet.get_records(client)
    raw["record"][0]["MPPB"] = "100.01"
    with pytest.raises(ConnectorError):
        table.READERS["fraction_unbound"].read(raw, [1], None)


def test_card_deck_molsys_and_source_match_without_mutation(pc, client, tmp_path):
    store = sab.KnowledgeStore(tmp_path / "exp.db")
    cards = [
        sab.get_card("pubchem:" + cid, pubchem_client=pc, unichem=False)
        for cid in ("97618792", "162755169")
    ]
    pins = [store.save(c) for c in cards]
    deck = Deck([store.load(p) for p in pins])
    query = deck.query(openadmet_client=client)
    flags = {k: True for k in table.ENDPOINTS}
    detailed = query.get(**flags, output="both")
    for key in flags:
        for i, code in enumerate(["E-0011890", "E-0010600"]):
            card = cards[i]
            info = card.describe_property(key)
            assert info["client"] == "openadmet_client" and info["direct"]
            answer = detailed[key][i]
            assert answer == getattr(query.small_molecules, key)(output="both")[i]
            assert (
                getattr(card.small_molecules, key)(openadmet_client=client)
                == answer.value
            )
            exact = getattr(openadmet, "get_" + key)(code, client)
            assert (
                answer.value == exact["readings"] and answer.status == exact["status"]
            )
            assert [s.assertion_id for s in answer.sources] == [
                s["id"] for s in exact["assertions"]
            ]
            assert card.pinned_ref() == pins[i]
    free = detailed["fraction_unbound"][1]
    assert free.status == "partial" and "mouse plasma" in free.explain()["summary"]
    assert [x["column"] for x in free.coverage[0]["missing_cells"]] == ["MBPB", "MGMB"]
    assert detailed["caco2_permeability"][1].reason == "expansion_not_stated"
    assert detailed["caco2_efflux_ratio"][0].value[0]["reported_value"] == "0.86"
    assert detailed["caco2_permeability"][0].value[0]["reported_value"] == "31.75"
    assert cards[1].get(fraction_unbound=True, output="both").status == "not_queried"
    msm = pytest.importorskip("molsysmt")
    for i, code in enumerate(["E-0011890", "E-0010600"]):
        text = (
            "smiles:" + openadmet.get_fraction_unbound(code, client)["record"]["SMILES"]
        )
        inputs = [text]
        model = msm.convert(text)
        if msm.physchem.get_chemical_readiness(model).get("rule_version") == 2:
            inputs.append(model)
        for system in inputs:
            actual = sab.get(
                system,
                **flags,
                pubchem_client=pc,
                openadmet_client=client,
                output="both",
            )
            for key in flags:
                (cell,) = actual[key]
                assert (
                    cell.value == detailed[key][i].value
                    and cell.sources == detailed[key][i].sources
                )
