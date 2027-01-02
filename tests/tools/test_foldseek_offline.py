"""Synthetic web responses reflecting MMseqs2-App 0e8a0806. No search jobs."""

import io
import json
import socket
from copy import deepcopy
from email.message import Message
from hashlib import sha256
from urllib.error import HTTPError

import pytest

import sabueso as sab
from sabueso.core.errors import ArgumentError, ConnectorError, StorageError
from sabueso.tools.db import _http
from sabueso.tools.db import foldseek as fs

DATABASES = [
    dict(name="Other", path="pdb", interface=False, status="COMPLETE"),
    dict(
        name="PDB Clustered Interface",
        path="pdb_interface",
        version="20250313",
        interface=True,
        status="COMPLETE",
        default=True,
        complex=True,
    ),
    dict(
        name="HumanPPI Interface",
        path="humanppi_interface",
        version="v0",
        interface=True,
        status="COMPLETE",
    ),
    dict(
        name="AFDB Homodimer Clustered Interface",
        path="afdb_homodimer_interface",
        version="v0",
        interface=True,
        status="COMPLETE",
        default=False,
    ),
]


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def block(*args, **kwargs):
        pytest.fail("Unexpected Foldseek connection")

    monkeypatch.setattr(socket.socket, "connect", block)


def encode(data):
    return json.dumps(data).encode() + b"\n"


def catalog(rows=DATABASES):
    return fs.get_interface_databases(
        client=fs.FixtureFoldseekClient(encode({"databases": rows}))
    )


def alignment(target="5ZFX_C", query="mock_A", **more):
    return dict(
        query=query,
        target=target,
        complexid=7,
        complexqtm=0.52,
        complexttm=0.81,
        qStartPos=2,
        qEndPos=5,
        dbStartPos=11,
        dbEndPos=15,
        qLen=7,
        dbLen=20,
        qAln="TT-AA",
        dbAln="TTSAA",
        targetKey=4,
        score=52.0,
        eval=1.0,
        **more,
    )


def page(blocks, db="pdb_interface"):
    return {
        "type": "interfacesearch",
        "mode": "synthetic",
        "queries": [{"header": "mock_A"}, {"header": "mock_B"}],
        "results": [{"db": db, "alignments": blocks}],
    }


def read(payload, **options):
    return fs.get_interface_results(
        encode(payload), query_ref="synthetic:interface-1", catalog=catalog(), **options
    )


def test_complete_catalog_and_original_indices_with_versioned_snapshot():
    result = catalog()
    assert result["record"]["databases"] == DATABASES
    assert [r["row_index"] for r in result["databases"]] == [1, 2, 3]
    assert [r["clustered"] for r in result["databases"]] == [True, None, True]
    assert result["databases"][-1]["default"] is False
    assert result["source_assertions"][0]["asserted_value"] == DATABASES[1]
    new = deepcopy(DATABASES)
    new[1]["version"] = "next"
    assert (
        catalog(new)["databases"][0]["snapshot_id"]
        != result["databases"][0]["snapshot_id"]
    )
    assert (
        result["receipt"]["sha256"]
        == sha256(encode({"databases": DATABASES})).hexdigest()
    )


def test_only_the_catalog_get_uses_the_transport_and_replays(tmp_path, monkeypatch):
    requests = []

    def wire(request, **kwargs):
        requests.append((request.get_method(), request.full_url, request.data))
        response = io.BytesIO(encode({"databases": DATABASES}))
        response.status = 200
        response.headers = Message()
        return response

    monkeypatch.setattr(_http, "_urlopen", wire)
    archive = sab.RetrievalArchive(tmp_path / "catalog.db")
    with archive.recording():
        a = fs.get_interface_databases()
    with archive.replaying():
        b = fs.get_interface_databases(expected_sha256=a["receipt"]["sha256"])
    assert requests == [("GET", fs.CATALOG_URL, None)]
    assert a["receipt"]["retrieved_at"]
    assert a["catalog_sha256"] == b["catalog_sha256"]
    assert b["acquisition_trace"]["records"][0]["network_attempts"] == 0


def test_two_deposited_assemblies_and_repeated_chain_keep_separate_occurrences():
    blocks = [
        [
            alignment("5zfx-assembly1.cif_A"),
            alignment("5zfx-assembly2.cif_C"),
            alignment("5ZFX_B"),
        ],
        [
            alignment("1TPD_A", query="mock_B"),
            alignment("1TPD_A", query="mock_B"),
            alignment("ambiguous"),
        ],
    ]
    view = read(page(blocks))
    hits = view["results"][0]["alignments"]
    assert view["status"] == "matches" and view["coverage_complete"] is None
    assert [h["target_link"]["assembly_id"] for h in hits[:3]] == ["1", "2", None]
    assert hits[3]["target_link"] == hits[4]["target_link"]
    assert hits[3]["target_link"]["copy"] is None
    assert hits[3]["target_link"]["status"] == "ambiguous_assembly"
    assert hits[3]["indices"] == [0, 1, 0]
    assert hits[3]["source_assertion_ids"] != hits[4]["source_assertion_ids"]
    assert hits[5]["target_link"] == {"status": "unmapped"}
    assert hits[0]["rank"] is None and hits[0]["assignment_id"] == 7
    assert hits[0]["query"]["interface_tm_score"] == 0.52
    assert hits[0]["target"]["interface_tm_score"] == 0.81
    assert hits[0]["query"]["alignment"] == "TT-AA"
    assert hits[0]["target"]["start"] == 11
    assert hits[0]["interface_lddt"] is hits[0]["query"]["coverage"] is None
    assert view["source_assertions"][0]["asserted_value"] == blocks[0][0]
    assert view["record"] == page(blocks)
    assert view["acquisition_trace"]["records"] == []


