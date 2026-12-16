"""UniProt → ProteinCard mappings (minimal)."""

from __future__ import annotations

import re
from copy import deepcopy
from typing import Any, Dict, List, Tuple

from sabueso.core.errors import ConnectorError
from sabueso.core.quantities import LENGTH_UNIT, quantity_node
from sabueso.core.relationship_store import make_relationship
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.core.structures import coverage

from .base import get_in

# Free-text comment types → canonical field paths.
_TEXT_COMMENTS = {
    "FUNCTION": "annotations.function",
    "PATHWAY": "annotations.pathway",
    "SUBUNIT": "annotations.subunit",
    "TISSUE SPECIFICITY": "annotations.tissue_specificity",
    "PTM": "annotations.ptm",
    "POLYMORPHISM": "annotations.polymorphism",
    "ACTIVITY REGULATION": "annotations.activity_regulation",
    "DOMAIN": "annotations.domain_notes",
    "SIMILARITY": "annotations.similarity",
    "CAUTION": "annotations.source_cautions",
    "MISCELLANEOUS": "annotations.miscellaneous",
}

_RECOVERED_FEATURES = {
    "Domain": "features_positional.domains",
    "Chain": "features_positional.chain",
    "Lipidation": "features_positional.lipidation",
    "Motif": "features_positional.motif",
    "Region": "features_positional.region",
    "Sequence conflict": "features_positional.sequence_conflict",
    "Topological domain": "features_positional.topological_domain",
    "Transmembrane": "features_positional.transmembrane",
}

# Positional feature types → canonical field paths. Natural variants (observed in a
# population) and mutagenesis (an experiment the authors performed) stay apart: they are
# different kinds of statement about a position (uibcdf/sabueso#33).
_FEATURES = {
    **_RECOVERED_FEATURES,
    "Binding site": "features_positional.binding_site",
    "Active site": "features_positional.active_site",
    "Modified residue": "features_positional.modified_residue",
    "Glycosylation": "features_positional.glycosylation",
    "Disulfide bond": "features_positional.disulfide_bond",
    "Natural variant": "features_positional.natural_variant",
    "Mutagenesis": "features_positional.mutagenesis",
    # The segment an isoform replaces or lacks (VAR_SEQ, #80).
    "Alternative sequence": "features_positional.alternative_sequence",
    # Secondary structure, as read by UniProt from the PDB entry each segment cites (#80).
    "Helix": "features_positional.secondary_structure",
    "Beta strand": "features_positional.secondary_structure",
    "Turn": "features_positional.secondary_structure",
}
_SECONDARY_ELEMENTS = {"Helix": "helix", "Beta strand": "strand", "Turn": "turn"}


#: Every field the mapping can state, and the relationships it can give: what a card
#: built from UniProt knows, or knows UniProt does not state (knowledge states, #56).
STATED_FIELDS = frozenset(
    {
        *_TEXT_COMMENTS.values(),
        *_FEATURES.values(),
        "identifiers.uniprot",
        "identifiers.gene_loci",
        "identifiers.ensembl_transcripts",
        "names.canonical_name",
        "names.synonyms",
        "names.abbreviations",
        "names.gene_names",
        "annotations.catalytic_activity",
        "annotations.subcellular_location",
        "annotations.disease",
        "annotations.isoforms",
        "annotations.alternative_products",
        "annotations.organism",
        "annotations.taxon_id",
        "annotations.lineage",
        "sequence.primary",
        "sequence.length",
        "sequence.molecular_weight",
        "sequence.checksums",
    }
)
STATED_PREDICATES = frozenset(
    {
        "has_structure",
        "annotated_with",
        "classified_in",
        "interacts_with",
        "described_in",
    }
)


def _names(
    description: Dict[str, Any], canonical: str | None
) -> Tuple[List[tuple], List[tuple]]:
    """Synonyms and abbreviations, as ``(item, eco)`` pairs, from a protein description.

    - Synonyms (``{name, kind}``): the alternative names (``alternative_name``), and the
      submitter's names beyond the one taken as canonical (``submission_name``).
    - Abbreviations (``{name, of}``): the short names of the recommended and the
      alternative names, with the full name each shortens.
    Names are kept as UniProt states them; a name repeated with another case is kept
    once.
    """
    synonyms: List[tuple] = []
    abbreviations: List[tuple] = []
    seen = {(canonical or "").casefold()}
    short_seen: set = set()

    def short_names(entry: Dict[str, Any]) -> None:
        full = get_in(entry, ["fullName", "value"])
        for short in entry.get("shortNames") or []:
            value = short.get("value")
            if value and value.casefold() not in short_seen:
                short_seen.add(value.casefold())
                item = {"name": value, "of": full} if full else {"name": value}
                abbreviations.append((item, _eco(short.get("evidences"))))

    def synonym(entry: Dict[str, Any], kind: str) -> None:
        full = entry.get("fullName") or {}
        value = full.get("value")
        if value and value.casefold() not in seen:
            seen.add(value.casefold())
            synonyms.append(
                ({"name": value, "kind": kind}, _eco(full.get("evidences")))
            )

    short_names(description.get("recommendedName") or {})
    for entry in description.get("alternativeNames") or []:
        synonym(entry, "alternative_name")
        short_names(entry)
    for entry in description.get("submissionNames") or []:
        synonym(entry, "submission_name")
    return synonyms, abbreviations


