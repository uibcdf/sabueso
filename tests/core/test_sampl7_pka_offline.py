"""SAMPL7 pKa has 20 macroscopic means, two strict limits and two extrapolations."""

import socket
from pathlib import Path

import ackredit
import pytest
import pyunitwizard as puw

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.compound_tables import _combined
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, ConnectorError, RecordNotFoundError
from sabueso.core.molecular_properties import PropertyAnswer, SourceCitation
from sabueso.mappings import sampl7 as table
from sabueso.tools.db import partition_distribution as partition
from sabueso.tools.db import pubchem, sampl7

DATA = Path("temp_data/solubility")
CSV = DATA.parent / "partition_distribution" / partition.FILENAME
SMILES = "smiles:CC(=O)NS(=O)(=O)CCc1ccccc1"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args):
        pytest.fail("Unexpected network connection")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    with ackredit.session("SAMPL7 pKa"):
        yield


@pytest.fixture
def pc():
    return pubchem.FixturePubChemClient(DATA, retrieved_at="2026-12-29")


@pytest.fixture
def client(pc):
    return sampl7.SnapshotSAMPL7Client(DATA, pubchem_client=pc)


@pytest.fixture
def card(pc):
    return sab.get_card("pubchem:14947392", pubchem_client=pc, unichem=False)


def test_exact_join_all_means_sem_and_thresholds():
    client = sampl7.SnapshotSAMPL7Client(DATA)
    release = sampl7.get_pka_records(client)
    assert len(release["record"]) == len(release["links"]) == 22
    assert set(release["release_files"]) == set(sampl7.FILES) | {table.PKA_FILE}
    base, macro = release["acquisition_trace"]["records"]
    assert base["count"] == 22 and macro["count"] == 20
    assert macro["network_attempts"] == 0
    assert macro["response_identity"]["files"] == {
        table.PKA_FILE: sampl7.PKA_FILES[table.PKA_FILE][2]
    }
    bounds, extrapolations = [], []
    for i, (raw, link) in enumerate(
        zip(release["record"], release["links"], strict=True), 1
    ):
        code = raw["Molecule ID"]
        entry = sampl7.get_pka(code, client)
        fact = entry["assertion"]
        row = entry["reading"]
        assert entry["record"] == raw and entry["row"] == i and entry["kind"] == "pka"
        assert fact["source_metadata"]["link"] == link
        assert fact["field_path"] == "properties.physchem.pka"
        assert row["compound_id"] == code and row["experimental_id"] == str(i + 10)
        assert (
            row["reported_value"] == raw["pKa"]
            and row["reported_error"] == raw["pKa error"]
        )
        assert (
            row["species"] is row["site"] is row["step"] is row["temperature"] is None
        )
        assert "ph" not in row and "duration" not in row
        assert (
            row["instrument"] == "Sirius T3"
            and row["method"] == "potentiometric_titration"
        )
        assert [puw.get_value(x) for x in row["titration_ph_range"]] == [1.8, 12.2]
        assert (
            puw.get_value(row["electrolyte_concentration"], to_unit="millimolar") == 150
        )
        assert row["ionic_strength"] is None
        assert "method" not in fact["asserted_value"]
        if row["measurement_kind"] == "extrapolated":
            extrapolations.append(code)
            assert (
                row["cosolvent"] == "methanol"
                and row["extrapolation"] == "Yasuda-Shedlovsky"
            )
            assert (
                puw.get_value(row["target_cosolvent_fraction"], to_unit="percent") == 0
            )
        else:
            assert (
                row["cosolvent"]
                is row["extrapolation"]
                is row["target_cosolvent_fraction"]
                is None
            )
        paths = fact["source_metadata"]["locators"]
        assert paths[:2] == [
            [table.FILENAME, i, "pKa"],
            [table.FILENAME, i, "pKa error"],
        ]
        if link["pka_record"] is None:
            bounds.append(code)
            assert row["value"] is row["uncertainty"] is row["uncertainty_kind"] is None
            assert row["reported_value"] == ">12" and row["reported_error"] == ""
            assert row["relation"] == ">" and puw.get_value(row["limit"]) == 12
            assert row["statistic"] is row["scale"] is None
            assert len(paths) == 2 and row["smiles_source"] == table.STRUCTURES
        else:
            original = link["pka_record"]
            assert original["Molecule ID"] == code
            assert row["statistic"] == "mean" and row["scale"] == "macroscopic"
            assert row["uncertainty_kind"] == "standard_error_of_mean"
            assert row["limit"] is row["relation"] is None
            assert puw.get_value(row["value"]) == float(original["pKa mean"])
            assert puw.get_value(row["uncertainty"]) == float(original["pKa SEM"])
            assert row["smiles"] == original[table.PKA_SMILES]
            assert paths[2:] == [
                [table.PKA_FILE, link["pka_row"], c] for c in ("pKa mean", "pKa SEM")
            ]
    assert bounds == ["SM28", "SM33"] and extrapolations == ["SM30", "SM39"]
    with pytest.raises(RecordNotFoundError):
        sampl7.get_pka("12", client)
    with pytest.raises(ArgumentError):
        sampl7.get_pka(" SM26", client)


