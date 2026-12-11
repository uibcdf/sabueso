"""Exact, versioned protein records from the NCBI RefSeq collection."""

import re
import xml.etree.ElementTree as ET
from hashlib import sha256

from sabueso.core.errors import ConnectorError
from sabueso.core.source_assertion_store import make_source_assertion

SOURCE = "NCBI RefSeq"
ACCESSION = r"(?:AP|NP|XP|YP|WP|ZP)_[0-9]{6,15}"
EXACT = re.compile(rf"{ACCESSION}\.[1-9][0-9]{{0,8}}\Z", re.ASCII)
_LIFECYCLE = re.compile(
    r"(?:^|[.\n]\s+)(?:this |the )?(?:refseq )?(?:record|sequence) "
    r"(?:has been|was|is) (withdrawn|suppressed|replaced|superseded)\b",
    re.IGNORECASE,
)


def parse_protein(raw, identifier):
    """Admit one protein record and distinguish native lifecycle statements."""
    try:
        text = raw.decode("utf-8")
        if "<!ENTITY" in text:
            raise ValueError("XML entity declarations are unsupported.")
        root = ET.fromstring(text)
    except (UnicodeError, ValueError, ET.ParseError) as exc:
        raise ConnectorError("Malformed NCBI protein XML.") from exc
    digest = sha256(raw).hexdigest()
    if root.tag in {"eFetchResult", "eEfetchResult"}:
        reason = root.findtext("ERROR") or ""
        normalized = re.sub(r"\s+", "", reason).casefold()
        if normalized.endswith(f"failedtoretrievesequence:{identifier.casefold()}"):
            return {
                "status": "missing",
                "record_sha256": digest,
                "source_message": reason,
            }
        raise ConnectorError("NCBI did not return an exact protein record.")
    if root.tag != "GBSet" or len(root) != 1 or root[0].tag != "GBSeq":
        raise ConnectorError("NCBI did not return exactly one protein record.")
    native = root[0]

    def value(key):
        return (native.findtext(f"GBSeq_{key}") or "").strip()

    versioned, base, comment = (
        value("accession-version"),
        value("primary-accession"),
        value("comment"),
    )
    if (
        not EXACT.fullmatch(versioned)
        or base != versioned.partition(".")[0]
        or value("moltype") != "AA"
    ):
        raise ConnectorError(
            "NCBI returned an invalid protein accession or molecule type."
        )
    requested_base, _, requested_version = identifier.partition(".")
    if base != requested_base:
        raise ConnectorError("NCBI returned a different RefSeq accession.")
    lifecycle = _LIFECYCLE.search(comment)
    state = "recorded"
    if lifecycle:
        state = (
            "withdrawn"
            if lifecycle[1].lower() in {"withdrawn", "suppressed"}
            else "superseded"
        )
    elif versioned != identifier:
        if int(versioned.rsplit(".", 1)[1]) < int(requested_version):
            raise ConnectorError("NCBI returned an older version than requested.")
        state = "superseded"
    result = {
        "status": state,
        "accession": versioned,
        "record_sha256": digest,
        "source_message": comment or None,
    }
    if state != "recorded":
        return result
    sequence = value("sequence").upper()
    size = value("length")
    if not re.fullmatch(r"[A-Z]+", sequence, re.ASCII) or size != str(len(sequence)):
        raise ConnectorError(
            "The RefSeq protein sequence or declared length is invalid."
        )
    features = []
    for index, feature in enumerate(native.findall("GBSeq_feature-table/GBFeature")):
        key = feature.findtext("GBFeature_key")
        features.append(
            {
                "key": key,
                "record_index": index,
                "location": feature.findtext("GBFeature_location"),
                "qualifiers": [
                    [q.findtext("GBQualifier_name"), q.findtext("GBQualifier_value")]
                    for q in feature.findall("GBFeature_quals/GBQualifier")
                ],
            }
        )
    return {
        **result,
        "sequence": sequence,
        "length": int(size),
        "organism": value("organism") or None,
        "other_sequence_ids": [
            row.text for row in native.findall("GBSeq_other-seqids/GBSeqid") if row.text
        ],
        "features": features,
    }


def map_protein(source):
    record = source["record"]
    ref = f"refseq:{record['accession']}"
    fields, support, assertions = {}, {}, []

    def add(field, value, locator):
        assertion = make_source_assertion(
            field,
            value,
            SOURCE,
            record["accession"],
            source["retrieved_at"],
            subject_ref=ref,
        )
        assertion["source_metadata"] = {
            "record_path": locator,
            "record_sha256": record["record_sha256"],
            "sequence_version": int(record["accession"].rsplit(".", 1)[1]),
        }
        fields[field] = value
        support[field] = [assertion["id"]]
        assertions.append(assertion)

    add("identifiers.refseq", record["accession"], ["GBSeq_accession-version"])
    add("sequence.primary", record["sequence"], ["GBSeq_sequence"])
    add("sequence.length", record["length"], ["GBSeq_length"])
    if record["organism"]:
        add("annotations.organism", record["organism"], ["GBSeq_organism"])
    if record["source_message"]:
        add(
            "annotations.refseq_record_comment",
            record["source_message"],
            ["GBSeq_comment"],
        )
    links = make_source_assertion(
        "refseq.native_sequence_links",
        {
            "sequence_ids": record["other_sequence_ids"],
            "features": [
                {**row, "qualifiers": pairs}
                for row in record["features"]
                if (
                    pairs := [
                        pair
                        for pair in row["qualifiers"]
                        if pair[0] in {"db_xref", "coded_by"}
                    ]
                )
            ],
        },
        SOURCE,
        record["accession"],
        source["retrieved_at"],
        subject_ref=ref,
    )
    links["source_metadata"] = {
        "record_sha256": record["record_sha256"],
        "record_path": ["GBSeq_other-seqids", "GBSeq_feature-table"],
    }
    assertions.append(links)

    by_key = {key: [] for key in ("source", "Protein", "CDS")}
    for feature in record["features"]:
        if feature["key"] in by_key:
            by_key[feature["key"]].append(feature)
    for key, rows in by_key.items():
        if len(rows) != 1:
            continue
        feature = rows[0]
        locator = ["GBSeq_feature-table", feature["record_index"], "GBFeature_quals"]
        qualifiers = feature["qualifiers"]
        if key == "source":
            taxids = {
                v[6:]
                for name, v in qualifiers
                if name == "db_xref" and v and re.fullmatch(r"taxon:[1-9][0-9]*", v)
            }
            if len(taxids) == 1:
                add("annotations.taxon_id", int(next(iter(taxids))), locator)
        elif key == "Protein":
            names = {v for name, v in qualifiers if name == "product" and v}
            if len(names) == 1:
                add("names.canonical_name", next(iter(names)), locator)
        else:
            loci = list(
                dict.fromkeys(v for name, v in qualifiers if name == "locus_tag" and v)
            )
            if loci:
                add(
                    "names.gene_names",
                    [{"name": v, "kind": "ordered_locus"} for v in loci],
                    locator,
                )
            links = list(
                dict.fromkeys(
                    tuple(v.split(":", 1))
                    for name, v in qualifiers
                    if name == "db_xref" and v and ":" in v
                )
            )
            if links:
                add(
                    "identifiers.gene_loci",
                    [{"database": db, "id": ident} for db, ident in links],
                    locator,
                )
    return {
        "fields": fields,
        "source_assertions": assertions,
        "field_source_assertions": support,
    }
