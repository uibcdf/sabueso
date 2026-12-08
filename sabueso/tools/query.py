"""Query supplied knowledge without resolving a new subject."""

from sabueso._private.argdigest import arg_digest
from sabueso.core.errors import ArgumentError
from sabueso.core.molecular_properties import CARD_TYPES, property_names
from sabueso.core.molecular_query import UNSET, MolecularQuery
from sabueso.core.tile import KINDS


@arg_digest()
def list_properties(*, card_type=None, tile_type=None, include_aliases=False):
    """List the scientific getter keywords without opening subjects or sources.

    Specify one type to get an ordered tuple of names. With neither type,
    return the complete census grouped by category and type.
    """
    if card_type is not None and tile_type is not None:
        raise ArgumentError("Choose either card_type or tile_type.")
    for category, kind in (("cards", card_type), ("tiles", tile_type)):
        if kind is not None:
            return property_names(category, kind, include_aliases=include_aliases)
    return {
        category: {
            kind: property_names(category, kind, include_aliases=include_aliases)
            for kind in kinds
        }
        for category, kinds in (("cards", CARD_TYPES), ("tiles", KINDS.values()))
    }


def query(query_input=UNSET, *, cards=UNSET, tiles=UNSET, **options):
    """Bind a Deck, Card, Tile or explicit collections for repeated property reads."""
    return MolecularQuery(query_input, cards=cards, tiles=tiles, **options)
