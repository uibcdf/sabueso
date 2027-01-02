"""Local, source-bound protein correspondence by deposited chain and occurrence."""

from collections import Counter, defaultdict
from hashlib import sha256
from re import fullmatch

from sabueso._private.argdigest.argument.coordinate_source import (
    digest_coordinate_source,
)
from sabueso._private.argdigest.argument.pdb_entry import digest_pdb_entry
from sabueso.mappings.rcsb_structures import _entities
from sabueso.tools.db._rcsb_entry import REVISION_MISMATCH

from .assembly_candidates import _describe_entry
from .assembly_requests import budget
from .construct_reference import reference
from .construct_segments import Unsupported, _spans, compare, observations
from .errors import ArgumentError
from .snapshot import canonical_json, digest
from .source_assertion_store import make_source_assertion

RULE = "deposited_construct_correspondence@1"
SEGMENT_RULE = "deposited_common_segments@1"


def _common_segments(
    chain, data, ref, local, graph, query, sequence, alignments, cited
):
    """Verify only the shared UniProt spans around a separately declared PDB segment."""
    from .molecular_query_native import _accession_coverage

    author = chain["auth_asym_ids"][0]
    if (
        local.get("db_name") != "PDB"
        or local.get("pdbx_db_accession") != data.entry
        or not local.get("id")
        or data.references[local.get("id")] != 1
        or ref.get("pdbx_seq_one_letter_code")
        or ref.get("pdbx_align_begin")
        or len(graph["regions"]) != 1
        or len(chain["graph_alignments"]) != 1
    ):
        raise Unsupported("multiple_reference_rows", "ambiguous")
    other = cited("struct_ref_seq", (local["id"], author))
    chain["local_alignments"] = other
    if not other or any(
        row.get("pdbx_db_accession") != data.entry
        or row.get("pdbx_PDB_id_code") != data.entry
        or data.alignments[row.get("align_id")] != 1
        or row.get("align_id") in data.changes
        for row in other
    ):
        raise Unsupported("unverified_local_segment")
    spans = _spans(alignments, len(query), len(sequence))
    middle = _spans(other, len(query), len(query))
    if any(right - left != end - start for left, right, start, end, _ in middle):
        raise Unsupported("local_segment_length_mismatch", "conflicting")
    covered = sorted((left, right) for left, right, *_ in spans + middle)
    if (
        covered[0][0] != 1
        or covered[-1][1] != len(query)
        or any(a[1] + 1 != b[0] for a, b in zip(covered, covered[1:]))
    ):
        raise Unsupported("local_segment_coverage_mismatch", "conflicting")
    regions = graph["regions"].get(ref["pdbx_db_accession"], [])
    shared = [(left, start, right - left + 1) for left, right, start, *_ in spans]
    alignment = chain["graph_alignments"][0]
    if (
        alignment.get("reference_database_name") != "UniProt"
        or alignment.get("reference_database_accession") != ref["pdbx_db_accession"]
        or not _accession_coverage(shared, regions, alignment.get("aligned_regions"))
    ):
        raise Unsupported("deposited_span_disagrees", "conflicting")
    if any(
        q + length - 1 > len(query) or r + length - 1 > len(sequence)
        for q, r, length in regions
    ):
        raise Unsupported("graph_span_out_of_bounds", "conflicting")
    result, positions = compare(query, sequence, alignments, [])
    chain["reference_interval"] = {
        "rule": SEGMENT_RULE,
        "scope": "verified_segments",
        "ranges": [row["reference"] for row in result["segments"]],
    }
    chain["segment_rule"] = SEGMENT_RULE
    return result, positions


def _unique(rows, name):
    if len(rows) != 1:
        if rows:
            raise Unsupported("multiple_" + name, "ambiguous")
        raise Unsupported("missing_" + name)
    return rows[0]


def _sequence(row, key):
    value = row.get(key)
    if not isinstance(value, str) or not value.strip():
        raise Unsupported("missing_" + key)
    return "".join(value.split())


