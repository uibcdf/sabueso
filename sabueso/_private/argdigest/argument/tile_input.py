from sabueso._private.argdigest._shared import refuse


def digest_tile_input(tile_input, caller=None):
    from sabueso.core.card import Card
    from sabueso.core.tile import Tile
    from sabueso.tools.db._rcsb_entry import EntryResult

    if isinstance(tile_input, (str, EntryResult, Tile)):
        return tile_input
    if isinstance(tile_input, Card) and tile_input.meta.get("entity_type") == "disease":
        return tile_input
    raise refuse(
        "tile_input",
        tile_input,
        caller,
        "expected a Tile, Tile query, captured RCSB entry or disease Card",
    )
