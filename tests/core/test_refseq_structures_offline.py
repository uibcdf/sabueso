"""A source link can be reported without promoting it to molecular identity."""

import hashlib
import json
import socket
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

import pytest

import sabueso as sab
from sabueso.core.errors import ArgumentError, ConnectorError
from sabueso.tools.db import _http, alphafold, mmdb, refseq, uniprot

DATA = Path("temp_data/refseq_context")
XP = "XP_628120.1"
NP = "NP_010335.1"


def _card(accession=XP):
    return sab.get_card(accession, refseq_client=refseq.FixtureRefSeqClient(DATA))


def _lookup(card, **overrides):
    options = dict(
        mmdb_client=mmdb.FixtureMMDBClient(DATA),
        uniprot_client=uniprot.FixtureUniProtClient(DATA / "uniprot"),
        alphafold_client=alphafold.FixtureAlphaFoldClient(DATA),
    )
    return card.refseq_structure_references(**(options | overrides))


def _forbid(*args, **kwargs):
    pytest.fail("Unexpected network or downstream lookup.")


def test_exact_reference_is_detached_and_lazy(monkeypatch):
    monkeypatch.setattr(socket.socket, "connect", _forbid)
    monkeypatch.setattr(alphafold, "get_prediction_candidates", _forbid)
    card = _card()
    original = card.pinned_ref()
    result = _lookup(card)
    assert original == result["card_ref"] == card.pinned_ref()
    assert result["rule"] == "refseq_structure_references@1"
    support = card.source_assertion_store.get(result["accession_source_assertion_id"])
    assert support["asserted_value"] == XP
    exp = result["experimental"]
    assert exp["status"] == "acquired"
    link, pdb = exp["source_assertions"]
    assert exp["entries"] == [
        {
            "entry_ref": "pdb:3KRS",
            "mmdb_id": "78490",
            "source_assertion_ids": [link["id"], pdb["id"]],
        }
    ]
    assert link["subject_ref"] == "refseq:" + XP
    assert link["asserted_value"]["linksetdbs"][0]["links"] == ["78490"]
    assert pdb["subject_ref"] == "mmdb:78490"
    for assertion, filename in ((link, XP), (pdb, "78490")):
        raw = (DATA / "mmdb" / f"{filename}.json").read_bytes()
        assert (
            assertion["source_metadata"]["record_sha256"]
            == hashlib.sha256(raw).hexdigest()
        )
    pred = result["predicted"]
    assert pred["status"] == "absent" and pred["total"] == 0
    assert pred["model_status"] == "not_queried"
    assert (
        pred["source_assertions"][0]["source_metadata"]["source_version"] == "2026_04"
    )
    assert [r["source"] for r in result["acquisition_trace"]["records"]] == [
        "NCBI MMDB",
        "NCBI MMDB",
        "UniProt",
    ]
    assert card.pdb_entries() == card.relationships("same_as") == []
    assert card.get(uniprot_accession=True) is None


def test_one_explicit_pointer_receives_versioned_metadata_without_files(monkeypatch):
    monkeypatch.setattr(socket.socket, "connect", _forbid)
    monkeypatch.setattr(alphafold, "open_prediction_bundle", _forbid)
    card = _card(NP)
    report = _lookup(card)
    assert len(report["experimental"]["entries"]) == 8
    pred = report["predicted"]
    assert pred["status"] == pred["complexes_status"] == "acquired"
    assert pred["pointers"][0]["alphafold_ids"] == ["P00942"]
    assert [(m["model_id"], m["version"]) for m in pred["models"]] == [
        ("AF-P00942-F1", 6),
        ("AF-0000000066251772", 1),
    ]
    for model in pred["models"]:
        assert all(
            a["source_metadata"]["query"]["accession"] == "P00942"
            for a in model["source_assertions"]
        )
    assert card.relationships("has_predicted_structure") == []
    assert report["card_ref"] == card.pinned_ref()


