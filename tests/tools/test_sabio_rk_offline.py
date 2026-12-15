"""SABIO-RK contract checks with invented experiments and disconnected transport."""

import io
import json
import socket
from copy import deepcopy
from email.message import Message
from pathlib import Path

import pytest
import pyunitwizard as puw

import sabueso as sab
from sabueso._private.smonitor.warnings import (
    EnrichmentFailedWarning,
    EnrichmentTruncatedWarning,
)
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import (
    ArgumentError,
    ConnectorError,
    NotArchivedError,
    StorageError,
)
from sabueso.core.terms import retention
from sabueso.mappings import sabio_rk as mapping
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.card.storage import load_card_json, load_card_sqlite
from sabueso.tools.db import _http, rcsb, sabio_rk
from tools.sabio_rk_example import entry, page, write


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def block(*args, **kwargs):
        pytest.fail("Unexpected network access")

    monkeypatch.setattr(socket.socket, "connect", block)
    monkeypatch.setattr(sabio_rk._PACE, "wait", lambda: None)


def protein(client, enabled=True, **options):
    return sab.get_card(
        "P52270",
        resolver=EntityResolver(FixtureUniProtClient()),
        sabio_rk=enabled,
        sabio_rk_client=client,
        **options,
    )


def test_experiments_retain_mixed_complex_and_combined_mutations(tmp_path):
    mixed = entry(2)
    enzyme = mixed["enzyme_description"]
    enzyme["proteins"] = [
        {"uniprot_id": "((P52270)(P60174))", "stoch_value": None},
        {"uniprot_id": "P60174", "stoch_value": "1"},
        {"uniprot_id": "P52270", "stoch_value": "1"},
    ]
    enzyme["mutant_spec"] = "mixed"
    mutant = entry(3)
    mutant["enzyme_description"].update(
        wildtype="Mutant", mutant_spec="Example combined changes"
    )
    client = write(tmp_path, entry(), mixed, mutant)
    card = protein(client, terms="non_commercial")
    answer = card.get(enzyme_kinetics=True, output="both")
    assert answer.status == "known" and len(answer.sources) == 3
    assert [s.item_indices for s in answer.sources] == [(0,), (1,), (2,)]
    assert [s.record_id for s in answer.sources] == ["1", "2", "3"]
    first, second, last = [e["construct"] for e in answer.value]
    assert first["components"] == [{"accession": "P52270", "stoichiometry": "2"}]
    assert first["composition"] == "single_accession"
    assert second["composition"] == "mixed_complex" and second["variant"] == "Wildtype"
    assert len(second["components"]) == 2
    assert (
        last["variant"] == "Mutant"
        and last["description"] == "Example combined changes"
    )
    assert last["composition"] == "single_accession"
    fact = card.source_assertion_store.get(answer.sources[1].assertion_id)
    assert fact["asserted_value"] == mixed and fact["source_metadata"]["row_index"] == 1
    assert fact["source_metadata"]["rule"] == "sabio_rk_kinetic_entry@1"
    assert Deck([card]).proteins.enzyme_kinetics() == [answer.value]
    report = card.ligand_report()
    assert report["rule"] == "protein_ligand_report@5"
    assert report["by_action"] == report["by_endpoint"] == {}
    assert [v["source_assertion_ids"] for v in report["enzyme_kinetics"]] == [
        [s.assertion_id] for s in answer.sources
    ]
    assert (
        report["enzyme_kinetics"][0]["reaction"]["participants"][0]["role"]
        == "Substrate"
    )


