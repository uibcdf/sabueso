"""Source-scoped FASTA Cards from synthetic caller inputs (Forgejo #173)."""

import json
import socket
from hashlib import sha256

import pytest

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.tools.db import _http
from tools.validate_card import validate_card

SELECTED = b">demo.2 exact label with spaces\r\n m a\r\nsK* \r\n"
FASTA = b">demo.20 unrelated\nTEST\n" + SELECTED + b">end\nARG\n"
SCOPE = dict(
    record_id="demo.2",
    source_ref="synthetic:example#reference.fa",
    source_release="v1",
    taxon_id=1,
)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def refuse(*args, **kwargs):
        pytest.fail("A supplied reference must not trigger resolution or retrieval.")

    monkeypatch.setattr(_http, "_urlopen", refuse)
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(sab, "resolve", refuse)


def build(fasta=FASTA, **kwargs):
    return sab.get_protein_card_from_fasta(fasta, **{**SCOPE, **kwargs})


def test_selected_record_and_declared_taxon_have_separate_provenance():
    seq_hash = sha256(b"MASK").hexdigest()
    record_hash = sha256(SELECTED).hexdigest()
    card = build(
        expected_sequence_sha256=seq_hash.upper(), expected_record_sha256=record_hash
    )
    assert card.id.startswith("sabueso:protein:supplied_fasta:")
    assert validate_card(card.to_dict()) == []
    assert card.pinned_ref() == build(SELECTED.decode()).pinned_ref()
    assert card.pinned_ref() == build(skip_digestion=True).pinned_ref()
    assert card.get("identifiers.supplied_fasta.value") == "demo.2"
    assert card.get("sequence.primary") is None
    assert card.get("sequence.supplied.value") == "MASK"
    assert card.get(supplied_sequence=True, taxon_id=True) == {
        "supplied_sequence": "MASK",
        "taxon_id": 1,
    }
    assert card.to_deck().get(supplied_sequence=True) == ["MASK"]
    assert sab.query(card).get(supplied_sequence=True) == "MASK"
    assert "supplied_sequence" in card.list_properties()
    assert "supplied_sequence" not in sab.list_properties(
        direct=True, card_type="protein"
    )
    query = card.get(supplied_sequence=True, taxon_id=True, output="both")
    for key in query:
        (citation,) = query[key].sources
        assert citation.capture_ref == card.pinned_ref()
        statement = card.source_assertion_store.get(citation.assertion_id)
        assert statement["subject_ref"] == card.id.split(":", 2)[2]
        assert statement["retrieved_at"] is None
        metadata = statement["source_metadata"]
        assert metadata["record_id"] == "demo.2"
        assert metadata["source_ref"] == SCOPE["source_ref"]
        assert metadata["record_sha256"] == record_hash
        if key == "taxon_id":
            assert (
                citation.name == "Supplied taxon"
                and metadata["basis"] == "caller_declaration"
            )
        else:
            assert citation.name == "Supplied FASTA" and citation.revision == "v1"
            assert statement["asserted_value"] == "masK*"
            assert statement["normalized_value"] == "MASK"
            assert metadata["record"].encode() == SELECTED
            assert metadata["sequence_sha256"] == seq_hash
            assert metadata["normalization"]["removed_terminal_stop"] is True
            assert metadata["normalization"]["raw_input_sha256"] == record_hash
    assert "unrelated" not in json.dumps(card.to_dict())
    assert card.quality["supplied_reference"]["identity_scope"] == "selected_record"


@pytest.mark.parametrize(
    "field", ["record", "record_sha256", "sequence_sha256", "source_ref", "record_id"]
)
def test_changed_record_or_digest_no_longer_supports_a_known_sequence(field):
    card = build()
    (key,) = card.get("sequence.supplied.source_assertion_ids")
    statement = card.source_assertion_store.get(key)
    statement["source_metadata"][field] = "changed"
    answer = card.get(supplied_sequence=True, output="both")
    assert answer.status == "unavailable" and answer.value is None
    assert not answer.sources


