"""Keep only the applicable next step from a small-molecule Card reading."""

from dataclasses import replace

from .card_enrichment import plan
from .compound_tables import CLIENTS, TABLES, missing_reason
from .errors import ArgumentError, StorageError
from .molecule_enrichment import RULE as ENRICHMENT_RULE
from .molecule_enrichment import SOURCES
from .property_catalog import describe
from .quantities import quantity_node
from .solubility import SOLUBILITY_FIELDS

RULE = "molecule_query_guidance@1"


def _read_options(key, filters):
    options = {key: True, "output": "both"}
    if key in TABLES:
        if filters and key == "microsomal_clearance":
            options["assay_species"] = filters
        elif filters:
            options["ph"] = [quantity_node(x, "dimensionless") for x in filters]
        return options
    solvent, bounds = filters or (None, None)
    if solvent:
        options["solvent"] = solvent
    if bounds:
        options["temperature"] = [quantity_node(x, "kelvin") for x in bounds]
    return options


def _preview(subject, key, cache):
    """Match the public planner, including retained links, empty routes and terms."""
    info = describe(key, "cards", "small_molecule")
    options = info["enrichment"]
    if not options:
        # Shared descriptors such as logP can come from a PubChem record.
        provider = info["additional_sources"].get("PubChem")
        if not provider:
            return None
        options = {provider: True}
    index = (subject.ref, tuple(options.items()))
    if index not in cache:
        try:
            report = plan(subject.value, options)
        except (ArgumentError, StorageError):
            # Local or unverified Cards remain readable outside the planner.
            cache[index] = None
        else:
            cache[index] = report
    report = cache[index]
    if not report or report["card_ref"] != subject.ref or report["blocked"]:
        return None
    return options, report


def capture(subject, key, answer, filters, cache):
    """Summarize prerequisites only for a detailed, incomplete Card or Deck cell."""
    if answer.status not in {"unknown_coverage", "not_queried", "unavailable"}:
        return answer
    unconfigured = missing_reason(key) if key in TABLES else "BigSolDB_not_configured"
    if answer.reason not in (None, unconfigured, "pubchem_cid_not_recorded"):
        return answer
    step = {"rule": RULE, "subject_ref": subject.ref, "input_indices": [0]}
    target = key
    if key in SOLUBILITY_FIELDS or key in TABLES:
        source, option = (
            (TABLES[key][0].SOURCE, CLIENTS[TABLES[key][0]])
            if key in TABLES
            else ("BigSolDB", "bigsoldb_client")
        )
        options = _read_options(key, filters)
        # The reader already checked support and withheld contradictory CIDs.
        cid = (subject.value.get("identifiers.pubchem") or {}).get("value")
        if cid:
            if answer.reason != unconfigured:
                return answer
            if key in TABLES and len(TABLES[key]) > 1:
                step["client_options"] = [CLIENTS[t] for t in TABLES[key]]
            return replace(
                answer,
                _guidance={
                    **step,
                    "method": "get",
                    "options": options,
                    "required_inputs": [option],
                    "sources": [source],
                    "summary": f"Supply {option} to card.get for PubChem CID {cid}."
                    + (
                        " You can also use sampl7_client alone or with partition_client."
                        if key == "pka"
                        else ""
                    ),
                },
            )
        target = "pubchem_cid"
        step["read_options"] = options
    preview = _preview(subject, target, cache)
    if not preview:
        return answer
    options, report = preview
    sources = report["sources"]
    scope = set(sources) | {
        SOURCES[k] for k in (*report["requested"], *report["retained"])
    }
    # The planner permits explicit retries. An explanation must distinguish
    # those requests from providers that have yet to be checked.
    gaps = tuple(
        {k: row[k] for k in ("source", "status", "detail", "reason") if k in row}
        for row in subject.value.quality.get("enrichments", ())
        if row.get("data") in (None, ENRICHMENT_RULE)
        and row.get("source") in scope
        and row.get("status")
        in {"not_found", "not_queried", "error", "partial", "not_applicable"}
    )
    if gaps:
        return replace(answer, request_gaps=gaps)
    if not sources:
        return answer
    summary = f"Use card.plan_enrichment to check {', '.join(sources)}."
    if target != key:
        summary += f" Verify pubchem_cid before repeating the {source} read."
    return replace(
        answer,
        _guidance={
            **step,
            "method": "plan_enrichment",
            "options": options,
            "sources": sources,
            "summary": summary,
        },
    )
