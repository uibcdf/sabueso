"""Synthetic Search API pages, original PDB entry and header records. Never send a sequence."""

import io
import json
from copy import deepcopy
from hashlib import sha256

import pytest

import sabueso as sab
from sabueso.core.errors import ArgumentError, ConnectorError
from sabueso.core.snapshot import canonical_json
from sabueso.tools.db import _http, rcsb

STRUCTURES = "temp_data/rcsb_structural_context"
SEQUENCE = "ACDEFGHIKLMNPQRSTVWYACDEFGHIKLMNPQRSTVWY"
WHEN = "2026-12-11T00:00:00+00:00"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    monkeypatch.setattr(
        _http, "_urlopen", lambda *a, **k: pytest.fail("Unplanned source access")
    )
    monkeypatch.setattr(
        rcsb.FixtureRCSBClient,
        "fetch_coordinate_reference",
        lambda *a, **k: pytest.fail("Coordinate request"),
    )


def page(*ids, total=None):
    return {
        "total_count": len(ids) if total is None else total,
        "result_set": [{"identifier": i} for i in ids],
    }


class Pages:
    def __init__(self, *pages):
        self.pages = iter(pages)
        self.queries = []

    def search_sequence(self, query):
        self.queries.append(query)
        response = next(self.pages)
        if isinstance(response, Exception):
            raise response
        return {"record": response, "retrieved_at": WHEN}


class Answer(io.BytesIO):
    headers = {"Content-Type": "application/json"}
    status = 200


def test_no_sequence_transmission_without_strict_consent(tmp_path):
    for client in (None, rcsb.OnlineRCSBClient()):
        result = rcsb.get_homologs(SEQUENCE, client=client)
        assert (
            result["status"] == "not_queried"
            and not result["acquisition_trace"]["records"]
        )
        assert SEQUENCE not in str(result)
    archive = sab.RetrievalArchive(tmp_path / "search.db")
    with archive.recording():
        assert rcsb.get_homologs(SEQUENCE)["status"] == "not_queried"
    with archive.replaying():
        missed = rcsb.get_homologs(SEQUENCE)
        assert missed["status"] == "unavailable" and missed["reason"] == "archive_miss"
    with pytest.raises(ArgumentError):
        rcsb.get_homologs(SEQUENCE, allow_remote=1, skip_digestion=True)


@pytest.mark.parametrize(
    "bad",
    [
        {"limit": 0},
        {"page_size": 10001},
        {"evalue_cutoff": 0},
        {"identity_cutoff": 1.2},
        {"allow_remote": "yes"},
        {"page_size": True},
    ],
)
def test_invalid_arguments_refused(bad):
    with pytest.raises(ArgumentError):
        rcsb.get_homologs(SEQUENCE, **bad)


def test_unsupported_input_and_client():
    for value in ["CCC", ">sequence\n" + SEQUENCE, SEQUENCE + "!"]:
        assert rcsb.get_homologs(value, allow_remote=True)["status"] == "unsupported"
    assert rcsb.get_homologs(SEQUENCE, client=object())["status"] == "unsupported"


def test_paging_archive_and_preservation(tmp_path, monkeypatch):
    archive = sab.RetrievalArchive(tmp_path / "search.db")
    requests = []
    first = page("1TCD_1", "1TPD_1", total=3)
    context = {
        "query_beg": 2,
        "query_end": 31,
        "subject_beg": 4,
        "subject_end": 33,
        "sequence_identity": 0.75,
        "query_coverage": 0.81,
        "evalue": 0.0,
        "bitscore": 42,
    }
    first["result_set"][1].update(
        score=0.94,
        services=[
            {
                "service_type": "sequence",
                "nodes": [
                    {
                        "node_id": 0,
                        "original_score": 42,
                        "norm_score": 0.6,
                        "match_context": [context, {"subject_beg": 7}],
                    }
                ],
            }
        ],
    )
    second = page("6TIM_1", total=3)

    def fetch(request, timeout):
        assert (
            request.get_method() == "POST"
            and request.full_url == "https://search.rcsb.org/rcsbsearch/v2/query"
        )
        posted = json.loads(request.data)
        requests.append(posted)
        assert posted["query"]["parameters"] == {
            "sequence_type": "protein",
            "identity_cutoff": 0.5,
            "evalue_cutoff": 0.01,
            "value": SEQUENCE,
        }
        assert posted["return_type"] == "polymer_entity"
        assert posted["request_options"]["results_verbosity"] == "verbose"
        assert posted["request_options"]["results_content_type"] == ["experimental"]
        return Answer(json.dumps(first if len(requests) == 1 else second).encode())

    params = dict(limit=3, page_size=2, identity_cutoff=0.5, evalue_cutoff=0.01)
    with monkeypatch.context() as m:
        m.setattr(_http, "_urlopen", fetch)
        with archive.recording():
            original = rcsb.get_homologs(SEQUENCE.lower(), allow_remote=True, **params)
        with archive.recording():
            m.setattr(
                _http,
                "_urlopen",
                lambda request, timeout: Answer(json.dumps(page()).encode()),
            )
            assert (
                rcsb.get_homologs(SEQUENCE, allow_remote=True, **params)["status"]
                == "empty"
            )
    assert [r["request_options"]["paginate"] for r in requests] == [
        {"start": 0, "rows": 2},
        {"start": 2, "rows": 1},
    ]
    assert SEQUENCE not in str(original)
    assert (
        original["status"] == "success"
        and original["complete"]
        and not original["truncated"]
    )
    assert original["total_count"] == 3
    assert original["pages"][0]["record"] == first
    assert original["query"]["sequence_sha256"] == sha256(SEQUENCE.encode()).hexdigest()
    a, b, c = original["hits"]
    assert a["alignments"] == [] and a["score"] is None
    assert b["alignments"][0]["match_context"] == [context, {"subject_beg": 7}]
    assert b["assertion"]["asserted_value"] == first["result_set"][1]
    assert b["score"] == 0.94 and c["index"] == 2
    with archive.replaying(of=original["retrievals"]):
        again = rcsb.get_homologs(SEQUENCE, **params)
    for key in ("hits", "pages", "query", "status"):
        assert original[key] == again[key]
    assert [r["access"] for r in again["acquisition_trace"]["records"]] == [
        "replay",
        "replay",
    ]


