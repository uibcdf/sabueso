"""Q-BioLiP interaction sites with explicit assembly-level protein scope."""

from sabueso.enrichers import Enricher
from sabueso.mappings.q_biolip import FIELD, SOURCE, map_sites


class QBioLiP(Enricher):
    option = "q_biolip"
    source = SOURCE
    registry_id = "q_biolip"
    areas = (FIELD,)

    def client(self):
        from sabueso.tools.db.q_biolip import OnlineQBioLiPClient

        return OnlineQBioLiPClient()

    def fetch(self, client, request, options):
        from sabueso.tools.db.q_biolip import get_sites

        return get_sites(request.identifier, client=client)

    def map(self, context, request, response, options):
        return site_mapping(response)


def site_mapping(response):
    """Report multi-accession assemblies separately from empty searches."""
    mapping = map_sites(response)
    count = len(mapping["source_assertions"])
    outcome = {
        "status": "added" if count else "not_found",
        "version": None,
        "checksum": response["response_hash"],
        "count": count,
    }
    if count < len(response["sites"]):
        outcome.update(
            status="partial",
            missing=[
                s["record_id"] for s in response["sites"] if len(s["accessions"]) > 1
            ],
            detail="Q-BioLiP lists multiple accessions without assigning the site to one protein.",
        )
    return mapping, outcome


ENRICHER = QBioLiP()
