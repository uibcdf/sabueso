"""Scientific property readers and support for the molecular query API."""

from copy import deepcopy
from dataclasses import dataclass, field, replace
from datetime import date
from functools import partial
from math import isfinite
from typing import Any

from . import compound_tables, quaternary_properties
from .errors import StorageError
from .snapshot import canonical_json
from .source_assertion_store import assertion_value

CANONICAL_PATH = "sequence.primary"
CHANGE_KINDS = ("natural_variant", "mutagenesis")


@dataclass(frozen=True)
class SourceCitation:
    """A source record and the original assertion supporting all or part of a cell."""

    name: str
    record_id: str
    assertion_id: str
    capture_ref: str
    locator: Any = None
    revision: Any = None
    item_indices: tuple[int, ...] = ()


@dataclass(frozen=True)
class Alternative:
    value: Any
    sources: list[SourceCitation]
    scope: dict | None = None


@dataclass(frozen=True)
class PropertyAnswer:
    """One scientific property value, with its status and exact supporting records."""

    value: Any = None
    sources: list[SourceCitation] = field(default_factory=list)
    status: str = "unknown_coverage"
    alternatives: list[Alternative] = field(default_factory=list)
    coverage: list[dict] = field(default_factory=list)
    binding: dict | None = None
    subject_ref: str | None = None
    member_indices: tuple[int, ...] = ()
    reason: str | None = None
    selection_rule: Any = None
    property_name: str | None = None
    request_gaps: tuple[dict, ...] = ()
    # Detached planning information for explain(). Never keep a Card or a client.
    _guidance: dict | None = field(default=None, repr=False, compare=False)

    def explain(self):
        """Summarize this cell's status, supporting sources and unchecked scope locally."""
        from .property_explanation import explain

        return explain(self)


def _assertions(store, ids):
    for ref in dict.fromkeys(ids):
        assertion = store.get(ref)
        if assertion is None:
            raise StorageError(f"Missing SourceAssertion {ref} in query capture.")
        yield assertion


def _citations(store, support, capture_ref):
    citations = []
    for assertion in _assertions(store, support):
        source = assertion["source"]
        metadata = assertion.get("source_metadata") or {}
        citations.append(
            SourceCitation(
                source["name"],
                source["record_id"],
                assertion["id"],
                capture_ref,
                locator=metadata.get("record_path", metadata.get("locators")),
                revision=metadata.get(
                    "sequence_version",
                    metadata.get(
                        "entry_revision", source.get("version", metadata.get("release"))
                    ),
                ),
                item_indices=tuple(support[assertion["id"]] or ()),
            )
        )
    return citations


def _deposited_measurements(subject, pin, *, cite):
    from .deposited_measurements import read

    return read(subject, pin, cite=cite)


def _field_support(store, path, value, refs):
    return {
        a["id"]: None
        for a in _assertions(store, refs)
        if a["field_path"] == path and assertion_value(a) == value
    }


def _coverage(card, paths):
    from .knowledge_state import knowledge_state

    return [r for r in knowledge_state(card)["rows"] if r["area"] in paths]


def _missing(coverage, paths, *, collection=False):
    states = {r["state"] for r in coverage}
    complete_empty = {r["area"] for r in coverage if r["state"] == "not_stated"}
    if (
        complete_empty == set(paths)
        and states <= {"not_stated", "known"}
        and "known" not in states
    ):
        return PropertyAnswer(
            [] if collection else None, status="not_stated", coverage=coverage
        )
    for status in ("conflicting", "partial", "unavailable", "not_queried"):
        if status in states:
            return PropertyAnswer(status=status, coverage=coverage)
    return PropertyAnswer(coverage=coverage)


def _card_field(card, pin, *, cite, path, project, support_reader=_field_support):
    node = card.get(path) or {}
    store = card.source_assertion_store
    records = [
        r
        for r in card.quality.get("conflicts", [])
        if str(r.get("field")).removesuffix(".value") == path
    ]
    alternatives = []
    if cite:
        for record in records:
            for value, refs in zip(
                record.get("values", []),
                record.get("source_assertion_ids", []),
                strict=False,
            ):
                support = support_reader(store, path, value, refs)
                projected = project(value)
                if projected is not None and support:
                    alternatives.append(
                        Alternative(projected, _citations(store, support, pin))
                    )
        for record in card.quality.get("alternatives", []):
            if record["field"] != path:
                continue
            for partition in record["values"]:
                for value in partition["values"]:
                    support = support_reader(
                        store, path, value, partition["source_assertion_ids"]
                    )
                    projected = project(value)
                    if projected is not None and support:
                        alternatives.append(
                            Alternative(
                                projected,
                                _citations(store, support, pin),
                                partition["within"],
                            )
                        )
    if records:
        return PropertyAnswer(
            status="conflicting",
            alternatives=alternatives,
            selection_rule=deepcopy(card.selection_rules),
        )
    raw = node.get("value")
    value = project(raw)
    if value is None:
        return _missing(_coverage(card, (path,)), (path,))
    support = support_reader(store, path, raw, node.get("source_assertion_ids") or [])
    if not support:
        return PropertyAnswer(status="unavailable", reason="support_not_recorded")
    return PropertyAnswer(
        value, _citations(store, support, pin) if cite else [], "known", alternatives
    )


def _card_text(value):
    return value if isinstance(value, str) and value.strip() else None


def canonical_sequence(card, pin, *, cite):
    if (card.id or "").startswith("sabueso:protein:supplied_fasta:"):
        return PropertyAnswer(status="unavailable", reason="supplied_record_only")
    return _card_field(card, pin, cite=cite, path=CANONICAL_PATH, project=_card_text)


def supplied_sequence(card, pin, *, cite):
    from sabueso.tools.card.supplied_fasta import supports_sequence

    def support(store, path, value, refs):
        return {
            key: None
            for key in _field_support(store, path, value, refs)
            if supports_sequence(card, store.get(key))
        }

    return _card_field(
        card,
        pin,
        cite=cite,
        path="sequence.supplied",
        project=_card_text,
        support_reader=support,
    )


def _taxon_id(value):
    if type(value) is int and value > 0:
        return value
    if isinstance(value, str) and value.isascii() and value.isdecimal():
        try:
            identifier = int(value)
        except ValueError:
            return None
        return identifier or None
    return None


def _quantity_support(store, path, value, refs, *, stated_precision, units):
    from sabueso.resolver.field_resolver import _precision_groups

    assertions = [
        a
        for a in _assertions(store, refs)
        if a["field_path"] == path
        and (a.get("source_metadata") or {}).get("unit") in units
    ]
    if stated_precision:
        for group in (_precision_groups(assertions) or {}).values():
            if any(assertion_value(a) == value for a in group):
                return {a["id"]: None for a in group}
    return {a["id"]: None for a in assertions if assertion_value(a) == value}


def _card_quantity(card, pin, *, cite, path, unit_aliases=(), allow_zero=False):
    from .quantities import FIELD_UNITS, to_quantity

    unit = FIELD_UNITS[path]
    units = (unit, *unit_aliases)
    node = card.get(path) or {}
    if node.get("value") is not None and node.get("unit") not in units:
        return PropertyAnswer(
            status="unavailable", reason=f"{path.rsplit('.', 1)[1]}_unit_unavailable"
        )

    def project(value):
        if (
            type(value) in (float, int)
            and isfinite(value)
            and (value > 0 or (allow_zero and value == 0))
        ):
            return to_quantity({"value": value, "unit": unit})
        return None

    rules = card.selection_rules.get("field_rules", {}).get(path, {})
    return _card_field(
        card,
        pin,
        cite=cite,
        path=path,
        project=project,
        support_reader=partial(
            _quantity_support,
            stated_precision=rules.get("numeric_agreement") == "stated_precision",
            units=(None, *units),
        ),
    )


def _nonnegative_integer(value):
    if (
        type(value) in (int, float)
        and isfinite(value)
        and value >= 0
        and value == int(value)
    ):
        return int(value)
    return None


