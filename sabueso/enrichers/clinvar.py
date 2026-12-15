"""ClinVar: variants and their classification (``annotations.clinical_variants``)."""

from __future__ import annotations

from sabueso.enrichers import (
    Enricher,
    Request,
    RequestPrerequisiteMissing,
    _variant_result,
)


class ClinVar(Enricher):
    option = "clinvar"
    source = "ClinVar"
    registry_id = "clinvar"
    areas = ("annotations.clinical_variants",)
    organisms = (9606,)
    coverage_detail = "ClinVar covers human variants only"
    option_kind = "options"
    historical_parameters = {"limit": "limit"}

    def client(self):
        from sabueso.tools.db.clinvar import OnlineClinVarClient

        return OnlineClinVarClient()

    def _genes(self, context):
        return sorted({x["id"] for x in context.xrefs("GeneID")})

    def record(self, context, options):
        return {**super().record(context, options), "genes": self._genes(context)}

    def requests(self, context, options):
        if not self._genes(context):
            raise RequestPrerequisiteMissing(
                "the entry cross-references no NCBI Gene id"
            )
        return [Request(context.anchor, self.record(context, options))]

    def fetch(self, client, request, options):
        from sabueso.tools.db.clinvar import DEFAULT_LIMIT

        return client.variants(
            request.record["genes"], options.get("limit", DEFAULT_LIMIT)
        )

    def map(self, context, request, response, options):
        from sabueso.mappings.clinvar import map_variants

        mapped = map_variants(
            response["record"],
            context.anchor,
            context.transcripts,
            response.get("retrieved_at", ""),
            response.get("version"),
        )
        report = {
            "status": "added" if response["record"] else "not_found",
            "version": response.get("version"),
            "count": len(response["record"]),
            "truncated": response.get("truncated", False),
            "total_count": response.get("total_count"),
        }
        return _variant_result(mapped, report)


class ClinVarRecords(Enricher):
    """Explicitly selected VCV records, independent of gene summary coverage."""

    option = "clinvar_records"
    source = "ClinVar VCV"
    registry_id = "clinvar"
    areas = ("annotations.variant_references",)
    organisms = (9606,)
    coverage_detail = "ClinVar VCV covers human variants only"
    option_kind = "options"
    client_option = "clinvar_client"

    @property
    def default_request(self):
        """An allele and its version must always be selected explicitly."""
        return None

    def client(self):
        return ENRICHER.client()

    def fetch(self, client, request, options):
        from sabueso._private.argdigest.argument.clinvar_records import (
            digest_clinvar_records,
        )
        from sabueso.mappings.clinvar_vcv import map_records
        from sabueso.tools.db.clinvar import get_variant_record

        records = [
            get_variant_record(vcv, client=client)
            for vcv in digest_clinvar_records(options)
        ]
        return map_records(records, request.identifier)

    def map(self, context, request, response, options):
        return response, {
            "status": "added",
            "count": len(response["source_assertions"]),
        }


ENRICHER = ClinVar()
RECORDS = ClinVarRecords()