def test_units_ranges_and_uncertainty_are_sealed_and_portable(tmp_path):
    card = protein(write(tmp_path, entry()))
    (reading,) = card.get(enzyme_kinetics=True)
    rate, variable = reading["parameters"]
    assert rate["type"] == "kcat" and rate["role"] == "Constant"
    assert puw.get_value(rate["start"], to_unit="1/s") == 2
    assert puw.get_value(rate["standard_deviation"], to_unit="1/s") == pytest.approx(
        0.1
    )
    assert variable["species_key"] == "1 | A | Substrate"
    assert variable["role"] == "Variable" and variable["status"] == "reported"
    assert puw.get_value(variable["start"], to_unit="molar") == 0
    assert puw.get_value(variable["end"], to_unit="micromolar") == 50
    conditions = reading["conditions"]
    assert puw.get_value(
        conditions["temperature"]["end"], to_unit="kelvin"
    ) == pytest.approx(288.15)
    assert puw.get_value(conditions["ph"]["start"], to_unit="dimensionless") == 6
    for save, load, ext in [
        (sab.save_card_json, load_card_json, "json"),
        (sab.save_card_sqlite, load_card_sqlite, "sqlite"),
    ]:
        path = tmp_path / ("card." + ext)
        save(card, path)
        assert (
            load(path, expected_ref=card.pinned_ref()).ligand_report()
            == card.ligand_report()
        )
    changed = deepcopy(card.to_dict())
    changed["sections"]["annotations"]["enzyme_kinetics"]["value"][0]["parameters"][0][
        "start"
    ]["value"] = 56
    with pytest.raises(StorageError):
        Card.from_dict(changed)


def test_unsupported_units_do_not_borrow_provider_normalizations_or_imply_zero(
    tmp_path,
):
    row = entry()
    p, v = row["kineticlaw"]["parameter"]
    p.update(unit={"name": "unfamiliar", "n_name": "s^(-1)"}, n_start_value=10)
    v.update(start_value=None, end_value=None)
    row["enzyme_description"]["proteins"][0]["uniprot_id"] = "(P52270)*3"
    answer = protein(write(tmp_path, row)).get(enzyme_kinetics=True, output="both")
    (reading,) = answer.value
    assert reading["construct"]["composition"] == "unresolved"
    rate, variable = reading["parameters"]
    assert rate["status"] == "unit_unresolved" and rate["start"] is None
    assert rate["reported_unit"] == "unfamiliar"
    assert variable["status"] == "unquantified"
    assert reading["pubmed_id"] == "123"


def test_policy_and_empty_unqueried_failed_states(tmp_path):
    client = write(tmp_path)
    for card in [protein(client, False), protein(client, terms="commercial")]:
        assert card.get(enzyme_kinetics=True, output="both").status == "not_queried"
    empty = protein(client).get(enzyme_kinetics=True, output="both")
    assert empty.status == "not_stated" and empty.value == []
    card = protein(write(tmp_path, entry()))
    for use in ("commercial_product", "redistribution", "derived_dataset"):
        assert "SABIO-RK" in card.terms(use)["restricted"]
    assert (
        "attribution"
        in card.terms("academic_publication")["sources"]["SABIO-RK"]["obligations"]
    )
    assert (
        retention("SABIO-RK")["keep"] == "internal"
        and retention("SABIO-RK")["share"] == "unknown"
    )
    (tmp_path / "P52270.json").write_bytes(b"<html>error</html>")
    with pytest.warns(EnrichmentFailedWarning):
        failed = protein(client)
    assert failed.get(enzyme_kinetics=True, output="both").status == "unavailable"
    with pytest.raises(ArgumentError):
        protein(client, "yes")


@pytest.mark.parametrize("accession", ["P52270-2", "P52270 OR *", "1TCD", None])
def test_exact_base_accession_before_acquisition(accession):
    with pytest.raises(ConnectorError):
        sabio_rk.get_kinetics(accession, skip_digestion=True)


@pytest.mark.parametrize(
    "fault",
    [
        "total",
        "order",
        "page_size",
        "total_pages",
        "truncated",
        "repeat",
        "accession",
        "publication",
        "schema",
        "bool",
        "nonfinite",
        "missing",
    ],
)
def test_invalid_later_pages_fail_without_returning_the_first_page(tmp_path, fault):
    rows = [entry(n) for n in range(1, 12)]
    client = write(tmp_path, *rows)
    last = rows[-1]
    second = page([last], 2, 11)
    if fault == "total":
        second["meta"]["total_count"] = 12
    elif fault in ("page_size", "total_pages"):
        second["meta"][fault] = 0
    elif fault == "order":
        second["meta"]["page"] = 1
    elif fault == "truncated":
        second["data"] = []
    elif fault == "repeat":
        last["id"] = 3
    elif fault == "accession":
        last["enzyme_description"]["proteins"][1]["uniprot_id"] = "P52270-2"
    elif fault == "publication":
        last["publication"]["publication_id"] = 43
    elif fault == "schema":
        last["schema"] = "next"
    elif fault == "missing":
        del last["kineticlaw"]["parameter"]
    else:
        last["kineticlaw"]["parameter"][1]["start_value"] = (
            True if fault == "bool" else float("nan")
        )
    (tmp_path / "P52270.2.json").write_text(json.dumps(second))
    with pytest.raises(ConnectorError):
        sabio_rk.get_kinetics("P52270", client=client)


