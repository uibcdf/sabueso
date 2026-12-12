"""Offline protein Cards scoped to one supplied FASTA record (Forgejo #173)."""

from hashlib import sha256
from io import BytesIO

from sabueso._private.argdigest import arg_digest
from sabueso._private.argdigest.argument.artifact_sha256 import digest_artifact_sha256
from sabueso._private.argdigest.argument.expected_record_sha256 import (
    digest_expected_record_sha256,
)
from sabueso._private.argdigest.argument.expected_sequence_sha256 import (
    digest_expected_sequence_sha256,
)
from sabueso._private.argdigest.argument.fasta import digest_fasta
from sabueso._private.argdigest.argument.record_id import digest_record_id
from sabueso._private.argdigest.argument.source_ref import digest_source_ref
from sabueso._private.argdigest.argument.source_release import digest_source_release
from sabueso._private.argdigest.argument.taxon_id import digest_taxon_id
from sabueso.core.aggregator import build_card_from_mapping
from sabueso.core.errors import ArgumentError
from sabueso.core.snapshot import canonical_json
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.tools.sequence import _normalize

RULE = "supplied_fasta_record@1"
SCOPE_KEYS = (
    "source_ref",
    "source_release",
    "artifact_sha256",
    "record_id",
    "record_sha256",
    "taxon_id",
)


def _key(metadata):
    scope = {key: metadata[key] for key in SCOPE_KEYS}
    return sha256(canonical_json(scope).encode()).hexdigest()


def _letters(record):
    return "".join(record.partition("\n")[2].split())


def supports_sequence(card, assertion):
    """Check the scoped statement before treating its normalized letters as known."""
    metadata = assertion.get("source_metadata") or {}
    basis = card.quality.get("supplied_reference") or {}
    try:
        key = _key(metadata)
        record = metadata["record"]
        value, normalization = _normalize(record)
        return (
            basis.get("rule") == RULE
            and _key(basis) == key
            and card.id == f"sabueso:protein:supplied_fasta:{key}"
            and assertion["subject_ref"] == f"supplied_fasta:{key}"
            and assertion["source"]["name"] == "Supplied FASTA"
            and assertion["source"]["record_id"] == key
            and assertion["source"].get("version") == basis["source_release"]
            and assertion["asserted_value"] == _letters(record)
            and assertion["normalized_value"] == value
            and normalization["fasta_header"].split()[0] == basis["record_id"]
            and normalization["raw_input_sha256"] == basis["record_sha256"]
            and normalization == metadata["normalization"]
            and sha256(value.encode()).hexdigest()
            == metadata["sequence_sha256"]
            == basis["sequence_sha256"]
        )
    except (AttributeError, IndexError, KeyError, TypeError, ValueError):
        return False


def _selected_record(fasta, record_id):
    """Scan all headers for uniqueness. Preserve exact bytes up to the next header."""
    try:
        raw = fasta.encode("utf-8") if isinstance(fasta, str) else fasta
        token = record_id.encode("utf-8")
        start = end = None
        seen_header = False
        stream = BytesIO(raw)
        for line in stream:
            if line.startswith(b">"):
                seen_header = True
                offset = stream.tell() - len(line)
                if start is not None and end is None:
                    end = offset
                header = line[1:].split(None, 1)
                if not header:
                    raise ArgumentError("Empty FASTA header.")
                if header[0] == token:
                    if start is not None:
                        raise ArgumentError("The FASTA record identifier is ambiguous.")
                    start = offset
            elif line.lstrip().startswith(b">") or (not seen_header and line.strip()):
                raise ArgumentError(
                    "FASTA headers must begin with '>' in the first column."
                )
        if start is None:
            raise ArgumentError(
                "No FASTA header matches the requested record identifier."
            )
        selected = raw[start:end].decode("utf-8")
    except UnicodeError as error:
        raise ArgumentError("Expected a UTF-8 FASTA record.") from error
    try:
        sequence, normalization = _normalize(selected)
    except ValueError as error:
        raise ArgumentError(str(error)) from error
    if normalization["fasta_header"].split()[0] != record_id:
        raise ArgumentError("FASTA header does not match the selected record.")
    return selected, sequence, normalization