def _reference_interval(ref, sequence, alignments, is_refseq):
    """Check deposited letters on the stated axis without locating a substring."""
    letters = _sequence(ref, "pdbx_seq_one_letter_code")
    raw = ref.get("pdbx_align_begin")
    if not isinstance(raw, str) or not fullmatch("[1-9][0-9]{0,8}", raw):
        raise Unsupported("unsupported_reference_start")
    start = int(raw)
    end = start + len(letters) - 1
    if end > len(sequence):
        raise Unsupported("reference_interval_out_of_bounds", "conflicting")
    partial = start != 1 or end != len(sequence)
    if partial:
        # A partial historical UniProt record cannot certify a RefSeq axis.
        if is_refseq or len(alignments) != 1:
            raise Unsupported("unsupported_partial_reference")
        if not fullmatch("[ACDEFGHIKLMNPQRSTVWY]+", letters):
            raise Unsupported("unsupported_reference_letters")
        row = alignments[0]
        if not row.get("db_align_beg") or not row.get("db_align_end"):
            raise Unsupported("missing_reference_interval_bound")
        if row["db_align_beg"] != raw or row["db_align_end"] != str(end):
            raise Unsupported("reference_interval_disagrees", "conflicting")
    if letters != sequence[start - 1 : end]:
        raise Unsupported("reference_sequence_mismatch", "conflicting")
    return {
        "rule": "deposited_reference_interval@1",
        "scope": "partial" if partial else "full",
        "start": start,
        "end": end,
        "length": len(letters),
        "sha256": sha256(letters.encode()).hexdigest(),
    }


def _organism(chain, target, sources):
    row = _unique(sources, "gene_sources")
    taxon = row.get("pdbx_gene_src_ncbi_taxonomy_id")
    genes = row.get("pdbx_gene_src_gene")
    chain["organism"] = {"taxon_id": taxon, "gene": genes}
    if not taxon or not genes or not target["taxon_id"] or not target["loci"]:
        raise Unsupported("taxon_or_locus_missing")
    if taxon != str(target["taxon_id"]):
        raise Unsupported("taxon_mismatch", "conflicting")
    matches = {token.strip() for token in genes.split(",")}.intersection(target["loci"])
    if not matches:
        raise Unsupported("locus_mismatch", "conflicting")
    chain["organism"]["matched_locus"] = _unique(list(matches), "matching_loci")