def test_no_content_is_empty_and_invalid_body_is_unavailable(monkeypatch):
    def empty(*a, **k):
        answer = Answer(b"")
        answer.status = 204
        return answer

    monkeypatch.setattr(_http, "_urlopen", empty)
    result = rcsb.get_homologs(SEQUENCE, allow_remote=True)
    assert result["status"] == "empty" and result["total_count"] == 0
    assert result["pages"][0]["http_status"] == 204
    monkeypatch.setattr(_http, "_urlopen", lambda *a, **k: Answer(b"<html>"))
    assert rcsb.get_homologs(SEQUENCE, allow_remote=True)["status"] == "unavailable"


@pytest.mark.parametrize(
    ("pages", "status", "reason"),
    [
        ([page()], "empty", None),
        ([ConnectorError("failure")], "unavailable", "page_unavailable"),
        ([{"total_count": True}], "unavailable", "page_unavailable"),
        ([page("1TPD")], "unavailable", "page_unavailable"),
        ([page("1TPD_1", "1TCD_1", total=1)], "unavailable", "page_unavailable"),
        ([page("1TPD_1", total=3)], "partial", "short_page"),
        (
            [page("1TPD_1", "1TCD_1", total=3), ConnectorError("failed")],
            "partial",
            "page_unavailable",
        ),
        (
            [page("1TPD_1", "1TCD_1", total=3), page("1TPD_1", total=3)],
            "partial",
            "repeated_identifier",
        ),
        (
            [page("1TPD_1", "1TCD_1", total=3), page("1SUX_1", total=4)],
            "partial",
            "total_count_changed",
        ),
        (
            [page("1TPD_1", "1TCD_1", total=4), page("1SUX_1", total=4)],
            "partial",
            "limit_reached",
        ),
    ],
)
def test_partial_and_failed_pages(pages, status, reason):
    result = rcsb.get_homologs(SEQUENCE, client=Pages(*pages), page_size=2, limit=3)
    assert result["status"] == status and result["reason"] == reason
    assert result["complete"] == (status == "empty")
    if status == "partial":
        assert result["hits"][0]["identifier"] == "1TPD_1"
        assert result["truncated"]


def test_exact_card_and_public_assemblies_are_distinct(tmp_path):
    card = sab.create_protein_card("P52270", data_dir="temp_data")
    before = card.pinned_ref()
    raw = page("1TCD_1", "1TPD_1", "6TIM_1", "1MSS_1")
    client = Pages(raw)
    res = rcsb.get_homologs(card, client=client)
    assert res["status"] == "success" and res["query"]["card_ref"] == before
    assert res["query"]["namespace"] == "uniprot"
    assert card.get(canonical_sequence=True) not in str(client.queries)
    assert "accession" not in client.queries[0]
    fixture = rcsb.FixtureRCSBClient(tmp_path, retrieved_at=WHEN)
    path = (
        tmp_path
        / "rcsb_search"
        / (sha256(canonical_json(client.queries[0]).encode()).hexdigest() + ".json")
    )
    path.parent.mkdir()
    path.write_text(json.dumps(raw))
    assert rcsb.get_homologs(card, client=fixture)["hits"] == res["hits"]
    assert (
        rcsb.get_homologs(card, client=fixture, identity_cutoff=0.8)["status"]
        == "unavailable"
    )
    own, homolog, other, construct = res["hits"]
    structures = rcsb.FixtureRCSBClient(STRUCTURES)
    assert rcsb.get_template_assemblies(own, client=structures)["entity"][
        "uniprot_ids"
    ] == ["P52270"]
    found = rcsb.get_template_assemblies(homolog, client=structures)
    assert found["status"] == "acquired"
    assert (
        found["entity"]["uniprot_ids"] == ["P04789"]
        and found["hit_pin"] == homolog["pin"]
    )
    assert found["entry_ref"] and found["entry_revision"]
    assert [
        (r["assembly_id"], r["entity_copies"]["value"]) for r in found["assemblies"]
    ] == [("1", 2), ("2", 1), ("3", 2)]
    for assembly in found["assemblies"]:
        assert "target_copies" not in assembly
        assert assembly["assembly_ref"] and assembly["sources"]
        copies = [
            assembly["occurrences"][i] for i in assembly["entity_occurrence_indices"]
        ]
        assert len(
            {(row["label_asym_id"], tuple(row["operator_ids"])) for row in copies}
        ) == len(copies)
        assert all("target" not in row["member"] for row in copies)
    other_entry = rcsb.get_template_assemblies(other, client=structures)
    assert any(a["ligands"]["value"] for a in other_entry["assemblies"])
    assert rcsb.get_template_assemblies(construct, client=structures)[
        "construct_differences"
    ]
    assert card.pinned_ref() == before
    with pytest.raises(ArgumentError):
        rcsb.get_template_assemblies(homolog, client=structures, operation_budget=1)
    changed = deepcopy(homolog)
    changed["entity_id"] = "2"
    with pytest.raises(ArgumentError):
        rcsb.get_template_assemblies(changed, client=structures)


