"""Exact ClinVar single-allele records. Keep transcript names on their own axes."""

import re
import xml.etree.ElementTree as ET
from hashlib import sha256

from sabueso._private.argdigest.argument.clinvar_records import VCV
from sabueso.core.errors import ConnectorError
from sabueso.core.source_assertion_store import make_source_assertion

SOURCE = "ClinVar VCV"
FIELD = "annotations.variant_references"
MAX_BYTES = 2 * 1024**2


class _Builder(ET.TreeBuilder):
    def doctype(self, *_):
        raise ValueError("Unexpected document type in ClinVar XML.")


def _one(parent, path):
    items = parent.findall(path)
    if len(items) != 1:
        raise ConnectorError(f"Expected a single ClinVar {path}.")
    return items[0]


def _observations(record, allele, aliases):
    """Keep a cited alias only within the same current submission observation."""
    for submission in record.findall("ClinicalAssertionList/ClinicalAssertion"):
        if submission.findtext("RecordStatus") != "current":
            continue
        submitted = submission.findall("SimpleAllele")
        if len(submitted) != 1 or any(
            submitted[0].get(key) not in (None, allele.get(key))
            for key in ("AlleleID", "VariationID")
        ):
            continue
        scv = submission.find("ClinVarAccession")
        if (
            scv is None
            or scv.get("Type") != "SCV"
            or not re.fullmatch(r"SCV[0-9]{9}", scv.get("Accession", ""))
            or not re.fullmatch(r"[1-9][0-9]*", scv.get("Version", ""))
        ):
            continue
        for i, observation in enumerate(
            submission.findall("ObservedInList/ObservedIn/ObservedData")
        ):
            ids = {
                n.text
                for n in observation.findall("Citation/ID[@Source='PubMed']")
                if re.fullmatch(r"[1-9][0-9]*", n.text or "")
            }
            if not ids:
                continue
            words = {
                w
                for node in observation.findall("Attribute[@Type='Description']")
                for w in re.findall(r"[A-Za-z0-9_]+", node.text or "")
            }
            for alias in sorted(words.intersection(aliases)):
                yield {
                    "alias": alias,
                    "publications": sorted("pubmed:" + ident for ident in ids),
                    "submission": f"{scv.get('Accession')}.{scv.get('Version')}",
                    "observation_index": i,
                }


def parse(xml, vcv):
    if not isinstance(vcv, str) or not VCV.fullmatch(vcv):
        raise ConnectorError("Expected one versioned ClinVar VCV accession.")
    if not isinstance(xml, str) or len(xml.encode()) > MAX_BYTES:
        raise ConnectorError("Expected one bounded ClinVar XML document.")
    try:
        root = ET.fromstring(xml, parser=ET.XMLParser(target=_Builder()))
    except (ET.ParseError, ValueError) as exc:
        raise ConnectorError("Invalid ClinVar XML.") from exc
    entry = _one(root, "VariationArchive")
    accession, version = vcv.split(".")
    if (
        root.tag != "ClinVarResult-Set"
        or len(root) != 1
        or entry.get("Accession") != accession
        or entry.get("Version") != version
        or entry.get("VariationID") != str(int(accession[3:]))
        or entry.get("RecordType") != "classified"
        or entry.findtext("RecordStatus") != "current"
        or entry.findtext("Species") != "Homo sapiens"
    ):
        raise ConnectorError(
            "ClinVar did not return the requested current human VCV version."
        )
    record = _one(entry, "ClassifiedRecord")
    allele = _one(record, "SimpleAllele")
    if (
        allele.get("VariationID") != entry.get("VariationID")
        or not allele.get("AlleleID")
        or not allele.findtext("Name")
        or allele.findtext("Name") != entry.get("VariationName")
        or record.find("Haplotype") is not None
        or record.find("Genotype") is not None
    ):
        raise ConnectorError("Unexpected ClinVar allele identity.")
    aliases = [n.text for n in allele.findall("OtherNameList/Name") if n.text]
    refs = allele.findall("XRefList/XRef")
    return {
        "vcv": vcv,
        "allele_id": allele.get("AlleleID"),
        "preferred_name": allele.findtext("Name"),
        "aliases": aliases,
        "uniprot_features": [
            x.get("ID") for x in refs if x.get("DB") == "UniProtKB" and x.get("ID")
        ],
        "dbsnp": [
            "rs" + x.get("ID")
            for x in refs
            if x.get("DB") == "dbSNP" and x.get("Type") == "rs" and x.get("ID")
        ],
        "protein_expressions": [
            e.text
            for e in allele.findall("HGVSlist/HGVS/ProteinExpression/Expression")
            if e.text
        ],
        "cited_aliases": list(_observations(record, allele, aliases)),
        "xml_sha256": sha256(xml.encode()).hexdigest(),
    }


def map_records(responses, accession):
    items, assertions = [], []
    for response in responses:
        vcv = response["query"]["vcv"]
        native = response["record"]
        item = parse(native["xml"], vcv)
        if not any(
            re.fullmatch(re.escape(accession) + "#VAR_[0-9]+", ref)
            for ref in item["uniprot_features"]
        ):
            raise ConnectorError(
                "The requested ClinVar allele lacks an explicit feature link to this protein."
            )
        fact = make_source_assertion(
            FIELD,
            native,
            SOURCE,
            vcv,
            response["retrieved_at"],
            subject_ref="uniprot:" + accession,
        )
        fact["source"]["version"] = response["version"]
        fact["normalized_value"] = item
        assertions.append(fact)
        items.append(item)
    return {
        "fields": {FIELD: items},
        "source_assertions": assertions,
        "field_source_assertions": {FIELD: [a["id"] for a in assertions]},
    }
