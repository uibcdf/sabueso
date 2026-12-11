"""Receive exact RefSeq versions without promoting historical PDB references."""

import json
import socket
from io import BytesIO
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.errors import ArgumentError, ConnectorError, RecordNotFoundError
from sabueso.tools.db import _http, rcsb, refseq, uniprot

DATA = Path("temp_data/refseq_context")
ACCESSION = "XP_628120.1"
XML = (DATA / "refseq" / f"{ACCESSION}.xml").read_bytes()


def test_exact_refseq_card_preserves_construct_and_withdrawal(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("A fixture replay attempted to use the network.")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    tile = sab.get_tile("pdb_id:3KRS", rcsb_client=rcsb.FixtureRCSBClient(DATA))
    options = {
        "refseq_client": refseq.FixtureRefSeqClient(DATA),
        "pdb_entry": tile,
        "uniprot_client": uniprot.FixtureUniProtClient(DATA / "uniprot"),
    }
    card = sab.get_card(f"refseq:{ACCESSION}", **options)
    assert card.id == f"sabueso:protein:refseq:{ACCESSION}"
    assert sab.get_card(ACCESSION, **options).id == card.id
    assert card.get(refseq_accession=True) == ACCESSION
    sequence = card.get(canonical_sequence=True, output="both")
    assert len(sequence.value) == 250
    assert [(s.name, s.record_id, s.revision) for s in sequence.sources] == [
        ("NCBI RefSeq", ACCESSION, 1)
    ]
    assert card.get(taxon_id=True) == 353152
    assert card.get("names.gene_names.value") == [
        {"name": "cgd1_3040", "kind": "ordered_locus"}
    ]
    assert "PROVISIONAL REFSEQ" in card.get("annotations.refseq_record_comment.value")
    assert card.get(uniprot_accession=True) is None
    assert card.relationships("same_as") == card.relationships("has_structure") == []
    report = card.quality["refseq_pdb_context"]
    assert report["entry_ref"] == tile.pinned_ref()
    assert report["sequence_axis"] == "deposited_construct"
    assert report["coordinate_status"] == "not_queried"
    assert report["entry_revision"] == [1, 3, "2023-09-06"]
    assert [
        (r["label_asym_id"], r["construct_range"], r["status"])
        for r in report["comparisons"]
    ] == [(label, [22, 271], "exact_full_reference") for label in ("A", "B")]
    (history,) = report["historical_uniprot"]
    assert (
        history["accession"],
        history["status"],
        history["reason"],
        history["declared_successors"],
    ) == ("Q5CSE7", "inactive", "DELETED", [])
    original = card.source_assertion_store.get(history["source_assertion_id"])
    assert original["subject_ref"] == "uniprot:Q5CSE7"
    store = sab.KnowledgeStore(tmp_path / "cards.sqlite")
    reopened = store.load(store.save(card))
    assert reopened.pinned_ref() == card.pinned_ref()
    assert reopened.quality["refseq_pdb_context"] == report


def test_refseq_capture_replays_exactly_with_no_network(tmp_path, monkeypatch):
    def download(request, timeout, sleep):
        assert (
            "db=protein" in request.full_url and f"id={ACCESSION}" in request.full_url
        )
        return _http.Answer(XML, 200, {}, "")

    monkeypatch.setattr(_http, "_open", download)
    archive = sab.RetrievalArchive(tmp_path / "source.sqlite")
    with archive.recording():
        original = sab.get_card(ACCESSION)

    def forbidden(*args):
        pytest.fail("A retained RefSeq lookup attempted to use the network.")

    monkeypatch.setattr(_http, "_open", forbidden)
    with archive.replaying(of=original):
        replay = sab.get_card(f"refseq:{ACCESSION}")
    assert replay.get(canonical_sequence=True) == original.get(canonical_sequence=True)
    assert replay.get(taxon_id=True) == original.get(taxon_id=True)
    assert (
        original.quality["retrievals"]["records"]
        == replay.quality["retrievals"]["records"]
    )


@pytest.mark.parametrize(
    "raw,status",
    [
        (
            b"<eFetchResult><ERROR>Failed to retrieve sequence: XP_628120.1</ERROR></eFetchResult>",
            "missing",
        ),
        (
            XML.replace(
                b"XP_628120.1</GBSeq_accession-version>",
                b"XP_628120.2</GBSeq_accession-version>",
            ),
            "superseded",
        ),
        (
            XML.replace(b"PROVISIONAL REFSEQ:", b"This sequence was withdrawn."),
            "withdrawn",
        ),
    ],
)
def test_refseq_lifecycle_is_visible_without_substitution(monkeypatch, raw, status):
    monkeypatch.setattr(refseq, "urlopen", lambda *args, **kwargs: BytesIO(raw))
    card, resolution = sab.resolve(ACCESSION)
    assert card is None and resolution.status == "not_found"
    assert resolution.decision["record_status"] == status
    with pytest.raises(RecordNotFoundError) as error:
        sab.get_card(ACCESSION)
    assert error.value.extra["resolution"]["decision"]["record_status"] == status


def test_refseq_refuses_unversioned_and_malformed_data(monkeypatch):
    monkeypatch.setattr(
        refseq,
        "urlopen",
        lambda *args, **kwargs: BytesIO(json.dumps({"failed": True}).encode()),
    )
    with pytest.raises(ArgumentError, match="accession and version"):
        sab.get_card("refseq:XP_628120")
    with pytest.raises(ConnectorError) as error:
        sab.get_card(ACCESSION)
    assert (
        error.value.extra["resolution"]["decision"]["record_status"]
        == "retrieval_failed"
    )


def test_equal_sequences_without_deposited_taxon_agreement_stay_unlinked(tmp_path):
    fixture = tmp_path / "refseq" / f"{ACCESSION}.xml"
    fixture.parent.mkdir()
    fixture.write_bytes(XML.replace(b"taxon:353152", b"taxon:12345"))
    entry = sab.get_tile("3KRS", rcsb_client=rcsb.FixtureRCSBClient(DATA))

    class NoUniProt:
        def fetch_entry(self, identifier):
            pytest.fail(
                "Sequence equality alone triggered a historical cross-reference."
            )

    card = sab.get_card(
        ACCESSION,
        refseq_client=refseq.FixtureRefSeqClient(tmp_path),
        pdb_entry=entry,
        uniprot_client=NoUniProt(),
    )
    assert len(card.get(canonical_sequence=True)) == 250
    assert card.quality["refseq_pdb_context"]["status"] == "not_stated"
    assert card.relationships("has_structure") == []