def test_preserve_unknown_members_and_missing_entries(tmp_path):
    hit = rcsb.get_homologs(SEQUENCE, client=Pages(page("1TPD_99")))["hits"][0]
    missing = rcsb.get_template_assemblies(hit, client=rcsb.FixtureRCSBClient(tmp_path))
    assert missing["status"] == "unavailable"
    mismatch = rcsb.get_template_assemblies(
        hit, client=rcsb.FixtureRCSBClient(STRUCTURES)
    )
    assert mismatch["status"] == "conflicting" and mismatch["entity"] is None
    assert all(a["entity_copies"]["value"] is None for a in mismatch["assemblies"])


def test_exact_refseq_does_not_acquire_an_experimental_relationship():
    from sabueso.tools.db import refseq

    card = sab.get_card(
        "XP_628120.1",
        refseq_client=refseq.FixtureRefSeqClient("temp_data/refseq_context"),
    )
    client = Pages(page("1TCD_1"))
    report = rcsb.get_homologs(card, client=client)
    assert report["query"]["namespace"] == "refseq"
    assert report["query"]["accession"] == "XP_628120.1"
    assert report["query"]["sources"][0]["name"] == "NCBI RefSeq"
    assert report["status"] == "success"
    assert card.relationships("has_structure") == []


def test_template_reading_replays_its_entry_and_header(tmp_path, monkeypatch):
    from pathlib import Path

    hit = rcsb.get_homologs(SEQUENCE, client=Pages(page("1TPD_1")))["hits"][0]
    archive = sab.RetrievalArchive(tmp_path / "entry.db")

    def fetch(request, timeout):
        if request.full_url == rcsb.RCSB_GRAPHQL:
            assert json.loads(request.data)["variables"] == {"id": "1TPD"}
            entry = json.loads((Path(STRUCTURES) / "rcsb/1TPD.json").read_bytes())
            return Answer(json.dumps({"data": {"entry": entry}}).encode())
        assert request.full_url == "https://files.rcsb.org/download/1tpd-noatom.xml.gz"
        return Answer((Path(STRUCTURES) / "rcsb_headers/1TPD.xml.gz").read_bytes())

    with monkeypatch.context() as m:
        m.setattr(_http, "_urlopen", fetch)
        with archive.recording():
            original = rcsb.get_template_assemblies(hit)
    assert (
        original["status"] == "acquired" and len(original["retrievals"]["records"]) == 2
    )
    with archive.replaying(of=original["retrievals"]):
        again = rcsb.get_template_assemblies(hit)
    assert original["assemblies"] == again["assemblies"]
    assert original["entry_ref"] == again["entry_ref"]
    assert [r["access"] for r in again["acquisition_trace"]["records"]] == [
        "replay",
        "replay",
    ]


@pytest.mark.parametrize(
    "wrong",
    [
        {"http_status": 204},
        {"query": {"start": 12}},
        {"source": "another"},
        {"kind": "entry"},
    ],
)
def test_refuse_inconsistent_supplied_search_envelope(wrong):
    class Client:
        def search_sequence(self, query):
            return {"record": page("1TPD_1"), **wrong}

    report = rcsb.get_homologs(SEQUENCE, client=Client())
    assert report["status"] == "unavailable" and not report["hits"]


def test_card_without_its_exact_sequence_support_cannot_submit():
    card = sab.create_protein_card("P52270", data_dir="temp_data")
    value = card.get("sequence.primary")
    value["value"] = "A" * len(value["value"])
    result = rcsb.get_homologs(card, allow_remote=True)
    assert result["status"] == "unsupported"
