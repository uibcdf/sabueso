"""Q-BioLiP assembly sites. Keep the provider and PDB residue axes independent."""

import re
from copy import deepcopy

from sabueso.core.errors import ConnectorError
from sabueso.core.snapshot import canonical_json, digest
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.mappings.uniprot_isoforms import BASE

SOURCE = "Q-BioLiP"
FIELD = "annotations.q_biolip_sites"
RULE = "q_biolip_assembly_site@1"
COLUMNS = (
    "Q-BioLiP ID",
    "PDB ID",
    "Assembly ID",
    "Stoichiometry",
    "Resolution",
    "Uniprot ID",
    "Assembly Detail",
    "Ligand ID",
    "Site",
    "Ligand Filename",
    "Pubmed ID",
    "Interaction",
    "Relevant",
    "Binding Site",
    "Binding Site PDB",
    "Binding MOAD",
    "PDBbind-CN",
    "BindingDB",
)
_POLYMERS = {
    "III": "peptide",
    "NUC": "nucleic_acid",
    "DNA": "dna",
    "RNA": "rna",
    "DNA+RNA": "dna_rna",
}
_SECTIONS = {
    "Receptor": (
        "QBioLiP",
        "PDB_id",
        "resolution",
        "assembly",
        "stoichiometry",
        "uniprot",
        "pubmed",
        "assemblydetail",
    ),
    "Affinity": ("BindingMOAD", "pdbbind", "bindingdb"),
    "Ligand": ("ligname", "site", "ligdetail", "ligdetail_pdb"),
    "Complex": ("bs", "bs_pdb", "relvant", "interaction"),
}


def query_for(identifier):
    if (
        isinstance(identifier, str)
        and identifier.isascii()
        and not identifier.startswith(":")
    ):
        prefix, _, value = identifier.rpartition(":")
        value = value.upper()
        if prefix.lower() in ("", "pdb_id", "pdb", "pdbid") and re.fullmatch(
            "[0-9][A-Z0-9]{3}", value
        ):
            return {"PDB_ID": value, "relevance": "2"}
        if prefix.lower() in ("", "uniprot", "uniprot_id") and re.fullmatch(
            BASE, value
        ):
            return {"Uniprot_ID": value, "relevance": "2"}
    raise ConnectorError("Q-BioLiP requires one PDB ID or base UniProt accession.")


def _residues(text):
    """A chain prefix applies until the next one on this axis."""
    if text.strip() in ("", "N/A", "-"):
        return []
    chain = None
    residues = []
    for token in text.split():
        match = re.fullmatch(
            r"(?:([A-Za-z0-9.-]+):)?([A-Z])(-?[0-9]{1,9})([A-Za-z]?)", token
        )
        if not match or not (match[1] or chain):
            raise ConnectorError(f"Unresolved Q-BioLiP residue token {token!r}.")
        chain = match[1] or chain
        residues.append(
            {
                "chain": chain,
                "amino_acid": match[2],
                "number": int(match[3]),
                "insertion_code": match[4] or None,
            }
        )
    return residues


def _filename(token, name):
    # The HTML includes peptide letters in parentheses. The CSV names the file.
    return re.sub(r"_III\([^()]*\)_", "_III_", token) if name == "III" else token


def _ligand(row, assembly):
    name = row["ligname"]
    kind = _POLYMERS.get(name, "ccd")
    comp_id = None
    if kind == "ccd":
        comp_id = name[:-1] if name.endswith("_") and name[:-1] in _POLYMERS else name
        if not re.fullmatch("[A-Z0-9]{1,5}", comp_id):
            raise ConnectorError("Unknown Q-BioLiP ligand kind.")
    prefix = f"{assembly}_{name}_"
    provider = _filename(row["ligdetail"], name)
    if not provider.startswith(prefix) or not provider[len(prefix) :]:
        raise ConnectorError("Q-BioLiP ligand filename and assembly disagree.")
    locator = _filename(row["ligdetail_pdb"], name)
    chain = number = insertion = None
    if locator.strip() not in ("", "N/A", "-"):
        if not locator.startswith(prefix):
            raise ConnectorError(
                "Q-BioLiP PDB locator differs from the ligand or assembly."
            )
        if kind == "ccd":
            match = re.fullmatch(
                r"(-?[0-9]{1,9})([A-Za-z]?)_([A-Za-z0-9.-]+)", locator[len(prefix) :]
            )
            if not match:
                raise ConnectorError("Unsupported Q-BioLiP PDB locator.")
            chain, number, insertion = match[3], int(match[1]), match[2] or None
    return {
        "label": name,
        "kind": kind,
        "comp_id": comp_id,
        "provider_locator": row["ligdetail"],
        "pdb_locator": row["ligdetail_pdb"] or None,
        "chain": chain,
        "number": number,
        "insertion_code": insertion,
    }


def _words(text):
    return [] if text.strip() == "N/A" else text.split()


