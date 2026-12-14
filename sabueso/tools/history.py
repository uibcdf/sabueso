"""Explicit comparisons across independent source histories."""

from datetime import date
from typing import Any

from sabueso._private.argdigest import arg_digest
from sabueso._private.argdigest._shared import REFERENCE_COMPARISON
from sabueso._private.argdigest.argument.accession import digest_accession
from sabueso._private.argdigest.argument.after import digest_after
from sabueso._private.argdigest.argument.before import digest_before
from sabueso._private.argdigest.argument.history_revision import digest_history_revision
from sabueso._private.argdigest.argument.pdb_id import digest_pdb_id
from sabueso._private.argdigest.argument.rcsb_client import digest_rcsb_client
from sabueso._private.argdigest.argument.uniprot_client import digest_uniprot_client
from sabueso.core.errors import ArgumentError, ConnectorError, RecordNotFoundError
from sabueso.core.source_acquisition import capture_acquisitions
from sabueso.tools.db import rcsb, uniprot


def _comparison(compare, *args, **kwargs):
    """Selected file gaps already have a revision. Only a missing audit has none."""
    try:
        report = compare(*args, **kwargs)
    except RecordNotFoundError:
        reason = "history_not_found"
    except ConnectorError as error:
        if getattr(error, "acquisition_outcome", None) != "unavailable":
            raise
        reason = "history_unavailable"
    else:
        # The outer collector already includes each request in execution order.
        report.pop("acquisition_trace")
        return report
    return {"before": None, "after": None, "value_changed": None, "reason": reason}


@capture_acquisitions
@arg_digest()
def compare_reference(
    accession: str,
    pdb_id: str,
    *,
    before: date | str,
    after: date | str,
    history_revision: str | None = None,
    uniprot_client: Any = None,
    rcsb_client: Any = None,
    skip_digestion: bool = False,
):
    """Compare one UniProt–PDB reference on two inclusive release days.

    Read uniprot and pdb independently. Each value_changed compares only
    that source's own annotations and is None when the comparison lacks
    support. An absent history leaves both readings for that source empty.
    history_revision optionally pins the PDB audit used to select releases.
    The combined acquisition_trace covers both providers.
    """
    # Check both sides before either request, including calls bypassing ArgDigest.
    accession = digest_accession(accession, REFERENCE_COMPARISON)
    pdb_id = digest_pdb_id(pdb_id, REFERENCE_COMPARISON)
    before = digest_before(before, REFERENCE_COMPARISON)
    after = digest_after(after, REFERENCE_COMPARISON)
    if before > after:
        raise ArgumentError(
            "The first day cannot follow the second.", argument="before"
        )
    history_revision = digest_history_revision(history_revision)
    uniprot_client = digest_uniprot_client(uniprot_client)
    rcsb_client = digest_rcsb_client(rcsb_client)

    days = {"before": before, "after": after}
    return {
        "rule": "uniprot_pdb_reference_history@1",
        "query": {
            "accession": accession,
            "pdb_id": pdb_id,
            "history_revision": history_revision,
            **days,
        },
        "uniprot": _comparison(
            uniprot.compare_annotation,
            accession,
            "pdb_chains",
            pdb_id=pdb_id,
            client=uniprot_client,
            **days,
        ),
        "pdb": _comparison(
            rcsb.compare_annotation,
            pdb_id,
            "reference_segments",
            accession=accession,
            history_revision=history_revision,
            client=rcsb_client,
            **days,
        ),
    }