def _entry_claim(assertion, relationship, subject):
    entry = relationship["object_ref"]
    path = assertion["field_path"]
    value = assertion_value(assertion)
    if not isinstance(value, dict):
        return False
    if relationship["predicate"] == "observed_in":
        return (
            path == "pdb_entry.deposited_entity"
            and assertion["subject_ref"] == entry
            and value.get("entity_id") == relationship["qualifiers"].get("entity_id")
            and value.get("entity_id") is not None
        )
    return (
        path == "relationships.has_structure"
        and value.get("object_ref") == entry
        and (
            (
                assertion["subject_ref"] == subject
                and value.get("subject_ref", subject) == subject
            )
            or (
                assertion["subject_ref"] == entry
                and value.get("subject_ref") == subject
            )
        )
    )


def pdb_entries(card, pin, *, cite):
    if not card.id:
        return PropertyAnswer()
    subject = card.id.split(":", 2)[-1]
    entries, support = {}, {}
    incomplete = False
    store = card.source_assertion_store
    for association in card.pdb_entries():
        relationship = association["relationship"]
        if relationship["subject_ref"] != subject:
            continue
        refs = [
            a["id"]
            for a in _assertions(store, relationship["source_assertion_ids"])
            if _entry_claim(a, relationship, subject)
        ]
        if not refs:
            incomplete = True
            continue
        index = entries.setdefault(association["entry_ref"], len(entries))
        for ref in refs:
            indices = support.setdefault(ref, [])
            if index not in indices:
                indices.append(index)
    if not entries:
        return (
            PropertyAnswer(status="unavailable", reason="support_not_recorded")
            if incomplete
            else PropertyAnswer()
        )
    return PropertyAnswer(
        list(entries),
        _citations(store, support, pin) if cite else [],
        status="partial" if incomplete else "known",
        reason="support_not_recorded" if incomplete else None,
    )


def _add_support(support, refs, index):
    for ref in refs:
        support.setdefault(ref, []).append(index)


def _annotation_answer(card, pin, items, support, paths, *, cite):
    coverage = _coverage(card, paths)
    if not items:
        explicit = {}
        for path in paths:
            node = card.get(path) or {}
            explicit[path] = _field_support(
                card.source_assertion_store,
                path,
                [],
                node.get("source_assertion_ids") or [],
            )
        if all(explicit.values()):
            refs = {k: v for ids in explicit.values() for k, v in ids.items()}
            return PropertyAnswer(
                [],
                _citations(card.source_assertion_store, refs, pin) if cite else [],
                "not_stated",
                coverage=coverage,
            )
        return _missing(coverage, paths, collection=True)
    supported = {i for indices in support.values() for i in indices}
    covered = {
        row["area"] for row in coverage if row["state"] in ("known", "not_stated")
    }
    partial = (
        len(supported) != len(items)
        or covered != set(paths)
        or any(r["state"] not in ("known", "not_stated") for r in coverage)
    )
    return PropertyAnswer(
        items,
        _citations(card.source_assertion_store, support, pin) if cite else [],
        "partial" if partial else "known",
        coverage=coverage,
    )


def _card_annotation_list(card, pin, *, cite, path):
    node = card.get(path) or {}
    values = node.get("value")
    if values is not None and not isinstance(values, list):
        return PropertyAnswer(status="unavailable", reason="unsupported_source_value")
    store = card.source_assertion_store
    assertions = [
        assertion
        for assertion in _assertions(store, node.get("source_assertion_ids") or [])
        if assertion["field_path"] == path
    ]
    items, support = [], {}
    for item in values or []:
        refs = [
            a["id"]
            for a in assertions
            if isinstance(item, dict) and assertion_value(a) in (item, values)
        ]
        if refs:
            _add_support(support, refs, len(items))
            items.append(item)
    if values and not items:
        return PropertyAnswer(
            status="unavailable",
            reason="support_not_recorded",
            coverage=_coverage(card, (path,)),
        )
    answer = _annotation_answer(card, pin, items, support, (path,), cite=cite)
    if values and len(items) < len(values):
        return replace(answer, status="partial", reason="support_not_recorded")
    return answer


def _regulatory_relations(card, pin, *, cite, activity_only=False):
    from .regulatory_relations import read

    return read(card, pin, cite=cite, activity_only=activity_only)


def _activity_regulation(card, pin, *, cite):
    """Read declarations by supporting assertion, never by equal text alone."""
    from collections import Counter

    from .entities import _subject_ref

    path = "annotations.activity_regulation"
    node = card.get(path) or {}
    values = node.get("value")
    if values is not None and not isinstance(values, list):
        return PropertyAnswer(status="unavailable", reason="unsupported_source_value")
    subject = _subject_ref(card)
    support, items = {}, []
    # A field can contain the same text for two different isoforms. Its
    # flat ID list cannot establish which occurrence belongs to which one.
    for fact in _assertions(
        card.source_assertion_store, node.get("source_assertion_ids") or []
    ):
        text = assertion_value(fact)
        if (
            not subject
            or fact.get("subject_ref") != subject
            or fact["field_path"] != path
            or not isinstance(text, str)
            or not text.strip()
            or text not in (values or [])
        ):
            continue
        metadata = fact.get("source_metadata") or {}
        if fact["source"]["name"] == "UniProt":
            if subject != "uniprot:" + fact["source"]["record_id"]:
                continue
            native = fact["asserted_value"]
            if isinstance(native, dict):
                comment = native.get("comment")
                index = native.get("text_index")
                texts = comment.get("texts") if isinstance(comment, dict) else None
                if (
                    not isinstance(texts, list)
                    or type(index) is not int
                    or not 0 <= index < len(texts)
                    or not isinstance(texts[index], dict)
                    or comment.get("commentType") != "ACTIVITY REGULATION"
                    or texts[index].get("value") != text
                    or comment.get("molecule") != metadata.get("molecule")
                ):
                    continue
            elif native != text:
                continue
        _add_support(support, [fact["id"]], len(items))
        items.append(
            {
                "text": text,
                "molecule": metadata.get("molecule"),
                "eco": deepcopy(metadata.get("eco", [])),
            }
        )
    answer = _annotation_answer(card, pin, items, support, (path,), cite=cite)
    supported = Counter(item["text"] for item in items)
    if values and (
        any(not isinstance(v, str) for v in values) or Counter(values) - supported
    ):
        return replace(
            answer,
            status="partial" if items else "unavailable",
            reason="support_not_recorded",
        )
    return answer


def _effect_property(card, pin, *, cite, key, client=None):
    from .effect_properties import read_effect

    return read_effect(card, pin, key, cite=cite, readings=client)


def _reaction_participants(card, pin, *, cite):
    from .reaction_participants import read

    return read(card, pin, cite=cite)


def _enzyme_kinetics(card, pin, *, cite):
    from sabueso.mappings.sabio_rk import FIELD, VALUES

    from .quantities import to_quantity

    answer = _card_annotation_list(card, pin, cite=cite, path=FIELD)
    if not answer.value:
        return answer
    entries = deepcopy(answer.value)
    for entry in entries:
        conditions = entry["conditions"]
        for item in [conditions["ph"], conditions["temperature"], *entry["parameters"]]:
            for key in VALUES:
                if item.get(key) is not None:
                    item[key] = to_quantity(item[key])
    return replace(answer, value=entries)


def _road_sites(card, pin, *, cite):
    from sabueso.mappings.road import FIELD, LENGTHS

    from .quantities import LENGTH_UNIT, quantity_node, to_quantity

    answer = _card_annotation_list(card, pin, cite=cite, path=FIELD)
    if not answer.value:
        return answer
    sites = deepcopy(answer.value)
    for site in sites:
        # Interpretation of the pinned table, separate from its native row.
        site["assembly_id"] = None
        site["sequence_mapping"] = "not_projected"
        site["definition"] = {
            "rule": "road_nonredundant_site@1",
            "method_doi": "10.1002/pro.70845",
            "ligand_contact_cutoff": to_quantity(quantity_node(4.5, LENGTH_UNIT)),
            "allosteric_above": to_quantity(quantity_node(5.0, LENGTH_UNIT)),
            "distance_between": "binding_and_functional_residues",
        }
        for key in LENGTHS:
            if site.get(key) is not None:
                site[key] = to_quantity(site[key])
    return replace(answer, value=sites)