#: UniProt's kinds of gene names, as ``names.gene_names`` states them.
_GENE_NAME_KINDS = (
    ("geneName", "gene_name"),
    ("synonyms", "synonym"),
    ("orderedLocusNames", "ordered_locus"),
    ("orfNames", "orf"),
)


def _gene_names(genes: List[Dict[str, Any]] | None) -> List[tuple]:
    """``({name, kind, gene}, eco)`` pairs; ``gene`` numbers the gene in the entry (an
    entry can be encoded by several genes, each with its own synonyms)."""
    out: List[tuple] = []
    for index, gene in enumerate(genes or [], start=1):
        for key, kind in _GENE_NAME_KINDS:
            entries = gene.get(key)
            for entry in [entries] if isinstance(entries, dict) else entries or []:
                if entry and entry.get("value"):
                    item = {"name": entry["value"], "kind": kind, "gene": index}
                    out.append((item, _eco(entry.get("evidences"))))
    return out


def _eco(evidences: List[Dict[str, Any]] | None) -> List[Dict[str, str]]:
    """UniProt evidence qualifiers as ECO codes with their cited source, if any."""
    out: List[Dict[str, str]] = []
    for ev in evidences or []:
        code = ev.get("evidenceCode")
        if not code:
            continue
        item = {"code": code}
        if ev.get("source"):
            item["source"] = ev["source"]
        if ev.get("id"):
            item["id"] = ev["id"]
        out.append(item)
    return out


def _isoform(isoform: Dict[str, Any]) -> Dict[str, Any] | None:
    """One isoform of an ``ALTERNATIVE PRODUCTS`` comment, as stated (#80)."""
    ids = [i for i in isoform.get("isoformIds") or [] if i]
    if not ids:
        return None
    item: Dict[str, Any] = {"isoform_id": ids[0]}
    if len(ids) > 1:
        item["isoform_ids"] = ids
    name = get_in(isoform, ["name", "value"])
    if name:
        item["name"] = name
    synonyms = [s["value"] for s in isoform.get("synonyms") or [] if s.get("value")]
    if synonyms:
        item["synonyms"] = synonyms
    if isoform.get("isoformSequenceStatus"):
        item["sequence_status"] = isoform["isoformSequenceStatus"]
    if isoform.get("sequenceIds"):
        item["alternative_sequence_ids"] = list(isoform["sequenceIds"])
    note = " ".join(
        t["value"] for t in get_in(isoform, ["note", "texts"]) or [] if t.get("value")
    )
    if note:
        item["note"] = note
    return item


def _disease(comment: Dict[str, Any]) -> Dict[str, Any] | None:
    """A UniProt DISEASE comment as stated: the disease entry, and UniProt's note on how
    this protein is involved (uibcdf/sabueso#39)."""
    disease = comment.get("disease") or {}
    if not disease.get("diseaseId"):
        return None
    item: Dict[str, Any] = {"name": disease["diseaseId"]}
    for key, source_key in (
        ("accession", "diseaseAccession"),
        ("acronym", "acronym"),
        ("description", "description"),
    ):
        if disease.get(source_key):
            item[key] = disease[source_key]
    xref = disease.get("diseaseCrossReference") or {}
    if xref.get("database") and xref.get("id"):
        item["cross_references"] = [{"database": xref["database"], "id": xref["id"]}]
    notes = [
        t["value"] for t in get_in(comment, ["note", "texts"]) or [] if t.get("value")
    ]
    if notes:
        item["note"] = " ".join(notes)
    return item


def _reaction_reference(ref: Any) -> Dict[str, str]:
    if not isinstance(ref, dict) or not all(
        isinstance(ref.get(key), str) and ref[key].strip() for key in ("database", "id")
    ):
        raise ConnectorError("Invalid UniProt reaction cross-reference.")
    return {"database": ref["database"], "id": ref["id"]}


