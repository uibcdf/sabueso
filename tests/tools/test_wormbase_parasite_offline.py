"""Synthetic BioMart and FASTA responses. No redistributed genome data."""

import gzip
import json
from email.message import Message
from hashlib import sha256
from io import BytesIO
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode
from xml.etree.ElementTree import fromstring

import pytest

import sabueso as sab
from sabueso.core.errors import (
    ArgumentError,
    ConnectorError,
    NotArchivedError,
    RecordNotFoundError,
    ResponseTooLargeError,
)
from sabueso.tools.db import _http
from sabueso.tools.db import wormbase_parasite as wb

A, B = "testprjna1", "testprjeb2"
DATA = (
    b" \nTableSet\twbps_gene\tAll Species (WBPS19)\t1\t19\t200\t50000\tdefault\tdate\n"
)
FILTERS = b"species_id_1010\tGenome\t[testprjna1,testprjeb2,other]\npfam_pf\tPfam\ninterpro_id\tInterPro\n"
ROW = b"testprjna1\ttest_species_prjna1\t9\tgene1\tid.1\t\n"
ALT = b"testprjeb2\ttest_species_prjeb2\t9\tgene1\tid.1\tUniProtKB:TEST\n"
END = b"[success]\n"
TSV = ROW + ALT + ROW + ROW.replace(b"id.1", b"id.2") + ROW.replace(b"id.1", b"") + END
FASTA = b">id.1 description\r\nAcd\r\nE*\r\n"
ARCHIVE = gzip.compress(b">id.10\nTTT\n" + FASTA + b">id.2\nCCC\n", mtime=0)
URL = "https://ftp.ebi.ac.uk/pub/databases/wormbase/parasite/releases/WBPS19/species/test_species/PRJNA1/test_species.PRJNA1.WBPS19.protein.fa.gz"
SECOND = URL.replace("PRJNA1", "PRJEB2")


def fixtures(tsv=TSV, archive=ARCHIVE):
    form = urlencode({"query": wb._xml([A, B], "pfam_pf", "PF00121")})
    return wb.FixtureWormBaseParaSiteClient(
        {
            (wb.DATASETS, None): DATA,
            (wb.FILTERS, None): FILTERS,
            (wb.MART, form): tsv,
            (URL, None): archive,
            (SECOND, None): gzip.compress(b">id.1\nYYY\n", mtime=0),
        }
    )


def search(client, family_id="PF00121", projects=(A, B), **kwargs):
    return wb.get_family_records(
        family_id, projects=projects, release="WBPS19", client=client, **kwargs
    )


def select(result, client, project=A, peptide_id="id.1", **kwargs):
    return wb.get_protein_record(
        result, project=project, peptide_id=peptide_id, client=client, **kwargs
    )


def test_exact_project_translation_occurrences_and_card():
    client = fixtures()
    result = search(client)
    assert result["version"] == "WBPS19"
    assert result["coverage"][A] == {"count": 4, "status": "received"}
    assert result["missing_peptide_indices"] == [4]
    assert result["record"][0]["description"] == ""
    assert result["record"][1]["description"] == "UniProtKB:TEST"
    assert result["record"][0] == result["record"][2]
    assert result["receipts"]["family"]["sha256"] == sha256(TSV).hexdigest()
    assert [t["row_indices"] for t in result["translations"]] == [[0, 2], [1], [3]]
    assert {t["status"] for t in result["translations"]} == {"selectable"}
    assert len({a["id"] for a in result["source_assertions"]}) == 5
    assert all(r["access"] == "fixture" for r in result["acquisition_trace"]["records"])
    rec = select(
        json.loads(json.dumps(result)),
        client,
        expected_sha256=sha256(ARCHIVE).hexdigest(),
        expected_record_sha256=sha256(FASTA).hexdigest(),
        expected_sequence_sha256=sha256(b"ACDE").hexdigest(),
    )
    assert rec["record"] == FASTA
    assert rec["gene_check"] == "not_stated"
    assert rec["archive"]["url"] == URL
    assert rec["translation"]["source_assertion_ids"] == [
        a["id"] for a in rec["source_assertions"]
    ]
    assert rec["query"]["family_sha256"] == result["family_sha256"]
    assert select(result, client, peptide_id="id.2")["record"] == b">id.2\nCCC\n"
    other = select(result, client, project=B)
    assert other["archive"]["url"] == SECOND
    c1, c2 = [sab.get_protein_card_from_fasta(**r["card_input"]) for r in (rec, other)]
    assert c1.get(supplied_sequence=True) == "ACDE"
    assert c2.get(supplied_sequence=True) == "YYY"
    assert c2.get(canonical_sequence=True) is None
    assert c1.pinned_ref() != c2.pinned_ref()
    assert (
        c1.quality["supplied_reference"]["artifact_sha256"]
        == sha256(ARCHIVE).hexdigest()
    )


