"""Explicit native SIGNOR requests for a verified UniProt protein and organism."""

from hashlib import sha256

from sabueso.enrichers import Enricher, Request, RequestPrerequisiteMissing
from sabueso.mappings.signor import FIELD, ORGANISMS, map_regulatory_relations


class Signor(Enricher):
    option = "signor"
    source = "SIGNOR"
    registry_id = "signor"
    areas = (FIELD,)
    organisms = ORGANISMS
    coverage_detail = "SIGNOR requests require UniProt taxon 9606, 10090 or 10116"

    def client(self):
        from sabueso.tools.db.signor import OnlineSignorClient

        return OnlineSignorClient()

    def requests(self, context, options):
        if type(context.taxon) is not int:
            raise RequestPrerequisiteMissing(self.coverage_detail)
        record = self.record(context, options)
        record["requested_organism"] = context.taxon
        return [Request(context.anchor, record)]

    def fetch(self, client, request, options):
        from sabueso.tools.db.signor import get_relations

        return get_relations(
            request.identifier,
            taxon_id=request.record["requested_organism"],
            client=client,
        )

    def map(self, context, request, response, options):
        mapping = map_regulatory_relations(response)
        count = len(mapping["source_assertions"])
        return mapping, {
            "status": "added" if count else "not_found",
            "version": None,
            "count": count,
            "checksum": sha256(response["record"].encode("utf-8")).hexdigest(),
            "truncated": False,
        }


ENRICHER = Signor()