def test_order_independent_join_and_bad_links(client):
    raw = sampl7.get_records(client)
    body = (DATA / table.PKA_FILE).read_bytes()
    header, *rows = body.splitlines()
    links = table.pka_links(raw, b"\n".join([header, *reversed(rows)]))
    assert links[1]["pka_row"] == 19 and links[1]["pka_record"]["Molecule ID"] == "SM26"
    for old, new in [
        (b"SM26,", b"SM28,"),
        (b"4.91,0.01", b"4.91,0.02"),
        (b"4.91,", b"4.99,"),
    ]:
        with pytest.raises(ConnectorError):
            table.pka_links(raw, body.replace(old, new, 1))
    raw["record"][3]["pKa error"] = "0"
    with pytest.raises(ConnectorError):
        table.pka_links(raw, body)


def test_sm26_query_direct_native_and_both_citations(card, pc, client):
    original = card.to_dict()
    restored = Card.from_dict(original, expected_ref=card.pinned_ref())
    info = restored.describe_property("pka")
    assert info["client_options"] == ["partition_client", "sampl7_client"]
    assert info["sources"] == ["Zenodo 13208946", "SAMPL7", "Literature"]
    pending = restored.get(pka=True, output="both")
    assert (
        pending.status == "not_queried"
        and "sampl7_client" in pending.explain()["summary"]
    )
    (step,) = pending.explain()["next_steps"]
    answer = restored.get(**step["options"], sampl7_client=client)
    entry = sampl7.get_pka("SM26", client)
    assert answer.status == "known" and answer.value == [entry["reading"]]
    assert answer.value[0]["reported_value"] == "4.91"
    assert "standard error 0.01" in answer.explain()["summary"]
    assert "reporting" not in answer.coverage[0]
    measurement, protocol = answer.sources
    assert measurement.assertion_id == entry["assertion"]["id"]
    assert protocol.assertion_id == entry["protocol_assertion"]["id"]
    assert measurement.item_indices == protocol.item_indices == (0,)
    assert measurement.locator[-1] == [table.PKA_FILE, 2, "pKa SEM"]
    assert (
        answer.binding["sampl7_pka_identity"]["checks"][0]["query"]["structure"]
        == entry["reading"]["smiles"]
    )
    assert card.get(pka=True, sampl7_client=client, output="source") == answer.sources
    a, b = (
        Deck([card, restored])
        .query(sampl7_client=client)
        .small_molecules.pka(output="both")
    )
    a.value[0]["titration_ph_range"].clear()
    a.coverage[0]["source_rows"][0]["link"]["pka_record"].clear()
    assert b.value == answer.value and b.coverage == answer.coverage
    assert card.to_dict() == original
    msm = pytest.importorskip("molsysmt")
    model = msm.convert(SMILES)
    inputs = [SMILES]
    if msm.physchem.get_chemical_readiness(model).get("rule_version") == 2:
        inputs.append(model)
    for system in inputs:
        (direct,) = sab.get(
            system, **step["options"], sampl7_client=client, pubchem_client=pc
        )
        assert (direct.value, direct.sources, direct.explain()) == (
            answer.value,
            answer.sources,
            answer.explain(),
        )