def test_prediction_label_is_specific_to_its_database_and_omissions_are_retained():
    a = alignment(
        "AF-P52270-F1-model_v6.cif_A", qcov=0, tcov=0.5, interfacelddt=0.87, rank=2
    )
    del a["complexqtm"]
    hit = read(page([[a]], "afdb_homodimer_interface"))["results"][0]["alignments"][0]
    assert hit["target_link"]["model_id"] == "AF-P52270-F1"
    assert hit["target_link"]["version"] == "6"
    assert hit["query"]["coverage"] == 0 and hit["target"]["coverage"] == 0.5
    assert hit["query"]["interface_tm_score"] is None
    assert hit["interface_lddt"] == 0.87 and hit["rank"] == 2
    assert (
        read(page([[a]]))["results"][0]["alignments"][0]["target_link"]["status"]
        == "unmapped"
    )


def test_explicit_pair_and_side_are_not_operators_or_unique_copy_assignments():
    rows = [
        [alignment("12DI_1tpd-assembly1.cif.gz_A_A-2_B title"), alignment("1TPD_A-2")]
    ]
    hits = read(page(rows))["results"][0]["alignments"]
    label = hits[0]["target_link"]
    assert label["assembly_id"] == "1" and label["cluster_label"] == "12DI"
    assert label["pair_labels"] == ["A", "A-2"] and label["side_label"] == "B"
    assert label["operator"] is label["copy"] is None
    assert hits[1]["target_link"]["chain_label"] == "A-2"
    af = read(
        page(
            [[alignment("AF-0000000066251434-model_v1_A_B_A")]],
            "afdb_homodimer_interface",
        )
    )
    model = af["results"][0]["alignments"][0]["target_link"]
    assert model["model_id"] == "AF-0000000066251434" and model["pair_labels"] == [
        "A",
        "B",
    ]
    assert "uniprot" not in model


def test_reopen_exact_bytes_and_explicit_scope():
    original = read(page([[alignment()]]))
    receipt = original["receipt"]
    raw = receipt["text"].encode("utf-8")
    replay = fs.get_interface_results(
        raw,
        query_ref="synthetic:interface-1",
        catalog=json.loads(json.dumps(catalog())),
        expected_sha256=receipt["sha256"],
    )
    assert replay["reading_sha256"] == original["reading_sha256"]
    assert replay["source_assertions"] == original["source_assertions"]
    other = fs.get_interface_results(
        raw, query_ref="synthetic:interface-2", catalog=catalog()
    )
    assert other["reading_sha256"] != original["reading_sha256"]
    with pytest.raises(StorageError):
        fs.get_interface_results(
            raw + b" ",
            query_ref="test",
            catalog=catalog(),
            expected_sha256=receipt["sha256"],
        )
    changed = catalog()
    changed["databases"][0]["version"] = "changed"
    with pytest.raises(StorageError):
        fs.get_interface_results(raw, query_ref="test", catalog=changed)


def test_explicit_empty_is_distinct_from_incomplete_and_unavailable(monkeypatch):
    assert read(page([]))["status"] == "no_matches"
    assert read(page(None))["status"] == "incomplete"
    assert read(dict(page([]), results=[]))["status"] == "incomplete"
    assert read(dict(page([]), truncated=True))["results"][0]["status"] == "incomplete"

    def fail(*args, **kwargs):
        raise HTTPError(fs.CATALOG_URL, 403, "unavailable", {}, None)

    monkeypatch.setattr(_http, "_urlopen", fail)
    with pytest.raises(ConnectorError, match="403"):
        fs.get_interface_databases()


@pytest.mark.parametrize(
    "bad",
    [
        {"type": "complexsearch"},
        page([{}]),
        page([[{"query": "unknown"}]]),
        page([], "pdb"),
        page([], "unknown"),
        page([[alignment(rank=False)]]),
        dict(
            page([]),
            results=[dict(db="pdb_interface", version="mismatch", alignments=[])],
        ),
        dict(page([]), queries=[{}]),
        dict(page([]), truncated="true"),
        dict(
            page([]),
            results=[{"db": "pdb_interface", "alignments": [], "truncated": 1}],
        ),
        page([[dict(alignment(), complexqtm=float("nan"))]]),
    ],
)
def test_incompatible_results_never_become_an_empty_hit_list(bad):
    with pytest.raises(ConnectorError):
        read(bad)


@pytest.mark.parametrize(
    "bad",
    [
        b"not JSON",
        b'{"databases":[],"databases":[]}',
        b" " * (fs.CATALOG_LIMIT + 1),
        encode({"databases": [{}]}),
        encode({"databases": [DATABASES[1]] * 2}),
    ],
    ids=["text", "duplicate-key", "large", "flag", "duplicate-path"],
)
def test_catalog_guards(bad):
    with pytest.raises(ConnectorError):
        fs.get_interface_databases(client=fs.FixtureFoldseekClient(bad))


@pytest.mark.parametrize(
    "override",
    [
        {"query_ref": ""},
        {"catalog": {}},
        {"result_bytes": "https://example.org"},
        {"expected_sha256": "bad"},
    ],
)
def test_invalid_scopes_are_rejected_before_reads(override):
    args = {
        "query_ref": "mock",
        "catalog": catalog(),
        "result_bytes": encode(page([])),
        **override,
    }
    with pytest.raises(ArgumentError):
        fs.get_interface_results(**args)