def test_empty_unsupported_and_partial_project_coverage():
    client = fixtures(END)
    result = search(client, projects=[A, "unknown", B])
    assert not result["truncated"] and result["record"] == []
    assert result["coverage"]["unknown"]["status"] == "unsupported_project"
    assert result["coverage"][A]["status"] == "empty"
    assert result["query"]["queried_projects"] == [A, B]
    unknown = search(client, projects=["unknown"])
    assert "family" not in unknown["receipts"]
    assert unknown["coverage"]["unknown"]["status"] == "unsupported_project"
    assert len(unknown["acquisition_trace"]["records"]) == 2


@pytest.mark.parametrize("tsv", [ROW, ROW + b"abc\tcut", ROW + b"[succ", b""])
def test_no_completion_is_never_a_negative_or_a_selection(tsv):
    result = search(fixtures(tsv))
    assert result["truncated"]
    assert result["coverage"][B]["status"] == "truncated"
    assert len(result["record"]) == int(bool(tsv))
    with pytest.raises(ArgumentError, match="truncated"):
        select(result, None)


@pytest.mark.parametrize(
    "body",
    [
        b"Query ERROR: unknown filter",
        b"Query ERROR: unknown filter\tdetail",
        b"<html>error</html>\n",
        b"\xff",
        b"too\tshort\n" + END,
        ROW.replace(b"testprjna1", b"wrong") + END,
        ROW.replace(b"\t9\t", b"\tNaN\t") + END,
        END + END,
    ],
)
def test_source_failures_are_not_empty(body):
    with pytest.raises(ConnectorError):
        search(fixtures(body))


@pytest.mark.parametrize(
    ("rows", "status"),
    [
        (ROW + ROW.replace(b"gene1", b"gene2"), "conflicting_rows"),
        (ROW + ROW.replace(b"\t9\t", b"\t8\t"), "conflicting_rows"),
        (
            ROW
            + ROW.replace(b"id.1", b"id.2").replace(b"test_species", b"other_species"),
            "conflicting_rows",
        ),
        (ROW.replace(b"\t9\t", b"\t\t"), "missing_identity"),
        (ROW.replace(b"_prjna1", b"_prjeb2"), "unsupported_archive"),
        (ROW.replace(b"test_species", b"../other"), "unsupported_archive"),
    ],
)
def test_unknown_or_disputed_scope_stays_visible(rows, status):
    result = search(fixtures(rows + END))
    assert result["translations"][0]["status"] == status
    with pytest.raises(ArgumentError, match=status):
        select(result, None)


@pytest.mark.parametrize(
    "field",
    [
        "query",
        "record",
        "receipt",
        "receipt_hash",
        "status",
        "rows",
        "assertion",
        "version",
    ],
)
def test_edited_search_cannot_authorize_a_download(field):
    result = search(fixtures())
    if field == "query":
        result["query"]["family_id"] = "PF00001"
    elif field == "record":
        result["record"][0]["wbps_peptide_id"] = "other"
    elif field == "receipt":
        result["receipts"]["family"]["text"] += "more\n"
    elif field == "receipt_hash":
        result["receipts"]["family"]["sha256"] = "0" * 64
    elif field == "status":
        result["truncated"] = True
    elif field == "rows":
        result["translations"][0]["row_indices"] = [1]
    elif field == "assertion":
        result["source_assertions"][0]["asserted_value"]["taxonomy_id_1010"] = "1"
    else:
        result["version"] = "WBPS18"
    with pytest.raises((ConnectorError, ArgumentError)):
        select(result, None)


@pytest.mark.parametrize("skip", [True, False])
def test_invalid_queries_and_non_members_fail_before_transport(skip):
    for family, projects in [
        ("PF123", [A]),
        ("PF00121", []),
        ("IPR000652", A),
        ("PF00121", [A, A]),
        ("PF00121", ['x"/>']),
    ]:
        with pytest.raises(ArgumentError):
            search(None, family, projects, skip_digestion=skip)
    result = search(fixtures())
    for project, peptide in [
        (A, "id"),
        (B, "id.2"),
        (A, "id.1 description"),
        ("unknown", "id.1"),
    ]:
        with pytest.raises(ArgumentError):
            select(result, None, project, peptide, skip_digestion=skip)


def test_stale_release_filter_failure_and_fixture_absence():
    client = fixtures()
    with pytest.raises(ConnectorError, match="advertises WBPS19"):
        wb.get_family_records("PF00121", projects=[A], release="WBPS18", client=client)
    client.responses[wb.FILTERS, None] = b"unavailable"
    with pytest.raises(ConnectorError, match="metadata"):
        search(client)
    with pytest.raises(ConnectorError) as error:
        search(wb.FixtureWormBaseParaSiteClient({}))
    assert error.value.acquisition_trace["records"][0]["outcome"] == "unavailable"


