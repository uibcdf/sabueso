from sabueso._private.argdigest._shared import refuse

from .clinvar_records import VCV


def digest_vcv(vcv, caller=None):
    if not isinstance(vcv, str) or not VCV.fullmatch(vcv):
        raise refuse(
            "vcv",
            vcv,
            caller,
            "expected a versioned ClinVar accession such as VCV000012470.2",
        )
    return vcv
