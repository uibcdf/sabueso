"""Accession-specific enzyme regulation records from the BRENDA graph."""

from sabueso.enrichers import Enricher
from sabueso.mappings.brenda import MODULATOR_FIELD, MODULATOR_LIMIT, map_modulators


class Brenda(Enricher):
    option = "brenda"
    source = "BRENDA"
    registry_id = "brenda"
    areas = (MODULATOR_FIELD,)

    def client(self):
        from sabueso.tools.db.brenda import OnlineBrendaClient

        return OnlineBrendaClient()

    def fetch(self, client, request, options):
        from sabueso.tools.db.brenda import get_modulators

        return get_modulators(request.identifier, client=client)

    def map(self, context, request, response, options):
        return modulator_mapping(response)


def modulator_mapping(response):
    """Share field support and coverage between Card and direct queries."""
    mapping = map_modulators(response)
    return mapping, {
        "status": "added" if mapping["source_assertions"] else "not_found",
        "version": None,
        # The cap applies to native bindings, even within a single role.
        "count": min(MODULATOR_LIMIT, len(response["record"]["results"]["bindings"])),
        "truncated": response["truncated"],
    }


ENRICHER = Brenda()