def test_macrostate_and_logp_representations_do_not_substitute_for_one_another(
    card, pc
):
    class Lookup:
        def structure(self, kind, smiles):
            if smiles == SMILES.removeprefix("smiles:"):
                return pc.structure(kind, smiles)
            return {"retrieved_at": None, "cids": ["17"]}

    client = sampl7.SnapshotSAMPL7Client(DATA, pubchem_client=Lookup())
    both = card.get(
        pka=True, chemical_stability=True, sampl7_client=client, output="both"
    )
    assert both["chemical_stability"].status == "known"
    pka = both["pka"]
    assert pka.status == "conflicting" and pka.value is None and not pka.sources
    link = pka.coverage[0]["unassigned"][0]["link"]
    assert link["pka_record"][table.PKA_SMILES] != link["structure"][table.SMILES]
    assert "protocol_assertion" not in pka.coverage[0]


def test_both_sources_and_unavailable_companion_preserve_other_readings(
    card, pc, client
):
    pt = partition.SnapshotPartitionClient(CSV, pubchem_client=pc)
    options = dict(pka=True, output="both", partition_client=pt)
    expected = card.get(pka=True, output="both", sampl7_client=client)
    answer = card.get(**options, sampl7_client=client)
    assert (
        answer.status == "known"
        and answer.value == expected.value
        and answer.sources == expected.sources
    )
    assert [c["item_indices"] for c in answer.coverage] == [[], [0]]
    assert set(answer.binding) == {"partition_identity", "sampl7_pka_identity"}

    class Bad(sampl7.SnapshotSAMPL7Client):
        def fetch_pka(self):
            files, date = super().fetch_pka()
            files[table.PKA_FILE] = files[table.PKA_FILE].replace(b"4.91", b"4.92")
            return files, date

    broken = Bad(DATA, pubchem_client=pc)
    with pytest.raises(ConnectorError):
        sampl7.get_pka("SM26", broken)
    results = card.get(**options, sampl7_client=broken, intrinsic_solubility=True)
    assert results["intrinsic_solubility"].status == "known"
    bad = results["pka"]
    assert bad.status == "unavailable" and bad.value is None
    assert bad.coverage[1]["lookup_reason"] == "sampl7_pka_release_unavailable"
    assert bad.coverage[1]["reason"]


def test_good_values_survive_a_second_release_failure(client):
    pc = pubchem.FixturePubChemClient(CSV.parent, retrieved_at="2026-12-28")
    card = sab.get_card("pubchem:3672", pubchem_client=pc, unichem=False)
    pt = partition.SnapshotPartitionClient(CSV, pubchem_client=pc)

    class Failure:
        def fetch_release(self):
            raise ConnectorError("SAMPL7 offline")

    expected = card.get(pka=True, partition_client=pt, output="both")
    q = card.query(partition_client=pt, sampl7_client=Failure())
    got = q.get(pka=True, logd=True, ph=7.4, output="both")["pka"]
    assert (
        got.status == "partial"
        and got.value == expected.value
        and got.sources == expected.sources
    )
    assert got.coverage[1]["reason"] == "SAMPL7 offline"
    assert got.coverage[0]["item_indices"] == list(range(4))
    assert "selection" not in got.coverage[0]
    assert "fully checked" in got.explain()["summary"]


def test_equal_numbers_from_separate_tables_keep_their_positions():
    def example(source):
        return PropertyAnswer(
            value=[{"reported_value": "4.91"}],
            status="known",
            sources=[
                SourceCitation(source, "row 1", "assertion", "test", item_indices=(0,))
            ],
            coverage=[{"source": source, "status": "complete"}],
        )

    a, b = example("first"), example("second")
    combined = _combined([a, b])
    assert len(combined.value) == 2 and combined.status == "known"
    assert [s.item_indices for s in combined.sources] == [(0,), (1,)]
    assert [c["item_indices"] for c in combined.coverage] == [[0], [1]]
    assert b.sources[0].item_indices == (0,)


def test_legacy_three_file_client_can_still_read_non_pka_columns(pc, card):
    class Legacy:
        pubchem_client = pc

        def fetch_release(self):
            return sampl7.SnapshotSAMPL7Client(DATA).fetch_release()

    got = card.get(
        sampl7_client=Legacy(), chemical_stability=True, pka=True, output="both"
    )
    assert got["chemical_stability"].status == "known"
    assert got["pka"].status == "unavailable" and got["pka"].value is None
    assert "fetch_pka" in got["pka"].coverage[0]["reason"]
