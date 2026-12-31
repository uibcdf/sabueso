"""Check explicit PDB alignment rows and gaps against two captured sequences."""

import re
from collections import defaultdict

from .curation import _THREE_TO_ONE
from .structures import merge_ranges


class Unsupported(Exception):
    """An observation with insufficient or contradictory support."""

    def __init__(self, reason, status="unresolved"):
        self.reason = reason
        self.status = status


def ranges(positions):
    return merge_ranges((p, p) for p in positions)


def _number(value, limit):
    if (
        not isinstance(value, str)
        or not re.fullmatch("[1-9][0-9]{0,8}", value)
        or int(value) > limit
    ):
        raise Unsupported("invalid_position", "conflicting")
    return int(value)


def _spans(rows, query_length, reference_length):
    """Check both axes before expanding any span."""
    spans = []
    for row in rows:
        if any(
            row.get(key) not in (None, "", ".", "?")
            for key in (
                "pdbx_seq_align_beg_ins_code",
                "pdbx_seq_align_end_ins_code",
                "pdbx_db_align_beg_ins_code",
                "pdbx_db_align_end_ins_code",
            )
        ):
            raise Unsupported("unsupported_insertion_code")
        left, right = (
            _number(row.get(key), query_length)
            for key in ("seq_align_beg", "seq_align_end")
        )
        start, end = (
            _number(row.get(key), reference_length)
            for key in ("db_align_beg", "db_align_end")
        )
        if left > right or start > end:
            raise Unsupported("reversed_span", "conflicting")
        spans.append((left, right, start, end, row["align_id"]))
    spans.sort()
    for first, last in zip(spans, spans[1:]):
        if first[1] >= last[0] or first[3] >= last[2]:
            raise Unsupported("overlapping_or_reordered_spans", "ambiguous")
    return spans


def _events(rows, query, reference):
    """Keep declared gaps separate from paired residue differences."""
    insertions, deletions, replacements = {}, set(), {}
    used_query, used_reference = set(), set()
    for row in rows:
        q, r = row.get("seq_num"), row.get("pdbx_seq_db_seq_num")
        detail = str(row.get("details", "")).lower()
        if q is not None:
            q = _number(q, len(query))
            if q in used_query:
                raise Unsupported("repeated_difference", "ambiguous")
            used_query.add(q)
            if _THREE_TO_ONE.get(row.get("mon_id")) != query[q - 1]:
                raise Unsupported("construct_letter_disagrees", "conflicting")
        if r is not None:
            r = _number(r, len(reference))
            if r in used_reference:
                raise Unsupported("repeated_difference", "ambiguous")
            used_reference.add(r)
            if _THREE_TO_ONE.get(row.get("db_mon_id")) != reference[r - 1]:
                raise Unsupported("reference_letter_disagrees", "conflicting")
        if q is None and r is not None and detail == "deletion":
            deletions.add(r)
        elif r is None and q is not None and detail in ("insertion", "expression tag"):
            insertions[q] = detail
        elif q and r and detail not in ("deletion", "insertion", "expression tag"):
            replacements[q] = r
        else:
            raise Unsupported("unsupported_difference")
    return insertions, deletions, replacements


def _segments(pairs):
    segments = []
    for q, r in pairs:
        if (
            not segments
            or q != segments[-1]["construct"][1] + 1
            or r != segments[-1]["reference"][1] + 1
        ):
            segments.append({"construct": [q, q], "reference": [r, r]})
        else:
            segments[-1]["construct"][1] = q
            segments[-1]["reference"][1] = r
    return segments


