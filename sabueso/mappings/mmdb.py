"""Native Entrez protein links and the PDB accessions MMDB states for them."""

import re

from sabueso.core.errors import ArgumentError, ConnectorError

SOURCE = "NCBI MMDB"
BATCH_SIZE = 100
LINK_LIMIT = 10_000


def _uids(values):
    return (
        isinstance(values, list)
        and all(
            isinstance(uid, str) and re.fullmatch("[1-9][0-9]{0,11}", uid)
            for uid in values
        )
        and len(set(values)) == len(values)
    )


def check_request(identifiers):
    if not _uids(identifiers) or not 1 <= len(identifiers) <= BATCH_SIZE:
        raise ArgumentError(
            "Supply 1 to 100 distinct positive MMDB UIDs.", argument="identifiers"
        )


def _check(row):
    if not isinstance(row, dict) or any(
        k.lower().startswith(("error", "warning")) for k in row
    ):
        raise ConnectorError("Entrez did not return a usable MMDB record.")
    return row


def _result(payload, operation):
    if _check(_check(payload).get("header")).get("type") != operation:
        raise ConnectorError("Unexpected MMDB E-utility response.")


def link_ids(payload, accession):
    """Only the requested native link class from one exact protein version."""
    _result(payload, "elink")
    sets = payload.get("linksets")
    if not isinstance(sets, list) or len(sets) != 1:
        raise ConnectorError("Expected one protein link set.")
    row = _check(sets[0])
    if row.get("dbfrom") != "protein" or row.get("ids") != [accession]:
        raise ConnectorError("ELink did not echo the exact requested protein.")
    # Entrez omits linksetdbs for a successful empty answer.
    groups = row.get("linksetdbs", [])
    if groups == []:
        return []
    if not isinstance(groups, list) or len(groups) != 1:
        raise ConnectorError("Unexpected protein link groups.")
    group = _check(groups[0])
    if (
        group.get("dbto") != "structure"
        or group.get("linkname") != "protein_structure"
        or not _uids(group.get("links"))
    ):
        raise ConnectorError("Expected MMDB UIDs for protein_structure.")
    return group["links"]


def summary_rows(payload, identifiers):
    """Bind each accession to its declared MMDB UID, independent of row order."""
    _result(payload, "esummary")
    result = _check(payload.get("result"))
    uids = result.get("uids")
    if (
        not _uids(uids)
        or set(uids) != set(identifiers)
        or set(result) != {"uids", *uids}
    ):
        raise ConnectorError("The MMDB summary set differs from the requested UIDs.")
    for uid in identifiers:
        row = _check(result[uid])
        pdb = row.get("pdbacc")
        if (
            row.get("uid") != uid
            or not isinstance(pdb, str)
            or not re.fullmatch(r"[1-9][A-Za-z0-9]{3}", pdb)
        ):
            raise ConnectorError("The MMDB summary lacks a bound PDB accession.")
    return [result[uid] for uid in identifiers]
