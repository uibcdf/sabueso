from sabueso._private.argdigest._shared import refuse


def digest_source_citation(source_citation, caller=None):
    """A supporting record from a property answer."""
    from sabueso.core.molecular_properties import SourceCitation

    if isinstance(source_citation, SourceCitation):
        return source_citation
    raise refuse(
        "source_citation", source_citation, caller, "expected a SourceCitation"
    )
