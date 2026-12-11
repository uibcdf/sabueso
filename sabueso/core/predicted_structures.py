"""Conservative model scope from original stored AlphaFold derivation inputs."""

from copy import deepcopy

from sabueso.mappings import alphafold_context_v1, alphafold_context_v2
from sabueso.mappings.alphafold_context_v1 import (
    QUALIFIER_PATHS,
    original_inputs,
)
from sabueso.mappings.alphafold_context_v1 import RULE as CONTEXT_RULE

from .snapshot import canonical_json

RULE = "predicted_structure_scope@1"
RANGE_RULE = "predicted_structure_scope@2"


def bound_context(
    card, relationship, *, allow_alternatives=False, include_range_aliases=True
):
    """Replay only the actual stored inputs; never use present sequence fields."""
    q = relationship.get("qualifiers")
    if not isinstance(q, dict):
        return None
    context = q.get("sequence_context")
    if not isinstance(context, dict):
        return None
    interpreter = (
        alphafold_context_v2
        if include_range_aliases and context.get("rule") == alphafold_context_v2.RULE
        else alphafold_context_v1
        if context.get("rule") == CONTEXT_RULE
        else None
    )
    if interpreter is None:
        return None
    paths = interpreter.QUALIFIER_PATHS
    if relationship.get("qualifier_conflicts") is not None and not isinstance(
        relationship["qualifier_conflicts"], dict
    ):
        return None
    alternatives = relationship.get("qualifier_conflicts") or {}
    if (
        not allow_alternatives
        and isinstance(alternatives, dict)
        and any(key in alternatives for key in paths)
    ):
        # Different original contexts are not silently replaced by the first one.
        # They may be scientifically compatible; this slice does not establish
        # that agreement or choose a historical execution for the researcher.
        return None
    applications = relationship.get("derivation_applications")
    if not isinstance(applications, list):
        return None
    for application in applications:
        if not isinstance(application, dict):
            continue
        if application.get("binding") != "original_output":
            continue
        derivation = application.get("derivation") or {}
        if not isinstance(derivation, dict):
            continue
        params = derivation.get("parameters") or {}
        if not isinstance(params, dict) or derivation.get("rule") != interpreter.RULE:
            continue
        if params.get("qualifier_paths") != paths or params.get("model_input_path") != [
            "asserted_value",
            "model",
        ]:
            continue
        focal = params.get("focal_accession")
        if (
            not isinstance(focal, str)
            or relationship.get("subject_ref") != f"uniprot:{focal}"
        ):
            continue
        recorded = application.get("qualifiers") or {}
        if not isinstance(recorded, dict):
            continue
        if canonical_json({key: recorded.get(key) for key in paths}) != canonical_json(
            {key: q.get(key) for key in paths}
        ):
            continue
        refs = params.get("focal_input_assertion_ids")
        inputs = derivation.get("inputs")
        if (
            not isinstance(refs, list)
            or not isinstance(inputs, list)
            or not all(isinstance(ref, str) for ref in refs + inputs)
        ):
            continue
        rows = [card.source_assertion_store.get(ref) for ref in refs]
        if any(row is None for row in rows) or {
            r["id"] for r in original_inputs(rows, focal)
        } != set(refs):
            continue
        for model_ref in relationship.get("source_assertion_ids", []):
            source = card.source_assertion_store.get(model_ref) or {}
            value = source.get("asserted_value") or {}
            if not isinstance(value, dict) or not isinstance(value.get("model"), dict):
                continue
            if (
                source.get("field_path") != "relationships.has_predicted_structure"
                or not isinstance(source.get("source"), dict)
                or source["source"].get("name") != "AlphaFold DB"
                or source.get("subject_ref") != relationship["subject_ref"]
                or value.get("object_ref") != relationship["object_ref"]
            ):
                continue
            if set(inputs) != {model_ref, *refs}:
                continue
            binding = params.get("input_binding")
            if binding not in ("source_assertions", "supplied_argument") or (
                binding == "supplied_argument" and refs
            ):
                continue
            replay = interpreter.interpret(
                value["model"],
                focal,
                params.get("sequence_md5_argument"),
                rows if binding == "source_assertions" else None,
            )
            if canonical_json(replay) == canonical_json(context) and canonical_json(
                q.get("range")
            ) == canonical_json(replay["model_range"]):
                return deepcopy(context)
    return None


