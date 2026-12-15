"""Explicit ROAD site declarations on a protein Card."""

from sabueso.enrichers import Enricher
from sabueso.mappings.road import FIELD, SOURCE, map_sites


class Road(Enricher):
    option = "road"
    source = SOURCE
    registry_id = "road"
    areas = (FIELD,)

    def client(self):
        from sabueso.tools.db.road import OnlineROADClient

        return OnlineROADClient()

    def fetch(self, client, request, options):
        from sabueso.tools.db.road import get_sites

        return get_sites(request.identifier, client=client)

    def map(self, context, request, response, options):
        return site_mapping(response)


def site_mapping(response):
    mapping = map_sites(response)
    return mapping, {
        "status": "added" if mapping["source_assertions"] else "not_found",
        "version": response["version"],
        "checksum": response["checksum"],
        "count": len(mapping["source_assertions"]),
    }


ENRICHER = Road()
