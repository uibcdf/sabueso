"""Bind an explicit catalogue row to original bytes and release temporary files."""

import gzip
import io
from hashlib import sha256
from urllib.error import HTTPError

import pytest

from sabueso import RetrievalArchive
from sabueso.core.errors import ArgumentError, ConnectorError, RecordNotFoundError
from sabueso.tools.db import _http, swissmodel

# Synthetic metadata-only control with an atom table marker. Never interpreted as a system.
CIF = b"""data_example
_entry.id example
_ma_model_list.ordinal_id 1
_ma_target_ref_db_details.db_name UNP
_ma_target_ref_db_details.db_accession P60174
_ma_target_ref_db_details.seq_db_sequence_checksum 73844175635F858E
_ma_template_ref_db_details.db_name PDB
_ma_template_ref_db_details.db_accession_code 4poc
loop_
_ma_template_details.target_asym_id
_ma_template_details.template_entity_type
A polymer
B polymer
C non-polymer
_atom_site.id 1
"""


@pytest.fixture
def metadata(monkeypatch):
    monkeypatch.setattr(
        _http, "_urlopen", lambda *a, **k: pytest.fail("Unplanned access")
    )
    return swissmodel.get_metadata(
        "P60174", client=swissmodel.FixtureSwissModelClient()
    )


def structures(metadata):
    return metadata["record"]["result"]["structures"]


class Answer(io.BytesIO):
    status = 200
    headers = {"Last-Modified": "Fri, 11 Dec 2026 12:00:00 GMT"}


@pytest.mark.parametrize("raw", [CIF, gzip.compress(CIF)])
def test_open_replay_pinned_occurrence_and_integrity(
    metadata, raw, tmp_path, monkeypatch
):
    url = structures(metadata)[29]["modelcif"]
    fingerprint = sha256(raw).hexdigest()
    archive = RetrievalArchive(tmp_path / "models.db")

    def fetch(request, timeout):
        assert request.full_url == url and request.get_method() == "GET"
        return Answer(raw)

    with monkeypatch.context() as m:
        m.setattr(_http, "_urlopen", fetch)
        with (
            archive.recording(),
            swissmodel.open_model_bundle(
                metadata, occurrence=29, expected_sha256=fingerprint
            ) as result,
        ):
            assert result["occurrence"] == 29 and result["revision"] is None
            assert result["accession"] == "P60174"
            assert (
                result["sequence_sha256"]
                == sha256(metadata["record"]["result"]["sequence"].encode()).hexdigest()
            )
            row = result["structure"]
            assert row == structures(metadata)[29]
            assert row["oligo-state"] == "homo-2-mer"
            assert [c["segments"][0]["uniprot"]["from"] for c in row["chains"]] == [
                4,
                3,
            ]
            assert [chain["count"] for chain in row["ligand_chains"]] == [2, 1]
            f = result["artifacts"]["coordinates"]
            path = f["path"]
            assert path.read_bytes() == raw
            assert path.name == ("model.cif" if raw == CIF else "model.cif.gz")
            assert f["sha256"] == fingerprint and f["url"] == url
            assert f["last_modified"] == Answer.headers["Last-Modified"]
    assert not path.exists()
    with (
        archive.replaying(of=result["retrievals"]),
        swissmodel.open_model_bundle(
            metadata, occurrence=29, expected_sha256=fingerprint
        ) as replay,
    ):
        assert replay["assertion"] == result["assertion"]
        assert replay["modelcif_assertion"] == result["modelcif_assertion"]
        assert replay["acquisition_trace"]["records"][0]["access"] == "replay"
        assert replay["artifacts"]["coordinates"]["path"].read_bytes() == raw
    with (
        archive.replaying(),
        pytest.raises(swissmodel.ModelHashMismatchError),
        swissmodel.open_model_bundle(metadata, occurrence=29, expected_sha256="0" * 64),
    ):
        pytest.fail()