def _method_readings(card, pin, *, cite, path, count=False):
    """Keep each method's values and support separate, including zero counts."""
    node = card.get(path) or {}
    refs = list(node.get("source_assertion_ids") or ())
    for record in card.quality.get("alternatives", []):
        if record.get("field") == path:
            for partition in record["values"]:
                refs.extend(partition["source_assertion_ids"])
    for record in card.quality.get("conflicts", []):
        if str(record.get("field")).removesuffix(".value") == path:
            for group in record["source_assertion_ids"]:
                refs.extend(group)

    if not refs and node.get("value") is None:
        return _annotation_answer(card, pin, [], {}, (path,), cite=cite)
    store = card.source_assertion_store
    items, indices, support, method_values = [], {}, {}, {}
    incomplete = False
    for assertion in _assertions(store, refs):
        value = assertion_value(assertion)
        if count:
            value = _nonnegative_integer(value)
        if (
            assertion["field_path"] != path
            or type(value) not in (int, float)
            or not isfinite(value)
        ):
            incomplete = True
            continue
        metadata = assertion.get("source_metadata") or {}
        method = _card_text(metadata.get("method"))
        source = assertion["source"]
        scope = method if method is not None else (source["name"], source["record_id"])
        key = (scope, value)
        if key not in indices:
            indices[key] = len(items)
            items.append({"method": method, "value": value})
        if method is not None:
            method_values.setdefault(method, set()).add(value)
        _add_support(support, (assertion["id"],), indices[key])
    if not items:
        return PropertyAnswer(
            status="unavailable",
            reason="support_not_recorded",
            coverage=_coverage(card, (path,)),
        )
    answer = _annotation_answer(card, pin, items, support, (path,), cite=cite)
    if any(len(values) > 1 for values in method_values.values()):
        return replace(
            answer, status="conflicting", reason="values_disagree_within_method"
        )
    if incomplete:
        return replace(answer, status="partial", reason="support_not_recorded")
    return answer


def _chemical_terms(card, pin, *, cite, path):
    """Use the verified focal identity and original ChEBI member assignments."""
    classification = card.chemical_classification()
    field = classification["fields"][path]
    rule = classification["rule"]
    conflicts = classification["stored_conflicts"] or ()
    if any(record["field"] == path for record in conflicts):
        return PropertyAnswer(
            status="conflicting",
            reason="chemical_membership_conflict",
            selection_rule=rule,
            coverage=_coverage(card, (path,)),
        )
    if field["state"] == "retained_empty":
        refs = {
            ref: None
            for ref, check in field["support_checks"].items()
            if check == "eligible_original_list"
            and classification["input_source_assertions"][ref]["asserted_value"] == []
        }
        if refs:
            return PropertyAnswer(
                [],
                _citations(card.source_assertion_store, refs, pin) if cite else [],
                "not_stated",
                selection_rule=rule,
                coverage=_coverage(card, (path,)),
            )
    items, support = [], {}
    omitted = field["state"] in ("retained_empty", "unrecognized_shape")
    incomplete = False
    for row in classification["rows"]:
        if row["field_path"] != path:
            continue
        if row["state"] != "source_supported":
            omitted = True
            continue
        if (
            row["assignment"] in ("not_stated", "unrecognized")
            or None in row["categories"].values()
        ):
            incomplete = True
        value = row["value"]
        items.append(
            {
                "chebi_id": value["chebi_id"],
                "name": value.get("name"),
                "assignment": row["assignment"],
                **row["categories"],
            }
        )
        refs = [m["source_assertion_id"] for m in row["source_memberships"]]
        _add_support(support, dict.fromkeys(refs), len(items) - 1)
    if not items:
        if omitted:
            return PropertyAnswer(
                status="unavailable",
                reason="chemical_membership_unverified",
                selection_rule=rule,
            )
        return _missing(_coverage(card, (path,)), (path,), collection=True)
    answer = _annotation_answer(card, pin, items, support, (path,), cite=cite)
    if omitted:
        answer = replace(
            answer, status="partial", reason="chemical_membership_unverified"
        )
    elif incomplete:
        answer = replace(
            answer, status="partial", reason="chemical_role_scope_incomplete"
        )
    return replace(answer, selection_rule=rule)


def _site_annotations(card, pin, *, cite, kind):
    from .ligand_sites import ANNOTATED_SITES, annotated_sites

    path = ANNOTATED_SITES[kind]

    items = []
    support = {}
    node = card.get(path) or {}
    # Validate retained links, including field references omitted by the site reader.
    list(
        _assertions(card.source_assertion_store, node.get("source_assertion_ids") or [])
    )
    by_occurrence = {}
    for site in annotated_sites(card, kinds=(kind,)):
        if not isinstance(site["recorded_annotation"], dict):
            continue
        occurrence = site["scope"]["index"]
        if occurrence not in by_occurrence:
            by_occurrence[occurrence] = len(items)
            items.append(
                {
                    "kind": site["kind"],
                    "positions": site["positions"],
                    "annotation": site["recorded_annotation"],
                    "reference": site["scope"].get("sequence_ref"),
                }
            )
        if site["source_assertion_id"]:
            _add_support(
                support, (site["source_assertion_id"],), by_occurrence[occurrence]
            )
    return _annotation_answer(card, pin, items, support, (path,), cite=cite)


def sequence_changes(card, pin, *, cite):
    from .card_sequence_change_access import materialize
    from .ligand_site_scope import annotation, reference

    result = materialize(card.access())
    canonical = reference(card)
    items, support = [], {}
    for key, row in result.wire["rows"].items():
        details = result.wire["support"][key]
        ids = details["source_assertion_ids"]
        sources = list(_assertions(card.source_assertion_store, ids))
        kind, index = key.rsplit(":", 1)
        scope = annotation(
            card,
            canonical,
            kind,
            f"features_positional.{kind}",
            int(index),
            row["item"],
            sources,
            [],
        )
        _add_support(support, ids, len(items))
        items.append(
            {
                "kind": row["kind"],
                "positions": scope["positions"],
                "annotation": row["item"],
                "reference": canonical["sequence_ref"]
                if scope["positions"]
                else row["sequence_ref"],
            }
        )
    paths = tuple(f"features_positional.{kind}" for kind in CHANGE_KINDS)
    for path in paths:
        node = card.get(path) or {}
        list(
            _assertions(
                card.source_assertion_store, node.get("source_assertion_ids") or []
            )
        )
    return _annotation_answer(card, pin, items, support, paths, cite=cite)


def _tile_field(tile, pin, *, cite, field_name, project=None, assertion_path=None):
    node = tile.fields.get(field_name)
    if node is None:
        return PropertyAnswer()
    raw = node["value"]
    refs = node["source_assertion_ids"]
    assertions = [a for a in tile.source_assertions if a["id"] in refs]
    foreign = {a["id"] for a in assertions if a["subject_ref"] != tile.subject_ref}
    store = {a["id"]: a for a in assertions if a["id"] not in foreign}
    support = _field_support(
        store,
        assertion_path or f"{tile.kind}.{field_name}",
        raw,
        [key for key in refs if key in store],
    )
    if not support:
        return PropertyAnswer(status="unavailable", reason="support_not_recorded")
    try:
        value = raw if project is None else project(raw)
    except (TypeError, ValueError):
        return PropertyAnswer(status="unavailable", reason="unsupported_source_value")
    if value is None:
        return PropertyAnswer()
    return PropertyAnswer(
        value,
        _citations(store, support, pin) if cite else [],
        "known",
    )


def resolution(tile, pin, *, cite):
    from .quantities import to_quantity

    return _tile_field(
        tile,
        pin,
        cite=cite,
        field_name="resolution",
        project=lambda values: [to_quantity(item) for item in values],
    )