def test_three_native_alternatives_never_elect_the_reviewed_entry(monkeypatch):
    monkeypatch.setattr(alphafold, "get_prediction_candidates", _forbid)
    from sabueso.core.refseq_structures import _predicted

    pred = _predicted(
        "NP_000356.1", uniprot.FixtureUniProtClient(DATA / "uniprot"), None
    )
    assert pred["status"] == "ambiguous"
    assert [p["uniprot_accession"] for p in pred["pointers"]] == [
        "P60174",
        "Q53HE2",
        "V9HWK1",
    ]
    assert pred["pointers"][0]["isoform_id"] == "P60174-1"


@pytest.mark.parametrize(
    "change,status",
    [
        ("wrong_version", "absent"),
        ("no_total", "partial"),
        ("more_results", "partial"),
        ("isoform", "unavailable"),
        ("missing_target", "absent"),
        ("wrong_target", "ambiguous"),
        ("wrong_query", "retrieval_failed"),
        ("inactive", "retrieval_failed"),
    ],
)
def test_a_search_hit_alone_cannot_start_a_model_lookup(change, status, monkeypatch):
    monkeypatch.setattr(alphafold, "get_prediction_candidates", _forbid)
    client = uniprot.FixtureUniProtClient(DATA / "uniprot")
    page = client.refseq_links(NP)
    row = page["results"][0]
    refs = row["uniProtKBCrossReferences"]
    if change == "wrong_version":
        refs[0]["id"] = "NP_010335.2"
    elif change == "isoform":
        refs[0]["isoformId"] = "P00942-2"
    elif change == "missing_target":
        refs.pop()
    elif change == "wrong_target":
        refs[1]["id"] = "P60174"
    elif change == "no_total":
        page["total"] = None
    elif change == "more_results":
        page["total"] = 2
    elif change == "inactive":
        row["entryType"] = "Inactive"
    else:
        page["query"] = "xref:refseq-NP_010335.2"
    monkeypatch.setattr(client, "refseq_links", lambda identifier: page)
    out = _lookup(_card(NP), uniprot_client=client)["predicted"]
    assert out["status"] == status
    assert out["model_status"] == "not_queried"


@pytest.mark.parametrize(
    "change,status",
    [
        ("empty", "absent"),
        ("wrong_version", "retrieval_failed"),
        ("related", "retrieval_failed"),
        ("duplicate", "retrieval_failed"),
        ("native_error", "retrieval_failed"),
        ("warning", "retrieval_failed"),
        ("wrong_uid", "partial"),
        ("wrong_row", "partial"),
        ("summary_unavailable", "partial"),
        ("same_entry", "ambiguous"),
        ("many", "partial"),
    ],
)
def test_native_scope_and_missing_summaries(change, status, monkeypatch):
    client = mmdb.FixtureMMDBClient(DATA)
    packet, _, _ = client.links(XP)
    group = packet["linksets"][0]
    links = group["linksetdbs"][0]
    if change == "empty":
        del group["linksetdbs"]
    elif change == "wrong_version":
        group["ids"] = ["XP_628120.2"]
    elif change == "related":
        links["linkname"] = "protein_structure_related"
    elif change == "duplicate":
        links["links"] *= 2
    elif change == "native_error":
        group["ERROR"] = "unavailable"
    elif change == "warning":
        packet["warninglist"] = ["partial"]
    elif change == "same_entry":
        links["links"].append("1234")
    elif change == "many":
        links["links"] = [str(i + 1) for i in range(101)]

    def summaries(ids):
        if change == "summary_unavailable":
            raise ConnectorError("simulated")
        assert change in {"wrong_uid", "wrong_row", "same_entry", "many"}
        assert len(ids) <= 100
        result = {"uids": list(reversed(ids))}
        for uid in ids:
            result[uid] = {
                "uid": uid,
                "pdbacc": "3KRS"
                if change == "same_entry"
                else f"{1000 + int(uid) % 1000}",
            }
        if change == "wrong_uid":
            result["uids"] = ["9"]
        if change == "wrong_row":
            result["78490"]["uid"] = "9"
        return {"header": {"type": "esummary"}, "result": result}, "fixture", "a" * 64

    monkeypatch.setattr(
        client, "links", lambda accession: (packet, "fixture", "b" * 64)
    )
    monkeypatch.setattr(client, "summaries", summaries)
    exp = _lookup(_card(), mmdb_client=client)["experimental"]
    assert exp["status"] == status
    if change == "many":
        assert len(exp["mmdb_ids"]) == 101
        assert len(exp["entries"]) == 100
        assert exp["entries"][0]["mmdb_id"] == "1"
    elif change == "same_entry":
        assert [r["mmdb_id"] for r in exp["entries"]] == ["78490", "1234"]
    else:
        assert exp["entries"] == []
    if status == "partial":
        assert exp["source_assertions"][0]["subject_ref"] == "refseq:" + XP