def test_partial_page_limit_and_mutated_results(tmp_path):
    client = write(tmp_path, *(entry(i) for i in range(1, 102)))
    result = sabio_rk.get_kinetics("P52270", client=client)
    assert result["truncated"] and len(result["record"]) == 10
    with pytest.warns(EnrichmentTruncatedWarning):
        answer = protein(client).get(enzyme_kinetics=True, output="both")
    assert answer.status == "partial" and len(answer.value) == 100
    for key, new in [
        ("truncated", False),
        ("page_sha256", []),
        ("record", []),
        ("entries", []),
    ]:
        with pytest.raises(ConnectorError):
            mapping.map_kinetics({**result, key: new})


def test_no_candidates_or_commercial_lookups_and_one_read_per_accession(
    tmp_path, monkeypatch
):
    pytest.importorskip("molsysmt")
    client = write(tmp_path, entry())
    calls = []
    fetch = client.fetch_page

    def counted(accession, page):
        calls.append((accession, page))
        return fetch(accession, page)

    monkeypatch.setattr(client, "fetch_page", counted)
    protein(client, terms="commercial")
    protein(client, False)
    assert calls == []
    indices, values = sab.get(
        "1TCD",
        selection=[1, 0, 1],
        return_indices=True,
        enzyme_kinetics=True,
        uniprot_client=FixtureUniProtClient(),
        sabio_rk_client=client,
        rcsb_client=rcsb.FixtureRCSBClient(Path("temp_data/rcsb_structural_context")),
    )
    assert indices == [1, 0, 1] and calls == [("P52270", 1)]
    assert values == [protein(client).get(enzyme_kinetics=True)] * 3


def test_http_content_type_paging_and_disconnected_replay(tmp_path, monkeypatch):
    calls = []
    rows = [entry(i) for i in range(1, 12)]
    content_type = "text/html"

    def wire(request, **kwargs):
        calls.append(request.full_url)
        second = "&page=2" in request.full_url
        data = page(rows[10:] if second else rows[:10], 2 if second else 1, 11)
        response = io.BytesIO(json.dumps(data).encode())
        response.status = 200
        response.headers = Message()
        response.headers["Content-Type"] = content_type
        return response

    monkeypatch.setattr(_http, "_urlopen", wire)
    with pytest.raises(ConnectorError):
        sabio_rk.get_kinetics("P52270")
    content_type = "application/json; charset=utf-8"
    archive = sab.RetrievalArchive(tmp_path / "kinetics.sqlite")
    with archive.recording():
        result = sabio_rk.get_kinetics("P52270")
    with archive.replaying():
        replay = sabio_rk.get_kinetics("P52270")
        with pytest.raises(NotArchivedError):
            sabio_rk.get_kinetics("P60174")
    assert mapping.map_kinetics(result) == mapping.map_kinetics(replay)
    assert [r["network_attempts"] for r in replay["acquisition_trace"]["records"]] == [
        0,
        0,
    ]
    assert calls == [
        sabio_rk.URL + "?q=UniprotID%3AP52270&pageSize=10" + s
        for s in ("", "", "&page=2")
    ]
    fact = mapping.map_kinetics(result)["source_assertions"][-1]
    assert fact["retrieved_at"] == result["page_retrieved_at"][1]
    assert (
        fact["source_metadata"]["page"] == 2
        and fact["source_metadata"]["row_index"] == 0
    )
