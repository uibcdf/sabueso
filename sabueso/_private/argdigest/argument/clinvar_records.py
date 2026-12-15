import re

from sabueso._private.argdigest._shared import refuse

VCV = re.compile(r"VCV[0-9]{9}\.[1-9][0-9]{0,8}")


def digest_clinvar_records(clinvar_records, caller=None):
    """Ask for explicitly versioned records only, at most one version per VCV."""
    if clinvar_records is None:
        return None
    records = [clinvar_records] if isinstance(clinvar_records, str) else clinvar_records
    if (
        not isinstance(records, (list, tuple))
        or not 1 <= len(records) <= 20
        or not all(isinstance(r, str) and VCV.fullmatch(r) for r in records)
        or len({r.split(".")[0] for r in records}) != len(records)
    ):
        raise refuse(
            "clinvar_records",
            clinvar_records,
            caller,
            "expected 1 to 20 distinct versioned ClinVar accessions such as VCV000012470.2",
        )
    return list(records)
