"""Read literal assay descriptions alongside individual source measurements."""

from collections import defaultdict
from copy import deepcopy
from difflib import SequenceMatcher
from html import escape
from re import finditer

RULE = "assay_description_review@1"


def _observation(index, row):
    """Both projections already carry normalized quantities and exact source links."""
    value = row.get("normalized", row["value"])
    return {
        "row_index": index,
        **{
            name: row[name]
            for name in (
                "protein_ref",
                "ligand_deck_snapshot",
                "protein_indices",
                "member_indices",
                "molecule_ref",
                "anchors",
                "parent_ref",
                "source",
                "curation_source",
                "reported_chembl_id",
                "target_ref",
                "assay_target_ref",
                "assay",
                "assay_type",
                "assay_variant",
                "assay_parameter_count",
                "activity_property_count",
                "reported_action",
                "activity_id",
                "relation",
                "source_readout",
                "reported_value",
                "reported_unit",
                "activity_time",
                "activity_time_status",
                "test_concentration",
                "assay_description",
                "assay_description_status",
                "pubmed",
                "pubmed_supported",
                "doi",
                "copy",
                "relationship_id",
                "source_assertion_ids",
                "activity_assertion_id",
                "assay_assertion_id",
            )
        },
        "endpoint": row.get("type", row.get("endpoint")),
        "value": value,
        "result_status": row["result_status"],
        "upper_value": row.get("normalized_upper", row.get("upper_value")),
        "compared_assay": None,
        "marked_description": None,
        "rule": RULE,
    }


def _differences(left, right):
    """Mark literal changes in place, retaining every word and its context."""
    if left == right or max(len(left), len(right)) > 4096:
        return None
    if any(symbol in text for text in (left, right) for symbol in "⟦⟧"):
        return None
    words = [list(finditer(r"\w+(?:\.\d+)*|[^\w\s]", s)) for s in (left, right)]
    if max(map(len, words)) > 512:
        return None
    matcher = SequenceMatcher(None, *([m[0] for m in w] for w in words), autojunk=False)
    changes = [op for op in matcher.get_opcodes() if op[0] != "equal"]
    if not changes or not any(m.size for m in matcher.get_matching_blocks()):
        return None
    marked = [left, right]
    for _, a, b, c, d in reversed(changes):
        for side, (first, last) in enumerate(((a, b), (c, d))):
            if first < last:
                start, end = words[side][first].start(), words[side][last - 1].end()
                text = marked[side]
                marked[side] = f"{text[:start]}⟦{text[start:end]}⟧{text[end:]}"
    return marked


def _compare(rows):
    groups = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if (
            r["assay_description_status"] == "reported"
            and isinstance(r["assay_description"], str)
            and r["pubmed_supported"]
            and r["pubmed"]
            and r["assay_target_ref"]
            and r["assay_assertion_id"]
            and r["activity_assertion_id"]
            and r["assay"]
            and r["endpoint"]
            and not r["copy"]
        ):
            key = (
                r["protein_ref"],
                r["assay_target_ref"],
                r["source"],
                r["pubmed"],
                r["molecule_ref"],
                r["endpoint"],
            )
            groups[key][r["assay"]].append(r)
    for assays in groups.values():
        if len(assays) != 2:
            continue
        left, right = (assays[key] for key in sorted(assays))
        texts = [group[0]["assay_description"] for group in (left, right)]
        if any(
            r["assay_description"] != text
            for group, text in zip((left, right), texts)
            for r in group
        ):
            continue
        marked = _differences(*texts)
        if marked:
            for group, other, text in zip((left, right), (right, left), marked):
                for row in group:
                    row["compared_assay"] = other[0]["assay"]
                    row["marked_description"] = text


def _measurement_line(row):
    value = row["value"]
    reading = (
        row["result_status"] if value is None else f"{row['relation'] or ''} {value}"
    )
    if row["upper_value"] is not None:
        reading += f" to {row['upper_value']}"
    if value is None and row["source_readout"]:
        reading = f"{row['source_readout']} ({reading})"
    paper = (
        f"PMID {row['pubmed']}"
        if row["pubmed_supported"]
        else "PMID unverified or absent"
    )
    return f"{row['molecule_ref']}  {row['endpoint']} {reading}  {paper}"


def excluded_assay_line(row):
    """Show the original assay without assigning it a position in the selected rows."""
    text = _measurement_line(_observation(None, row))
    return "".join(c if c.isprintable() else " " for c in text)


def _lines(row):
    yield f"[{row['row_index']}] {_measurement_line(row)}"
    details = [row["source"], f"target {row['target_ref']}"]
    if row["assay"]:
        details.append(row["assay"])
    for label, key in (
        ("type", "assay_type"),
        ("variant", "assay_variant"),
        ("action", "reported_action"),
        ("time", "activity_time"),
    ):
        if row[key] is not None:
            details.append(f"{label} {row[key]}")
    yield "  " + "  ".join(details)
    if row["compared_assay"]:
        yield f"  Wording vs {row['compared_assay']}  {row['marked_description']}"
    elif row["assay_description_status"] == "reported":
        yield f"  {row['assay_description']}"
    else:
        yield f"  Assay description   {row['assay_description_status']}"


class AssayReview(list[dict]):
    """One row per selected assay observation, with a bounded plain-text preview."""

    def __repr__(self):
        if not self:
            return "No direct assay rows matched this selection." + self._coverage
        described = sum(r["assay_description_status"] == "reported" for r in self)
        lines = [
            f"Descriptions for {described} of {len(self)} assay rows. Check which partners were measured."
        ]
        if self._coverage:
            lines.append(self._coverage.strip())
        for row in self[:6]:
            lines.extend(_lines(row))
        if len(self) > 6:
            lines.append(f"{len(self) - 6} more rows. Iterate for the full selection.")
        return "\n".join(
            "".join(c if c.isprintable() else " " for c in line) for line in lines
        )

    def _repr_html_(self):
        return f'<pre style="white-space:pre-wrap">{escape(repr(self))}</pre>'

    def _repr_pretty_(self, printer, cycle):
        printer.text("..." if cycle else repr(self))


def review(rows, pubmed, *, compare, assay_description=None, assay_variant=None):
    candidates = [
        (index, row)
        for index, row in enumerate(rows)
        if row.get("category", "assay") == "assay"
        and (pubmed is None or (row["pubmed_supported"] and row["pubmed"] == pubmed))
    ]
    selected = AssayReview()
    for index, row in candidates:
        if assay_variant and row["assay_variant"] != assay_variant:
            continue
        if assay_description and (
            row["assay_description_status"] != "reported"
            or assay_description.casefold() not in row["assay_description"].casefold()
        ):
            continue
        selected.append(deepcopy(_observation(index, row)))
    selected._coverage = ""
    if assay_description or assay_variant:
        descriptions = sum(
            r["assay_description_status"] == "reported" for _, r in candidates
        )
        variants = sum(bool(r["assay_variant"]) for _, r in candidates)
        selected._coverage = (
            f"\nMatched {len(selected)} of {len(candidates)} assays. "
            f"Descriptions available for {descriptions}, structured variant labels for {variants}."
        )
    if compare:
        _compare(selected)
    # Keep the measured descriptions in reach even if a provider with no
    # assay text occurs first. row_index points into the calling table.
    selected.sort(
        key=lambda r: (
            r["compared_assay"] is None,
            r["assay_description_status"] != "reported",
            r["pubmed"] if r["pubmed_supported"] else "",
            r["molecule_ref"],
            r["endpoint"] or "",
        )
    )
    return selected
