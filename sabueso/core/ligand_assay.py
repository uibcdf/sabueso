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


def _description(activity, projected):
    """The activity carries the text. The separate assay lookup need not carry it."""
    if activity.get("assay_description") != projected:
        return "unverified"
    if "assay_description" not in activity:
        return "not_retained"
    if projected is None:
        # The fixed-field activity projection can also retain a missing key as null.
        return "retained_null"
    if not isinstance(projected, str):
        return "unsupported"
    return "reported" if projected.strip() else "not_stated"


def _source_readout(activity):
    """Keep ChEMBL's literal standard fields even outside the normalized unit set."""
    value = activity.get("standard_value")
    if value is None:
        return None
    relation = activity.get("standard_relation")
    upper = activity.get("standard_upper_value")
    units = activity.get("standard_units")
    text = f"{relation} {value}" if relation else str(value)
    if upper is not None:
        text += f" to {upper}"
    return f"{text} {units}" if units else f"{text} (unit unspecified)"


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
        "assay_description_status": "not_supplied",
        "assay_type": None,
        "assay_target_ref": None,
        "source_readout": None,
        "pubmed_supported": False,
    }
    if source not in {"ChEMBL", "BindingDB"}:
        return result
    result["activity_time_status"] = "unverified"
    result["assay_description_status"] = "unverified"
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
            from sabueso.mappings.bindingdb import parse_affinity

            # The BindingDB route declares nM for numeric affinities.
            affinity = record.get("affinity")
            if parse_affinity(affinity)[1] is not None:
                affinity = f"{affinity} nM"
            result.update(
                activity_assertion_id=fact["id"],
                curation_source=record.get("data_source"),
                reported_chembl_id=record.get("chembl_id"),
                activity_time_status="not_supplied",
                assay_description_status="not_supplied",
                assay_target_ref=fact["subject_ref"],
                source_readout=affinity,
                pubmed_supported=bool(pmid and str(record.get("pmid")) == pmid),
            )
        return result

    activity = native.get("activity")
    details = q.get("assay") or {}
    assay_id = details.get("id")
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
    result["assay_target_ref"] = fact["subject_ref"]
    result["source_readout"] = _source_readout(activity)
    result["assay_description_status"] = _description(
        activity, details.get("description")
    )
    if isinstance(kind := activity.get("assay_type"), str) and kind == details.get(
        "type"
    ):
        result["assay_type"] = kind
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


def result_status(measurement):
    """Distinguish a reported number from a supported quantity in both tables."""
    if measurement["normalized"] is None and measurement["value"] is not None:
        return "unsupported_unit"
    return measurement["result_status"]


def columns(item):
    """Keep one column layout, including profile rows without an assay."""
    ctx = item.get("assay_context") or {}
    result = {
        key: ctx.get(key)
        for key in (
            "assay_context_rule",
            "curation_source",
            "reported_chembl_id",
            "activity_time",
            "activity_time_status",
            "activity_property_count",
            "assay_parameter_count",
            "activity_assertion_id",
            "assay_assertion_id",
            "assay_description_status",
            "assay_type",
            "assay_target_ref",
            "source_readout",
            "pubmed_supported",
        )
    }
    if "reported_measurement" in item:
        result["reported_value"] = item["value"]
        result["reported_unit"] = item["units"]
    else:
        result["reported_value"] = result["reported_unit"] = None
    return result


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


def _comparison(rows, group):
    """Expose the original records, keeping agreement separate from copy evidence."""
    members = [rows[i] for i in group]
    fields = (
        "source",
        "molecule_ref",
        "curation_source",
        "reported_chembl_id",
        "parent_ref",
        "anchors",
        "assay",
        "assay_description_status",
        "activity_time_status",
        "activity_id",
        "activity_assertion_id",
        "assay_assertion_id",
    )
    return {
        "records": [{key: row.get(key) for key in fields} for row in members],
        "shared_group": len({row["group"] for row in members}) == 1,
        "declared_copy": any(row["copy"] for row in members),
        "source_dependence": (
            "declared_import"
            if any(
                row.get("curation_source") == "ChEMBL" and row["source"] == "BindingDB"
                for row in members
            )
            and any(row["source"] == "ChEMBL" for row in members)
            else "unresolved"
        ),
        "source_dependence_rule": "assay_source_dependence@1",
        "independence": "unresolved",
    }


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
        "description_statuses": dict(
            Counter(
                r.get("assay_description_status") or "unknown" for r in assays.values()
            )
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
                **_comparison(rows, group),
            }
            for (pmid, endpoint, _), indices in candidates.items()
            for status, group in _shared(rows, indices)
        ],
    }
