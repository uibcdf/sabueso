"""Validate explicitly supplied, cited assembly findings."""

import re
from datetime import date

from sabueso._private.argdigest._shared import refuse
from sabueso._private.argdigest.argument.assembly_id import digest_assembly_id
from sabueso._private.argdigest.argument.structure_ref import digest_structure_ref


def digest_assembly_claims(assembly_claims, caller=None):
    def invalid():
        return refuse(
            "assembly_claims",
            assembly_claims,
            caller,
            "expected a list of cited claims with a PDB revision and exact assembly scope",
        )

    if not isinstance(assembly_claims, (list, tuple)) or len(assembly_claims) > 1000:
        raise invalid()
    normalized = []
    for claim in assembly_claims:
        if not isinstance(claim, dict):
            raise invalid()
        ref = digest_structure_ref(claim.get("structure_ref"), caller=caller)
        assembly = digest_assembly_id(claim.get("assembly_id"), caller=caller)
        revision = claim.get("entry_revision")
        scope = claim.get("scope")
        pmid = claim.get("pmid")
        if (
            ref is None
            or not isinstance(revision, (list, tuple))
            or len(revision) != 3
            or any(type(n) is not int or n < 0 for n in revision[:2])
            or not isinstance(revision[2], str)
            or not isinstance(pmid, str)
            or not re.fullmatch(r"[1-9][0-9]{0,11}", pmid)
            or scope not in ("protein_occurrences", "stoichiometry", "unavailable")
            or any(
                not isinstance(claim.get(k), str)
                or not claim[k].strip()
                or len(claim[k]) > 2500
                for k in ("locator", "statement")
            )
        ):
            raise invalid()
        try:
            release = date.fromisoformat(revision[2]).isoformat()
        except ValueError:
            raise invalid() from None
        row = {
            "structure_ref": ref,
            "assembly_id": assembly,
            "entry_revision": [*revision[:2], release],
            "scope": scope,
            "pmid": pmid,
            "locator": claim["locator"],
            "statement": claim["statement"],
        }
        if scope == "stoichiometry":
            n = claim.get("subunit_count")
            if type(n) is not int or n < 1:
                raise invalid()
            row["subunit_count"] = n
        if scope == "protein_occurrences":
            occurrences = claim.get("occurrences")
            basis = claim.get("mapping_note")
            if (
                not isinstance(occurrences, (tuple, list))
                or not 0 < len(occurrences) <= 1000
                or not isinstance(basis, str)
                or not basis.strip()
                or len(basis) > 2500
            ):
                raise invalid()
            occurrences_out = []
            for occurrence in occurrences:
                if not isinstance(occurrence, dict):
                    raise invalid()
                label, operators = (
                    occurrence.get("label_asym_id"),
                    occurrence.get("operator_ids"),
                )
                if (
                    not isinstance(label, str)
                    or not re.fullmatch(r"[A-Za-z0-9_.-]{1,32}", label)
                    or not isinstance(operators, (list, tuple))
                    or not 0 < len(operators) <= 32
                    or any(
                        not isinstance(operator, str)
                        or not re.fullmatch(r"[A-Za-z0-9_.-]{1,32}", operator)
                        for operator in operators
                    )
                ):
                    raise invalid()
                occurrences_out.append(
                    {"label_asym_id": label, "operator_ids": list(operators)}
                )
            row.update(occurrences=occurrences_out, mapping_note=basis)
        normalized.append(row)
    return normalized