def _site(page, csv_row, query):
    if not isinstance(page, dict) or set(page) != set(_SECTIONS):
        raise ConnectorError("Invalid Q-BioLiP result sections.")
    for section, keys in _SECTIONS.items():
        values = page[section]
        if (
            not isinstance(values, dict)
            or set(values) != set(keys)
            or not all(isinstance(v, str) for v in values.values())
        ):
            raise ConnectorError("Incomplete Q-BioLiP result row.")
    r, lig, c, a = (page[k] for k in ("Receptor", "Ligand", "Complex", "Affinity"))
    pdb = r["PDB_id"]
    assembly = r["assembly"]
    match = re.fullmatch(r"([0-9][a-z0-9]{3})_([1-9][0-9]*)", assembly)
    if (
        not match
        or match[1] != pdb
        or ("PDB_ID" in query and pdb.upper() != query["PDB_ID"])
    ):
        raise ConnectorError("Q-BioLiP PDB or assembly differs from the request.")
    if not re.fullmatch(r"QBL[0-9]+", r["QBioLiP"]):
        raise ConnectorError("Invalid Q-BioLiP record ID.")
    full = csv_row["Uniprot ID"]
    accessions = [] if full.strip() in ("", "N/A", "-") else full.split("_")
    displayed = r["uniprot"]
    if (
        not all(re.fullmatch(BASE + r"(?:-[1-9][0-9]*)?", v) for v in accessions)
        or ("Uniprot_ID" in query and query["Uniprot_ID"] not in accessions)
        or (
            displayed != full
            and not (len(accessions) > 1 and displayed == accessions[0] + "...")
        )
    ):
        raise ConnectorError(
            "Q-BioLiP accession list differs from the query or display."
        )
    flags = (c["interaction"], c["relvant"])
    if flags not in {("1", "1"), ("1", "0"), ("-1", "-1"), ("0", "0")}:
        raise ConnectorError("Unexpected Q-BioLiP interaction or relevance code.")
    expected = (
        r["QBioLiP"][1:],
        pdb,
        assembly,
        r["stoichiometry"],
        r["resolution"],
        full,
        r["assemblydetail"],
        lig["ligname"],
        lig["site"],
        _filename(lig["ligdetail"], lig["ligname"]),
        r["pubmed"],
        "yes" if flags[0] == "1" else "no",
        "yes" if flags[1] == "1" else "no",
        c["bs"],
        c["bs_pdb"],
        a["BindingMOAD"],
        a["pdbbind"],
        a["bindingdb"],
    )
    for column, value in zip(COLUMNS, expected, strict=True):
        if _words(value) != _words(csv_row[column]):
            raise ConnectorError(f"Q-BioLiP HTML and CSV disagree on {column}.")
    if flags[0] != "1":
        return None
    if not re.fullmatch(r"BS[0-9]+", lig["site"]):
        raise ConnectorError("Missing site ID for a Q-BioLiP interaction.")
    return {
        "record_id": csv_row["Q-BioLiP ID"],
        "site_id": lig["site"],
        "pdb_id": pdb.upper(),
        "assembly_id": match[2],
        "accessions": accessions,
        "ligand": _ligand(lig, assembly),
        "relevant": flags[1] == "1",
        "provider_residues": _residues(c["bs"]),
        "pdb_residues": _residues(c["bs_pdb"]),
        "sequence_mapping": "not_projected",
        "pubmed_ids": [
            v for v in r["pubmed"].split(";") if re.fullmatch("[1-9][0-9]*", v)
        ],
        "affinity_sources": [col for col in COLUMNS[-3:] if _words(csv_row[col])],
    }


def project(record, query):
    """One validated pair per record. Non-interactions stay in the original array."""
    if not isinstance(record, list):
        raise ConnectorError("Expected a Q-BioLiP record list.")
    sites = []
    seen = set()
    for index, pair in enumerate(record):
        if not isinstance(pair, dict) or set(pair) != {"page", "csv"}:
            raise ConnectorError("Incomplete Q-BioLiP pair.")
        row = pair["csv"]
        if (
            not isinstance(row, dict)
            or set(row) != set(COLUMNS)
            or not all(isinstance(v, str) for v in row.values())
            or row["Q-BioLiP ID"] in seen
        ):
            raise ConnectorError("Malformed or duplicate Q-BioLiP CSV row.")
        seen.add(row["Q-BioLiP ID"])
        site = _site(pair["page"], row, query)
        if site is not None:
            sites.append({"row_index": index, **site})
    return sites


def map_sites(response):
    """Admit only single-accession sites to that protein Card."""
    query = response.get("query") if isinstance(response, dict) else None
    if (
        not isinstance(query, dict)
        or query != query_for(query.get("Uniprot_ID"))
        or "Uniprot_ID" not in query
        or response.get("source") != SOURCE
        or response.get("kind") != "sites"
        or response.get("truncated") is not False
        or response.get("version") is not None
    ):
        raise ConnectorError("Expected an accession-bound Q-BioLiP query.")
    accession = query["Uniprot_ID"]
    record = response.get("record")
    sites = project(record, query)
    hashes = response.get("sha256")
    if (
        sites != response.get("sites")
        or not isinstance(hashes, dict)
        or set(hashes) != {"page", "csv"}
        or not all(
            isinstance(v, str) and re.fullmatch("[a-f0-9]{64}", v)
            for v in hashes.values()
        )
        or digest(canonical_json([query, hashes, record]))
        != response.get("response_hash")
    ):
        raise ConnectorError("Q-BioLiP inputs differ from the checked response.")
    incomplete = any(v["accessions"] != [accession] for v in sites)
    assertions = []
    for site in sites:
        if site["accessions"] != [accession]:
            continue
        index = site["row_index"]
        fact = make_source_assertion(
            FIELD,
            deepcopy(record[index]),
            SOURCE,
            site["record_id"],
            response.get("retrieved_at"),
            subject_ref=f"uniprot:{accession}",
        )
        fact["normalized_value"] = site
        fact["source_metadata"] = {
            "rule": RULE,
            "row_index": index,
            "page_sha256": hashes["page"],
            "csv_sha256": hashes["csv"],
            "unassigned_sites": incomplete,
        }
        assertions.append(fact)
    return {
        "fields": {FIELD: [a["normalized_value"] for a in assertions]}
        if assertions
        else {},
        "field_source_assertions": {FIELD: [a["id"] for a in assertions]}
        if assertions
        else {},
        "source_assertions": assertions,
        "relationships": [],
    }