def test_unavailable_fixtures_and_provider_failure_are_independent(tmp_path):
    result = _lookup(
        _card(),
        mmdb_client=mmdb.FixtureMMDBClient(tmp_path),
        uniprot_client=uniprot.FixtureUniProtClient(DATA / "uniprot", failing={XP}),
    )
    assert result["experimental"]["status"] == "unavailable"
    assert result["predicted"]["status"] == "retrieval_failed"
    result = _lookup(
        _card(NP), alphafold_client=alphafold.FixtureAlphaFoldClient(tmp_path)
    )
    assert result["predicted"]["model_status"] == "unavailable"
    assert result["predicted"]["pointers"][0]["uniprot_accession"] == "P00942"
    assert result["experimental"]["status"] == "acquired"


def test_input_and_uid_guards_precede_retrieval(monkeypatch):
    monkeypatch.setattr(_http, "_open", _forbid)
    card = _card()
    with pytest.raises(ArgumentError):
        card.refseq_structure_references(mmdb_client="ncbi")
    with pytest.raises(ArgumentError):
        mmdb.get_structure_links("XP_628120")
    with pytest.raises(ArgumentError):
        uniprot.get_refseq_links("XP_628120")
    for invalid in (["1", "1"], ["../x"], ["1,2"], ["0"], list(range(1, 102))):
        with pytest.raises(ArgumentError):
            mmdb.get_summaries(invalid)
    support = card.get("identifiers.refseq")["source_assertion_ids"][0]
    card.source_assertion_store.get(support)["subject_ref"] = "refseq:XP_628120.2"
    with pytest.raises(ArgumentError):
        card.refseq_structure_references()


def test_error_closes_response_and_does_not_expose_ncbi_key(monkeypatch):
    stream = BytesIO(b"failure")

    def fail(*args, **kwargs):
        raise HTTPError(
            "https://example.org/?api_key=secret", 403, "secret", {}, stream
        )

    monkeypatch.setattr(mmdb, "urlopen", fail)
    with pytest.raises(ConnectorError) as error:
        mmdb.get_structure_links(XP, client=mmdb.OnlineMMDBClient(api_key="secret"))
    assert stream.closed
    assert "secret" not in str(error.value.acquisition_trace)


def test_replay_of_exact_card_and_pinned_reports(tmp_path, monkeypatch):
    def download(request, timeout, sleep):
        parsed = urlsplit(request.full_url)
        params = parse_qs(parsed.query)
        headers = {}
        if parsed.path.endswith("/elink.fcgi"):
            assert params["idtype"] == ["acc"] and params["linkname"] == [
                "protein_structure"
            ]
            raw = (DATA / "mmdb" / f"{NP}.json").read_bytes()
        elif parsed.path.endswith("/esummary.fcgi"):
            ids = params["id"][0].replace(",", "_")
            raw = (DATA / "mmdb" / f"{ids}.json").read_bytes()
        elif parsed.path.endswith("/uniprotkb/search"):
            page = json.loads((DATA / "uniprot" / "refseq" / f"{NP}.json").read_bytes())
            assert params["query"] == [page["query"]]
            headers = {"X-Total-Results": "1", "X-UniProt-Release": page["release"]}
            raw = json.dumps({"results": page["results"]}).encode()
        else:
            assert parsed.path.endswith("/prediction/P00942")
            assert params["include_complexes"] == ["true"]
            raw = (DATA / "alphafold" / "P00942-complexes.json").read_bytes()
        return _http.Answer(raw, 200, headers, "")

    monkeypatch.setattr(_http, "_open", download)
    archive = sab.RetrievalArchive(tmp_path / "source.sqlite")
    store = sab.KnowledgeStore(tmp_path / "cards.sqlite")
    card = _card(NP)
    with archive.recording():
        original = card.refseq_structure_references()
    reopened = store.load(store.save(card))
    monkeypatch.setattr(_http, "_open", _forbid)
    with archive.replaying(of=original["retrievals"]):
        replay = reopened.refseq_structure_references()
    assert len(original["retrievals"]["records"]) == 4
    assert replay["retrievals"]["records"] == original["retrievals"]["records"]
    assert original["predicted"]["status"] == "acquired"
    for key in (
        "rule",
        "card_ref",
        "experimental",
        "predicted",
        "accession_source_assertion_id",
    ):
        assert replay[key] == original[key]