def test_header_text_never_identifies_an_authority_or_an_assembly():
    card = build(">demo.2 UniProt P52270 taxon 42 homodimer PDB 1TCD\nMASK\n")
    assert card.get(taxon_id=True) == 1
    answer = card.get(canonical_sequence=True, output="both")
    assert answer.value is None and answer.reason == "supplied_record_only"
    values = card.get(
        canonical_sequence=True,
        uniprot_accession=True,
        refseq_accession=True,
        oligomeric_state=True,
        biological_assemblies=True,
        pdb_entries=True,
    )
    assert all(v is None for v in values.values())
    assert not card.relationships()
    assert list(card.entities()) == [card.id.split(":", 2)[2]]
    with pytest.raises(StorageError, match="FASTA"):
        sab.refresh_card(card)


def test_exact_record_identity_and_persistence(tmp_path):
    original = build()
    other = build(">other\nmask*\n", record_id="other")
    assert other.get(supplied_sequence=True) == original.get(supplied_sequence=True)
    cards = [
        original,
        other,
        build(FASTA.replace(b"sK", b"sT")),
        build(source_release="v2"),
        build(source_ref="synthetic:elsewhere"),
        build(taxon_id=2),
        build(source_release=None, artifact_sha256="B" * 64),
    ]
    assert len({c.id for c in cards}) == len(cards)
    context = cards[-1].quality["supplied_reference"]
    assert context["artifact_digest_basis"] == "caller_declaration"
    assert context["artifact_sha256"] == "b" * 64
    path = tmp_path / "references.sqlite"
    store = sab.KnowledgeStore(path)
    pins = [store.save(c) for c in cards]
    reader = sab.KnowledgeStore(path)
    for pin, expected in zip(pins, cards, strict=True):
        restored = reader.load(pin)
        assert restored.pinned_ref() == pin and restored.to_dict() == expected.to_dict()
        (src,) = restored.get(supplied_sequence=True, output="source")
        record = reader.source_assertion(f"{pin}#{src.assertion_id}")[
            "source_metadata"
        ]["record"]
        assert record.startswith(">")
        change = reader.compare_property(restored.id, "supplied_sequence", before=pin)
        assert change["value_changed"] is False
        restored.to_json(tmp_path / "card.json")
        assert (
            Card.from_json(tmp_path / "card.json", expected_ref=pin).pinned_ref() == pin
        )


@pytest.mark.parametrize(
    "fasta",
    [
        "",
        b"",
        None,
        {},
        b"MASK",
        b">demo.20\nMASK\n",
        b">demo.2\n",
        b">demo.2\n*\n",
        b">demo.2\nMA*SK\n",
        b">demo.2\nMASK**\n",
        b">demo.2\nM-SK\n",
        b">demo.2\nMX1\n",
        b">demo.2\n\xff\n",
        b">demo.2\nMASK\n" + FASTA,
        FASTA + b">demo.2 another\nMASK\n",
        b">demo.2\nTEST\n >demo.2\nSELF\n",
        b"invalid preamble\n" + FASTA,
        b">\n" + FASTA,
    ],
)
def test_reject_missing_ambiguous_or_invalid_record(fasta):
    for skip in (False, True):
        with pytest.raises(ArgumentError):
            build(fasta, skip_digestion=skip)


@pytest.mark.parametrize(
    "override",
    [
        dict(taxon_id=True),
        dict(taxon_id=None),
        dict(taxon_id=0),
        dict(taxon_id="1"),
        dict(record_id=""),
        dict(record_id=None),
        dict(record_id="demo.2 full"),
        dict(source_ref=None),
        dict(source_ref=" "),
        dict(source_ref="a\nb"),
        dict(source_release=None),
        dict(source_release=" "),
        dict(artifact_sha256="0" * 63),
        dict(expected_record_sha256=sha256(FASTA).hexdigest()),
        dict(expected_sequence_sha256=sha256(b"MASK*").hexdigest()),
        dict(expected_sequence_sha256=True),
        dict(expected_record_sha256="g" * 64),
    ],
)
def test_reference_scope_and_digest_mismatch_are_never_ignored(override):
    for skip in (False, True):
        with pytest.raises(ArgumentError):
            build(**override, skip_digestion=skip)
