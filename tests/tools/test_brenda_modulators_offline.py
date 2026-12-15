"""Public BRENDA graph controls for exact roles, attribution and replay."""

import io
import json
import socket
from contextlib import nullcontext
from copy import deepcopy
from email.message import Message
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

import sabueso as sab
from sabueso._private.smonitor.warnings import (
    EnrichmentFailedWarning,
    EnrichmentTruncatedWarning,
)
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, ConnectorError
from sabueso.mappings.brenda import (
    MODULATOR_LIMIT,
    map_modulators,
    modulator_query,
)
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.card.storage import load_card_json, load_card_sqlite
from sabueso.tools.db import brenda, rcsb

NATIVE = Path("temp_data/brenda/modulators__P52270.json").read_bytes()


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def block(*args, **kwargs):
        pytest.fail("Unexpected network access")

    monkeypatch.setattr(socket.socket, "connect", block)


def protein(**options):
    return sab.get_card(
        "P52270", resolver=EntityResolver(FixtureUniProtClient()), **options
    )


class Client:
    def __init__(self, payload, **extra):
        self.payload = payload
        self.extra = extra

    def modulators(self, accession):
        assert accession == "P52270"
        return {"record": self.payload, **self.extra}


def test_tctim_accession_report_getters_and_reopen(tmp_path):
    client = brenda.FixtureBrendaClient()
    card = protein(brenda=True, brenda_client=client)
    answer = card.get(enzyme_modulators=True, output="both")
    assert answer.status == "known" and len(answer.sources) == len(answer.value) == 4
    assert {i["effect"] for i in answer.value} == {"inhibits"}
    assert [i["compound_id"] for i in answer.value] == [
        "107236",
        "1690",
        "64951",
        "80996",
    ]
    assert answer.value[1]["shared_references"] == [
        {"reference_id": "749118", "pubmed_id": "29342154"}
    ]
    assert answer.value[-1]["shared_references"] == [
        {"reference_id": "662625", "pubmed_id": "15321726"}
    ]
    report = card.ligand_report()
    assert report["rule"] == "protein_ligand_report@2"
    assert report["items"] == [] and report["by_action"] == {}
    for i, ref in enumerate(answer.sources):
        assert ref.name == "BRENDA" and ref.item_indices == (i,)
        assert report["enzyme_modulators"][i]["source_assertion_ids"] == [
            ref.assertion_id
        ]
        fact = card.source_assertion_store.get(ref.assertion_id)
        assert fact["subject_ref"] == "uniprot:P52270"
        assert fact["asserted_value"]["bindings"] == [
            json.loads(NATIVE)["results"]["bindings"][i]
        ]
    for save, load, path in [
        (sab.save_card_json, load_card_json, tmp_path / "protein.json"),
        (sab.save_card_sqlite, load_card_sqlite, tmp_path / "protein.sqlite"),
    ]:
        save(card, path)
        reopened = load(path, expected_ref=card.pinned_ref())
        assert reopened.ligand_report() == report
        assert Deck([card, reopened]).proteins.enzyme_modulators() == [answer.value] * 2
    direct = sab.get(
        "uniprot_id:P52270",
        enzyme_modulators=True,
        output="both",
        uniprot_client=FixtureUniProtClient(),
        brenda_client=client,
    )
    assert direct[0].value == answer.value
    assert [s.assertion_id for s in direct[0].sources] == [
        s.assertion_id for s in answer.sources
    ]
    answer.value[0].clear()
    assert card.get(enzyme_modulators=True)[0]["enzyme_id"] == "294748"


def test_direct_deposit_preserves_copy_order_and_reads_accession_once():
    pytest.importorskip("molsysmt")
    calls = []

    class Counted(brenda.FixtureBrendaClient):
        def modulators(self, accession):
            calls.append(accession)
            return super().modulators(accession)

    indices, answers = sab.get(
        "1TCD",
        selection=[1, 0, 1],
        enzyme_modulators=True,
        return_indices=True,
        rcsb_client=rcsb.FixtureRCSBClient(Path("temp_data/rcsb_structural_context")),
        uniprot_client=FixtureUniProtClient(),
        brenda_client=Counted(),
    )
    assert calls == ["P52270"]
    assert indices == [1, 0, 1]
    assert len(answers[0]) == 4 and answers == [answers[0]] * 3


def test_native_activation_placeholder_and_shared_reference_scope():
    def mapping(acc):
        return map_modulators(
            brenda.get_modulators(acc, client=brenda.FixtureBrendaClient())
        )

    acts = mapping("Q9JMH6")["source_assertions"]
    assert [a["normalized_value"]["effect"] for a in acts] == ["activates"] * 2
    facts = mapping("Q9P2T1")["source_assertions"]
    generic = [a for a in facts if a["normalized_value"]["compound_id"] == "174770"]
    assert {a["normalized_value"]["effect"] for a in generic} == {
        "activates",
        "inhibits",
    }
    assert all(a["normalized_value"]["compound_name"] is None for a in generic)
    assert sorted(len(a["normalized_value"]["shared_references"]) for a in generic) == [
        1,
        2,
    ]
    assert all(
        a["asserted_value"]["bindings"][0]["label"]["value"] == "more" for a in generic
    )
    assert not mapping("P69905")["source_assertions"]


def test_optional_compound_and_reference_do_not_erase_roles():
    payload = json.loads(NATIVE)
    row = payload["results"]["bindings"][0]
    for key in ("compound", "label", "reference", "pmid"):
        del row[key]
    answer = protein(brenda=True, brenda_client=Client(payload)).get(
        enzyme_modulators=True
    )
    assert answer[0]["compound_id"] is None and answer[0]["compound_name"] is None
    assert answer[0]["shared_references"] == []


