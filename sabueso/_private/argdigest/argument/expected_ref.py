"""An independently retained whole-Card pin for historical replay."""

from sabueso._private.argdigest._shared import refuse
from sabueso.core.errors import StorageError
from sabueso.core.snapshot import parse_ref


def digest_expected_ref(expected_ref, caller=None):
    if expected_ref is None:
        return None
    try:
        ref = parse_ref(expected_ref)
    except StorageError:
        pass
    else:
        if ref.snapshot_id and not ref.item_id and str(ref) == expected_ref:
            return expected_ref
    raise refuse(
        "expected_ref", expected_ref, caller, "expected an exact whole-Card pin"
    )
