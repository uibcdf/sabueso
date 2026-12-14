from sabueso._private.argdigest._shared import refuse


def digest_annotation(annotation, caller=None):
    if isinstance(annotation, str) and annotation in (
        "canonical_sequence",
        "pdb_chains",
    ):
        return annotation
    raise refuse(
        "annotation", annotation, caller, "expected canonical_sequence or pdb_chains"
    )
