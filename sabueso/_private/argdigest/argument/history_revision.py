from sabueso._private.argdigest._shared import refuse
from sabueso._private.argdigest.argument.pdb_revision import valid_pdb_revision


def digest_history_revision(history_revision, caller=None):
    if history_revision is None or valid_pdb_revision(history_revision):
        return history_revision
    raise refuse(
        "history_revision", history_revision, caller, "expected a PDB revision or None"
    )
