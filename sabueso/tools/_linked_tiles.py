"""Source-backed Tile profiles for publications, assays and clinical studies."""

import re

from sabueso.core.errors import (
    ArgumentError,
    ConnectorError,
    RecordNotFoundError,
    ResolverError,
)
from sabueso.core.relationship_store import make_relationship
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.core.tile import Tile


def _tile(kind, subject, entries, links=()):
    assertions = []
    fields = {}

    def assertion(native, path, value):
        source, locators = native
        claim = make_source_assertion(
            path,
            value,
            source["source"],
            subject,
            source["retrieved_at"],
            subject_ref=subject,
        )
        claim["source"]["version"] = source.get("version")
        claim["source_metadata"] = {"query": source["query"], "record_path": locators}
        assertions.append(claim)
        return claim["id"]

    for name, value, source, locators in entries:
        if value is not None:
            identifier = assertion((source, locators), f"{kind}.{name}", value)
            fields[name] = {"value": value, "source_assertion_ids": [identifier]}
    relationships = []
    for start, predicate, end, qualified, value, source, locators in links:
        identifier = assertion((source, locators), f"{kind}.relationship", value)
        relationships.append(
            make_relationship(start, predicate, end, qualified, [identifier])
        )
    versions = sorted(
        {
            str(row["source"]["version"])
            for row in assertions
            if row["source"]["version"] is not None
        }
    )
    return Tile(
        {
            "format": f"sabueso.{kind}_tile@1",
            "id": f"sabueso:tile/{kind}/{subject}",
            "subject_ref": subject,
            "revision": versions or None,
            "fields": fields,
            "source_assertions": assertions,
            "relationships": relationships,
        }
    )


def _chembl_links(source, start):
    record = source["record"]
    links = []
    for index, activity in enumerate(record["activities"]):
        assay_id = activity.get("assay_chembl_id")
        assay_record = record["assays"].get(assay_id) or {}
        if not assay_id or assay_record.get("assay_chembl_id") != assay_id:
            continue
        assay = f"chembl_assay:{assay_id}"
        doc_id = activity.get("document_chembl_id")
        document = record["documents"].get(doc_id) or {}
        pmid = document.get("pubmed_id")
        molecule = activity.get("molecule_chembl_id")
        event = {
            "activity_id": activity["activity_id"],
            "assay_chembl_id": assay_id,
            "document_chembl_id": doc_id,
            "molecule_chembl_id": molecule,
        }
        scope = {"activity_id": activity["activity_id"]}
        if (
            doc_id
            and document.get("document_chembl_id") == doc_id
            and str(pmid).isdigit()
            and start in {assay, f"pubmed:{pmid}"}
        ):
            links.append(
                (
                    assay,
                    "reported_in",
                    f"pubmed:{pmid}",
                    scope,
                    {"activity": event, "document": document},
                    source,
                    [["activities", index], ["documents", doc_id]],
                )
            )
        if molecule and start == assay:
            links.append(
                (
                    assay,
                    "tests_molecule",
                    f"chembl:{molecule}",
                    scope,
                    event,
                    source,
                    ["activities", index],
                )
            )
    return links


def chembl_tile(query, source):
    if source.get("source") != "ChEMBL" or source.get("kind") != "target_assay_records":
        raise ConnectorError("Expected a captured ChEMBL target assay result.")
    record = source["record"]
    if query.startswith("chembl_assay:"):
        accession = query.split(":", 1)[1]
        assay = record["assays"].get(accession)
        if assay is None or assay.get("assay_chembl_id") != accession:
            raise RecordNotFoundError(f"The saved response holds no assay {accession}.")
        fields = [
            (key, value, source, ["assays", accession, key])
            for key, value in assay.items()
        ]
        return _tile("assay", query, fields, _chembl_links(source, query))
    documents = [
        (uid, row)
        for uid, row in record["documents"].items()
        if row.get("document_chembl_id") == uid
        and str(row.get("pubmed_id")).isdigit()
        and query == f"pubmed:{row['pubmed_id']}"
    ]
    if not documents:
        raise RecordNotFoundError(
            "The saved assay result holds no matching publication."
        )
    if len(documents) != 1:
        raise ResolverError("The saved assay result holds several matching documents.")
    uid, document = documents[0]
    fields = [
        (key, value, source, ["documents", uid, key]) for key, value in document.items()
    ]
    return _tile("publication", query, fields, _chembl_links(source, query))


def publication_tile(query, client):
    from sabueso.tools.db.europepmc import get_article

    source = get_article(query, client=client)
    record = source["record"]
    if not record["articles"]:
        raise RecordNotFoundError(
            f"Europe PMC has no matching publication for {query}."
        )
    if record["truncated"] or len(record["articles"]) != 1:
        raise ResolverError("The publication query does not establish one record.")
    article = record["articles"][0]
    refs = [f"pubmed:{article['pmid']}"] if article.get("pmid") else []
    refs.extend([f"pmc:{article['pmcid']}"] if article.get("pmcid") else [])
    refs.extend([f"doi:{article['doi']}"] if article.get("doi") else [])
    if query.casefold() not in {ref.casefold() for ref in refs}:
        raise ConnectorError("The publication identifiers do not match the request.")
    return _tile(
        "publication",
        refs[0],
        [(key, value, source, ["articles", 0, key]) for key, value in article.items()],
    )


def study_tile(query, client):
    from sabueso.tools.db.clinicaltrials import get_studies, get_study_references

    identifier = query.rsplit(":", 1)[-1].upper()
    if not re.fullmatch(r"NCT[0-9]{8}", identifier):
        raise ArgumentError("Expected a ClinicalTrials.gov NCT identifier.")
    subject = f"nct:{identifier}"
    study = get_studies([identifier], client=client)
    native = study["record"]["studies"].get(identifier)
    if native is None:
        raise RecordNotFoundError(f"ClinicalTrials.gov has no study {identifier}.")
    if (
        native.get("protocolSection", {}).get("identificationModule", {}).get("nctId")
        != identifier
    ):
        raise ConnectorError(
            "The returned study does not match the requested NCT identifier."
        )
    references = get_study_references([identifier], client=client)
    reference_record = references["record"]["studies"].get(identifier)
    protocol = (
        reference_record.get("protocolSection", {})
        if reference_record is not None
        else {}
    )
    if (
        reference_record is not None
        and protocol.get("identificationModule", {}).get("nctId") != identifier
    ):
        raise ConnectorError("The native citations belong to another study.")
    fields = [
        (key, value, study, ["studies", identifier, key])
        for key, value in native.items()
    ]
    links = []
    records = (protocol.get("referencesModule") or {}).get("references")
    references_path = [
        "studies",
        identifier,
        "protocolSection",
        "referencesModule",
        "references",
    ]
    if records is not None:
        fields.append(("references", records, references, references_path))
    for position, item in enumerate(records or []):
        pmid = item.get("pmid")
        if pmid and str(pmid).isdigit():
            links.append(
                (
                    subject,
                    "cites",
                    f"pubmed:{pmid}",
                    {"role": item.get("type"), "occurrence": position},
                    item,
                    references,
                    [*references_path, position],
                )
            )
    return _tile("clinical_study", subject, fields, links)
