"""Explicit kinetics query including construct and experiment context."""

from sabueso.enrichers import Enricher
from sabueso.mappings.sabio_rk import FIELD, SOURCE, map_kinetics


class SabioRK(Enricher):
    option = "sabio_rk"
    source = SOURCE
    registry_id = "sabio_rk"
    areas = (FIELD,)

    def client(self):
        from sabueso.tools.db.sabio_rk import OnlineSabioRKClient

        return OnlineSabioRKClient()

    def fetch(self, client, request, options):
        from sabueso.tools.db.sabio_rk import get_kinetics

        return get_kinetics(request.identifier, client=client)

    def map(self, context, request, response, options):
        return kinetics_mapping(response)


def kinetics_mapping(response):
    mapping = map_kinetics(response)
    count = len(mapping["source_assertions"])
    return mapping, {
        "status": "added" if count else "not_found",
        "version": None,
        "checksum": response["response_hash"],
        "count": count,
        "total_count": response["record"][0]["meta"]["total_count"],
        "truncated": response["truncated"],
    }


ENRICHER = SabioRK()