def global_confidence(tile, pin, *, cite):
    node = tile.fields.get("global_confidence")
    if node is None or not node["value"]:
        return PropertyAnswer()
    refs = node["source_assertion_ids"]
    store = {
        row["id"]: row
        for row in tile.source_assertions
        if row["id"] in refs and row["subject_ref"] == tile.subject_ref
    }
    if set(store) != set(refs):
        return PropertyAnswer(status="unavailable", reason="support_not_recorded")
    return PropertyAnswer(
        node["value"],
        _citations(store, dict.fromkeys(refs), pin) if cite else [],
        "known",
    )


def experimental_methods(tile, pin, *, cite):
    return _tile_field(tile, pin, cite=cite, field_name="methods")


def _date_text(value):
    text = _reported_text(value)
    return date.fromisoformat(text.partition("T")[0]).isoformat() if text else None


def assembly_refs(tile, pin, *, cite):
    from sabueso.tools._pdb_assembly_tiles import assembly_references

    accession = tile.subject_ref.split(":", 1)[1]
    answer = _tile_field(
        tile, pin, cite=cite, field_name="assemblies", project=_reported_list
    )
    if answer.status != "known":
        return answer
    refs = assembly_references(accession, answer.value)
    if len(refs) != len(answer.value):
        if not refs:
            return PropertyAnswer(
                status="unavailable", reason="assembly_identifiers_unavailable"
            )
        return replace(
            answer,
            value=refs,
            status="partial",
            reason="assembly_identifiers_unavailable",
        )
    return replace(answer, value=refs)


def _reported_text(value):
    if not isinstance(value, str):
        raise ValueError("Expected source text.")
    return value if value.strip() else None


def _journal_info_title(value):
    journal = value.get("journal") if isinstance(value, dict) else None
    title = journal.get("title") if isinstance(journal, dict) else None
    return _reported_text(title) if title is not None else None


def _reported_year(value):
    if isinstance(value, str) and value.isascii() and value.isdecimal():
        value = int(value) if len(value) <= 4 else None
    if type(value) is not int or not 1 <= value <= 9999:
        raise ValueError("Expected a publication year.")
    return value


def _merge_answers(answers):
    supported = {}
    unavailable = None
    for answer in answers:
        if answer.status in ("known", "partial"):
            choice = supported.setdefault(
                canonical_json(answer.value), Alternative(answer.value, [])
            )
            choice.sources.extend(answer.sources)
        if answer.status in ("partial", "unavailable"):
            unavailable = answer
    if len(supported) > 1:
        return PropertyAnswer(
            status="conflicting",
            alternatives=list(supported.values()),
        )
    if not supported:
        return unavailable or PropertyAnswer()
    (choice,) = supported.values()
    return PropertyAnswer(
        choice.value,
        choice.sources,
        status="partial" if unavailable is not None else "known",
        reason=unavailable.reason if unavailable is not None else None,
    )


def _publication_field(tile, pin, *, cite, fields):
    return _merge_answers(
        _tile_field(tile, pin, cite=cite, field_name=name, project=project)
        for name, project in fields
    )


def _reported_list(value):
    if not isinstance(value, list):
        raise ValueError("Expected a reported list.")
    return value


def _reported_labels(value):
    labels = _reported_list(value)
    if any(not _reported_text(label) for label in labels):
        raise ValueError("Expected nonempty reported labels.")
    return labels


def _reported_synonyms(value):
    synonyms = _reported_list(value)
    for synonym in synonyms:
        synonym = _reported_mapping(synonym)
        if not (
            _reported_text(synonym.get("name")) and _reported_text(synonym.get("kind"))
        ):
            raise ValueError("Expected a reported synonym and its type.")
    return synonyms


def _reported_mapping(value):
    if not isinstance(value, dict):
        raise ValueError("Expected a reported record.")
    return value


def _reported_score(value):
    if type(value) is not int:
        raise ValueError("Expected an integer confidence score.")
    return value


def _nested_field(*keys, project):
    def read(value):
        for key in keys:
            value = _reported_mapping(value).get(key)
            if value is None:
                return None
        return project(value)

    return read


def _study_field(tile, pin, *, cite, project):
    def from_protocol(protocol):
        if (
            _nested_field("identificationModule", "nctId", project=_reported_text)(
                protocol
            )
            != tile.subject_ref.split(":", 1)[1]
        ):
            raise ValueError("Protocol belongs to a different clinical study.")
        return project(protocol)

    return _tile_field(
        tile, pin, cite=cite, field_name="protocolSection", project=from_protocol
    )


def _reported_enrollment(value):
    record = _reported_mapping(value)
    count = record.get("count")
    kind = record.get("type")
    if count is not None and (type(count) is not int or count < 0):
        raise ValueError("Expected a nonnegative enrollment count.")
    if kind is not None:
        kind = _reported_text(kind)
    if count is None and kind is None:
        return None
    return {"count": count, "type": kind}


def study_enrollment(tile, pin, *, cite):
    answer = _study_field(
        tile,
        pin,
        cite=cite,
        project=_nested_field(
            "designModule", "enrollmentInfo", project=_reported_enrollment
        ),
    )
    if answer.value is not None and None in answer.value.values():
        return replace(answer, status="partial", reason="enrollment_details_not_stated")
    return answer


def reported_title(tile, pin, *, cite):
    if tile.kind == "clinical_study":
        return _study_field(
            tile,
            pin,
            cite=cite,
            project=_nested_field(
                "identificationModule", "briefTitle", project=_reported_text
            ),
        )
    return _tile_field(tile, pin, cite=cite, field_name="title", project=_reported_text)


def reported_name(subject, pin, *, cite):
    from .tile import Tile

    path = "names.canonical_name"
    if isinstance(subject, Tile):
        return _tile_field(
            subject,
            pin,
            cite=cite,
            field_name=path,
            assertion_path=path,
            project=_reported_text,
        )
    return _card_field(subject, pin, cite=cite, path=path, project=_card_text)


def _entity_declaration(card, pin, *, cite, project):
    path = "molecular_entity.declaration"
    subject = card.id.split(":", 2)[-1] if card.id and card.id.count(":") >= 2 else None
    answers = []
    for assertion in card.source_assertion_store.find_by_field(path):
        if not subject or assertion["subject_ref"] != subject:
            continue
        try:
            value = project(_reported_mapping(assertion_value(assertion)))
        except (TypeError, ValueError):
            answers.append(
                PropertyAnswer(status="unavailable", reason="unsupported_source_value")
            )
            continue
        if value is None:
            continue
        answer = (
            value
            if isinstance(value, PropertyAnswer)
            else PropertyAnswer(value, status="known")
        )
        if cite and answer.value is not None:
            aid = assertion["id"]
            answer = replace(
                answer, sources=_citations({aid: assertion}, {aid: None}, pin)
            )
        answers.append(answer)
    return _merge_answers(answers)


def _observed_sequences(declaration):
    if declaration.get("kind") != "peptide":
        return None
    instances = _reported_list(declaration.get("instances", []))
    sequences = [
        {
            "chain_index": instance["chain_index"],
            "asym_id": instance.get("asym_id"),
            "sequence": instance["observed_sequence"],
            "rule": instance["sequence_rule"],
        }
        for instance in instances
        if isinstance(instance, dict)
        and isinstance(instance.get("observed_sequence"), str)
        and instance["observed_sequence"]
        and isinstance(instance.get("sequence_rule"), str)
        and instance["sequence_rule"]
        and type(instance.get("chain_index")) is int
        and instance["chain_index"] >= 0
    ]
    failed = any(
        isinstance(instance, dict)
        and isinstance(instance.get("sequence_projection"), dict)
        and instance["sequence_projection"].get("status") == "unavailable"
        for instance in instances
    )
    if failed:
        return PropertyAnswer(
            sequences or None,
            status="partial" if sequences else "unavailable",
            reason="sequence_projection_unavailable",
        )
    return sequences or None


def publication_journal(tile, pin, *, cite):
    return _publication_field(
        tile,
        pin,
        cite=cite,
        fields=(
            ("journalInfo", _journal_info_title),
            ("journalTitle", _reported_text),
            ("journal", _reported_text),
        ),
    )


def publication_year(tile, pin, *, cite):
    return _publication_field(
        tile,
        pin,
        cite=cite,
        fields=(("pubYear", _reported_year), ("year", _reported_year)),
    )


