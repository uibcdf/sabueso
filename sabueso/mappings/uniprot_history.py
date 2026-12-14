"""Native UniSave version histories and exact UniProtKB flat files."""

import hashlib
import re
from datetime import date

from sabueso.core.errors import ConnectorError
from sabueso.core.source_assertion_store import make_source_assertion

from ._checksums import crc64
from .uniprot_isoforms import BASE

MAX_BYTES = 8 * 1024**2
MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()


def version_url(identifier, version):
    return (
        f"https://rest.uniprot.org/unisave/{identifier}?format=txt&versions={version}"
    )


def versions_url(identifier):
    return f"https://rest.uniprot.org/unisave/{identifier}?format=json"


def accession(identifier):
    if (
        not isinstance(identifier, str)
        or not identifier.isascii()
        or not re.fullmatch(BASE, identifier.upper())
    ):
        raise ConnectorError("UniSave requires one base UniProtKB accession.")
    return identifier.upper()


def _release_date(value):
    """Read UniSave's English month abbreviations independently of the locale."""
    match = re.fullmatch(r"([0-9]{2})-([A-Za-z]{3})-([0-9]{4})", value)
    if not match:
        raise ValueError("Invalid UniSave release date.")
    day, month, year = match.groups()
    return date(int(year), MONTHS.index(month.upper()) + 1, int(day)).isoformat()


def entry_history(record, identifier):
    """Check a single-accession index and preserve each original row location."""
    if not isinstance(record, dict) or set(record) != {"results"}:
        raise ConnectorError("Expected one complete UniSave history response.")
    rows = record["results"]
    if not isinstance(rows, list) or not rows:
        raise ConnectorError("UniSave supplied no verifiable entry history.")
    revisions = []
    try:
        for index, row in enumerate(rows):
            if not isinstance(row, dict) or row["accession"] != identifier:
                raise ValueError("Unexpected UniSave accession.")
            version = row["entryVersion"]
            sequence = row["sequenceVersion"]
            if type(version) is not int or type(sequence) is not int or sequence < 1:
                raise ValueError("Invalid UniSave version numbers.")
            if row["database"] not in ("Swiss-Prot", "TrEMBL") or any(
                not isinstance(row[key], str) or not row[key].strip()
                for key in ("name", "firstRelease", "lastRelease")
            ):
                raise ValueError("Missing UniSave name, database or release.")
            first = _release_date(row["firstReleaseDate"])
            last = _release_date(row["lastReleaseDate"])
            if first > last or (first == last) != (
                row["firstRelease"] == row["lastRelease"]
            ):
                raise ValueError("Inconsistent UniSave release span.")
            revisions.append(
                {
                    "version": version,
                    "revision_date": first,
                    "last_release_date": last,
                    "first_release": row["firstRelease"],
                    "last_release": row["lastRelease"],
                    "sequence_version": sequence,
                    "name": row["name"],
                    "database": row["database"],
                    "record_index": index,
                }
            )
    except (ValueError, KeyError, TypeError) as exc:
        raise ConnectorError(
            f"Invalid UniSave history for {identifier}: {exc}"
        ) from exc
    revisions.sort(key=lambda row: row["version"])
    for number, revision in enumerate(revisions, start=1):
        if number != revision["version"]:
            raise ConnectorError(
                "UniSave entry versions must run from 1 without gaps or repeats."
            )
        if number > 1:
            previous = revisions[number - 2]
            if (
                previous["last_release_date"] >= revision["revision_date"]
                or previous["sequence_version"] > revision["sequence_version"]
            ):
                raise ConnectorError("Overlapping or inconsistent UniSave history.")
    return revisions


def check_selected_entry(data, revision):
    """Bind an independently verified flat file to the selected index row."""
    _, name, status, *_ = data["lines"]["ID"][0].split()
    expected_status = (
        "Reviewed;" if revision["database"] == "Swiss-Prot" else "Unreviewed;"
    )
    if (
        data["entry_version"] != revision["version"]
        or data["entry_date"] != revision["revision_date"]
        or data["sequence_version"] != revision["sequence_version"]
        or data["sequence_date"] > data["entry_date"]
        or name != revision["name"]
        or status != expected_status
    ):
        raise ConnectorError(
            "The selected UniSave flat file disagrees with the version history."
        )