def _reaction(comment: Dict[str, Any]) -> Dict[str, Any]:
    reaction = comment["reaction"]
    if not isinstance(reaction, dict):
        raise ConnectorError("Invalid UniProt reaction.")
    refs = reaction.get("reactionCrossReferences", [])
    directions = comment.get("physiologicalReactions", [])
    if not isinstance(refs, list) or not isinstance(directions, list):
        raise ConnectorError("Invalid UniProt reaction reference or direction list.")
    # The same database also identifies reaction components (RHEA-COMP).
    # Neither those identifiers nor a directional entry identify the main reaction.
    references = [_reaction_reference(ref) for ref in refs]
    rhea = {
        ref["id"]
        for ref in references
        if ref["database"] == "Rhea" and re.fullmatch(r"RHEA:[0-9]+", ref["id"])
    }
    item: Dict[str, Any] = {
        "reaction": reaction.get("name"),
        "ec_number": reaction.get("ecNumber"),
        "rhea_id": next(iter(rhea)) if len(rhea) == 1 else None,
    }
    if comment.get("molecule"):
        item["molecule"] = comment["molecule"]
    if "reactionCrossReferences" in reaction:
        item["cross_references"] = references
    if "physiologicalReactions" in comment:
        item["physiological_reactions"] = []
        for entry in directions:
            if not isinstance(entry, dict) or not isinstance(
                entry.get("directionType"), str
            ):
                raise ConnectorError("Invalid UniProt physiological reaction.")
            row: Dict[str, Any] = {"direction": entry["directionType"]}
            if "reactionCrossReference" in entry:
                row["cross_reference"] = _reaction_reference(
                    entry["reactionCrossReference"]
                )
            if "evidences" in entry:
                if not isinstance(entry["evidences"], list) or not all(
                    isinstance(ev, dict) for ev in entry["evidences"]
                ):
                    raise ConnectorError("Invalid UniProt direction evidence.")
                row["eco"] = _eco(entry["evidences"])
            item["physiological_reactions"].append(row)
    return item


def _subcellular_location(
    entry: Dict[str, Any], molecule: str | None
) -> Dict[str, Any] | None:
    location = get_in(entry, ["location", "value"])
    if not location:
        return None
    item: Dict[str, Any] = {"location": location}
    for key in ("topology", "orientation"):
        value = get_in(entry, [key, "value"])
        if value:
            item[key] = value
    if molecule:
        item["molecule"] = molecule  # isoform/chain the comment is restricted to
    return item


# Classification cross-references -> namespace of the classified_in object.
# Gene3D ids are CATH superfamilies; SUPFAM ids are SUPERFAMILY models of SCOP superfamilies.
_CLASSIFICATIONS = {
    "InterPro": "interpro",
    "Pfam": "pfam",
    "Gene3D": "cath",
    "SUPFAM": "supfam",
    "PANTHER": "panther",
    "PROSITE": "prosite",
    "CDD": "cdd",
    # Orthology groups, as the database states them (#54). A missing group is "not
    # stated", never "not an ortholog".
    "OrthoDB": "orthodb",
    "eggNOG": "eggnog",
}
#: Gene loci in organism databases: identity anchors that tell paralogs apart (#54, #55).
_GENE_LOCI = {"VEuPathDB", "GeneID"}

_GO_ASPECTS = {
    "C": "cellular_component",
    "F": "molecular_function",
    "P": "biological_process",
}


def publication_ref(citation: Dict[str, Any]) -> str | None:
    """``pubmed:<id>``, else ``doi:<doi>``, else UniProt's own citation id."""
    xrefs = {
        x.get("database"): x.get("id")
        for x in citation.get("citationCrossReferences") or []
    }
    if xrefs.get("PubMed"):
        return f"pubmed:{xrefs['PubMed']}"
    if xrefs.get("DOI"):
        return f"doi:{xrefs['DOI']}"
    if citation.get("id"):
        return f"uniprot.citation:{citation['id']}"
    return None