@arg_digest()
def get_protein_card_from_fasta(
    fasta,
    *,
    record_id: str,
    source_ref: str,
    taxon_id: int,
    source_release: str | None = None,
    artifact_sha256: str | None = None,
    expected_record_sha256: str | None = None,
    expected_sequence_sha256: str | None = None,
    skip_digestion: bool = False,
):
    """Build a protein Card from a named FASTA record supplied as bytes or text.

    Supply the first header token, a stable source reference, the taxon and
    a source release or declared parent artifact SHA-256. The optional
    checks cover the selected FASTA bytes and the normalized letters.
    Read the record-scoped sequence with card.get(supplied_sequence=True).
    No identity lookup, taxon verification or source retrieval occurs.
    """
    fasta = digest_fasta(fasta)
    record_id = digest_record_id(record_id)
    source_ref = digest_source_ref(source_ref)
    source_release = digest_source_release(source_release)
    taxon_id = digest_taxon_id(taxon_id)
    artifact_sha256 = digest_artifact_sha256(artifact_sha256)
    expected_record_sha256 = digest_expected_record_sha256(expected_record_sha256)
    expected_sequence_sha256 = digest_expected_sequence_sha256(expected_sequence_sha256)
    if taxon_id is None:
        raise ArgumentError("A supplied protein reference requires a taxon_id.")
    if source_release is None and artifact_sha256 is None:
        raise ArgumentError("Supply source_release or the parent artifact_sha256.")
    selected, sequence, normalization = _selected_record(fasta, record_id)
    record_hash = normalization["raw_input_sha256"]
    sequence_hash = sha256(sequence.encode("ascii")).hexdigest()
    if expected_record_sha256 is not None and record_hash != expected_record_sha256:
        raise ArgumentError(
            "The selected FASTA record SHA-256 differs from the expected digest."
        )
    if (
        expected_sequence_sha256 is not None
        and sequence_hash != expected_sequence_sha256
    ):
        raise ArgumentError(
            "The normalized sequence SHA-256 differs from the expected digest."
        )

    scope = {
        "source_ref": source_ref,
        "source_release": source_release,
        "artifact_sha256": artifact_sha256,
        "record_id": record_id,
        "record_sha256": record_hash,
        "taxon_id": taxon_id,
    }
    key = _key(scope)
    subject = f"supplied_fasta:{key}"
    fields = {
        "identifiers.supplied_fasta": record_id,
        "sequence.supplied": sequence,
        "annotations.taxon_id": taxon_id,
    }
    assertions, support = [], {}
    for path, value in fields.items():
        supplied_taxon = path == "annotations.taxon_id"
        assertion = make_source_assertion(
            path,
            _letters(selected) if path == "sequence.supplied" else value,
            "Supplied taxon" if supplied_taxon else "Supplied FASTA",
            key,
            None,
            source_type="other",
            subject_ref=subject,
        )
        if source_release is not None and not supplied_taxon:
            assertion["source"]["version"] = source_release
        assertion["source_metadata"] = {
            **scope,
            "basis": "caller_declaration"
            if supplied_taxon
            else "selected_fasta_record",
            "record_path": "taxon_id" if supplied_taxon else record_id,
        }
        if path == "sequence.supplied":
            assertion["normalized_value"] = sequence
            assertion["source_metadata"].update(
                record=selected,
                sequence_sha256=sequence_hash,
                normalization=normalization,
            )
        assertions.append(assertion)
        support[path] = [assertion["id"]]
    card = build_card_from_mapping(
        {
            "fields": fields,
            "field_source_assertions": support,
            "source_assertions": assertions,
        },
        meta={"entity_type": "protein"},
        entity_subjects={subject},
    )
    card.quality["supplied_reference"] = {
        "rule": RULE,
        "identity_scope": "selected_record",
        "source_access": "not_queried",
        "artifact_digest_basis": "caller_declaration" if artifact_sha256 else None,
        "sequence_sha256": sequence_hash,
        **scope,
    }
    return card
