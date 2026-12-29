"""Read each ExpansionRx CLint cell with its own species, unit and support."""

import socket
from collections import Counter
from pathlib import Path

import ackredit
import pytest
import pyunitwizard as puw

import sabueso as sab
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, ConnectorError, RecordNotFoundError
from sabueso.mappings import openadmet as table
from sabueso.tools.db import openadmet, pubchem

DATA = Path("temp_data/solubility")
SMILES = "smiles:COc1ccc2oc3c(C)c4ccncc4cc3c2c1"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected network access")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    with ackredit.session("ExpansionRx CLint"):
        yield


@pytest.fixture
def pc():
    return pubchem.FixturePubChemClient(DATA, retrieved_at="2026-12-29")


@pytest.fixture
def client(pc):
    return openadmet.SnapshotOpenADMETClient(DATA, pubchem_client=pc)


@pytest.fixture
def card(pc):
    return sab.get_card("pubchem:162755169", pubchem_client=pc, unichem=False)


def test_inventory_keeps_zeros_bounds_and_gaps_in_each_column(client):
    release = openadmet.get_records(client)
    counts = {key: Counter() for key in ("human", "rat", "mouse")}
    review = []
    for i, raw in enumerate(release["record"], 1):
        facts, coverage = table.select_clearance(release, [i], None)
        assert len(facts) + len(coverage["missing_cells"]) == 3
        assert len({f["id"] for f in facts}) == len(facts)
        for cell in coverage["missing_cells"]:
            assert cell["row"] == i and not raw[cell["column"]].strip()
            counts[cell["species"]]["blank"] += 1
        for index, fact in enumerate(facts):
            v = fact["asserted_value"]
            meta = fact["source_metadata"]
            assert meta["original"] == raw
            assert meta["record_path"] == [table.FILENAME, i, v["endpoint"]]
            assert raw[v["endpoint"]] == v["reported_value"]
            assert v["unit_source"] == f"doi:{table.DOI}"
            assert v["reported_unit"] == "mL/min/kg"
            assert v["preparation"] == "liver_microsomes"
            assert v["normalization"] == "per_kilogram"
            assert v["method"] is v["scaling_method"] is v["duration"] is None
            assert v["temperature"] is v["pH"] is v["uncertainty"] is None
            assert "half_life" not in v and "review" not in v
            relation = v["relation"]
            if relation:
                assert v["value"] is None and v["limit"]["value"] >= 0
                counts[v["species"]][relation] += 1
            else:
                assert v["limit"] is None
                assert v["value"]["value"] == float(v["reported_value"])
                counts[v["species"]]["positive" if v["value"]["value"] else "zero"] += 1
            if index in coverage["review_item_indices"]:
                review.append((v["compound_id"], v["species"], v["reported_value"]))
    assert counts == {
        "human": {"positive": 4363, "zero": 179, "<": 265, ">": 15, "blank": 2796},
        "rat": {"positive": 550, "zero": 3, "<": 49, ">": 31, "blank": 6985},
        "mouse": {"positive": 5537, "zero": 156, "<": 54, ">": 58, "blank": 1813},
    }
    assert review == [("E-0017007", species, "< 0.0") for species in ("human", "mouse")]


def test_exact_id_quantities_and_separate_source_locators(client):
    result = openadmet.get_microsomal_clearance("E-0017321", client)
    assert result["kind"] == "microsomal_clearance" and result["status"] == "known"
    assert result["row"] == 3970 and result["record"]["RLM CLint"] == "103.4"
    assert result["coverage"]["missing_cells"] == []
    assert [a["source_metadata"]["record_path"][-1] for a in result["assertions"]] == [
        "HLM CLint",
        "RLM CLint",
        "MLM CLint",
    ]
    human, rat, mouse = result["readings"]
    assert human["relation"] == "<" and human["value"] is None
    assert mouse["relation"] == ">" and mouse["value"] is None
    assert puw.get_value(human["limit"], to_unit="mL/min/kg") == 4.5
    assert puw.get_value(mouse["limit"], to_unit="mL/min/kg") == 793.6
    assert rat["relation"] is rat["limit"] is None
    assert puw.get_value(rat["value"], to_unit="liter/hour/kg") == pytest.approx(6.204)
    single = openadmet.get_microsomal_clearance(
        "E-0017321", client, assay_species=" RAT "
    )
    assert single["record"] == result["record"] and single["readings"] == [rat]
    assert single["assertions"] == [result["assertions"][1]]
    (trace,) = single["acquisition_trace"]["records"]
    assert trace["count"] == 7618 and trace["network_attempts"] == 0
    assert trace["response_identity"]["files"] == {table.FILENAME: table.SHA256}
    with pytest.raises(RecordNotFoundError):
        openadmet.get_microsomal_clearance("E-9999999", client)