def _reference_relationships(
    uniprot_json: Dict[str, Any], primary: str, retrieved_at: str
) -> tuple:
    """The publications a UniProt entry cites, as ``described_in`` relationships
    (uibcdf/sabueso#41). Qualifiers keep the publication record and what UniProt cites it
    for (``scope``, e.g. ``HOMODIMERIZATION``); the assertion keeps the reference
    verbatim. Sequence submissions are kept too, typed as such."""
    assertions: List[Dict[str, Any]] = []
    relationships: List[Dict[str, Any]] = []
    for reference in uniprot_json.get("references") or []:
        citation = reference.get("citation") or {}
        object_ref = publication_ref(citation)
        if object_ref is None:
            continue
        xrefs = {
            x.get("database"): x.get("id")
            for x in citation.get("citationCrossReferences") or []
        }
        assertion = make_source_assertion(
            "relationships.described_in",
            {"object_ref": object_ref, "reference": reference},
            "UniProt",
            primary,
            retrieved_at,
        )
        assertions.append(assertion)
        authors = citation.get("authors") or []
        relationships.append(
            make_relationship(
                f"uniprot:{primary}",
                "described_in",
                object_ref,
                qualifiers={
                    "citation_type": citation.get("citationType"),
                    "title": citation.get("title"),
                    "journal": citation.get("journal"),
                    "year": citation.get("publicationDate"),
                    "first_author": authors[0] if authors else None,
                    "n_authors": len(authors),
                    "pubmed": xrefs.get("PubMed"),
                    "doi": xrefs.get("DOI"),
                    "uniprot_citation": citation.get("id"),
                    "reference_number": reference.get("referenceNumber"),
                    "scope": reference.get("referencePositions") or [],
                    "comments": [
                        {"type": c.get("type"), "value": c.get("value")}
                        for c in reference.get("referenceComments") or []
                    ],
                },
                source_assertion_ids=[assertion["id"]],
            )
        )
    return assertions, relationships


def _knowledge_relationships(
    uniprot_json: Dict[str, Any], primary: str, retrieved_at: str
) -> tuple:
    """GO annotations, classifications and curated interactions stated by UniProt.

    Each becomes a typed relationship of the protein backed by a UniProt SourceAssertion
    whose asserted value keeps the source's own properties verbatim.
    """
    subject = f"uniprot:{primary}"
    assertions: List[Dict[str, Any]] = []
    relationships: List[Dict[str, Any]] = []

    def add(predicate: str, object_ref: str, stated: Dict[str, Any], qualifiers, eco):
        assertion = make_source_assertion(
            f"relationships.{predicate}",
            {"object_ref": object_ref, **stated},
            "UniProt",
            primary,
            retrieved_at,
        )
        if eco:
            assertion["source_metadata"] = {"eco": eco}
        assertions.append(assertion)
        relationships.append(
            make_relationship(
                subject,
                predicate,
                object_ref,
                qualifiers=qualifiers,
                source_assertion_ids=[assertion["id"]],
            )
        )

    for xref in uniprot_json.get("uniProtKBCrossReferences", []) or []:
        db = xref.get("database")
        props = {p.get("key"): p.get("value") for p in xref.get("properties", []) or []}
        eco = _eco(xref.get("evidences"))
        if db == "GO":
            aspect, _, term = (props.get("GoTerm") or "").partition(":")
            code, _, assigned_by = (props.get("GoEvidenceType") or "").partition(":")
            add(
                "annotated_with",
                f"go:{xref['id']}",
                {"properties": props},
                {
                    "aspect": _GO_ASPECTS.get(aspect, aspect or None),
                    "term": term or None,
                    "go_code": code or None,  # GO's own annotation code (e.g. IDA, IEA)
                    "assigned_by": assigned_by or None,
                },
                eco,
            )
        elif db in _CLASSIFICATIONS:
            add(
                "classified_in",
                f"{_CLASSIFICATIONS[db]}:{xref['id']}",
                {"properties": props},
                {
                    "classification": db,
                    "name": props.get("EntryName"),
                    "match_count": int(props["MatchStatus"])
                    if str(props.get("MatchStatus", "")).isdigit()
                    else None,
                    # eggNOG's taxonomic scope of the group (UniProt spells the key
                    # "ToxonomicScope").
                    **(
                        {
                            "scope": props.get("ToxonomicScope")
                            or props.get("TaxonomicScope")
                        }
                        if db == "eggNOG"
                        else {}
                    ),
                },
                eco,
            )

    for comment in uniprot_json.get("comments", []) or []:
        if comment.get("commentType") != "INTERACTION":
            continue
        for item in comment.get("interactions", []) or []:
            one, two = item.get("interactantOne", {}), item.get("interactantTwo", {})
            partner = two.get("uniProtKBAccession")
            if not partner:
                continue
            add(
                "interacts_with",
                f"uniprot:{partner}",
                {"interaction": item},
                {
                    "partner_gene": two.get("geneName"),
                    "intact_ids": [one.get("intActId"), two.get("intActId")],
                    "experiments": item.get("numberOfExperiments"),
                    "organism_differ": item.get("organismDiffer"),
                    "curated_by": "IntAct",
                },
                None,
            )
    return assertions, relationships