def _verify(chain, entity, data, target, sequence):
    label, number = chain["label_asym_id"], chain["entity_id"]
    author = _unique(chain["auth_asym_ids"], "author_chains")
    if data.authors[number, author] != 1:
        raise Unsupported("ambiguous_label_chain", "ambiguous")
    if entity["polymer_type"] != "polypeptide(L)":
        raise Unsupported("different_polymer_type", "not_target")
    is_refseq = target["namespace"] == "refseq"

    def cited(category, key):
        rows = data.rows[category][key]
        chain["source_assertion_ids"].extend(identifier for _, identifier in rows)
        return [row for row, _ in rows]

    if is_refseq:
        _organism(chain, target, cited("entity_src_gen", number))
    polymer = _unique(cited("entity_poly", number), "deposited_polymers")
    query = _sequence(polymer, "pdbx_seq_one_letter_code_can")
    chain["construct_length"] = len(query)
    chain["construct_sha256"] = sha256(query.encode()).hexdigest()
    graph = _unique(data.polymers[number], "graph_polymers")
    if not graph["sequence"] or "".join(graph["sequence"].split()) != query:
        raise Unsupported("construct_sequence_disagrees", "conflicting")

    refs = cited("struct_ref", number)
    local = None
    if not is_refseq and len(refs) == 2:
        ref = _unique([r for r in refs if r.get("db_name") == "UNP"], "reference_rows")
        local = next(r for r in refs if r is not ref)
    else:
        ref = _unique(refs, "reference_rows")
    accession = ref.get("pdbx_db_accession")
    chain["deposited_reference"] = {
        "database": ref.get("db_name"),
        "accession": accession,
        "sequence_version": ref.get("pdbx_db_sequence_version"),
    }
    if ref.get("db_name") != "UNP" or not accession or ref.get("pdbx_db_isoform"):
        raise Unsupported("unsupported_deposited_reference")
    if not ref.get("id") or data.references[ref["id"]] != 1:
        raise Unsupported("ambiguous_reference_id", "ambiguous")
    if set(graph["uniprot"]) != {accession}:
        raise Unsupported("graph_accession_disagrees", "conflicting")
    if not is_refseq and accession != target["accession"]:
        raise Unsupported("different_accession", "not_target")
    alignments = cited("struct_ref_seq", (ref["id"], author))
    chain["deposited_alignments"] = alignments
    if not alignments:
        raise Unsupported("missing_chain_alignment")
    ids = set()
    for row in alignments:
        if (
            row.get("pdbx_db_accession") != accession
            or row.get("pdbx_PDB_id_code") != data.entry
        ):
            raise Unsupported("alignment_subject_mismatch", "conflicting")
        if not row.get("align_id") or data.alignments[row["align_id"]] != 1:
            raise Unsupported("ambiguous_alignment_id", "ambiguous")
        ids.add(row["align_id"])

    # Sequence equality certifies the two letter axes only after source binding.
    # No declared historical position is promoted to a current Card annotation.
    stated_version = ref.get("pdbx_db_sequence_version")
    if (
        not is_refseq
        and stated_version is not None
        and str(target["sequence_version"]) != stated_version
    ):
        raise Unsupported("reference_version_mismatch", "conflicting")
    if local is None:
        chain["reference_interval"] = _reference_interval(
            ref, sequence, alignments, is_refseq
        )
    changes = []
    if data.claims_by_author[author] - ids:
        raise Unsupported("unbound_chain_difference", "conflicting")
    for identifier in sorted(ids):
        for item, claim in data.changes[identifier]:
            if (
                item["entity_id"] != number
                or item["label_asym_id"] != label
                or item["auth_asym_id"] != author
                or item["reference_accession"] != accession
            ):
                raise Unsupported("unbound_difference", "conflicting")
            changes.append(claim["asserted_value"])
            chain["source_assertion_ids"].append(item["source_assertion_id"])
    if local is None:
        result, positions = compare(query, sequence, alignments, changes)
    else:
        if changes:
            raise Unsupported("unsupported_segment_differences")
        result, positions = _common_segments(
            chain, data, ref, local, graph, query, sequence, alignments, cited
        )
    graph_spans = graph["regions"].get(accession, [])
    segments = [
        (
            row["construct"][0],
            row["reference"][0],
            row["construct"][1] - row["construct"][0] + 1,
        )
        for row in result["segments"]
    ]
    partial = chain["reference_interval"]["scope"] == "partial"
    if partial and not graph_spans:
        raise Unsupported("missing_partial_graph_alignment")
    if partial and graph_spans != segments:
        raise Unsupported("partial_graph_alignment_disagrees", "conflicting")
    chain.update(
        status="verified",
        reason=None,
        graph_alignment_status="not_stated"
        if not graph_spans
        else "same_spans"
        if graph_spans == segments
        else "different_spans",
        **result,
        basis="mmdb_taxon_locus_and_full_reference"
        if is_refseq
        else "uniprot_accession_and_common_segments"
        if local is not None
        else "uniprot_accession_and_reference_interval"
        if partial
        else "uniprot_accession_and_full_reference",
    )
    try:
        scheme = cited("pdbx_poly_seq_scheme", label)
        modifications = (
            cited("pdbx_struct_mod_residue", label) if local is not None else ()
        )
        chain["scheme"] = observations(scheme, query, positions, author, modifications)
    except Unsupported as exc:
        chain["scheme"] = {"status": exc.status, "reason": exc.reason}
    return positions


class _Declarations:
    """Index native rows once. Keep a single copy of support across occurrences."""

    def __init__(self, entry, report):
        self.entry = entry.accession
        self.rows = defaultdict(lambda: defaultdict(list))
        self.authors = Counter()
        self.polymers = defaultdict(list)
        self.changes = defaultdict(list)
        self.claims_by_author = defaultdict(set)
        graph, header = entry.sources
        for polymer in _entities(graph["record"]):
            self.polymers[polymer["polymer_entity"]].append(polymer)
        for entity in entry.inventory["entities"]:
            for instance in entity["instances"]:
                for author in instance["auth_asym_ids"]:
                    self.authors[entity["entity_id"], author] += 1
        categories = header["record"]["categories"]
        self.references = Counter(r.get("id") for r in categories.get("struct_ref", ()))
        self.alignments = Counter(
            r.get("align_id") for r in categories.get("struct_ref_seq", ())
        )
        diffs = report["construct_differences"]
        for item, fact in zip(diffs["items"], diffs["sources"], strict=True):
            self.changes[item["alignment_id"]].append((item, fact))
            self.claims_by_author[item["auth_asym_id"]].add(item["alignment_id"])
        keys = {
            "entity_poly": "entity_id",
            "entity_src_gen": "entity_id",
            "struct_ref": "entity_id",
            "struct_ref_seq": "ref_id",
            "pdbx_poly_seq_scheme": "asym_id",
            "pdbx_struct_mod_residue": "label_asym_id",
        }
        for category, key in keys.items():
            grouped = defaultdict(list)
            for index, row in enumerate(categories.get(category, ())):
                group = row.get(key)
                if category == "struct_ref_seq":
                    group = (group, row.get("pdbx_strand_id"))
                grouped[group].append((index, row))
            for group, records in grouped.items():
                values = [row for _, row in records]
                fact = make_source_assertion(
                    "pdb_entry." + category,
                    values,
                    "wwPDB",
                    self.entry,
                    header["retrieved_at"],
                    subject_ref="pdb:" + self.entry,
                )
                fact["source_metadata"] = {
                    "category": category,
                    "row_indices": [i for i, _ in records],
                    "entry_revision": report["entry_revision"],
                    "record_sha256": header["record"]["sha256"],
                }
                report["source_assertions"].append(fact)
                self.rows[category][group] = [(row, fact["id"]) for row in values]