@pytest.mark.parametrize("i", [True, -1, 0, 30])
def test_refuse_non_model_or_invalid_occurrence_before_io(metadata, i):
    with (
        pytest.raises(ArgumentError),
        swissmodel.open_model_bundle(metadata, occurrence=i),
    ):
        pytest.fail()


def test_absence_and_failed_transport_are_distinct(metadata, monkeypatch):
    rows = structures(metadata)
    for status, cls in [(404, RecordNotFoundError), (403, ConnectorError)]:

        def fail(request, timeout):
            raise HTTPError(request.full_url, status, "Error", {}, io.BytesIO())

        with monkeypatch.context() as m:
            m.setattr(_http, "_urlopen", fail)
            with (
                pytest.raises(cls),
                swissmodel.open_model_bundle(metadata, occurrence=29),
            ):
                pytest.fail()
    rows[29].pop("modelcif")
    with (
        pytest.raises(RecordNotFoundError, match="link"),
        swissmodel.open_model_bundle(metadata, occurrence=29),
    ):
        pytest.fail()
    rows.clear()
    with (
        pytest.raises(RecordNotFoundError, match="catalogue"),
        swissmodel.open_model_bundle(metadata, occurrence=0),
    ):
        pytest.fail()


@pytest.mark.parametrize(
    "substitution", ["other.invalid", "swissmodel.expasy.org/other"]
)
def test_untrusted_links_never_requested(metadata, substitution):
    row = structures(metadata)[29]
    row["modelcif"] = row["modelcif"].replace("swissmodel.expasy.org", substitution)
    with (
        pytest.raises(ConnectorError),
        swissmodel.open_model_bundle(metadata, occurrence=29),
    ):
        pytest.fail()


@pytest.mark.parametrize(
    "raw",
    [
        b"html",
        CIF.replace(b"P60174", b"P52270"),
        CIF.replace(b"4poc", b"1abc"),
        CIF.replace(b"B polymer", b"D polymer"),
        CIF.replace(b"73844", b"01234"),
    ],
)
def test_wrong_file_declarations_rejected(metadata, raw):
    class Client:
        def modelcif(self, url, *, max_encoded_bytes):
            return {"content": raw, "retrieved_at": "fixture"}

    with (
        pytest.raises(ConnectorError),
        swissmodel.open_model_bundle(metadata, occurrence=29, client=Client()),
    ):
        pytest.fail()


def test_independent_fixture_links_and_limits(metadata, tmp_path):
    client = swissmodel.FixtureSwissModelClient(tmp_path)
    client.directory.mkdir()
    rows = structures(metadata)
    rows.append(dict(rows[29], gmqe=None))
    rows[30].pop("template_qsqe")
    url = rows[30]["modelcif"]
    (
        client.directory / f"modelcif__{sha256(url.encode()).hexdigest()}.cif"
    ).write_bytes(gzip.compress(CIF))
    with swissmodel.open_model_bundle(metadata, occurrence=30, client=client) as b:
        assert b["structure"]["gmqe"] is None and "template_qsqe" not in b["structure"]
        assert b["assertion"]["source_metadata"]["native_structure_index"] == 30
    for key in ("max_encoded_bytes", "max_decoded_bytes"):
        with (
            pytest.raises(ConnectorError),
            swissmodel.open_model_bundle(
                metadata, occurrence=30, client=client, **{key: 8}
            ),
        ):
            pytest.fail()


def test_wrong_target_alignment_or_locator_never_becomes_a_pin(metadata):
    class Client:
        def modelcif(self, url, *, max_encoded_bytes):
            return {
                "content": CIF
                + b"_ma_alignment.target_template_flag 1\n_ma_alignment.sequence WRONG\n"
            }

    with (
        pytest.raises(ConnectorError, match="inconsistent"),
        swissmodel.open_model_bundle(metadata, occurrence=29, client=Client()),
    ):
        pytest.fail()
    row = structures(metadata)[29]
    row["modelcif"] = row["modelcif"].replace("range=3-", "range=4-")
    with (
        pytest.raises(ConnectorError, match="occurrence"),
        swissmodel.open_model_bundle(metadata, occurrence=29),
    ):
        pytest.fail()