def _parse_pdb_chains(chains: str) -> tuple:
    """UniProt PDB 'Chains' property, e.g. 'A/B=2-249' or 'A/B=3-18, A/B=44-100'."""
    chain_ids: set = set()
    ranges: List[List[int]] = []
    for segment in (chains or "").split(","):
        ids, _, span = segment.strip().partition("=")
        chain_ids.update(c for c in ids.split("/") if c)
        beg, _, end = span.partition("-")
        if beg.strip().isdigit() and end.strip().isdigit():
            ranges.append([int(beg), int(end)])
    return sorted(chain_ids), ranges


def _angstrom(resolution: str | None) -> float | None:
    """'2.80 A' -> 2.8; '-' (e.g. NMR) -> None."""
    try:
        return float(str(resolution).split()[0])
    except (ValueError, IndexError):
        return None


def map_protein(uniprot_json: Dict[str, Any], retrieved_at: str) -> Dict[str, Any]:
    """Map UniProt payload data into canonical Sabueso structures.

    Returns a dictionary with canonical mappings, including:
    - ``fields``: ``field_path -> value``
    - ``features``: ``feature_field_path -> list[feature]``
    - ``source_assertions`` and ``field_source_assertions`` links for provenance

    UniProt evidence qualifiers are kept on each SourceAssertion as
    ``source_metadata["eco"]`` (ECO code plus cited source), never as project Evidence.
    """
    fields: Dict[str, Any] = {}
    features: Dict[str, Any] = {}
    source_assertions: List[Dict[str, Any]] = []
    field_source_assertions: Dict[str, List[str]] = {}

    primary = uniprot_json.get("primaryAccession")
    record_id = primary or ""

    def assert_value(
        fp: str, value: Any, metadata: Dict[str, Any] | None = None, native_value=None
    ) -> None:
        native = (
            metadata.get("uniprot_feature")
            if fp.startswith("features_positional.") and metadata
            else native_value
        )
        assertion = make_source_assertion(
            fp,
            deepcopy(native) if native is not None else value,
            "UniProt",
            record_id,
            retrieved_at,
        )
        if native is not None:
            # Keep complete original contexts distinct, including citations and
            # native fields not projected into the normalized annotation (#162).
            assertion["normalized_value"] = deepcopy(value)
        if metadata:
            assertion["source_metadata"] = metadata
        source_assertions.append(assertion)
        field_source_assertions.setdefault(fp, []).append(assertion["id"])

    def assert_list(fp: str, items: List[tuple], target: Dict[str, Any]) -> None:
        """Record a list-valued field; ``items`` holds ``(value, eco)`` pairs, or
        ``(value, eco, metadata)`` when the statement carries more (e.g. the isoform a
        comment is restricted to)."""
        if not items:
            return
        target[fp] = [item[0] for item in items]
        for value, eco, *extra in items:
            metadata = {"eco": eco} if eco else {}
            metadata.update(extra[0] if extra else {})
            assert_value(
                fp, value, metadata or None, extra[1] if len(extra) > 1 else None
            )

    # identifiers and names
    if primary:
        fields["identifiers.uniprot"] = primary
        # Retain the exact target pointers for later assay requests. Absence of
        # this metadata on an older Card does not establish an empty list.
        targets = [
            ref["id"]
            for ref in uniprot_json.get("uniProtKBCrossReferences") or []
            if ref.get("database") == "ChEMBL" and ref.get("id")
        ]
        assert_value(
            "identifiers.uniprot",
            primary,
            {"chembl_targets": targets}
            if "uniProtKBCrossReferences" in uniprot_json
            else None,
        )
    description = uniprot_json.get("proteinDescription") or {}
    recommended = description.get("recommendedName") or {}
    name_metadata = None
    if not recommended.get("fullName") and description.get("submissionNames"):
        # An unreviewed entry may state only the name its submitter gave.
        recommended = description["submissionNames"][0]
        name_metadata = {"uniprot_name": "submission"}
    name = get_in(recommended, ["fullName", "value"])
    if name:
        fields["names.canonical_name"] = name
        assert_value("names.canonical_name", name, name_metadata)
    synonyms, abbreviations = _names(description, name)
    assert_list("names.synonyms", synonyms, fields)
    assert_list("names.abbreviations", abbreviations, fields)
    assert_list("names.gene_names", _gene_names(uniprot_json.get("genes")), fields)

    # comments
    comments = uniprot_json.get("comments", []) or []
    text_items: Dict[str, List[tuple]] = {fp: [] for fp in _TEXT_COMMENTS.values()}
    reactions: List[tuple] = []
    locations: List[tuple] = []
    diseases: List[tuple] = []
    isoforms: List[tuple] = []
    for c in comments:
        ctype = c.get("commentType")
        if ctype in _TEXT_COMMENTS:
            # A comment restricted to one isoform or chain keeps that restriction on
            # its SourceAssertion (#80). Scoped statements also retain their
            # native context in semantic identity; equal text is not equal scope.
            molecule = {"molecule": c["molecule"]} if c.get("molecule") else {}
            for index, t in enumerate(c.get("texts", []) or []):
                if t.get("value"):
                    text_items[_TEXT_COMMENTS[ctype]].append(
                        (
                            t["value"],
                            _eco(t.get("evidences")),
                            molecule,
                            {"comment": deepcopy(c), "text_index": index}
                            if molecule
                            else None,
                        )
                    )
        elif ctype == "ALTERNATIVE PRODUCTS":
            for isoform in c.get("isoforms") or []:
                item = _isoform(isoform)
                if item:
                    isoforms.append((item, None))
            products = {"events": list(c["events"])} if c.get("events") else {}
            note = " ".join(
                t["value"] for t in get_in(c, ["note", "texts"]) or [] if t.get("value")
            )
            if note:
                products["note"] = note
            if products:
                fields["annotations.alternative_products"] = products
                assert_value("annotations.alternative_products", products)
        elif ctype == "CATALYTIC ACTIVITY" and c.get("reaction"):
            reactions.append(
                (
                    _reaction(c),
                    _eco(c["reaction"].get("evidences")),
                    {"molecule": c["molecule"]} if c.get("molecule") else {},
                    c,
                )
            )
        elif ctype == "DISEASE":
            item = _disease(c)
            if item:
                diseases.append(
                    (
                        item,
                        _eco(get_in(c, ["disease", "evidences"]) or c.get("evidences")),
                    )
                )
        elif ctype == "SUBCELLULAR LOCATION":
            for entry in c.get("subcellularLocations", []) or []:
                item = _subcellular_location(entry, c.get("molecule"))
                if item:
                    locations.append(
                        (item, _eco(get_in(entry, ["location", "evidences"])))
                    )

    assert_list("annotations.function", text_items["annotations.function"], fields)
    assert_list("annotations.catalytic_activity", reactions, fields)
    assert_list("annotations.pathway", text_items["annotations.pathway"], fields)
    assert_list("annotations.subunit", text_items["annotations.subunit"], fields)
    assert_list("annotations.subcellular_location", locations, fields)
    assert_list("annotations.disease", diseases, fields)
    assert_list("annotations.isoforms", isoforms, fields)
    for fp in (
        "annotations.tissue_specificity",
        "annotations.ptm",
        "annotations.polymorphism",
        "annotations.activity_regulation",
        "annotations.domain_notes",
        "annotations.similarity",
        "annotations.source_cautions",
        "annotations.miscellaneous",
    ):
        assert_list(fp, text_items[fp], fields)

    # organism: the name, the NCBI taxon (strain-level when the entry is), and the
    # lineage from the root down, the organism itself excluded (#54)
    org_name = get_in(uniprot_json, ["organism", "scientificName"])
    if org_name:
        fields["annotations.organism"] = org_name
        assert_value("annotations.organism", org_name)
    taxon_id = get_in(uniprot_json, ["organism", "taxonId"])
    if taxon_id is not None:
        fields["annotations.taxon_id"] = int(taxon_id)
        assert_value("annotations.taxon_id", int(taxon_id))
    lineage = get_in(uniprot_json, ["organism", "lineage"])
    if lineage:
        fields["annotations.lineage"] = list(lineage)
        assert_value("annotations.lineage", list(lineage))

    # gene loci in organism databases (#54)
    loci = []
    for xref in uniprot_json.get("uniProtKBCrossReferences", []) or []:
        if xref.get("database") not in _GENE_LOCI:
            continue
        if xref["database"] == "GeneID":
            locus = {"database": "NCBI Gene", "id": xref["id"]}
        else:  # VEuPathDB states "<component database>:<gene id>"
            component, _, gene = xref["id"].partition(":")
            locus = {"database": component, "id": gene} if gene else None
        if locus and (locus, None) not in loci:
            loci.append((locus, None))
    assert_list("identifiers.gene_loci", loci, fields)

    # the Ensembl transcripts UniProt states, and the isoform each encodes (#102)
    transcripts = []
    for xref in uniprot_json.get("uniProtKBCrossReferences", []) or []:
        if xref.get("database") != "Ensembl" or not xref.get("id"):
            continue
        props = {p.get("key"): p.get("value") for p in xref.get("properties") or []}
        item = {
            "transcript": xref["id"],
            "protein": props.get("ProteinId"),
            "gene": props.get("GeneId"),
            "isoform": xref.get("isoformId"),
        }
        item = {k: v for k, v in item.items() if v}
        if (item, None) not in transcripts:
            transcripts.append((item, None))
    assert_list("identifiers.ensembl_transcripts", transcripts, fields)

    # sequence
    sequence = uniprot_json.get("sequence", {}) or {}
    if sequence.get("value"):
        seq_version = get_in(uniprot_json, ["entryAudit", "sequenceVersion"])
        fields["sequence.primary"] = sequence["value"]
        assert_value(
            "sequence.primary",
            sequence["value"],
            {"sequence_version": seq_version} if seq_version is not None else None,
        )
        if sequence.get("length") is not None:
            fields["sequence.length"] = sequence["length"]
            assert_value("sequence.length", sequence["length"])
        if sequence.get("molWeight") is not None:
            fields["sequence.molecular_weight"] = sequence["molWeight"]
            assert_value(
                "sequence.molecular_weight", sequence["molWeight"], {"unit": "Da"}
            )
        checksums = {k: sequence[k] for k in ("crc64", "md5") if sequence.get(k)}
        if checksums:
            fields["sequence.checksums"] = checksums
            assert_value("sequence.checksums", checksums)

    # positional features
    feature_items: Dict[str, List[tuple]] = {fp: [] for fp in _FEATURES.values()}
    # The isoforms each alternative sequence makes, as the entry lists them (#80).
    isoforms_of: Dict[str, List[str]] = {}
    for isoform, _ in isoforms:
        for vsp in isoform.get("alternative_sequence_ids") or []:
            isoforms_of.setdefault(vsp, []).append(isoform["isoform_id"])
    native_features = uniprot_json.get("features")
    if native_features is None:
        native_features = []
    if not isinstance(native_features, list):
        raise ConnectorError("UniProt features must be a native array.")
    for f in native_features:
        if not isinstance(f, dict):
            raise ConnectorError("UniProt features must be native objects.")
        if not isinstance(f.get("type"), str) or not f["type"]:
            raise ConnectorError(
                "UniProt feature types must be nonempty native strings."
            )
        fp = _FEATURES.get(f.get("type"))
        if not fp:
            continue
        native_location = f.get("location")
        if native_location is not None and not isinstance(native_location, dict):
            raise ConnectorError("UniProt feature location must be a native object.")
        for endpoint in ("start", "end"):
            native_endpoint = (native_location or {}).get(endpoint)
            if native_endpoint is not None and not isinstance(native_endpoint, dict):
                raise ConnectorError(
                    "UniProt feature endpoint must be a native object."
                )
        loc = f.get("location", {}) or {}
        start = get_in(loc, ["start", "value"])
        end = get_in(loc, ["end", "value"])
        if any(
            value is not None
            and (isinstance(value, bool) or not isinstance(value, int))
            for value in (start, end)
        ):
            raise ConnectorError(
                f"UniProt {f['type'].lower()} endpoints must be integers or unstated."
            )
        item = {
            "location": {
                "kind": "sequence",
                "sequence": {
                    "sequence_id": f"UniProt:{primary}" if primary else None,
                    "start": start,
                    "end": end,
                    "indexing": "1-based",
                },
            },
            "description": f.get("description") or "",
        }
        # Variants, mutagenesis and alternative sequences state a substitution. UniProt
        # may list several alternative residues for one item; they are kept as stated,
        # not split. A stated substitution with no residues is UniProt's "Missing": a
        # deletion, kept as ``missing`` (#80).
        substitution = f.get("alternativeSequence")
        original = (substitution or {}).get("originalSequence")
        alternatives = [
            a for a in (substitution or {}).get("alternativeSequences") or [] if a
        ]
        if original or alternatives:
            item["substitution"] = {
                k: v
                for k, v in (("original", original), ("alternatives", alternatives))
                if v
            }
        if substitution is not None and not alternatives:
            item.setdefault("substitution", {})["missing"] = True
        if f.get("type") in _SECONDARY_ELEMENTS:
            item["element"] = _SECONDARY_ELEMENTS[f["type"]]
            structures = [
                f"pdb:{e['id']}"
                for e in f.get("evidences") or []
                if e.get("source") == "PDB" and e.get("id")
            ]
            if structures:
                item["structures"] = structures
        if isoforms_of.get(f.get("featureId")):
            item["isoform_ids"] = isoforms_of[f["featureId"]]
        if f.get("featureId"):
            item["feature_id"] = f["featureId"]
        cross_references = [
            {"database": x["database"], "id": x["id"]}
            for x in f.get("featureCrossReferences") or []
            if x.get("database") and x.get("id")
        ]
        if cross_references:
            item["cross_references"] = cross_references
        # Binding sites name their ligand: "substrate", or a ChEBI id. ``label`` tells
        # apart two sites of the same ligand (e.g. two ATP sites of one protein).
        ligand = f.get("ligand") or {}
        ligand = {
            k: ligand[k] for k in ("name", "id", "label", "note") if ligand.get(k)
        }
        if ligand:
            item["ligand"] = ligand
        coordinates = item["location"]["sequence"]
        # Native molecule scope is part of the statement, not just its metadata.
        # Otherwise equal unplaced positions collapse distinct source molecules
        # under the deterministic assertion ID (#162). A label is not a mapping.
        molecule = f.get("molecule")
        if molecule is not None:
            if not isinstance(molecule, str):
                raise ConnectorError(
                    "UniProt feature molecule must be a native string or unstated."
                )
            item["molecule"] = molecule
        for endpoint in ("start", "end"):
            modifier = get_in(loc, [endpoint, "modifier"])
            if modifier is not None:
                coordinates[f"{endpoint}_modifier"] = modifier
        # A molecule label does not identify its sequence as the canonical one.
        if f.get("molecule") is not None and f["molecule"] not in (
            primary,
            f"UniProt:{primary}",
        ):
            coordinates["sequence_id"] = None
        metadata = {"uniprot_feature": deepcopy(f)}
        sequence_version = get_in(uniprot_json, ["entryAudit", "sequenceVersion"])
        if sequence_version is not None:
            metadata["sequence_version"] = sequence_version
        feature_items[fp].append((item, _eco(f.get("evidences")), metadata))
    for fp in feature_items:
        assert_list(fp, feature_items[fp], features)

    # experimental structures (PDB cross-references) as has_structure relationships
    relationships: List[Dict[str, Any]] = []
    for xref in uniprot_json.get("uniProtKBCrossReferences", []) or []:
        if xref.get("database") != "PDB" or not primary:
            continue
        props = {p.get("key"): p.get("value") for p in xref.get("properties", []) or []}
        chain_ids, ranges = _parse_pdb_chains(props.get("Chains", ""))
        structure_ref = f"pdb:{xref['id']}"
        stated = {
            "object_ref": structure_ref,
            **{k.lower(): v for k, v in props.items()},
        }
        assertion = make_source_assertion(
            "relationships.has_structure", stated, "UniProt", record_id, retrieved_at
        )
        source_assertions.append(assertion)
        relationships.append(
            make_relationship(
                f"uniprot:{primary}",
                "has_structure",
                structure_ref,
                qualifiers={
                    "method": props.get("Method"),
                    "resolution": quantity_node(
                        _angstrom(props.get("Resolution")), LENGTH_UNIT
                    ),
                    "chains": chain_ids,
                    "ranges": ranges,
                    "coverage": coverage(ranges, sequence.get("length")),
                },
                source_assertion_ids=[assertion["id"]],
            )
        )

    # publications the entry cites
    if primary:
        extra_assertions, extra_relationships = _reference_relationships(
            uniprot_json, primary, retrieved_at
        )
        source_assertions.extend(extra_assertions)
        relationships.extend(extra_relationships)

    # GO annotations, classifications and curated interactions
    if primary:
        extra_assertions, extra_relationships = _knowledge_relationships(
            uniprot_json, primary, retrieved_at
        )
        source_assertions.extend(extra_assertions)
        relationships.extend(extra_relationships)

    # The entry release every assertion comes from (uibcdf/sabueso#7): UniProt's entry
    # version, and for sequence fields the sequence version. Not part of the assertion
    # id, so the same statement in two releases stays one assertion.
    audit = uniprot_json.get("entryAudit") or {}
    if audit.get("entryVersion") is not None:
        for assertion in source_assertions:
            if assertion["source"].get("name") != "UniProt":
                continue
            assertion["source"]["version"] = str(audit["entryVersion"])
            if assertion["field_path"].startswith("sequence.") and audit.get(
                "sequenceVersion"
            ):
                assertion.setdefault("source_metadata", {})["sequence_version"] = audit[
                    "sequenceVersion"
                ]

    return {
        "fields": fields,
        "features": features,
        "source_assertions": source_assertions,
        "field_source_assertions": field_source_assertions,
        "relationships": relationships,
    }
