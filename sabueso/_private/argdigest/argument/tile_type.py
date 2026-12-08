from .card_type import check_subject_type


def digest_tile_type(tile_type, caller=None):
    """An optional exact Tile kind."""
    from sabueso.core.tile import KINDS

    return check_subject_type(tile_type, tuple(KINDS.values()), "tile_type", caller)
