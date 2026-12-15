"""Keep native BioMart rows, including repeated hits and missing translations."""

import re
from collections import Counter, defaultdict

from sabueso.core.errors import ConnectorError
from sabueso.core.source_assertion_store import make_source_assertion

SOURCE = "WormBase ParaSite"
COLUMNS = (
    "species_id_key",
    "production_name_1010",
    "taxonomy_id_1010",
    "wbps_gene_id",
    "wbps_peptide_id",
    "description",
)


def dataset_release(text):
    entries = [line.split("\t") for line in text.splitlines() if line.strip()]
    matches = [fields for fields in entries if fields[:2] == ["TableSet", "wbps_gene"]]
    if len(matches) != 1 or len(matches[0]) < 5:
        raise ConnectorError("BioMart did not declare one wbps_gene dataset.")
    dataset = matches[0]
    release = "WBPS" + dataset[4]
    if (
        not re.fullmatch(r"WBPS[1-9][0-9]*", release)
        or dataset[2] != f"All Species ({release})"
    ):
        raise ConnectorError("BioMart dataset release declarations disagree.")
    return release


def project_catalog(text, family_filter):
    filters = [line.split("\t") for line in text.splitlines()]
    genomes = [
        fields[2]
        for fields in filters
        if fields[0] == "species_id_1010" and len(fields) >= 3
    ]
    if (
        len(genomes) != 1
        or not re.fullmatch(r"\[[a-z0-9_]+(?:,[a-z0-9_]+)*\]", genomes[0])
        or not any(fields[0] == family_filter for fields in filters)
    ):
        raise ConnectorError(
            "BioMart genome or family filter metadata is missing or malformed."
        )
    return set(genomes[0][1:-1].split(","))


def archive_url(project, production, release):
    """Only the release layout with an explicit matching BioProject is supported."""
    if not re.fullmatch(r"WBPS[1-9][0-9]*", release):
        return None
    match = re.fullmatch(r"([a-z][a-z0-9_]+)_(prj[a-z]{2}[0-9]+)", production)
    if not match or not project.endswith(match[2]):
        return None
    species, bioproject = match[1], match[2].upper()
    return (
        "https://ftp.ebi.ac.uk/pub/databases/wormbase/parasite/releases/"
        f"{release}/species/{species}/{bioproject}/{species}.{bioproject}.{release}.protein.fa.gz"
    )


def _rows(text, projects):
    if text.lstrip().startswith(("Query ERROR", "<")):
        raise ConnectorError(
            "BioMart returned an error or markup instead of a TSV result."
        )
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    lines = [line.removesuffix("\r") for line in lines]
    complete = bool(lines and lines[-1] == "[success]")
    if complete:
        lines.pop()
    # An interrupted last line cannot certify even a syntactically valid description.
    elif (
        lines
        and not text.endswith("\n")
        and ("\t" in lines[-1] or "[success]".startswith(lines[-1]))
    ):
        lines.pop()
    rows = []
    for line in lines:
        fields = line.split("\t")
        if len(fields) != len(COLUMNS) or fields[0] not in projects:
            raise ConnectorError("Malformed or out-of-scope BioMart response row.")
        if fields[2] and not re.fullmatch(r"[1-9][0-9]{0,11}", fields[2]):
            raise ConnectorError("Invalid BioMart taxonomy ID.")
        if fields[4] and (
            not fields[4].isprintable()
            or any(c.isspace() or c == ">" for c in fields[4])
        ):
            raise ConnectorError("Invalid BioMart peptide identifier.")
        rows.append(dict(zip(COLUMNS, fields, strict=True)))
    return rows, not complete


def map_family_records(response, query, retrieved_at):
    """Index exact translations. Keep empty fields and every contributing row."""
    projects = query["queried_projects"]
    release = query["release"]
    if projects:
        rows, truncated = _rows(response["text"], projects)
    else:
        rows, truncated = [], False
    counts = Counter()
    groups = defaultdict(list)
    productions = defaultdict(set)
    taxa = defaultdict(set)
    assertions = []
    missing = []
    for i, row in enumerate(rows):
        project = row["species_id_key"]
        counts[project] += 1
        if row["production_name_1010"]:
            productions[project].add(row["production_name_1010"])
        if row["taxonomy_id_1010"]:
            taxa[project].add(row["taxonomy_id_1010"])
        peptide = row["wbps_peptide_id"]
        key = f"{release}:{response['request_sha256']}:{response['sha256']}:{i}"
        assertion = make_source_assertion(
            "sequence.family_record",
            row.copy(),
            SOURCE,
            key,
            retrieved_at,
            subject_ref=f"wormbase_parasite:{key}",
        )
        assertion["source"]["version"] = release
        assertion["source_metadata"] = {
            "row_index": i,
            "family_id": query["family_id"],
            "filter": query["filter"],
            "response_sha256": response["sha256"],
            "request_sha256": response["request_sha256"],
        }
        assertions.append(assertion)
        if peptide:
            groups[project, peptide].append(i)
        else:
            missing.append(i)

    translations = []
    for (project, peptide), indices in groups.items():
        identities = {
            (
                rows[i]["production_name_1010"],
                rows[i]["taxonomy_id_1010"],
                rows[i]["wbps_gene_id"],
            )
            for i in indices
        }
        status = "selectable"
        if (
            len(identities) != 1
            or len(productions[project]) > 1
            or len(taxa[project]) > 1
        ):
            status = "conflicting_rows"
        else:
            production, taxon, gene = identities.pop()
            if not (production and taxon and gene):
                status = "missing_identity"
            elif not archive_url(project, production, release):
                status = "unsupported_archive"
        translations.append(
            {
                "project": project,
                "peptide_id": peptide,
                "row_indices": indices,
                "source_assertion_ids": [assertions[i]["id"] for i in indices],
                "status": "truncated" if truncated else status,
            }
        )
    coverage = {}
    for project in query["projects"]:
        if project not in projects:
            status = "unsupported_project"
        elif truncated:
            status = "truncated"
        else:
            status = "received" if counts[project] else "empty"
        coverage[project] = {"count": counts[project], "status": status}
    return {
        "rule": "wormbase_parasite_translations@1",
        "record": rows,
        "truncated": truncated,
        "translations": translations,
        "source_assertions": assertions,
        "missing_peptide_indices": missing,
        "coverage": coverage,
    }
