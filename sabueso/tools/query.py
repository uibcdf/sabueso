"""Query supplied knowledge without resolving a new subject."""

from sabueso._private.argdigest import arg_digest
from sabueso.core.errors import ArgumentError
from sabueso.core.molecular_properties import CARD_TYPES, property_names
from sabueso.core.molecular_query import UNSET, MolecularQuery
from sabueso.core.tile import KINDS


@arg_digest()
def describe_property(property_name, *, card_type=None, tile_type=None):
    """Describe a getter flag, its source routes and inputs without reading a subject.

    Specify a type to narrow a shared name. The returned dictionary is independent
    of the catalogue. Pass its non-null ``enrichment`` options to a matching
    Card's ``plan_enrichment`` for the actual acquisition scope.
    """
    from sabueso.core.property_catalog import describe

    if card_type is not None and tile_type is not None:
        raise ArgumentError("Choose either card_type or tile_type.")
    category = "cards" if card_type else "tiles" if tile_type else None
    return describe(property_name, category, card_type or tile_type)


@arg_digest()
def list_properties(
    *, card_type=None, tile_type=None, include_aliases=False, direct=False
):
    """List the scientific getter keywords without opening subjects or sources.

    Specify one type to get an ordered tuple of names. With neither type,
    return the complete census grouped by category and type. Use
    ``direct=True`` for the flags accepted by ``sabueso.get``, optionally
    filtered by molecular Card type.
    """
    if card_type is not None and tile_type is not None:
        raise ArgumentError("Choose either card_type or tile_type.")
    if direct:
        if tile_type is not None:
            raise ArgumentError(
                "The direct getter takes molecular inputs, not Tiles.",
                argument="tile_type",
            )
        return property_names(
            "cards", card_type, direct=True, include_aliases=include_aliases
        )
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
