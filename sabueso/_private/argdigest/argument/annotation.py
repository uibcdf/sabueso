from sabueso._private.argdigest._shared import PDB_COMPARISON, refuse


def digest_annotation(annotation, caller=None):
    if caller == PDB_COMPARISON:
        if isinstance(annotation, str) and annotation == "reference_segments":
            return annotation
        raise refuse("annotation", annotation, caller, "expected reference_segments")
    if isinstance(annotation, str) and annotation in (
        "canonical_sequence",
        "pdb_chains",
    ):
        return annotation
    raise refuse(
        "annotation", annotation, caller, "expected canonical_sequence or pdb_chains"
    )