def _pubchem_cid(card, pin):
    """Qualify the join with the same conflict and support checks as the CID getter."""
    answer = PROPERTIES["pubchem_cid"].reader(card, pin, cite=False)
    if answer.status == "conflicting":
        return None, "pubchem_cid_conflicting"
    if answer.reason == "support_not_recorded":
        return None, "pubchem_cid_support_not_recorded"
    cid = answer.value
    if cid is None and (card.get("identifiers.pubchem") or {}).get("value") is None:
        return None, "pubchem_cid_not_recorded"
    if not cid or not cid.isascii() or not cid.isdecimal() or not cid.lstrip("0"):
        return None, "pubchem_cid_invalid"
    return cid, None


def solubility(card, pin, *, cite, client=None, conditions=None, molar=False):
    from sabueso.tools.db.bigsoldb import DOI, SHA256

    from .errors import ConnectorError
    from .quantities import to_quantity

    cid, reason = _pubchem_cid(card, pin)
    if client is None and reason in (None, "pubchem_cid_not_recorded"):
        return PropertyAnswer(status="not_queried", reason="BigSolDB_not_configured")
    if reason:
        return PropertyAnswer(
            status="conflicting"
            if reason == "pubchem_cid_conflicting"
            else "unavailable",
            reason=reason,
        )
    try:
        assertions, scope = client.select(cid, conditions, molar=molar)
    except ConnectorError as exc:
        return PropertyAnswer(
            status="unavailable",
            coverage=[{"source": "BigSolDB", "reason": str(exc)}],
        )
    coverage = [scope]
    if not assertions:
        complete = scope["status"] == "complete"
        reason = None
        if complete and "missing_molar_values" in scope:
            reason = "molar_concentration_not_stated"
        elif complete and conditions and scope["selection"]["total_rows"]:
            reason = "no_matching_conditions"
        return PropertyAnswer(
            [] if complete else None,
            status="not_stated" if complete else "partial",
            reason=reason,
            coverage=coverage,
        )
    values, store, ids = [], {}, {}
    for i, assertion in enumerate(assertions):
        value = assertion_value(assertion)
        values.append(
            {
                **value,
                "value": to_quantity(value["value"]),
                "temperature": to_quantity(value["temperature"]),
            }
        )
        store[assertion["id"]] = assertion
        _add_support(ids, (assertion["id"],), i)
    return PropertyAnswer(
        values,
        _citations(store, ids, f"doi:{DOI}@sha256:{SHA256}") if cite else [],
        "known"
        if scope["status"] == "complete" and not scope.get("missing_molar_values")
        else "partial",
        coverage=coverage,
    )


CARD_TYPES = ("protein", "small_molecule", "peptide", "molecular_entity")


@dataclass(frozen=True)
class Property:
    reader: Any
    description: str
    card_types: tuple[str, ...] = ()
    tile_types: tuple[str, ...] = ()
    aliases: tuple[str, ...] = ()
    shortcut: str = ""
    place_row: bool = False
    place_binding_sites: bool = False
    client_option: str | None = None
    acquire_pdb_entry: bool = False
    local_capture: bool = False
    direct: bool = False
    linked_source: str | None = None

    def types_for(self, category):
        return self.card_types if category == "cards" else self.tile_types

    @property
    def positional(self):
        return self.place_row or self.place_binding_sites

    @property
    def places_ligands(self):
        return self.positional and self.client_option == "effect_readings"

    def positional_items(self, row):
        """Only declared annotation rows and binding sites carry a residue axis."""
        # Unresolved site-effect claims have no residue axis of their own.
        if self.place_row and "positions" in row:
            yield row
        if self.place_binding_sites:
            yield from row["binding_sites"]


CCD_PROPERTIES = frozenset(
    {"inchikey", "inchi", "molecular_formula", "molecular_weight"}
)


def _tested_targets(card, pin, *, cite, client=None):
    from .tested_targets import read

    return read(card, pin, cite=cite, client=client)