def _chain_mappings(entry, report, data, target, sequence, *, labels=None):
    mappings = {}
    for entity in entry.inventory["entities"]:
        if entity["kind"] != "polymer":
            continue
        for instance in entity["instances"]:
            label = instance["asym_id"]
            if labels is not None and label not in labels:
                continue
            chain = {
                "entity_id": entity["entity_id"],
                "label_asym_id": label,
                "auth_asym_ids": instance["auth_asym_ids"],
                "graph_alignments": entity["alignments"],
                "source_assertion_ids": [],
                "coordinates": dict(report["coordinates"]),
            }
            report["chains"].append(chain)
            if data is None:
                chain.update(status="unresolved", reason="incomplete_inventory")
                continue
            try:
                mappings[label] = _verify(chain, entity, data, target, sequence)
            except Unsupported as exc:
                chain.update(status=exc.status, reason=exc.reason)
            chain["source_assertion_ids"] = list(
                dict.fromkeys(chain["source_assertion_ids"])
            )
    return mappings


def _occurrences(report):
    chains = report["chains"]
    indices = {c["label_asym_id"]: i for i, c in enumerate(chains)}
    for assembly in report["assemblies"]:
        matched = []
        incomplete = assembly["status"] != "acquired"
        for occurrence in assembly.get("occurrences", []):
            index = indices.get(occurrence["label_asym_id"])
            occurrence["chain_index"] = index
            if index is None:
                continue
            status = chains[index]["status"]
            if status == "verified":
                matched.append(occurrence)
            elif status != "not_target":
                incomplete = True
        assembly["target_copies"] = {
            "status": "incomplete"
            if incomplete
            else "acquired"
            if matched
            else "absent",
            "value": len(matched),
        }
        assembly["representation"] = (
            "unresolved"
            if incomplete or not matched
            else "requires_generation"
            if any(row["operation"] != "identity" for row in assembly["occurrences"])
            else "deposited"
        )


def compare_constructs(card, tile, references, system, source, operation_budget):
    from sabueso.tools.tile import verify_pdb_tile

    if digest_pdb_entry(tile) is None:
        raise ArgumentError("Supply a captured PDB entry Tile.", argument="pdb_entry")
    source = digest_coordinate_source(source)
    if (source is None) != (system is None):
        raise ArgumentError(
            "Supply both molecular_system and coordinate_source or omit both."
        )
    target, sequence, link = reference(card, tile, references)
    entry = tile.source_entry()
    if not verify_pdb_tile(tile, entry):
        raise ArgumentError("The Tile differs from its reconstructed source records.")
    if entry.inventory["reason"] == REVISION_MISMATCH:
        raise ArgumentError("The entry and its header have different revisions.")
    _, report, _ = _describe_entry(
        entry, None, None, budget(operation_budget), tile=tile
    )
    report.update(
        rule=RULE,
        card_ref=card.pinned_ref(),
        structure_ref=tile.subject_ref,
        reference=target,
        link=link,
        chains=[],
        source_assertions=[],
        coordinates={"status": "not_queried" if source is None else "unresolved"},
    )
    report["sources"][0]["record_digest"] = digest(
        canonical_json(entry.sources[0]["record"])
    )
    complete = report["inventory_status"] == "complete"
    data = _Declarations(entry, report) if complete else None
    mappings = _chain_mappings(entry, report, data, target, sequence)
    report["assembly_status"] = report.pop("status")
    states = {chain["status"] for chain in report["chains"]} - {"not_target"}
    if not complete or not states:
        report["status"] = "unresolved"
    elif len(states) == 1:
        report["status"] = states.pop()
    else:
        report["status"] = "partial"
    _occurrences(report)
    if system is not None and complete:
        from .construct_coordinates import check_coordinates

        check_coordinates(report, tile, system, source, mappings)
    return report
