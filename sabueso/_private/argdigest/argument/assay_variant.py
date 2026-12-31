from sabueso._private.argdigest._shared import optional_text


def digest_assay_variant(assay_variant, caller=None):
    """An exact assay variant label as supplied by the source."""
    return optional_text("assay_variant", assay_variant, caller)