def compare(query, reference, alignments, differences):
    """Expand only explicitly bounded segments after removing stated gap positions."""
    if (
        not query
        or not reference
        or not re.fullmatch("[ACDEFGHIKLMNPQRSTVWY]+", query + reference)
    ):
        raise Unsupported("nonstandard_or_missing_sequence")
    spans = _spans(alignments, len(query), len(reference))
    events = defaultdict(list)
    for row in differences:
        events[row["align_id"]].append(row)
    positions, absent, added = {}, set(), {}
    terminal_insertions = set()
    substitutions = []
    for left, right, start, end, identifier in spans:
        insertions, deletions, replacements = _events(
            events[identifier], query, reference
        )
        # A declared extension belongs to its outermost span only. It
        # contributes no aligned letter, even when coordinates are present.
        extensions = {
            q
            for q, kind in insertions.items()
            if kind == "insertion"
            and ((q < left == spans[0][0]) or (q > right == spans[-1][1]))
        }
        if (
            any(not start <= r <= end for r in deletions)
            or any(not left <= q <= right for q in replacements)
            or any(
                not left <= q <= right
                and kind != "expression tag"
                and q not in extensions
                for q, kind in insertions.items()
            )
            or added.keys() & insertions.keys()
        ):
            raise Unsupported("difference_outside_span", "conflicting")
        local = [q for q in range(left, right + 1) if q not in insertions]
        target = [r for r in range(start, end + 1) if r not in deletions]
        if not local or len(local) != len(target):
            raise Unsupported("unexplained_length_difference")
        for q, r in zip(local, target, strict=True):
            if replacements.get(q, r) != r:
                raise Unsupported("difference_position_disagrees", "conflicting")
            if query[q - 1] != reference[r - 1]:
                if q not in replacements:
                    raise Unsupported("undeclared_substitution", "conflicting")
                substitutions.append(
                    {
                        "construct_position": q,
                        "reference_position": r,
                        "construct_residue": query[q - 1],
                        "reference_residue": reference[r - 1],
                    }
                )
            positions[q] = r
        absent.update(deletions)
        added.update(insertions)
        terminal_insertions.update(extensions)
    if positions.keys() & added.keys():
        raise Unsupported("tag_overlaps_mapping", "conflicting")
    return {
        "segments": _segments(positions.items()),
        "substitutions": substitutions,
        "deleted_reference_ranges": ranges(absent),
        "inserted_construct_ranges": ranges(added),
        "terminal_insertion_ranges": ranges(terminal_insertions),
        "expression_tag_ranges": ranges(
            q for q, kind in added.items() if kind == "expression tag"
        ),
        "unmapped_reference_ranges": ranges(
            set(range(1, len(reference) + 1)) - set(positions.values()) - absent
        ),
        "unmapped_construct_ranges": ranges(
            set(range(1, len(query) + 1)) - positions.keys() - added.keys()
        ),
    }, positions


def observations(rows, query, positions, author, modifications=()):
    """Read the per-chain coordinate declaration independently of the alignment."""
    labels = {}
    parents = {}
    for row in modifications:
        index = _number(row.get("label_seq_id"), len(query))
        if index in parents or row.get("auth_asym_id") != author:
            raise Unsupported("ambiguous_modified_residue", "ambiguous")
        parents[index] = row
    for row in rows:
        index = _number(row.get("seq_id"), len(query))
        if index in labels:
            raise Unsupported("ambiguous_coordinate_scheme", "ambiguous")
        code = row.get("mon_id")
        if index in parents:
            mod = parents[index]
            if (
                mod.get("label_comp_id") != code
                or mod.get("auth_comp_id") != row.get("auth_mon_id")
                or mod.get("auth_seq_id") != row.get("auth_seq_num")
            ):
                raise Unsupported("modified_residue_disagrees", "conflicting")
            code = mod.get("parent_comp_id")
        if (
            row.get("pdb_strand_id") != author
            or _THREE_TO_ONE.get(code) != query[index - 1]
        ):
            raise Unsupported("scheme_disagrees", "conflicting")
        labels[index] = row
    if len(labels) != len(query):
        raise Unsupported("incomplete_coordinate_scheme")
    observed = {
        q
        for q, row in labels.items()
        if row.get("pdb_mon_id") not in (None, "", ".", "?")
    }
    return {
        "status": "acquired",
        "observed_construct_ranges": ranges(observed),
        "unobserved_construct_ranges": ranges(labels.keys() - observed),
        "observed_reference_ranges": ranges(
            r for q, r in positions.items() if q in observed
        ),
        "unobserved_reference_ranges": ranges(
            r for q, r in positions.items() if q not in observed
        ),
    }