def _revision(line, kind):
    match = re.fullmatch(
        r"DT   ([0-9]{2})-([A-Z]{3})-([0-9]{4}), " + kind + r" version ([1-9][0-9]*)\.",
        line,
    )
    if match:
        day, month, year, version = match.groups()
        try:
            return int(version), date(
                int(year), MONTHS.index(month) + 1, int(day)
            ).isoformat()
        except ValueError:
            pass
    raise ConnectorError(f"UniSave lacks a supported {kind} revision and date.")


def parse_entry_version(document, identifier, entry_version):
    """Require a single, terminated record with a native primary AC and DT/SQ binding."""
    if not isinstance(document, str) or len(document) > MAX_BYTES:
        raise ConnectorError("Expected a bounded UniSave text record.")
    try:
        raw = document.encode("utf-8")
    except UnicodeError as exc:
        raise ConnectorError("Invalid UniSave text.") from exc
    if len(raw) > MAX_BYTES:
        raise ConnectorError("UniSave record exceeds the byte budget.")
    lines = document.replace("\r\n", "\n").removesuffix("\n").split("\n")
    if lines[-1] != "//" or any("\r" in line for line in lines):
        raise ConnectorError("Expected one complete UniSave record.")
    header = re.fullmatch(
        r"ID   \S+ +(?:Unreviewed|Reviewed); +([1-9][0-9]*) AA\.", lines[0]
    )
    if not header:
        raise ConnectorError("Unsupported UniSave ID line.")
    groups = {}
    for index, line in enumerate(lines[:-1]):
        if not re.fullmatch(r"[A-Z]{2}   .*", line):
            raise ConnectorError("Malformed or multiple UniSave entries.")
        groups.setdefault(line[:2], []).append(line)
        if line.startswith("SQ"):
            break
    if len(groups["ID"]) != 1 or "SQ" not in groups:
        raise ConnectorError("UniSave requires one ID and sequence.")
    ac = groups.get("AC", [])
    if not ac or not all(re.fullmatch(r"AC   (?:[A-Z0-9]+; *)+", row) for row in ac):
        raise ConnectorError("Invalid UniSave accession list.")
    primary = ac[0][5:].split(";")[0]
    if primary != accession(identifier):
        raise ConnectorError(
            "UniSave primary accession differs from the requested accession."
        )
    audit = groups.get("DT", [])
    if len(audit) != 3 or ", integrated into UniProtKB/" not in audit[0]:
        raise ConnectorError("Unsupported UniSave entry history.")
    sequence_version, sequence_date = _revision(audit[1], "sequence")
    version, entry_date = _revision(audit[2], "entry")
    if type(entry_version) is not int or version != entry_version:
        raise ConnectorError("UniSave returned a different entry version.")
    sq = re.fullmatch(
        r"SQ   SEQUENCE +([1-9][0-9]*) AA; +[0-9]+ MW; +([A-F0-9]{16}) CRC64;",
        lines[index],
    )
    residues = lines[index + 1 : -1]
    if (
        not sq
        or not residues
        or not all(re.fullmatch(r"     [A-Z][A-Z ]*", line) for line in residues)
    ):
        raise ConnectorError("Invalid UniSave sequence block.")
    sequence = "".join(residues).replace(" ", "")
    if not str(len(sequence)) == sq[1] == header[1] or crc64(sequence) != sq[2]:
        raise ConnectorError("UniSave sequence length or CRC64 mismatch.")
    pdb = []
    for number, line in enumerate(lines[:index], start=1):
        if re.match(r"DR   PDB(?:$|[; ])", line):
            parts = line[5:].removesuffix(".").split("; ")
            if (
                len(parts) != 5
                or parts[0] != "PDB"
                or not line.endswith(".")
                or not all(parts)
                or not re.fullmatch(r"[0-9A-Za-z]{4}|pdb_[0-9A-Za-z]{8}", parts[1])
            ):
                raise ConnectorError("Malformed UniSave PDB cross-reference.")
            pdb.append(
                {
                    "id": parts[1],
                    "method": parts[2],
                    "resolution": parts[3],
                    "chains": parts[4],
                    "line": number,
                    "original": line,
                }
            )
    return {
        "accession": primary,
        "entry_version": version,
        "entry_date": entry_date,
        "sequence_version": sequence_version,
        "sequence_date": sequence_date,
        "sequence": {"value": sequence, "length": len(sequence), "crc64": sq[2]},
        "pdb_references": pdb,
        "lines": groups,
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


def version_sections(envelope):
    """Reopen the exact response behind a historical entry."""
    if not isinstance(envelope, dict):
        raise ConnectorError("Expected a UniSave entry envelope.")
    query = envelope.get("query") or {}
    if (
        envelope.get("source") != "UniProt"
        or envelope.get("kind") != "entry_version"
        or not isinstance(query, dict)
        or set(query) != {"accession", "entry_version"}
        or envelope.get("truncated") is not False
    ):
        raise ConnectorError("Expected one exact UniSave entry envelope.")
    data = parse_entry_version(
        envelope.get("record"), query.get("accession"), query.get("entry_version")
    )
    if (
        envelope.get("sha256") != data["sha256"]
        or envelope.get("version") != str(data["entry_version"])
        or envelope.get("url") != version_url(data["accession"], data["entry_version"])
    ):
        raise ConnectorError("The UniSave digest or native revision has changed.")
    return data


def map_version_sequence(envelope):
    """One source statement on the historical sequence. Verify the original again."""
    data = version_sections(envelope)
    assertion = make_source_assertion(
        "sequence.primary",
        data["sequence"]["value"],
        "UniProt",
        data["accession"],
        envelope.get("retrieved_at"),
    )
    assertion["source"]["version"] = envelope["version"]
    assertion["source_metadata"] = {
        "sequence_version": data["sequence_version"],
        "sequence_date": data["sequence_date"],
        "entry_date": data["entry_date"],
        "crc64": data["sequence"]["crc64"],
        "document_sha256": data["sha256"],
        "url": envelope["url"],
        "record_path": "UniSave/SQ",
    }
    return assertion


def _pdb_statement(envelope, data, row):
    """Keep the same has_structure statement shape as the UniProtKB JSON mapping."""
    assertion = make_source_assertion(
        "relationships.has_structure",
        {
            "object_ref": "pdb:" + row["id"],
            "method": row["method"],
            "resolution": row["resolution"],
            "chains": row["chains"],
        },
        "UniProt",
        data["accession"],
        envelope.get("retrieved_at"),
    )
    assertion["source"]["version"] = envelope["version"]
    assertion["source_metadata"] = {
        "entry_date": data["entry_date"],
        "document_sha256": data["sha256"],
        "url": envelope["url"],
        "record_path": "UniSave/DR/PDB",
        "line": row["line"],
        "original": row["original"],
    }
    return assertion


def annotation_reading(envelope, annotation, pdb_id):
    """Read one annotation in a verified revision, retaining every matching line."""
    if envelope is None:
        return {"status": "unknown", "value": None, "source_assertions": []}
    if annotation == "canonical_sequence":
        statement = map_version_sequence(envelope)
        return {
            "status": "known",
            "value": statement["asserted_value"],
            "source_assertions": [statement],
        }

    data = version_sections(envelope)
    statements = [
        _pdb_statement(envelope, data, row)
        for row in data["pdb_references"]
        if row["id"].upper() == pdb_id
    ]
    values = {item["asserted_value"]["chains"] for item in statements}
    value = None
    if all(text.strip() in ("", "-", "?") for text in values):
        status = "not_stated"
    elif len(values) > 1:
        status = "ambiguous"
    else:
        status = "known"
        (value,) = values
    return {"status": status, "value": value, "source_assertions": statements}