@pytest.mark.parametrize("change", ["foreign", "no_version", "incomplete"])
def test_uncertain_model_binding_does_not_pass_as_complete(change, monkeypatch):
    client = alphafold.FixtureAlphaFoldClient(DATA)
    response = client.prediction("P00942", include_complexes=True)
    first = response["record"][0]
    if change == "foreign":
        first["uniprotAccession"] = "P60174"
    elif change == "no_version":
        del first["latestVersion"]
    else:
        first.pop("chainId")
    monkeypatch.setattr(client, "prediction", lambda *args, **kwargs: response)
    pred = _lookup(_card(NP), alphafold_client=client)["predicted"]
    assert pred["model_status"] == "partial"
    if change != "incomplete":
        assert [m["model_id"] for m in pred["models"]] == ["AF-0000000066251772"]
        assert pred["unresolved_models"][0]["model_id"] == "AF-P00942-F1"


def test_open_entry_explicitly_and_keep_deleted_accession_historical(monkeypatch):
    from sabueso.tools.db import rcsb

    refs = _lookup(_card())
    entry = sab.get_tile(
        refs["experimental"]["entries"][0]["entry_ref"],
        rcsb_client=rcsb.FixtureRCSBClient(DATA),
    )
    card = sab.get_card(
        XP,
        pdb_entry=entry,
        refseq_client=refseq.FixtureRefSeqClient(DATA),
        uniprot_client=uniprot.FixtureUniProtClient(DATA / "uniprot"),
    )
    assert (
        card.quality["refseq_pdb_context"]["historical_uniprot"][0]["reason"]
        == "DELETED"
    )
    monkeypatch.setattr(alphafold, "get_prediction_candidates", _forbid)
    report = _lookup(card)
    assert report["predicted"] == refs["predicted"]
    assert report["card_ref"] != refs["card_ref"]


def test_replay_with_no_archived_sources_is_not_a_negative_search(
    tmp_path, monkeypatch
):
    card = _card()
    monkeypatch.setattr(_http, "_open", _forbid)
    with sab.RetrievalArchive(tmp_path / "empty.sqlite").replaying():
        result = card.refseq_structure_references()
    for branch in ("experimental", "predicted"):
        assert result[branch]["status"] == "unavailable"
        assert result[branch]["reason"] == "NotArchivedError"


def test_malformed_json_and_explicit_empty_entrez_response(monkeypatch):
    raw = b'{"header":{"type":"elink"},"linksets":[{"ids":["XP_628120.1"],"dbfrom":"protein"}]}'
    monkeypatch.setattr(mmdb, "urlopen", lambda *args, **kwargs: BytesIO(raw))
    result = mmdb.get_structure_links(XP)
    assert result["acquisition_trace"]["records"][0]["outcome"] == "empty"
    monkeypatch.setattr(
        mmdb,
        "urlopen",
        lambda *args, **kwargs: BytesIO(b'{"linksets":[],"linksets":[]}'),
    )
    with pytest.raises(ConnectorError):
        mmdb.get_structure_links(XP)