PROPERTIES = {
    "canonical_sequence": Property(
        canonical_sequence,
        "Complete canonical amino acid sequence as a string.",
        card_types=("protein",),
        aliases=("canonical_sequences",),
        shortcut="deck.proteins.canonical_sequences()",
        direct=True,
    ),
    "supplied_sequence": Property(
        supplied_sequence,
        "Normalized amino acid sequence of the explicitly supplied FASTA record.",
        card_types=("protein",),
    ),
    "annotated_binding_sites": Property(
        partial(_site_annotations, kind="binding_site"),
        "List of source-reported binding sites with native placements when verified.",
        card_types=("protein",),
        shortcut="deck.proteins.annotated_binding_sites()",
        place_row=True,
        direct=True,
    ),
    "annotated_active_sites": Property(
        partial(_site_annotations, kind="active_site"),
        "Source-reported catalytic residues and their roles, with native placements when verified.",
        card_types=("protein",),
        shortcut="deck.proteins.annotated_active_sites()",
        place_row=True,
        direct=True,
    ),
    "sequence_changes": Property(
        sequence_changes,
        "List of reported natural variants and experimental mutagenesis, with native placements when verified.",
        card_types=("protein",),
        shortcut="deck.proteins.sequence_changes()",
        place_row=True,
        direct=True,
    ),
    "resolution": Property(
        resolution,
        "List of deposited resolution quantities with units.",
        tile_types=("pdb_entry",),
        acquire_pdb_entry=True,
    ),
    "solubility": Property(
        solubility,
        "List of experimental solute mole fractions with solvent, temperature and publication from a supplied BigSolDB 2.0 snapshot.",
        card_types=("small_molecule",),
        shortcut="deck.small_molecules.solubility(bigsoldb_client=client)",
        client_option="bigsoldb_client",
        direct=True,
    ),
    "experimental_methods": Property(
        experimental_methods,
        "List of experimental method names in deposited order.",
        tile_types=("pdb_entry",),
    ),
    "title": Property(
        reported_title,
        "The reported article title or the registry's brief study title as text.",
        tile_types=("publication", "clinical_study"),
    ),
    "journal": Property(
        publication_journal,
        "The reported journal name or abbreviation as text.",
        tile_types=("publication",),
    ),
    "publication_year": Property(
        publication_year,
        "The reported publication year as an integer.",
        tile_types=("publication",),
    ),
    "entity_declaration": Property(
        partial(_entity_declaration, project=_reported_mapping),
        "The captured entity declaration with its source identifiers and reported instances.",
        card_types=("peptide", "molecular_entity"),
        local_capture=True,
    ),
    "observed_sequences": Property(
        partial(_entity_declaration, project=_observed_sequences),
        "List of observed peptide sequences with the input chain indices, labels and projection rules.",
        card_types=("peptide",),
        local_capture=True,
    ),
    "component_id": Property(
        partial(
            _entity_declaration,
            project=_nested_field("component_id", project=_reported_text),
        ),
        "The reported chemical component code when the declaration includes one.",
        card_types=("molecular_entity",),
        local_capture=True,
    ),
    "name": Property(
        reported_name,
        "The preferred name of the molecular entity or disease in the capture.",
        card_types=("protein", "small_molecule"),
        tile_types=("disease",),
        direct=True,
    ),
    "definition": Property(
        partial(
            _tile_field,
            field_name="annotations.definition",
            assertion_path="annotations.definition",
        ),
        "The reported disease definition with its references when supplied.",
        tile_types=("disease",),
    ),
    "assembly_details": Property(
        partial(
            _tile_field,
            field_name="declaration",
            project=_nested_field("pdbx_struct_assembly", project=_reported_mapping),
        ),
        "The deposited assembly description and oligomeric details.",
        tile_types=("pdb_assembly",),
    ),
    "assembly_generators": Property(
        partial(
            _tile_field,
            field_name="declaration",
            project=_nested_field("pdbx_struct_assembly_gen", project=_reported_list),
        ),
        "The deposited generator records with chain lists and operator expressions.",
        tile_types=("pdb_assembly",),
    ),
    "assembly_operators": Property(
        partial(
            _tile_field,
            field_name="declaration",
            project=_nested_field("pdbx_struct_oper_list", project=_reported_list),
        ),
        "The deposited assembly operator records in source order.",
        tile_types=("pdb_assembly",),
    ),
    "global_confidence": Property(
        global_confidence,
        "Global model confidence scores declared by the prediction artifacts.",
        tile_types=("prediction_confidence",),
    ),
    "assay_organism": Property(
        partial(_tile_field, field_name="assay_organism", project=_reported_text),
        "The organism named in the assay record.",
        tile_types=("assay",),
    ),
    "assay_confidence_score": Property(
        partial(_tile_field, field_name="confidence_score", project=_reported_score),
        "The ChEMBL confidence score for the reported assay-to-target assignment.",
        tile_types=("assay",),
    ),
    "study_status": Property(
        partial(
            _study_field,
            project=_nested_field(
                "statusModule", "overallStatus", project=_reported_text
            ),
        ),
        "The clinical registry's reported overall study status.",
        tile_types=("clinical_study",),
    ),
    "study_conditions": Property(
        partial(
            _study_field,
            project=_nested_field(
                "conditionsModule", "conditions", project=_reported_list
            ),
        ),
        "The clinical registry's reported conditions in source order.",
        tile_types=("clinical_study",),
    ),
    "organism": Property(
        partial(_card_field, path="annotations.organism", project=_card_text),
        "The source-reported scientific name of the protein's organism.",
        card_types=("protein",),
        direct=True,
    ),
    "taxon_id": Property(
        partial(_card_field, path="annotations.taxon_id", project=_taxon_id),
        "The reported NCBI taxonomy identifier as an integer.",
        card_types=("protein",),
        direct=True,
    ),
    "pdb_entries": Property(
        pdb_entries,
        "List of retained PDB entry references with the sources for each association.",
        card_types=("protein",),
        direct=True,
    ),
    "molecular_formula": Property(
        partial(_card_field, path="properties.physchem.formula", project=_card_text),
        "The reported molecular formula as text.",
        card_types=("small_molecule",),
        shortcut="deck.small_molecules.molecular_formula()",
        direct=True,
    ),
    "inchikey": Property(
        partial(_card_field, path="identifiers.inchikey", project=_card_text),
        "The reported InChIKey.",
        card_types=("small_molecule",),
        shortcut="deck.small_molecules.inchikey()",
        direct=True,
    ),
    "isomeric_smiles": Property(
        partial(_card_field, path="identifiers.smiles", project=_card_text),
        "The SMILES from the stored isomeric representation field.",
        card_types=("small_molecule",),
        direct=True,
    ),
    "molecular_weight": Property(
        partial(
            _card_quantity,
            path="properties.physchem.molecular_weight",
            unit_aliases=("Da",),
        ),
        "The reported molecular weight as a quantity in daltons.",
        card_types=("small_molecule",),
        shortcut="deck.small_molecules.molecular_weight()",
        direct=True,
    ),
    "deposition_date": Property(
        partial(
            _tile_field,
            field_name="deposition",
            project=_nested_field("deposit_date", project=_date_text),
        ),
        "The original PDB deposition date as an ISO calendar date.",
        tile_types=("pdb_entry",),
    ),
    "primary_citation": Property(
        partial(_tile_field, field_name="citation", project=_reported_mapping),
        "The PDB entry's reported primary citation record, including identifiers and authors when supplied.",
        tile_types=("pdb_entry",),
    ),
    "assembly_refs": Property(
        assembly_refs,
        "List of unambiguous PDB assembly references in deposited order.",
        tile_types=("pdb_entry",),
    ),
    "uniprot_accession": Property(
        partial(_card_field, path="identifiers.uniprot", project=_card_text),
        "The UniProt accession attached to the protein Card.",
        card_types=("protein",),
        direct=True,
    ),
    "refseq_accession": Property(
        partial(_card_field, path="identifiers.refseq", project=_card_text),
        "The exact RefSeq protein accession and version.",
        card_types=("protein",),
    ),
    "q_biolip_sites": Property(
        partial(_card_annotation_list, path="annotations.q_biolip_sites"),
        "Q-BioLiP assembly sites for one accession, with ligand instances, relevance and both residue axes.",
        card_types=("protein",),
        shortcut="deck.proteins.q_biolip_sites()",
        direct=True,
    ),
    "road_sites": Property(
        _road_sites,
        "ROAD sites by ligand instance, with PDB residues, distance quantities and geometric class.",
        card_types=("protein",),
        shortcut="deck.proteins.road_sites()",
        direct=True,
    ),
    "reaction_participants": Property(
        _reaction_participants,
        "Rhea participants per UniProt reaction reference, with side, stoichiometry and explicitly supported roles.",
        card_types=("protein",),
        shortcut="deck.proteins.reaction_participants()",
        direct=True,
    ),
    "reaction_ligand_links": Property(
        partial(_effect_property, key="reaction_ligand_links"),
        "Reaction participants with independently reported sites and direct measurements linked by exact chemical identity.",
        card_types=("protein",),
        shortcut="deck.proteins.reaction_ligand_links()",
        place_binding_sites=True,
        direct=True,
        client_option="effect_readings",
    ),
    "enzyme_kinetics": Property(
        _enzyme_kinetics,
        "SABIO-RK kinetic entries by construct, reaction and conditions, with quantities and publication IDs.",
        card_types=("protein",),
        shortcut="deck.proteins.enzyme_kinetics()",
        direct=True,
    ),
    "enzyme_modulators": Property(
        partial(_card_annotation_list, path="annotations.enzyme_modulators"),
        "BRENDA inhibitor and activator records for this accession, with shared reference IDs.",
        card_types=("protein",),
        shortcut="deck.proteins.enzyme_modulators()",
        direct=True,
    ),
    "regulatory_relations": Property(
        _regulatory_relations,
        "SIGNOR relations in either direction, with the original participant and taxon contexts.",
        card_types=("protein",),
        shortcut="deck.proteins.regulatory_relations()",
        direct=True,
    ),
    "activity_regulators": Property(
        partial(_regulatory_relations, activity_only=True),
        "SIGNOR statements explicitly increasing or decreasing this protein's activity in its taxon.",
        card_types=("protein",),
        shortcut="deck.proteins.activity_regulators()",
        direct=True,
    ),
    "activity_regulation": Property(
        _activity_regulation,
        "Reported regulation of protein activity, with the original wording, molecule scope and ECO references.",
        card_types=("protein",),
        shortcut="deck.proteins.activity_regulation()",
        direct=True,
    ),
    "catalytic_activity": Property(
        partial(_card_annotation_list, path="annotations.catalytic_activity"),
        "List of reported catalytic reactions with EC numbers and Rhea identifiers when supplied.",
        card_types=("protein",),
        shortcut="deck.proteins.catalytic_activity()",
        direct=True,
    ),
    "ligand_effects": Property(
        partial(_effect_property, key="ligand_effects"),
        "Declared ligand roles, their own measurements and conditions, independent sites and verified copies of tested compounds.",
        card_types=("protein",),
        shortcut="deck.proteins.ligand_effects()",
        place_binding_sites=True,
        direct=True,
        client_option="effect_readings",
    ),
    "inhibitors": Property(
        partial(_effect_property, key="inhibitors"),
        "Explicit inhibitor declarations by source, with the original assay, role or kinetic participant reference.",
        card_types=("protein",),
        shortcut="deck.proteins.inhibitors()",
        direct=True,
        client_option="effect_readings",
    ),
    "activators": Property(
        partial(_effect_property, key="activators"),
        "Explicit activator declarations by source, with the original assay, role or kinetic participant reference.",
        card_types=("protein",),
        shortcut="deck.proteins.activators()",
        direct=True,
        client_option="effect_readings",
    ),
    "binding_sites": Property(
        partial(_effect_property, key="binding_sites"),
        "Binding annotations and sites with separate placements for reference residues, reported contacts and verified ligand copies.",
        card_types=("protein",),
        shortcut="deck.proteins.binding_sites()",
        direct=True,
        place_row=True,
        client_option="effect_readings",
    ),
    "reported_sites": Property(
        partial(_effect_property, key="reported_sites"),
        "Binding, active and family site observations with source ligands, canonical residue labels and separate native placements.",
        card_types=("protein",),
        shortcut="deck.proteins.reported_sites()",
        direct=True,
        place_row=True,
        client_option="effect_readings",
    ),
    "reported_ligands": Property(
        partial(_effect_property, key="reported_ligands"),
        "Reported ligand forms with names, identity support, sites, actions and measurements.",
        card_types=("protein",),
        shortcut="deck.proteins.reported_ligands()",
        direct=True,
        client_option="effect_readings",
    ),
    "ligand_profiles": Property(
        partial(_effect_property, key="ligand_profiles"),
        "Sites, direct assays, Kd and Ki, entry measurements, declared roles and reviewed site effects by exact ligand, with coverage gaps.",
        card_types=("protein",),
        shortcut="deck.proteins.ligand_profiles()",
        place_binding_sites=True,
        direct=True,
        client_option="effect_readings",
    ),
    "ligand_site_links": Property(
        partial(_effect_property, key="ligand_site_links"),
        "ChEMBL and BindingDB measurements per tested record, with sites, residue placements and verified copies of the exact chemical form.",
        card_types=("protein",),
        shortcut="deck.proteins.ligand_site_links()",
        place_binding_sites=True,
        direct=True,
        client_option="effect_readings",
    ),
    "ligand_measurements": Property(
        partial(_effect_property, key="ligand_measurements"),
        "Direct-target measurements by tested form and assay, retaining units, limits and documents.",
        card_types=("protein",),
        shortcut="deck.proteins.ligand_measurements()",
        direct=True,
        client_option="effect_readings",
    ),
    "binding_affinities": Property(
        partial(_effect_property, key="binding_affinities"),
        "Kd and Ki assay records with distinct endpoint types, limits, quantities and sources.",
        card_types=("protein",),
        shortcut="deck.proteins.binding_affinities()",
        direct=True,
        client_option="effect_readings",
    ),
    "mutation_effects": Property(
        partial(_effect_property, key="mutation_effects"),
        "Natural variants and experimental changes with full descriptions, clauses and feature-level support.",
        card_types=("protein",),
        shortcut="deck.proteins.mutation_effects()",
        direct=True,
        place_row=True,
    ),
    "site_mutations": Property(
        partial(_effect_property, key="site_mutations"),
        "Sequence changes with overlapping binding, active and family sites on the verified canonical sequence.",
        card_types=("protein",),
        shortcut="deck.proteins.site_mutations()",
        direct=True,
        place_row=True,
        place_binding_sites=True,
        client_option="effect_readings",
    ),
    "interface_mutations": Property(
        partial(_effect_property, key="interface_mutations"),
        "Paired SKEMPI binding measurements with the full mutation set, partner chains, conditions and supported positions.",
        card_types=("protein",),
        shortcut="deck.proteins.interface_mutations()",
        direct=True,
        place_row=True,
    ),
    "kinetic_participants": Property(
        partial(_effect_property, key="kinetic_participants"),
        "Kinetic entries with links from parameters to reaction participants within each experimental construct.",
        card_types=("protein",),
        shortcut="deck.proteins.kinetic_participants()",
        direct=True,
    ),
    "variant_references": Property(
        partial(_effect_property, key="variant_references"),
        "Selected ClinVar VCV aliases, cited observations and verified UniProt feature positions.",
        card_types=("protein",),
        shortcut="deck.proteins.variant_references()",
        place_row=True,
    ),
    "site_effects": Property(
        partial(_effect_property, key="site_effects"),
        "Deposited ligand instances, their primary publications, reviewed effects with exact assay or change references and copy-specific contacts.",
        card_types=("protein",),
        shortcut="deck.proteins.site_effects()",
        place_row=True,
        client_option="effect_readings",
    ),
    "catalytic_comparisons": Property(
        partial(_effect_property, key="catalytic_comparisons"),
        "Curated pairs of kinetic parameters with verified source support and matched reported contexts.",
        card_types=("protein",),
        shortcut="deck.proteins.catalytic_comparisons()",
    ),
    "enzyme_activity": Property(
        partial(_effect_property, key="enzyme_activity"),
        "Regulation, explicit ligand roles, mutation mentions, kinetic experiments and curated comparisons with their own scope and support.",
        card_types=("protein",),
        shortcut="deck.proteins.enzyme_activity()",
        place_row=True,
        place_binding_sites=True,
        direct=True,
        client_option="effect_readings",
    ),
    "functional_effects": Property(
        partial(_effect_property, key="functional_effects"),
        "Complete local effects report with scoped changes, roles, ligands, experiments, conflicts and coverage.",
        card_types=("protein",),
        shortcut="deck.proteins.functional_effects()",
        direct=True,
        client_option="effect_readings",
    ),
    "subcellular_locations": Property(
        partial(_card_annotation_list, path="annotations.subcellular_location"),
        "List of reported subcellular locations with any retained scope or topology.",
        card_types=("protein",),
        direct=True,
    ),
    "isoforms": Property(
        partial(_card_annotation_list, path="annotations.isoforms"),
        "List of reported isoform identifiers, sequence statuses and alternative sequence references.",
        card_types=("protein",),
        direct=True,
    ),
    "tpsa": Property(
        partial(_card_quantity, path="properties.physchem.tpsa", allow_zero=True),
        "The reported topological polar surface area as a quantity in square angstroms.",
        card_types=("small_molecule",),
        direct=True,
    ),
    "hydrogen_bond_donors": Property(
        partial(
            _card_field, path="properties.physchem.hbd", project=_nonnegative_integer
        ),
        "The reported number of hydrogen-bond donors as an integer.",
        card_types=("small_molecule",),
        direct=True,
    ),
    "hydrogen_bond_acceptors": Property(
        partial(
            _card_field, path="properties.physchem.hba", project=_nonnegative_integer
        ),
        "The reported number of hydrogen-bond acceptors as an integer.",
        card_types=("small_molecule",),
        direct=True,
    ),
    "logp": Property(
        partial(_method_readings, path="properties.physchem.logp"),
        "List of reported dimensionless logP values and their methods, with separate source support.",
        card_types=("small_molecule",),
        direct=True,
    ),
    "pubchem_cid": Property(
        partial(_card_field, path="identifiers.pubchem", project=_card_text),
        "The retained PubChem compound identifier as text.",
        card_types=("small_molecule",),
        direct=True,
    ),
    "inchi": Property(
        partial(_card_field, path="identifiers.inchi", project=_card_text),
        "The source-reported InChI representation.",
        card_types=("small_molecule",),
        shortcut="deck.small_molecules.inchi()",
        direct=True,
    ),
    "connectivity_smiles": Property(
        partial(
            _card_field, path="identifiers.smiles_connectivity", project=_card_text
        ),
        "The source's connectivity SMILES, without stereochemical assignment.",
        card_types=("small_molecule",),
        direct=True,
    ),
    "rotatable_bonds": Property(
        partial(
            _method_readings, path="properties.physchem.rotatable_bonds", count=True
        ),
        "List of rotatable bond counts with the method for each count.",
        card_types=("small_molecule",),
        direct=True,
    ),
    "logd": Property(
        partial(compound_tables.read, key="logd"),
        "Reported n-octanol/water logD readings with pH, methods and reference codes.",
        card_types=("small_molecule",),
        shortcut="deck.small_molecules.logd(partition_client=client, ph=7.4)",
        client_option="partition_client",
        direct=True,
    ),
    "partition_coefficients": Property(
        partial(compound_tables.read, key="partition_coefficients"),
        "Reported n-octanol/water logPN and logPI for neutral and ionized species, respectively.",
        card_types=("small_molecule",),
        shortcut="deck.small_molecules.partition_coefficients(partition_client=client)",
        client_option="partition_client",
        direct=True,
    ),
    "pka": Property(
        partial(compound_tables.read, key="pka"),
        "Reported pKa by source row with available labels, references, standard errors and strict limits.",
        card_types=("small_molecule",),
        shortcut="deck.small_molecules.pka(partition_client=client)",
        client_option="partition_client",
        direct=True,
    ),
    "intrinsic_solubility": Property(
        partial(compound_tables.read, key="intrinsic_solubility"),
        "SAMPL7 intrinsic solubility estimates from the general solubility equation in mol/L.",
        card_types=("small_molecule",),
        shortcut="deck.small_molecules.intrinsic_solubility(sampl7_client=client)",
        client_option="sampl7_client",
        direct=True,
    ),
    "chemical_stability": Property(
        partial(compound_tables.read, key="chemical_stability"),
        "Percentage of test compound remaining in aqueous buffer, with exposure time and conditions.",
        card_types=("small_molecule",),
        shortcut="deck.small_molecules.chemical_stability(sampl7_client=client)",
        client_option="sampl7_client",
        direct=True,
    ),
    "kinetic_solubility": Property(
        partial(compound_tables.read, key="kinetic_solubility"),
        "OpenADMET kinetic solubility measurements and strict limits in micromolar.",
        card_types=("small_molecule",),
        shortcut="deck.small_molecules.kinetic_solubility(openadmet_client=client)",
        client_option="openadmet_client",
        direct=True,
    ),
    "microsomal_clearance": Property(
        partial(compound_tables.read, key="microsomal_clearance"),
        "Liver microsomal intrinsic clearance (CLint) in mL/min/kg by assay species, with strict limits.",
        card_types=("small_molecule",),
        shortcut="deck.small_molecules.microsomal_clearance(openadmet_client=client)",
        client_option="openadmet_client",
        direct=True,
    ),
    "caco2_permeability": Property(
        partial(compound_tables.read, key="caco2_permeability"),
        "Caco-2 apparent permeability A to B in cm/s with the original scale and strict limits.",
        card_types=("small_molecule",),
        shortcut="deck.small_molecules.caco2_permeability(openadmet_client=client)",
        client_option="openadmet_client",
        direct=True,
    ),
    "caco2_efflux_ratio": Property(
        partial(compound_tables.read, key="caco2_efflux_ratio"),
        "Dimensionless Caco-2 efflux ratios and strict limits.",
        card_types=("small_molecule",),
        shortcut="deck.small_molecules.caco2_efflux_ratio(openadmet_client=client)",
        client_option="openadmet_client",
        direct=True,
    ),
    "fraction_unbound": Property(
        partial(compound_tables.read, key="fraction_unbound"),
        "Percent unbound in mouse plasma, brain and gastrocnemius muscle, by matrix.",
        card_types=("small_molecule",),
        shortcut="deck.small_molecules.fraction_unbound(openadmet_client=client)",
        client_option="openadmet_client",
        direct=True,
    ),
    "molar_solubility": Property(
        partial(solubility, molar=True),
        "Source-derived solute concentrations in mole per liter with original conditions and citations.",
        card_types=("small_molecule",),
        shortcut="deck.small_molecules.molar_solubility(bigsoldb_client=client)",
        client_option="bigsoldb_client",
        direct=True,
    ),
    "tested_targets": Property(
        _tested_targets,
        "Targets with measurements of this exact tested form, grouped by target record.",
        card_types=("small_molecule",),
        client_option="target_lookup",
        shortcut="deck.small_molecules.tested_targets(target_deck=proteins)",
        direct=True,
        linked_source="ChEMBL",
    ),
    "chembl_id": Property(
        partial(_card_field, path="identifiers.chembl", project=_card_text),
        "The retained ChEMBL molecule identifier.",
        card_types=("small_molecule",),
        direct=True,
        linked_source="ChEMBL",
    ),
    "aromatic_rings": Property(
        partial(
            _card_field,
            path="properties.physchem.aromatic_rings",
            project=_nonnegative_integer,
        ),
        "The reported aromatic ring count.",
        card_types=("small_molecule",),
        direct=True,
        linked_source="ChEMBL",
    ),
    "chebi_id": Property(
        partial(_card_field, path="identifiers.chebi", project=_card_text),
        "The retained ChEBI accession.",
        card_types=("small_molecule",),
        direct=True,
        linked_source="ChEBI",
    ),
    "chemical_classes": Property(
        partial(_chemical_terms, path="annotations.chemical_classes"),
        "ChEBI classes with verified membership for this chemical identity.",
        card_types=("small_molecule",),
        direct=True,
        linked_source="ChEBI",
    ),
    "chemical_roles": Property(
        partial(_chemical_terms, path="annotations.chemical_roles"),
        "ChEBI roles with reported categories and direct or inherited assignment when supported.",
        card_types=("small_molecule",),
        direct=True,
        linked_source="ChEBI",
    ),
    "synonyms": Property(
        partial(
            _tile_field,
            field_name="names.synonyms",
            assertion_path="names.synonyms",
            project=_reported_synonyms,
        ),
        "List of reported disease synonyms with their original synonym types.",
        tile_types=("disease",),
    ),
    "equivalent_ids": Property(
        partial(
            _tile_field,
            field_name="identifiers.equivalent_ids",
            assertion_path="identifiers.equivalent_ids",
            project=_reported_labels,
        ),
        "List of identifiers the source declares equivalent to the disease.",
        tile_types=("disease",),
    ),
    "study_phases": Property(
        partial(
            _study_field,
            project=_nested_field("designModule", "phases", project=_reported_labels),
        ),
        "List of clinical study phases as reported by the registry.",
        tile_types=("clinical_study",),
    ),
    "study_enrollment": Property(
        study_enrollment,
        "The reported participant count and enrollment type, such as actual or estimated.",
        tile_types=("clinical_study",),
    ),
    "oligomeric_state": Property(
        quaternary_properties.oligomeric_state,
        "Reported protein subunit statements with exact recognized states and counts.",
        card_types=("protein",),
        shortcut="deck.proteins.oligomeric_state()",
        direct=True,
    ),
    "biological_assemblies": Property(
        quaternary_properties.biological_assemblies,
        "Deposited assembly declarations with their structure identifiers and stoichiometry.",
        card_types=("protein",),
        tile_types=("pdb_entry",),
        shortcut="deck.proteins.biological_assemblies()",
        direct=True,
    ),
    "deposited_ligand_measurements": Property(
        _deposited_measurements,
        "Measurements relayed by PDB entry and component, with independent contact instances and original providers.",
        card_types=("protein",),
        tile_types=("pdb_entry",),
        shortcut="deck.proteins.deposited_ligand_measurements()",
        direct=True,
    ),
    "interfaces": Property(
        quaternary_properties.interfaces,
        "Source-reported partner residues for a protein or detailed PDBePISA interfaces for an assembly.",
        card_types=("protein",),
        tile_types=("pdb_assembly",),
        shortcut="deck.proteins.interfaces()",
        direct=True,
    ),
    "pisa_summary": Property(
        quaternary_properties.pisa_summary,
        "The captured PDBePISA assembly summary with computed surface area and interface count.",
        tile_types=("pdb_assembly",),
    ),
    **{
        name: Property(
            partial(quaternary_properties.interface_property, name=name),
            description,
            tile_types=("interface",),
        )
        for name, description in (
            (
                "interface_context",
                "Source, PISA version, native interface ID and exact assembly capture.",
            ),
            (
                "interface_participants",
                "Both reported participants in source order, with molecule and chain identifiers.",
            ),
            (
                "interface_area",
                "PDBePISA area for the selected interface as a physical quantity.",
            ),
            (
                "contact_counts",
                "Reported contact counts by PDBePISA category, including zeros.",
            ),
            (
                "contacts",
                "Atom pairs and distance quantities by PDBePISA contact category.",
            ),
            (
                "residue_surfaces",
                "All reported participant residues with accessible and buried surface areas, including zero burial.",
            ),
            (
                "buried_residues",
                "Participant residues with strictly positive reported PDBePISA burial, in source order.",
            ),
        )
    },
}


def property_names(category, kind=None, *, include_aliases=False, direct=False):
    names = []
    for name, definition in PROPERTIES.items():
        if direct and not definition.direct:
            continue
        types = definition.types_for(category)
        if types and (kind is None or kind in types):
            names.append(name)
            if include_aliases:
                names.extend(definition.aliases)
    return tuple(dict.fromkeys(names))