def test_zero_and_questionable_threshold_keep_different_meanings(client):
    get = openadmet.get_microsomal_clearance
    raw = get("E-0012213", client, assay_species="human")
    (zero,) = raw["readings"]
    assert raw["status"] == "known" and puw.get_value(zero["value"]) == 0
    assert zero["limit"] is None and "review" not in zero
    bound = get("E-0017007", client, assay_species="mouse")
    assert bound["status"] == "partial" and bound["coverage"][
        "review_item_indices"
    ] == [0]
    (item,) = bound["readings"]
    assert item["value"] is None and item["relation"] == "<"
    assert puw.get_value(item["limit"]) == 0
    assert item["review"]["rule"] == "openadmet_clearance_limit@1"
    missing = get("E-0010647", client)
    assert missing["status"] == "not_stated"
    assert missing["readings"] == missing["assertions"] == []
    assert len(missing["coverage"]["missing_cells"]) == 3


def test_census_card_reopening_and_selection_guidance(card, client, tmp_path):
    info = card.describe_property("microsomal_clearance")
    assert info["direct"] and info["optional_inputs"] == ["assay_species"]
    assert info["client"] == "openadmet_client" and info["sources"] == [table.SOURCE]
    initial = card.to_dict()
    store = sab.KnowledgeStore(tmp_path / "compounds.db")
    restored = store.load(store.save(card))
    pending = restored.get(
        microsomal_clearance=True, assay_species="Human", output="both"
    )
    assert (
        pending.status == "not_queried" and pending.reason == "openadmet_not_configured"
    )
    (step,) = pending.explain()["next_steps"]
    assert step["options"]["assay_species"] == "human"
    single = restored.get(**step["options"], openadmet_client=client)
    all_species = card.small_molecules.microsomal_clearance(
        openadmet_client=client, output="both"
    )
    assert all_species.status == "partial" and single.status == "known"
    assert single.value == all_species.value[:1]
    assert single.sources == all_species.sources[:1]
    assert all_species.coverage[0]["missing_cells"] == [
        {"row": 53, "column": "RLM CLint", "species": "rat"}
    ]
    assert "rat (row 53)" in all_species.explain()["summary"]
    assert "112.1 mL/min/kg" in single.explain()["summary"]
    native = openadmet.get_microsomal_clearance("E-0010600", client)
    assert all_species.value == native["readings"]
    for i, citation in enumerate(all_species.sources):
        assertion = native["assertions"][i]
        assert citation.assertion_id == assertion["id"]
        assert citation.locator == assertion["source_metadata"]["record_path"]
        assert citation.item_indices == (i,)
    assert initial == card.to_dict() == restored.to_dict()


def test_reuse_and_distinct_duplicate_records_by_species(pc):
    class Counted(openadmet.SnapshotOpenADMETClient):
        calls = 0

        def fetch_release(self):
            self.calls += 1
            return super().fetch_release()

    client = Counted(DATA, pubchem_client=pc)
    card = sab.get_card("pubchem:162754873", pubchem_client=pc, unichem=False)
    q = Deck([card, card]).query(openadmet_client=client)
    answers = q.get(
        kinetic_solubility=True,
        microsomal_clearance=True,
        assay_species="human",
        output="both",
    )
    assert answers["kinetic_solubility"][0].coverage[0]["missing_value_rows"] == [4]
    a, b = answers["microsomal_clearance"]
    assert a.status == b.status == "known"
    assert [(v["compound_id"], v["reported_value"]) for v in a.value] == [
        ("E-0001829", "4.7"),
        ("E-0014119", "17.2"),
    ]
    assert [s.locator[1:] for s in a.sources] == [[4, "HLM CLint"], [1211, "HLM CLint"]]
    a.coverage[0]["source_rows"].clear()
    a.value.clear()
    assert len(b.coverage[0]["source_rows"]) == len(b.value) == 2
    missing = q.small_molecules.microsomal_clearance(
        assay_species="rat", output="both"
    )[0]
    assert missing.status == "not_stated" and missing.reason == "clearance_not_stated"
    assert missing.value == [] and missing.sources == []
    all_species = q.small_molecules.microsomal_clearance(output="both")[0]
    assert all_species.status == "partial"
    assert [v["reported_value"] for v in all_species.value] == [
        "4.7",
        "393",
        "17.2",
        "226.8",
    ]
    assert [c.item_indices for c in all_species.sources] == [(0,), (1,), (2,), (3,)]
    assert q.get(microsomal_clearance=True, assay_species="mouse", output="source")[0][
        0
    ].item_indices == (0,)
    assert q.get(microsomal_clearance=True, assay_species="human")[0] == b.value
    assert client.calls == 1


