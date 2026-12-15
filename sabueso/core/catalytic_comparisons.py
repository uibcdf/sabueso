"""Read explicitly curated catalytic comparisons on two verified kinetic records."""

from copy import deepcopy
from dataclasses import replace

from .curation import curated_id
from .entities import _subject_ref
from .errors import ArgumentError
from .molecular_properties import _add_support, _citations
from .quantities import _dimensionality
from .snapshot import canonical_json

RULE = "curated_catalytic_comparison@2"
# The reference grammar identifies the same original statements across rules.
PREFIX = "sabio-rk:comparison@1:"
SIDES = ("reference", "variant")


# Compare dimensions independently of agreement on the reported unit. Two
# concentrations with identical spellings cannot support a turnover number.
_ENDPOINT_UNITS = {
    "kcat": ("1/second",),
    "kcat/Km": ("1/(molar*second)",),
    "Vmax": ("molar/second", "enzyme_unit", "enzyme_unit/milligram"),
    "specific enz. activity": ("enzyme_unit/milligram",),
}


def _supported_endpoint(parameter):
    expected = _ENDPOINT_UNITS.get(parameter["type"], ())
    if (
        not expected
        or parameter["role"] != "Constant"
        or parameter["status"] != "reported"
        or parameter["start"] is None
    ):
        return False
    actual = _dimensionality(parameter["start"]["unit"])
    return any(actual == _dimensionality(unit) for unit in expected)


def _entries(card, pin):
    from .effect_properties import _participants

    answer = _participants(card, pin, True)
    records = {}
    for item in answer.value or []:
        if item["record_status"] != "verified":
            continue
        ident = item["entry_id"]
        if ident in records:
            records[ident] = None
            continue
        assertion = card.source_assertion_store.get(item["source_assertion_ids"][0])
        records[ident] = (item, assertion["normalized_value"])
    return answer, records


def _select(records, parameters, publication):
    pair = {}
    native = []
    for side, (ident, index) in zip(SIDES, parameters, strict=True):
        if not records.get(ident):
            raise ArgumentError("Expected a uniquely supported SABIO-RK experiment.")
        reading, row = records[ident]
        if (
            not 0 <= index < len(row["parameters"])
            or not row["pubmed_id"]
            or publication != "pubmed:" + row["pubmed_id"]
        ):
            raise ArgumentError(
                "The publication and parameter must belong to both experiments."
            )
        selected = row["parameters"][index]
        construct = row["construct"]
        if (
            construct["composition"] != "single_accession"
            or construct["variant"] != ("Wildtype" if side == "reference" else "Mutant")
            or (side == "variant" and not (construct["description"] or "").strip())
            or (side == "reference" and construct["description"])
        ):
            raise ArgumentError(
                "Expected an explicit reference and a described variant of the same protein."
            )
        if not _supported_endpoint(selected) or (
            selected["species_key"]
            and reading["parameters"][index].get("participant_status") != "linked"
        ):
            raise ArgumentError(
                "Expected a reported catalytic parameter with supported scope and units."
            )
        conditions = row["conditions"]
        if (
            not row["reaction"]["id"]
            or not row["reaction"]["equation"]
            or not row["taxon_id"]
            or not row["publication_id"]
            or not row["experiment_type"]
            or not any(
                p["role"] == "Substrate" and p["compound_id"]
                for p in row["reaction"]["participants"]
            )
            or not (conditions["buffer"] or "").strip()
            or any(conditions[k]["start"] is None for k in ("ph", "temperature"))
        ):
            raise ArgumentError(
                "The reaction, experimental conditions and source context must be stated."
            )
        native.append(
            {
                **{
                    k: row[k]
                    for k in (
                        "reaction",
                        "taxon_id",
                        "publication_id",
                        "ec_number",
                        "conditions",
                        "experiment_type",
                        "law",
                        "reversibility",
                        "formula",
                    )
                },
                "construct": {
                    k: v
                    for k, v in construct.items()
                    if k not in ("variant", "description")
                },
                "endpoint": {
                    k: selected[k]
                    for k in (
                        "role",
                        "type",
                        "sbo_term",
                        "name",
                        "comment",
                        "species_key",
                        "reported_unit",
                    )
                },
            }
        )
        pair[side] = {
            k: deepcopy(reading[k])
            for k in (
                "entry_id",
                "construct",
                "conditions",
                "reaction",
                "experiment_type",
                "comment",
                "source_assertion_ids",
            )
        }
        pair[side]["parameter"] = deepcopy(reading["parameters"][index])
    if canonical_json(native[0]) != canonical_json(native[1]):
        raise ArgumentError(
            "The two records do not share the same reported kinetic context."
        )
    return pair


