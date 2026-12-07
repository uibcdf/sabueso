from sabueso._private.argdigest._shared import refuse


def digest_related_tiles(related_tiles, caller=None):
    from sabueso.core.tile import Tile

    if isinstance(related_tiles, (list, tuple)) and all(
        isinstance(tile, Tile) for tile in related_tiles
    ):
        return tuple(related_tiles)
    raise refuse(
        "related_tiles", related_tiles, caller, "expected a list or tuple of Tiles"
    )