def test_direct_native_and_smiles_agree(card, client, pc):
    msm = pytest.importorskip("molsysmt")
    opts = dict(microsomal_clearance=True, openadmet_client=client, output="both")
    model = msm.convert(SMILES)
    inputs = [SMILES]
    if msm.physchem.get_chemical_readiness(model).get("rule_version") == 2:
        inputs.append(model)
    for selection in (None, "human", "mouse", "rat"):
        expected = card.get(**opts, assay_species=selection)
        for system in inputs:
            (answer,) = sab.get(
                system, pubchem_client=pc, assay_species=selection, **opts
            )
            assert answer.value == expected.value and answer.sources == expected.sources
            assert (
                answer.status == expected.status
                and answer.explain() == expected.explain()
            )


def test_invalid_species_and_conditions_rejected_before_lookup(card):
    class Forbidden:
        def fetch_release(self):
            pytest.fail("Invalid query must not fetch a release")

    opts = dict(microsomal_clearance=True, openadmet_client=Forbidden())
    for bad in ["", "HLM", "hamster", True, 9606, ["human"]]:
        with pytest.raises(ArgumentError):
            sab.get(SMILES, **opts, assay_species=bad)
        with pytest.raises(ArgumentError):
            card.get(**opts, assay_species=bad)
        with pytest.raises(ArgumentError):
            openadmet.get_microsomal_clearance(
                "E-0010600", Forbidden(), assay_species=bad
            )
    with pytest.raises(ArgumentError):
        card.get(kinetic_solubility=True, assay_species="mouse")
    with pytest.raises(ArgumentError):
        card.query().small_molecules.kinetic_solubility(assay_species="rat")
    for invalid in (dict(ph=7.4), dict(temperature="298 K"), dict(solvent="water")):
        with pytest.raises(ArgumentError):
            card.get(**opts, **invalid)


def test_incomplete_assignments_and_damaged_release(card, client, pc):
    class Unconfirmed:
        def structure(self, kind, smiles):
            return {"retrieved_at": None, "cids": ["1", "2"]}

    class Broken(openadmet.SnapshotOpenADMETClient):
        def fetch_release(self):
            files, date = super().fetch_release()
            files[table.FILENAME] = files[table.FILENAME].replace(b"112.1", b"112.2", 1)
            return files, date

    def read(client, obj=card):
        return obj.get(
            microsomal_clearance=True, openadmet_client=client, output="both"
        )

    unassigned = read(
        openadmet.SnapshotOpenADMETClient(DATA, pubchem_client=Unconfirmed())
    )
    assert unassigned.status == "ambiguous" and unassigned.value is None
    assert (
        not unassigned.sources and unassigned.coverage[0]["unassigned"][0]["row"] == 53
    )
    assert (
        read(openadmet.SnapshotOpenADMETClient(DATA)).reason
        == "clearance_identity_unchecked"
    )
    assert (
        read(Broken(DATA, pubchem_client=pc)).reason == "clearance_release_unavailable"
    )
    with pytest.raises(ConnectorError):
        openadmet.get_microsomal_clearance("E-0010600", Broken(DATA))
    mismatch = sab.get_card("pubchem:138650037", pubchem_client=pc, unichem=False)
    assert read(client, mismatch).reason == "clearance_no_matching_graph"