@pytest.mark.parametrize(
    "archive",
    [
        ARCHIVE[:-2],
        b"not gzip",
        gzip.compress(FASTA * 2, mtime=0),
        gzip.compress(b">id.10\nABC\n", mtime=0),
        gzip.compress(b">id.1\n!!!\n", mtime=0),
        gzip.compress(b">id.1 gene=wrong\nAAA\n", mtime=0),
        gzip.compress(b">id.1 gene=gene1 gene=gene1\nAAA\n", mtime=0),
    ],
)
def test_invalid_archive_or_selection(archive):
    client = fixtures(archive=archive)
    with pytest.raises(ConnectorError):
        select(search(client), client)


def test_exact_gene_and_detached_parent_assertions():
    client = fixtures(
        archive=gzip.compress(b">id.1 transcript=t gene=gene1\nAAA\n", mtime=0)
    )
    family = search(client)
    rec = select(family, client)
    assert rec["gene_check"] == "matched"
    rec["source_assertions"][0]["asserted_value"]["taxonomy_id_1010"] = "10"
    assert family["source_assertions"][0]["asserted_value"]["taxonomy_id_1010"] == "9"


@pytest.mark.parametrize(
    "pin", ["expected_sha256", "expected_record_sha256", "expected_sequence_sha256"]
)
def test_changed_bytes_refused_at_each_level(pin):
    client = fixtures()
    with pytest.raises(ConnectorError, match="SHA-256"):
        select(search(client), client, **{pin: "0" * 64})


def test_limits_are_enforced_even_for_supplied_content(monkeypatch):
    client = fixtures()
    result = search(client)
    monkeypatch.setattr(wb, "EXPANDED_BYTES", len(FASTA))
    with pytest.raises(ConnectorError, match="expanded"):
        select(result, client)
    monkeypatch.setitem(wb.LIMITS, "protein", len(ARCHIVE) - 1)
    with pytest.raises(ConnectorError, match="oversized"):
        select(result, client)
    monkeypatch.setitem(wb.LIMITS, "family", len(TSV) - 1)
    with pytest.raises(ConnectorError, match="oversized"):
        search(client)


def test_biomart_and_proteome_archive_round_trip(tmp_path, monkeypatch):
    archive = sab.RetrievalArchive(tmp_path / "wb.db")
    asked = []

    def respond(request, timeout):
        asked.append(request.full_url)
        if request.full_url == wb.MART:
            form = parse_qs(request.data.decode())
            root = fromstring(form["query"][0])
            assert (
                root.attrib["completionStamp"] == "1"
                and root.attrib["uniqueRows"] == "0"
            )
            assert [f.attrib["value"] for f in root.findall("Dataset/Filter")] == [
                A + "," + B,
                "IPR000652",
            ]
            assert root.findall("Dataset/Filter")[1].attrib["name"] == "interpro_id"
            assert [
                f.attrib["name"] for f in root.findall("Dataset/Attribute")
            ] == list(wb.COLUMNS)
            data = TSV
        else:
            assert request.data is None
            data = {wb.DATASETS: DATA, wb.FILTERS: FILTERS, URL: ARCHIVE}[
                request.full_url
            ]
        stream = BytesIO(data)
        stream.headers = Message()
        stream.headers["Content-Type"] = "application/octet-stream"
        stream.status = 200
        return stream

    monkeypatch.setattr(_http, "_urlopen", respond)
    with archive.recording():
        original = search(None, "IPR000652")
        protein = select(original, None)
    assert asked == [wb.DATASETS, wb.FILTERS, wb.MART, URL]
    monkeypatch.setattr(
        _http, "_urlopen", lambda *a, **k: pytest.fail("network during replay")
    )
    with archive.replaying():
        replay = search(None, "IPR000652")
        reopened = select(replay, None)
        with pytest.raises(NotArchivedError):
            search(None, "PF00121")
        monkeypatch.setitem(wb.LIMITS, "protein", len(ARCHIVE) - 1)
        with pytest.raises(ResponseTooLargeError):
            select(replay, None)
    for before, after in [(original, replay), (protein, reopened)]:
        before.pop("acquisition_trace")
        for item in after.pop("acquisition_trace")["records"]:
            assert item["access"] == "replay" and item["network_attempts"] == 0
            assert item["source"] == "WormBase ParaSite"
            assert "recording_error" not in item
        assert before == after


@pytest.mark.parametrize(
    "status,exception", [(404, RecordNotFoundError), (403, ConnectorError)]
)
def test_http_absence_and_failure(monkeypatch, status, exception):
    def unavailable(request, timeout):
        raise HTTPError(request.full_url, status, "failed", Message(), BytesIO())

    monkeypatch.setattr(_http, "_urlopen", unavailable)
    with pytest.raises(exception):
        select(search(fixtures()), None)
    with pytest.raises(ConnectorError):
        search(None)
