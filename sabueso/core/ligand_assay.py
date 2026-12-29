"""Read structured fields of a tested activity separately from its assay."""

from collections import Counter, defaultdict
from math import isfinite
from re import fullmatch

from .ligand_site_scope import equal
from .quantities import quantity_node, to_quantity

RULE = "ligand_assay_context@1"
_TIME_UNITS = {"hr": "hour", "h": "hour", "min": "minute", "s": "second", "day": "day"}


def chembl_document_matches(fact, doc):
    """Require the linked literature record, independent of a projected PMID."""
    native = (fact.get("source_metadata") or {}).get("chembl_document") or {}
    identifier = fact["asserted_value"]["activity"].get("document_chembl_id")
    return bool(
        identifier
        and native.get("document_chembl_id") == identifier
        and equal(native.get("src_id"), 1)
        and doc.get("pubmed")
        == (str(native["pubmed_id"]) if native.get("pubmed_id") else None)
        and doc.get("doi") == (native.get("doi") or None)
    )


def _time(activity):
    """TIME alone says nothing about which stage of the assay was timed."""
    if "activity_properties" not in activity:
        return "not_retained", None
    props = activity["activity_properties"]
    if props is None:
        return "stated_null", None
    if not isinstance(props, list) or not all(isinstance(p, dict) for p in props):
        return "unsupported", None
    times = [p for p in props if p.get("standard_type") == "TIME"]
    if not times:
        return "not_stated", None
    if len(times) != 1:
        return "ambiguous", None
    p = times[0]
    # result_flag=0 marks a condition. An outcome or a bound is not a
    # single stated time for this activity.
    unit = p.get("standard_units")
    value = p.get("standard_value")
    if (
        type(p.get("result_flag")) is not int
        or p["result_flag"] != 0
        or p.get("standard_relation") != "="
        or p.get("standard_text_value") not in (None, "")
        or not isinstance(unit, str)
        or unit not in _TIME_UNITS
        or isinstance(value, bool)
    ):
        return "unsupported", None
    try:
        number = float(value)
    except (ValueError, TypeError, OverflowError):
        return "unsupported", None
    if not isfinite(number) or number < 0:
        return "unsupported", None
    return "reported", to_quantity(quantity_node(number, _TIME_UNITS[unit]))


def chembl_assay_matches(assay, assay_id):
    return (
        assay
        and assay_id
        and assay["source"]["name"] == "ChEMBL"
        and assay["source"]["record_id"] == assay_id
        and assay.get("subject_ref") == f"chembl:{assay_id}"
        and assay["asserted_value"].get("assay_chembl_id") == assay_id
    )


def context(rel, source, facts, assay):
    """Read the original assertion IDs on this relationship only."""
    result = {
        "assay_context_rule": RULE,
        "activity_time": None,
        "activity_time_status": "not_supplied",
        "activity_property_count": None,
        "assay_parameter_count": None,
        "activity_assertion_id": None,
        "assay_assertion_id": None,
        "pubmed_supported": False,
    }
    if source not in {"ChEMBL", "BindingDB"}:
        return result
    result["activity_time_status"] = "unverified"
    if len(facts) != 1:
        return result
    fact = facts[0]
    native = fact["asserted_value"]
    q = rel["qualifiers"]
    doc = q.get("document") or {}
    pmid = doc.get("pubmed")
    if not isinstance(pmid, str) or not fullmatch("[1-9][0-9]*", pmid):
        pmid = None
    if (
        fact["source"]["name"] != source
        or native.get("object_ref") != rel["object_ref"]
    ):
        return result
    if source == "BindingDB":
        record = native.get("record") or {}
        if (
            isinstance(record, dict)
            and fact.get("subject_ref") == rel["subject_ref"]
            and rel["object_ref"] == "bindingdb:" + str(record.get("monomerid"))
        ):
            result.update(
                activity_assertion_id=fact["id"],
                activity_time_status="not_supplied",
                pubmed_supported=bool(pmid and str(record.get("pmid")) == pmid),
            )
        return result

    activity = native.get("activity")
    assay_id = (q.get("assay") or {}).get("id")
    target = fact["source"]["record_id"]
    if (
        not isinstance(activity, dict)
        or not target
        or fact.get("subject_ref") != f"chembl:{target}"
        or activity.get("target_chembl_id") != target
        or activity.get("activity_id") is None
        or activity.get("activity_id") != q.get("activity_id")
        or f"chembl:{activity.get('molecule_chembl_id')}" != rel["object_ref"]
        or activity.get("assay_chembl_id") != assay_id
    ):
        return result
    props = activity.get("activity_properties")
    result["activity_assertion_id"] = fact["id"]
    result["activity_time_status"], result["activity_time"] = _time(activity)
    result["pubmed_supported"] = bool(pmid and chembl_document_matches(fact, doc))
    if isinstance(props, list):
        result["activity_property_count"] = len(props)
    if chembl_assay_matches(assay, assay_id):
        result["assay_assertion_id"] = assay["id"]
        parameters = assay["asserted_value"].get("assay_parameters")
        if isinstance(parameters, list):
            result["assay_parameter_count"] = len(parameters)
    return result


