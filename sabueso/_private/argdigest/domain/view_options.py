from argdigest import Domain


def _members():
    """The options of the card views ``Card.table`` runs, read from their signatures."""
    from sabueso.core.tables import TABLES, _view_options

    return tuple(
        sorted({k for method, _ in TABLES.values() for k in _view_options(method)})
    )


domain = Domain(
    name="view_options",
    members=_members,
    description="options of the card views behind Card.table",
)
