"""Attach reviewed publication statements to a captured assembly."""

from collections import Counter

from .errors import ArgumentError, StorageError
from .source_assertion_store import make_acquisition, make_source_assertion
from .tile import Tile

RULE = "pdb_assembly_corroboration@1"
FIELD = "assembly_corroboration"


def _keys(occurrences):
    return Counter(
        (row["label_asym_id"], tuple(row["operator_ids"])) for row in occurrences
    )


def attach(assembly, claims, occurrences, complete):
    """Compare at the asserted scope and retain the original claim and mapping."""
    structure, _, assembly_id = assembly.subject_ref.rpartition(":")
    structure = structure.replace("pdb_assembly:", "pdb:", 1)
    declaration = assembly.fields["declaration"]
    document = assembly.to_dict()
    base_ref = document.pop("pin")
    complete = complete and all(
        row["member"]["kind"] != "polymer" or row["member"]["polymer_type"]
        for row in occurrences
    )
    proteins = [
        {"label_asym_id": row["label_asym_id"], "operator_ids": row["operator_ids"]}
        for row in occurrences
        if row["member"]
        and row["member"].get("polymer_type") in {"polypeptide(L)", "polypeptide(D)"}
    ]
    assertions = {}
    comparisons = []
    for claim in claims:
        if (claim["structure_ref"], claim["assembly_id"], claim["entry_revision"]) != (
            structure,
            assembly_id,
            assembly.revision,
        ):
            raise ArgumentError(
                "The claim belongs to another entry, assembly or revision.",
                argument="assembly_claims",
            )
        statement = make_source_assertion(
            "pdb_assembly.publication_statement",
            {"statement": claim["statement"], "locator": claim["locator"]},
            "PubMed",
            claim["pmid"],
            None,
            source_type="literature",
            subject_ref=f"pubmed:{claim['pmid']}",
            acquisition=make_acquisition("curation"),
        )
        statement["source_metadata"] = {
            "url": f"https://pubmed.ncbi.nlm.nih.gov/{claim['pmid']}/",
        }
        assertions[statement["id"]] = statement
        scope = claim["scope"]
        agrees = None
        if complete and scope == "protein_occurrences":
            agrees = _keys(claim["occurrences"]) == _keys(proteins)
        if complete and scope == "stoichiometry":
            agrees = claim["subunit_count"] == len(proteins)
        comparisons.append(
            {
                "mapping": {
                    k: v
                    for k, v in claim.items()
                    if k not in {"statement", "locator", "pmid"}
                },
                "status": "unavailable"
                if agrees is None
                else "agrees"
                if agrees
                else "conflicts",
                "source_assertion_id": statement["id"],
            }
        )
    evidence = {
        "rule": RULE,
        "declaration_ref": base_ref,
        "protein_occurrences": proteins if complete else None,
        "comparisons": comparisons,
    }
    document["fields"][FIELD] = {
        "value": evidence,
        "source_assertion_ids": [*declaration["source_assertion_ids"], *assertions],
    }
    document["source_assertions"].extend(assertions.values())
    return Tile(document)


def corroborate_from_entry(entry_tile, assembly, assembly_id, assembly_claims):
    from sabueso._private.argdigest.argument.assembly_claims import (
        digest_assembly_claims,
    )

    from .assembly_candidates import _candidate, _inventory
    from .assembly_requests import DEFAULT_OPERATION_BUDGET

    claims = digest_assembly_claims(assembly_claims)
    entry = entry_tile.source_entry()
    native, _ = _candidate(
        entry_tile,
        assembly_id,
        _inventory(entry, None, None),
        entry.inventory["status"],
        DEFAULT_OPERATION_BUDGET,
    )
    return attach(
        assembly, claims, native["occurrences"], native["status"] == "acquired"
    )


def declaration_document(document, declaration_ref):
    """Recover the native declaration for a saved parent-capture check."""
    if FIELD not in document["fields"]:
        return document
    fields = dict(document["fields"])
    review = fields.pop(FIELD).get("value")
    if not isinstance(review, dict) or review.get("declaration_ref") != declaration_ref:
        raise StorageError("The comparison refers to a different assembly declaration.")
    comparisons = review.get("comparisons")
    if (
        not isinstance(comparisons, list)
        or not comparisons
        or any(
            not isinstance(row, dict)
            or not isinstance(row.get("source_assertion_id"), str)
            for row in comparisons
        )
    ):
        raise StorageError("Invalid assembly comparisons in a saved reading.")
    added = {row["source_assertion_id"] for row in comparisons}
    return {
        **document,
        "fields": fields,
        "source_assertions": [
            row for row in document["source_assertions"] if row["id"] not in added
        ],
    }