def columns(item):
    """Keep one column layout, including profile rows without an assay."""
    ctx = item.get("assay_context") or {}
    return {
        key: ctx.get(key)
        for key in (
            "assay_context_rule",
            "activity_time",
            "activity_time_status",
            "activity_property_count",
            "assay_parameter_count",
            "activity_assertion_id",
            "assay_assertion_id",
            "pubmed_supported",
        )
    }


def _reading_key(row):
    """A comparison candidate needs a verified article and a point concentration."""
    endpoint = row.get("type", row.get("endpoint"))
    if (
        endpoint not in {"Kd", "Ki", "IC50", "EC50"}
        or not row.get("pubmed_supported")
        or not row.get("pubmed")
        or row.get("copy")
        or row["relation"] != "="
        or row.get("normalized_upper", row.get("upper_value")) is not None
    ):
        return None
    quantity = row.get("normalized", row["value"])
    if quantity is None:
        return None
    import pyunitwizard as puw

    value, unit = puw.get_value_and_unit(quantity)
    if str(unit) == "nanomolar" and isfinite(value):
        return row["pubmed"], endpoint, float(value)
    return None


def _shared(rows, indices):
    """Never pair unrelated forms just because two sources give the same value."""
    if len({rows[i]["source"] for i in indices}) < 2:
        return
    by_anchor = defaultdict(list)
    for i in indices:
        if rows[i]["identity_status"] == "anchored" and rows[i]["anchors"]:
            by_anchor[rows[i]["anchors"]].append(i)
    matched = set()
    for group in by_anchor.values():
        if len({rows[i]["source"] for i in group}) > 1:
            yield "same_anchor", group
            matched.update(group)
    remaining = [i for i in indices if i not in matched]
    if len({rows[i]["source"] for i in remaining}) < 2:
        return
    if any(
        rows[i]["identity_status"] != "anchored" or not rows[i]["anchors"]
        for i in remaining
    ):
        yield "unresolved", remaining
    elif len(indices) == 2:
        yield "different_anchors", remaining
    else:
        yield "multiple_candidates", remaining


def selection_context(rows):
    """Describe the original selection without collapsing any measurement groups."""
    assays = {i: r for i, r in enumerate(rows) if r.get("category", "assay") == "assay"}
    if not assays:
        return None
    candidates = defaultdict(list)
    variants = Counter()
    for i, row in assays.items():
        label = row.get("assay_variant")
        if isinstance(label, str) and label.strip():
            variants[label] += 1
        if key := _reading_key(row):
            candidates[key].append(i)
    return {
        "rule": "ligand_assay_overlap@1",
        "measurements": len(assays),
        "variant_labels": dict(variants),
        "without_variant_label": len(assays) - sum(variants.values()),
        "supported_pmids": len(
            {r["pubmed"] for r in assays.values() if r.get("pubmed_supported")}
        ),
        "with_description": sum(
            bool(r.get("assay_description")) for r in assays.values()
        ),
        "activity_time_statuses": dict(
            Counter(r.get("activity_time_status") or "unknown" for r in assays.values())
        ),
        "shared_values": [
            {
                "pubmed": pmid,
                "endpoint": endpoint,
                "identity": status,
                "row_indices": group,
                "relationship_ids": [rows[i]["relationship_id"] for i in group],
            }
            for (pmid, endpoint, _), indices in candidates.items()
            for status, group in _shared(rows, indices)
        ],
    }