def predicted_structures_view(card, *, include_range_aliases=True):
    items = []
    for rel in card.relationships(predicate="has_predicted_structure"):
        q = rel.get("qualifiers") if isinstance(rel.get("qualifiers"), dict) else {}
        context = bound_context(card, rel, include_range_aliases=include_range_aliases)
        supported = context is not None
        alternatives = rel.get("qualifier_conflicts") or {}
        multiple = isinstance(alternatives, dict) and any(
            key in alternatives for key in QUALIFIER_PATHS
        )
        item = {
            "model_ref": rel["object_ref"],
            **{
                key: deepcopy(q.get(key))
                for key in (
                    "model_version",
                    "tool",
                    "mean_plddt",
                    "plddt_fractions",
                    "range",
                )
            },
            "isoform": context["model_accession"]
            if supported and context["identity_state"] == "source_stated_isoform"
            else None,
            "coverage": context["coverage"] if supported else None,
            "coverage_scope": "original_whole_sequence_input"
            if supported and context["coverage"] is not None
            else None,
            "sequence_matches": context["sequence_matches"] if supported else None,
            "recorded_isoform": deepcopy(q.get("isoform")),
            "recorded_sequence_matches": deepcopy(q.get("sequence_matches")),
            "context_state": (
                "original_source_inputs_bound"
                if context["input_binding"] == "source_assertions"
                else "supplied_argument_bound"
            )
            if supported
            else "multiple_original_contexts"
            if multiple
            else "original_basis_not_established",
            "qualifier_conflicts": deepcopy(alternatives),
            "sequence_context": context,
            "rule": RANGE_RULE
            if include_range_aliases
            and isinstance(q.get("sequence_context"), dict)
            and q["sequence_context"].get("rule") == alphafold_context_v2.RULE
            else RULE,
            "relationship_id": rel["id"],
            "source_assertion_ids": list(rel.get("source_assertion_ids") or []),
        }
        items.append(item)
    return {"items": sorted(items, key=lambda item: item["model_ref"])}


def confidence_link(card, item):
    """Use the original versioned model record for a confidence artifact link."""
    import re

    subject, version = item["model_ref"], item["model_version"]
    if (
        not re.fullmatch(r"alphafold:AF-[A-Za-z0-9-]+", subject)
        or type(version) is not int
    ):
        return None
    if item["qualifier_conflicts"].get("model_version"):
        return None
    model_id = subject.partition(":")[2]
    root = f"https://alphafold.ebi.ac.uk/files/{model_id}"
    coordinates = f"{root}-model_v{version}.cif"
    pae = f"{root}-predicted_aligned_error_v{version}.json"
    matches = []
    for identifier in item["source_assertion_ids"]:
        assertion = card.source_assertion_store.get(identifier) or {}
        value = assertion.get("asserted_value", {})
        model = value.get("model", {}) if isinstance(value, dict) else {}
        if (
            assertion.get("source", {}).get("name") == "AlphaFold DB"
            and value.get("object_ref") == subject
            and model.get("latestVersion") == version
            and model.get("cifUrl") == coordinates
        ):
            matches.append((identifier, model))
    if len(matches) != 1:
        return None
    assertion_id, model = matches[0]
    return {
        "tile_id": "sabueso:tile/prediction_confidence/" + subject,
        "model_ref": subject,
        "version": version,
        "source_assertion_id": assertion_id,
        "coordinates": coordinates,
        "pae": pae if model.get("paeDocUrl") == pae else None,
    }