def _refs(pair):
    return [
        f"{PREFIX}{role}:{pair[role]['entry_id']}:{pair[role]['parameter']['index']}:{pair[role]['source_assertion_ids'][0]}"
        for role in SIDES
    ]


def add(
    card, reference_parameter, variant_parameter, text, publication, curator, locator
):
    if not locator or not locator.strip():
        raise ArgumentError(
            "Identify the place in the publication declaring the comparison.",
            argument="locator",
        )
    _, records = _entries(card, card.pinned_ref())
    pair = _select(records, (reference_parameter, variant_parameter), publication)
    return card.add_literature_claim(
        "mechanism", text, publication, curator, locator=locator, about=_refs(pair)
    )


def _read(card, claim, records):
    key = claim["source_assertion_id"]
    fact = card.source_assertion_store.get(key)
    subject = _subject_ref(card)
    value = fact["asserted_value"]
    if (
        not claim["locator"]
        or not claim["curator"]
        or fact["subject_ref"] != subject
        or fact["source"]["type"] != "literature"
        or fact["field_path"] != "literature.claims"
        or key
        != curated_id(
            claim["publication"], "literature.claims", value, claim["locator"], subject
        )
    ):
        raise ArgumentError("Unsupported literature reference.")
    parts = [item.removeprefix(PREFIX).split(":", 3) for item in claim["about"]]
    params = [(int(entry), int(i)) for role, entry, i, ident in parts]
    pair = _select(records, params, claim["publication"])
    if _refs(pair) != claim["about"]:
        raise ArgumentError("The referenced kinetic statements changed.")
    return pair


def read(card, pin, *, cite):
    from . import variant_references

    answer, records = _entries(card, pin)
    variants = None
    rows = []
    support = {}
    for claim in card.claims("mechanism")["items"]:
        if not any(
            isinstance(ref, str) and ref.startswith(PREFIX) for ref in claim["about"]
        ):
            continue
        ids = [claim["source_assertion_id"]]
        try:
            pair = _read(card, claim, records)
        except (ArgumentError, ValueError, TypeError, KeyError, AttributeError):
            item = {"status": "unresolved", "reason": "comparison_support_unverified"}
        else:
            ids.extend(pair[side]["source_assertion_ids"][0] for side in SIDES)
            if variants is None:
                variants = variant_references.read(card, pin, cite=False)
            link = variant_references.for_comparison(
                variants, pair["variant"], claim["publication"]
            )
            ids.extend(link["source_assertion_ids"])
            item = {
                "status": "curated",
                "comparison_scope": "whole_construct",
                "conditions_scope": "sabio_rk_entry",
                "variant_correspondence": link,
                **pair,
            }
        _add_support(support, ids, len(rows))
        rows.append({**item, "claim": claim, "source_assertion_ids": ids})
    if rows:
        status = (
            answer.status if all(r["status"] == "curated" for r in rows) else "partial"
        )
    else:
        status = "not_stated" if answer.status == "known" else answer.status
    return replace(
        answer,
        value=rows if rows or answer.value is not None else None,
        status=status,
        reason="no_explicit_pair"
        if not rows and answer.status == "known"
        else answer.reason,
        sources=_citations(card.source_assertion_store, support, pin) if cite else [],
        coverage=answer.coverage + (variants.coverage if variants is not None else []),
        selection_rule=RULE,
    )