def test_no_request_empty_failed_and_truncated():
    no = protein(brenda_client=Client(None))
    assert no.get(enzyme_modulators=True, output="both").status == "not_queried"
    assert no.ligand_report()["rule"] == "protein_ligand_report@1"
    blank = json.loads(NATIVE)
    blank["results"]["bindings"] = []
    for payload, status, value in [
        (blank, "not_stated", []),
        (None, "unavailable", None),
    ]:
        with (
            pytest.warns(EnrichmentFailedWarning) if payload is None else nullcontext()
        ):
            card = protein(brenda=True, brenda_client=Client(payload))
        answer = card.get(enzyme_modulators=True, output="both")
        assert (answer.status, answer.value) == (status, value)
        assert card.get(canonical_sequence=True)
    payload = json.loads(NATIVE)
    rows = payload["results"]["bindings"]
    rows[:] = [
        dict(
            rows[0],
            role={
                "type": "uri",
                "value": f"https://purl.dsmz.de/brenda/inhibitor/{i + 1}",
            },
        )
        for i in range(MODULATOR_LIMIT + 1)
    ]
    result = brenda.get_modulators("P52270", client=Client(payload))
    assert result["truncated"] and result["record"] == payload
    assert len(map_modulators(result)["source_assertions"]) == MODULATOR_LIMIT
    rows[-1]["effect"] = None
    with pytest.raises(ConnectorError):
        brenda.get_modulators("P52270", client=Client(payload))


def test_cut_inside_one_role_keeps_partial_reference_coverage():
    payload = json.loads(NATIVE)
    rows = payload["results"]["bindings"]
    rows[:] = [
        dict(
            rows[0],
            reference={
                "type": "uri",
                "value": f"https://purl.dsmz.de/brenda/reference/{i + 10000}",
            },
        )
        for i in range(MODULATOR_LIMIT + 1)
    ]
    with pytest.warns(EnrichmentTruncatedWarning):
        card = protein(brenda=True, brenda_client=Client(payload))
    answer = card.get(enzyme_modulators=True, output="both")
    assert answer.status == "partial"
    assert answer.coverage[0]["count"] == 1
    assert answer.coverage[0]["basis"]["truncated_for"] == ["uniprot:P52270"]
    assert card.quality["enrichments"][0]["count"] == MODULATOR_LIMIT
    assert len(answer.value) == 1
    assert len(answer.value[0]["shared_references"]) == MODULATOR_LIMIT
    report = card.ligand_report()
    assert report["enzyme_modulators"][0]["source_assertion_ids"]
    assert answer.coverage[0] in report["coverage"]
    explained = card.explain_knowledge_state("annotations.enzyme_modulators")
    assert explained["rows"][0]["row"] == answer.coverage[0]
    direct = sab.get(
        "uniprot_id:P52270",
        enzyme_modulators=True,
        output="both",
        uniprot_client=FixtureUniProtClient(),
        brenda_client=Client(payload),
    )[0]
    assert direct.status == "partial" and direct.coverage == answer.coverage


@pytest.mark.parametrize(
    "acc", ["P52270-2", "1TCD", "P52270> } UNION {", None, "5.3.1.1"]
)
@pytest.mark.parametrize("skip", [True, False])
def test_exact_accession_before_request(acc, skip):
    with pytest.raises((ArgumentError, ConnectorError)):
        brenda.get_modulators(acc, client=Client(None), skip_digestion=skip)


@pytest.mark.parametrize(
    "field,bad",
    [
        (
            "accession",
            {"type": "uri", "value": "http://purl.uniprot.org/uniprot/P60174"},
        ),
        (
            "role",
            {"type": "uri", "value": "https://purl.dsmz.de/brenda/activator/80996"},
        ),
        (
            "effect",
            {"type": "uri", "value": "https://purl.dsmz.de/schema/isCofactorOf"},
        ),
        ("compound", {"type": "literal", "value": "BTS"}),
        ("reference", None),
        ("pmid", {"type": "literal", "value": "n/a"}),
    ],
)
def test_foreign_or_malformed_binding_rejected(field, bad):
    payload = json.loads(NATIVE)
    payload["results"]["bindings"][-1][field] = bad
    with pytest.raises(ConnectorError):
        brenda.get_modulators("P52270", client=Client(payload))


def test_query_binding_and_native_archive_replay(monkeypatch, tmp_path):
    from sabueso.tools.db import _http

    calls = []

    def wire(request, **kwargs):
        calls.append(request.full_url)
        response = io.BytesIO(NATIVE)
        response.status = 200
        response.headers = Message()
        return response

    monkeypatch.setattr(_http, "_urlopen", wire)
    archive = sab.RetrievalArchive(tmp_path / "roles.sqlite")
    with archive.recording():
        first = brenda.get_modulators("P52270")
    with archive.replaying():
        replay = brenda.get_modulators("P52270")
    assert len(calls) == 1
    assert parse_qs(urlparse(calls[0]).query) == {
        "query": [modulator_query("P52270")["sparql"]],
        "format": ["json"],
    }
    assert map_modulators(first) == map_modulators(replay)
    assert replay["acquisition_trace"]["records"][0]["network_attempts"] == 0
    assert first["acquisition_trace"]["records"][0]["count"] == 4
    for key, value in [
        ("source", "Other"),
        ("kind", "enzyme_class"),
        ("query", modulator_query("P60174")),
        ("truncated", True),
    ]:
        changed = deepcopy(first)
        changed[key] = value
        with pytest.raises(ConnectorError):
            map_modulators(changed)
        with pytest.raises(ConnectorError):
            brenda.get_modulators(
                "P52270", client=Client(first["record"], **{key: value})
            )
