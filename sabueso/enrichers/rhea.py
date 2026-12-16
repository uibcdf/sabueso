"""Capture only the Rhea identifiers that UniProt supplies for this protein."""

from sabueso.enrichers import Enricher, Request, RequestPrerequisiteMissing
from sabueso.mappings.rhea import links, matches


class Rhea(Enricher):
    option = registry_id = "rhea"
    source = "Rhea"
    areas = ("reaction",)

    def client(self):
        from sabueso.tools.db.rhea import OnlineRheaClient

        return OnlineRheaClient()

    def requests(self, context, options):
        # The raw catalytic comments are available during both initial resolution
        # and incremental enrichment. Never reconstruct a query from reaction text.
        selected = {
            key
            for mapping in context.mappings
            for key in mapping.get("field_source_assertions", {}).get(
                "annotations.catalytic_activity", ()
            )
        }
        facts = (
            fact
            for mapping in context.mappings
            for fact in mapping.get("source_assertions", ())
            if fact["id"] in selected
        )
        refs = links(facts, "uniprot:" + context.anchor)
        if not refs:
            raise RequestPrerequisiteMissing(
                "No unambiguous Rhea reaction reference in the retained UniProt comments."
            )
        retained = {
            row["identifier"]
            for row in context.prior_enrichments
            if row["source"] == self.source and row["status"] in {"added", "not_found"}
        }
        return [
            Request(
                identifier,
                {"source": self.source, "identifier": identifier},
                {"links": rows},
            )
            for identifier, rows in refs.items()
            if identifier not in retained
        ]

    def fetch(self, client, request, options):
        from sabueso.tools.db.rhea import get_reaction

        return get_reaction(request.identifier, client=client)

    def map(self, context, request, response, options):
        reaction = response["reaction"]
        outcome = {"version": response["version"], "checksum": response["sha256"]}
        if reaction is None:
            return None, dict(outcome, status="not_found", count=0)
        if not all(matches(link, reaction) for link in request.args["links"]):
            return None, dict(
                outcome,
                status="error",
                detail="Rhea master or direction conflicts with the UniProt reference.",
            )
        # Preserve the source's own reaction subject. The protein-to-reaction
        # association belongs to UniProt and is evaluated only on reading.
        return {"source_assertions": response["source_assertions"]}, dict(
            outcome,
            status="added",
            count=len(reaction["participants"]),
            source_assertion_ids=reaction["source_assertion_ids"],
        )


ENRICHER = Rhea()
