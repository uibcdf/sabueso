"""Accept the entry-wide EPPIC bundle, leaving source checks to its mapper."""

from sabueso._private.argdigest._shared import refuse


def digest_eppic_annotations(eppic_annotations, caller=None):
    if (
        isinstance(eppic_annotations, dict)
        and eppic_annotations.get("source") == "EPPIC"
        and eppic_annotations.get("kind") == "annotations"
    ):
        return eppic_annotations
    raise refuse(
        "eppic_annotations",
        eppic_annotations,
        caller,
        "expected the bundle returned by eppic.get_annotations",
    )
