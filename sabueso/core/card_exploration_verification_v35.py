"""Protein comparative and association context @35 with independent SDK243 and earlier frozen predicates.

Earlier formats keep their original verifiers; this module admits no new source knowledge.
"""

from copy import deepcopy
from dataclasses import replace

from . import card_exploration_clinical as clinical
from . import card_exploration_disease_association as disease
from . import card_exploration_knowledge_comparison as comparison
from . import card_exploration_molecule_activity as molecule
from . import card_exploration_protein_context as protein
from . import card_exploration_sequence_change as changes
from . import card_exploration_variant as variant
from .card_access import _handle
from .card_exploration_assembly_v2 import (
    is_explanation as is_assembly_explanation,
)
from .card_exploration_assembly_v2 import (
    is_view as is_assembly_view,
)
from .card_exploration_assembly_v2 import (
    verify_explanation as verify_assembly_explanation,
)
from .card_exploration_assembly_v2 import (
    verify_links as verify_assembly_links,
)
from .card_exploration_assembly_v2 import (
    verify_view as verify_assembly_view,
)
from .card_exploration_verification import (
    _historical_resolution,
    _verify_cell,
    _verify_display,
    equal,
    require,
)
from .card_exploration_verification import _verify_request as _original_request
from .errors import StorageError
from .snapshot import canonical_json, digest


def _verify_request(view, access, resolved_target, encoded_payload=None):
    _, target_location = resolved_target
    if (
        target_location["kind"] == "result"
        and target_location["result_ref"] in access._metadata_refs
    ):
        return _verify_literal_metadata_request(
            view, access, resolved_target, encoded_payload
        )
    from .card_exploration_bioactivity_v2 import (
        is_explanation as is_bioactivity_explanation,
    )

    if is_bioactivity_explanation(view):
        return molecule.verify_bioactivity_explanation(
            comparison.bioactivity_bridge(view)
        )
    from .card_exploration_chemical import is_explanation, verify_explanation

    if is_explanation(view):
        return verify_explanation(view)
    if is_assembly_explanation(view):
        return verify_assembly_explanation(view)
    bound_native = (
        None if encoded_payload is None else (resolved_target, encoded_payload)
    )
    return _original_request(view, access, _bound_native=bound_native)


def verify_bundle(bundle, expected_digest):
    _verify_header(bundle, lambda: _verify_seal(bundle, expected_digest))


def verify_projection(bundle):
    """Verify the header projected from an independently checked physical bundle."""
    _verify_header(bundle, None)


def _verify_header(bundle, verify_seal):
    from .card_exploration_knowledge_comparison import (
        ADAPTERS as EXTENDED_ADAPTERS,
    )
    from .card_exploration_knowledge_comparison import (
        FORMAT as EXTENDED_FORMAT,
    )
    from .card_exploration_knowledge_comparison import (
        VERIFIER as EXTENDED_VERIFIER,
    )
    from .card_exploration_quaternary import ADAPTERS as QUAT_ADAPTERS
    from .card_exploration_quaternary import FORMAT as QUAT_FORMAT
    from .card_exploration_quaternary import VERIFIER as QUAT_VERIFIER
    from .card_exploration_science import ADAPTERS
    from .card_exploration_science import FORMAT as SCIENCE_FORMAT
    from .card_exploration_science import VERIFIER as SCIENCE_VERIFIER
    from .card_exploration_sites import ADAPTERS as SITE_ADAPTERS
    from .card_exploration_sites import FORMAT as SITE_FORMAT
    from .card_exploration_sites import VERIFIER as SITE_VERIFIER
    from .card_exploration_storage import VERIFIER

    require(
        isinstance(bundle, dict) and bundle.get("format") == EXTENDED_FORMAT,
        "Unsupported exploration format.",
    )
    require(
        isinstance(bundle.get("producer"), dict)
        and set(bundle["producer"]) == {"sabueso_version", "verifier", "scope"}
        and all(
            isinstance(value, str) and value for value in bundle["producer"].values()
        ),
        "Unsupported original exploration producer manifest.",
    )
    names = {
        "format",
        "producer",
        "root_view_ref",
        "root_navigation_ref",
        "cards",
        "inputs",
        "objects",
        "locations",
        "views",
        "navigation",
        "capabilities",
        "presentation_metadata",
        "knowledge_comparison_access_origins",
    }
    if verify_seal is not None:
        names.update(("digests", "bundle_digest"))
    extended = bundle["format"] == EXTENDED_FORMAT
    if extended:
        require(
            any(
                ref in bundle.get("scientific_results", {})
                and "native_payload" in value
                and value.get("context", {}).get("adapter")
                == "protein_knowledge_comparison_exploration@1"
                for ref, value in bundle["objects"].items()
                if isinstance(value, dict)
            )
            or comparison.has_observed_catalog(bundle)
            or comparison.has_observed_topics(bundle)
            or comparison.has_sequence_context_display(bundle)
            or comparison.machine_request_witness(bundle) is not None,
            "Format @35 requires an original comparison, catalog, sequence-context display or scientific machine request.",
        )
    quaternary = bundle["format"] in (QUAT_FORMAT, EXTENDED_FORMAT)
    sites = bundle["format"] in (SITE_FORMAT, QUAT_FORMAT, EXTENDED_FORMAT)
    scientific = bundle["format"] in (
        SCIENCE_FORMAT,
        SITE_FORMAT,
        QUAT_FORMAT,
        EXTENDED_FORMAT,
    )
    if scientific:
        names.update(
            (
                "scientific_results",
                "molecule_activity_crossings",
                "molecule_activity_operations",
                "molecule_activity_root_returns",
            )
        )
    require(set(bundle) == names, "Missing or unsupported required bundle member.")
    require(
        bundle["producer"]["verifier"]
        == (
            EXTENDED_VERIFIER
            if extended
            else QUAT_VERIFIER
            if quaternary
            else SITE_VERIFIER
            if sites
            else SCIENCE_VERIFIER
            if scientific
            else VERIFIER
        ),
        "The required historical verifier is unavailable.",
    )
    if verify_seal is not None:
        verify_seal()
    require(
        bundle["capabilities"]["scientific_saved_adapters"]
        == list(
            EXTENDED_ADAPTERS
            if extended
            else QUAT_ADAPTERS
            if quaternary
            else SITE_ADAPTERS
            if sites
            else ADAPTERS
        )
        if scientific
        else not bundle["capabilities"]["scientific_saved_adapters"],
        "Unsupported saved scientific adapter.",
    )
    for key, value in bundle["objects"].items():
        if key == _handle("XR_", {"adapter": "literal_metadata@1", "value": value}):
            require(
                key not in bundle["scientific_results"],
                "A literal metadata object cannot be a scientific result.",
            )
            continue
        if (
            isinstance(value, dict)
            and "native_payload" in value
            and value.get("context", {}).get("adapter")
            in (
                "assembly_generation_exploration@1",
                "assembly_generation_exploration@2",
            )
        ):
            require(
                extended and key in bundle["scientific_results"],
                "Assembly findings require their explicit original manifest.",
            )
        if (
            isinstance(value, dict)
            and "native_payload" in value
            and value.get("context", {}).get("adapter") == "quaternary_exploration@1"
        ):
            require(
                quaternary and key in bundle["scientific_results"],
                "A quaternary result needs its explicit original manifest.",
            )
        if (
            isinstance(value, dict)
            and "native_payload" in value
            and value.get("context", {}).get("adapter") == "ligand_site_exploration@1"
        ):
            require(
                sites and key in bundle["scientific_results"],
                "A site result is missing its explicit historical manifest.",
            )
        if scientific and key in bundle["scientific_results"]:
            continue
        require(
            key == _handle("XR_", {"adapter": "literal_metadata@1", "value": value}),
            "Retained metadata identity differs.",
        )


def _verify_seal(bundle, expected_digest):
    actual = digest(
        canonical_json(
            {key: value for key, value in bundle.items() if key != "bundle_digest"}
        )
    )
    require(
        actual == bundle["bundle_digest"]
        and (expected_digest is None or actual == expected_digest),
        "Exploration digest differs from its retained/expected binding.",
    )
    members = {
        key: digest(canonical_json(value))
        for key, value in bundle.items()
        if key not in ("digests", "bundle_digest")
    }
    require(members == bundle["digests"], "Exploration member digest differs.")


def _verify_links(view):
    payload = view.native_payload
    require(isinstance(payload, dict), "Unsupported navigation payload.")
    rule = payload.get("rule")
    if rule == "knowledge_comparison_links@1":
        return comparison.verify_links(view)
    if rule == "protein_context_links@1":
        return protein.verify_links(view)
    if rule == "literature_context_links@1":
        from .card_exploration_literature import verify_links

        return verify_links(view)
    if rule == "bioactivity_context_links@1":
        return molecule.verify_bioactivity_links(comparison.bioactivity_bridge(view))
    if rule == "chemical_classification_links@1":
        from .card_exploration_chemical import verify_links

        return verify_links(view)
    if rule == "retained_context_links@7":
        from .card_context_support_v1 import verify_links

        return verify_links(view)
    if rule == "structure_declaration_context_links@3":
        from .card_structure_context_v3 import verify_links

        return verify_links(view)
    if rule in (
        "assembly_generation_links@3",
        "assembly_component_list_links@1",
        "assembly_component_detail_links@1",
    ):
        from .card_assembly_component_context_v1 import verify_links

        return verify_links(view)
    if rule == "structure_declaration_context_links@2":
        from .card_structure_context_v2 import verify_links

        return verify_links(view)
    if rule in (
        "assembly_generation_links@1",
        "assembly_generation_links@2",
    ):
        return verify_assembly_links(view)
    if rule == "structure_declaration_context_links@1":
        from .card_structure_context_v1 import verify_links

        return verify_links(view)
    if rule == "ligand_instance_context_links@1":
        from .card_ligand_instance_navigation_v1 import verify_links

        return verify_links(view)
    if rule == "ligand_instance_component_links@1":
        from .card_ligand_component_links_v1 import verify_links

        return verify_links(view)
    if rule == "quaternary_interpretation_links@1":
        from .card_exploration_quaternary import verify_links

        return verify_links(view)
    if rule == "quaternary_context_links@1":
        from .card_quaternary_source_v1 import verify_links

        return verify_links(view)
    if rule == "ligand_site_context_links@1":
        from .card_exploration_sites import verify_links

        return verify_links(view)
    access = view._explorer.access
    require(
        rule
        in (
            "retained_context_links@1",
            "retained_context_links@2",
            "retained_context_links@3",
            "retained_context_links@4",
            "retained_context_links@5",
            "retained_context_links@6",
            "retained_context_links@8",
        ),
        "Unsupported navigation rule.",
    )
    source = payload["source_location"]
    if source is None:
        if not payload["links"]:
            if (
                view._origin is not None
                and view._origin.native_payload.get("rule") == clinical.LINK_RULE
            ):
                detail = view._origin
                if not clinical.is_links(detail):
                    parent = detail._origin
                    require(
                        parent is not None and clinical.is_links(parent),
                        "Clinical link detail has no original link-panel owner.",
                    )
                    full = access._resolve(detail._selection._target["location"])[1]
                    require(
                        any(
                            equal(entry.location, full)
                            and equal(entry.value, detail.native_payload)
                            for entry in parent._selected
                        ),
                        "Clinical link detail differs from its exact original occurrence.",
                    )
            if (
                view._origin is not None
                and view._origin.native_payload.get("rule") == molecule.LINK_RULE
            ):
                detail, parent = view._origin, view._origin._origin
                require(
                    parent is not None
                    and parent._link_panel
                    and molecule.is_context(parent),
                    "Molecule link detail has no original link-panel owner.",
                )
                full = access._resolve(detail._selection._target["location"])[1]
                require(
                    any(
                        entry.location == full
                        and equal(entry.value, detail.native_payload)
                        for entry in parent._selected
                    ),
                    "Molecule link detail is outside the exact displayed link occurrences.",
                )
            require(
                view._origin is not None
                and view._origin.native_payload.get("rule")
                in (
                    "retained_context_links@1",
                    "retained_context_links@2",
                    "retained_context_links@3",
                    "retained_context_links@4",
                    "retained_context_links@5",
                    "retained_context_links@6",
                    "retained_context_links@8",
                    "retained_context_links@7",
                    "ligand_site_context_links@1",
                    "quaternary_context_links@1",
                    "quaternary_interpretation_links@1",
                    "chemical_classification_links@1",
                    "literature_context_links@1",
                    "bioactivity_context_links@1",
                    "molecule_activity_context_links@1",
                    "clinical_context_links@1",
                    "disease_association_context_links@1",
                    "variant_context_links@1",
                    "protein_context_links@1",
                    "knowledge_comparison_links@1",
                    "assembly_generation_links@1",
                    "assembly_generation_links@2",
                    "ligand_instance_context_links@1",
                    "ligand_instance_component_links@1",
                    "structure_declaration_context_links@1",
                    "structure_declaration_context_links@2",
                    "structure_declaration_context_links@3",
                    "assembly_generation_links@3",
                    "assembly_component_list_links@1",
                    "assembly_component_detail_links@1",
                ),
                "Missing retained link-detail origin.",
            )
            return
        # Candidate rows explicitly select exactly one of a recorded parent's pins.
        require(
            view._origin is not None and view._origin._link_panel,
            "Missing candidate origin.",
        )
        parents = view._origin.native_payload["links"]
        for link in payload["links"]:
            require(
                link["role"] == "candidate" and len(link["candidates"]) == 1,
                "Invalid candidate choice.",
            )
            candidate = link["candidates"][0]
            require(
                any(
                    candidate in parent["candidates"]
                    and link["paths"] == parent["paths"]
                    and link["blocked_paths"] == parent["blocked_paths"]
                    for parent in parents
                ),
                "Candidate is not bound to its original ambiguity.",
            )
            shared_parents = [
                parent
                for parent in parents
                if parent["rule"] == "retained_context_links@7"
                and candidate in parent["candidates"]
            ]
            if shared_parents:
                require(
                    any(
                        link["rule"] == parent["rule"]
                        and equal(link["support"], parent["support"])
                        and link["paths"] == parent["paths"]
                        and link["blocked_paths"] == parent["blocked_paths"]
                        for parent in shared_parents
                    ),
                    "Candidate shared support differs from its original ambiguity.",
                )
            capture = access._captures[candidate["capture"]]
            require(
                link["target_ref"] == (capture.pin or capture.snapshot),
                "Candidate target pin differs.",
            )
        return
    _, source = access._resolve(source)
    support = view._explorer._support(source)
    question = None
    if payload["rule"] == "retained_context_links@3":
        from ._sequence_change_history_v1.annotations import (
            link as original_annotation_link,
        )

        question = original_annotation_link(view._explorer, source)
        require(
            question is not None,
            "Annotation navigation has no original annotation location.",
        )
        support = question["support"]
    elif payload["rule"] == "retained_context_links@8":
        from .card_modelcif_regions_v1 import link as original_native_link

        question = original_native_link(view._explorer, source)
        require(
            question is not None,
            "Native model navigation has no original model location.",
        )
        support = question["support"]
    elif payload["rule"] in (
        "retained_context_links@4",
        "retained_context_links@5",
        "retained_context_links@6",
        "retained_context_links@8",
    ):
        if payload["rule"] == "retained_context_links@6":
            from .card_model_fragment_regions_v2 import link as original_model_link
        elif payload["rule"] == "retained_context_links@5":
            from .card_model_fragment_regions_v1 import link as original_model_link
        else:
            from .card_model_regions_v1 import link as original_model_link

        question = original_model_link(view._explorer, source)
        require(
            question is not None, "Model navigation has no original model location."
        )
        support = question["support"]
    relationship, statement = None, None
    segments = source["segments"]
    if (
        source["kind"] == "result"
        and source["result_ref"] not in access._metadata_refs
        and len(segments) == 2
        and segments[0]["value"] == "items"
    ):
        wire = access._objects[source["result_ref"]]
        if wire.get("context", {}).get("adapter") == "structure_exploration@1":
            key = segments[1]["value"]
            support = [wire["support"][key]]
            relationship = next(
                (
                    row
                    for row in access._focal.data["relationship_store"]
                    if row["id"] == key
                ),
                None,
            )
    if (
        source["kind"] == "card"
        and len(segments) >= 2
        and segments[0]["value"] in ("relationship_store", "source_assertion_store")
    ):
        owner, _ = access._resolve({**source, "segments": segments[:2]})
        if segments[0]["value"] == "relationship_store":
            relationship = owner
        else:
            statement = owner
    expected_targets = []
    seen = set()

    def statements(basis):
        return [
            *basis.get("statements", basis.get("source_assertions", [])),
            *(
                basis.get("derivation_input_statements", [])
                if payload["rule"]
                in (
                    "retained_context_links@2",
                    "retained_context_links@3",
                    "retained_context_links@4",
                    "retained_context_links@5",
                    "retained_context_links@6",
                    "retained_context_links@8",
                )
                else []
            ),
        ]

    for basis in support:
        for original in statements(basis):
            if original["id"] not in seen:
                expected_targets.append(("source", original["id"]))
                seen.add(original["id"])
    if (
        source["kind"] == "card"
        and len(segments) == 2
        and segments[0]["value"] == "entities"
    ):
        expected_targets.append(("entity", segments[1]["value"]))
    if relationship is not None:
        expected_targets.extend(
            (role, relationship[f"{role}_ref"]) for role in ("subject", "object")
        )
    if statement is not None and isinstance(statement.get("subject_ref"), str):
        expected_targets.append(("subject", statement["subject_ref"]))
    if question is not None:
        expected_targets.append(("question", "region_coverage"))
    require(
        [(link["role"], link["target_ref"]) for link in payload["links"]]
        == expected_targets,
        "Retained link membership differs from original references.",
    )
    for link in payload["links"]:
        require(link["rule"] == payload["rule"], "Link rule differs.")
        role, target = link["role"], link["target_ref"]
        if role == "question":
            require(
                question is not None and equal(link, question),
                "Structural request differs from its original source/axis basis.",
            )
            continue
        if role == "source":
            original = [
                record
                for basis in support
                for record in statements(basis)
                if record["id"] == target
            ]
            require(len(original) == 1, "Source link is not original support.")
            basis = original[0]
            require(link["support"] == support, "Source link support differs.")
            if basis["state"] == "present":
                expected = {
                    "candidates": [
                        {
                            "location": basis["location"],
                            "capture": access._focal_key,
                            "basis": "exact_retained_node",
                        }
                    ],
                    "paths": [],
                    "blocked_paths": [],
                    "availability": "available",
                }
            else:
                expected = {
                    "candidates": [],
                    "paths": [],
                    "blocked_paths": [],
                    "availability": "missing_prerequisite",
                }
        else:
            if role in ("subject", "object"):
                require(
                    relationship is not None
                    or (role == "subject" and statement is not None),
                    "Endpoint has no original record.",
                )
                record = relationship or statement
                require(
                    record[f"{role}_ref"] == target,
                    "Endpoint target differs from its original record.",
                )
            elif role == "entity":
                require(
                    source["kind"] == "card"
                    and len(segments) == 2
                    and segments[0]["value"] == "entities"
                    and segments[1]["value"] == target,
                    "Glossary target differs.",
                )
            else:
                raise StorageError("Unsupported saved link role.")
            require(link["support"] == support, "Endpoint source basis differs.")
            expected = _historical_resolution(access, target)
        require(
            all(equal(link[key], value) for key, value in expected.items()),
            "Recorded destination/identity decision differs from its captured basis.",
        )


def _equal_literal(value, expected):
    kind = type(value)
    if kind is type(expected):
        # These exact scalar types have a one-to-one canonical JSON encoding.
        # Floats retain the canonical comparison, including signed zero.
        if kind in (str, bool, int, type(None)):
            return value == expected
        if kind in (dict, list) and (not value or not expected):
            return not value and not expected
    return equal(value, expected)


def _verify_saved_cell(actual, expected):
    if actual.get("encoding") == expected["encoding"] == "json":
        require(
            actual.keys() == expected.keys()
            and all(
                _equal_literal(actual[key], value) for key, value in expected.items()
            ),
            "Saved cell differs from its original value/unit/support binding.",
        )
    else:
        _verify_cell(actual, expected)


def _verify_state(
    view, record, native, access, target_location, literal_items=None, *, item_refs=None
):
    from .card_exploration import CardItem
    from .card_exploration_quaternary import is_explanation as is_quaternary_explanation
    from .card_exploration_sites import is_explanation as is_site_explanation

    def is_explanation():
        if (
            target_location["kind"] == "result"
            and target_location["result_ref"] in access._metadata_refs
        ):
            return False
        from .card_exploration_bioactivity_v2 import (
            is_explanation as is_bioactivity_explanation,
        )
        from .card_exploration_chemical import is_explanation as is_chemical_explanation

        return (
            is_bioactivity_explanation(view)
            or is_chemical_explanation(view)
            or is_site_explanation(view)
            or is_quaternary_explanation(view)
            or is_assembly_explanation(view)
        )

    from .card_exploration_storage import _cell_record

    state = record["state"]
    if view._context_only:
        anchor = view
        while anchor._origin is not None and anchor._origin._context_only:
            anchor = anchor._origin
        anchor_payload = anchor.native_payload
        require(
            anchor._origin is not None and anchor._origin._link_panel,
            "Missing retained destination origin.",
        )
        require(
            anchor_payload["link"] in anchor._origin.native_payload["links"],
            "Context-only link differs from its originating result.",
        )
        require(
            state["context"]["card_ref"] is None
            and state["context"]["snapshot_id"] is None
            and state["context"]["subject_ref"]
            == anchor_payload["subject_ref"]
            == anchor_payload["link"]["target_ref"],
            "Context-only destination acquired a false focal identity.",
        )
        require(
            equal(
                anchor_payload["entity"],
                access._focal.data.get("entities", {}).get(
                    anchor_payload["subject_ref"]
                ),
            ),
            "Retained glossary context differs.",
        )
    else:
        require(
            state["context"]["card_ref"] == access._focal.pin
            and state["context"]["snapshot_id"] == access._focal.snapshot,
            "View focal capture differs.",
        )
    expected_adapter = (
        anchor_payload["link"]["rule"]
        if view._context_only
        else native["rule"]
        if view._link_panel
        else "structure_exploration@1"
        if view._selection._scientific is not None
        else "knowledge_coverage_exploration@1"
        if view._record_panel == "coverage"
        else "disease_classification_fields@1"
        if view._record_panel == "classification"
        else "protein_function_fields@1"
        if view._field_panel == "function"
        else f"{view._field_panel}_fields@1"
        if view._field_panel
        else "literal_human@1"
    )
    require(
        state["context"]["adapter"] == expected_adapter,
        "The required saved adapter version is unavailable or misbound.",
    )
    if view._context_only:
        require(
            state["context"]["profile"] is None,
            "Context-only destination acquired an invented profile.",
        )
    plain = replace(view, _saved_state=None)
    for key, value in plain.context.items():
        if key != "mode":
            require(
                key in state["context"] and equal(state["context"][key], value),
                "Saved adapter/input context differs from its capture binding.",
            )
    require(
        equal(state["context"]["captures"], sorted(access._captures)),
        "Saved contributing capture registry differs.",
    )
    if view._field_panel or (
        view._record_panel and view._selection._scientific is None
    ):
        require(
            native["context"]["card_ref"] == access._focal.pin
            and native["context"]["snapshot_id"] == access._focal.snapshot,
            "Native field/relationship context differs.",
        )
    require(
        equal(state["schema"], plain.schema),
        "Saved column/quantity schema differs from its adapter.",
    )
    require(
        equal(state["coverage"], plain.coverage),
        "Saved coverage claims differ from their literal scope.",
    )
    items = [CardItem(plain, entry) for entry in view._selection._entries]
    if item_refs is None:
        item_refs = [item.item_ref for item in items]
    require(set(state["items"]) == set(item_refs), "Saved item closure differs.")
    reuse_literals = (
        literal_items is not None
        and expected_adapter == "literal_human@1"
        and not (
            view._record_panel
            or view._link_panel
            or view._route_catalog
            or view._context_only
        )
    )
    for item, ref in zip(items, item_refs):
        entry = item._entry
        original, owned = access._resolve(entry.location, _detach_location=False)
        if owned["kind"] == "card":
            require(
                owned["card_ref"] == access._focal.pin
                and owned["snapshot_id"] == access._focal.snapshot,
                "Saved entry belongs to a different focal capture.",
            )
        require(
            _equal_literal(entry.value, original),
            "Saved entry value differs from its original captured location.",
        )
        segments = owned["segments"]
        if view._selection._scientific is not None:
            expected_key, expected_ordinal = segments[-1]["value"], None
        elif not isinstance(original, (dict, list)) and owned == target_location:
            expected_key, expected_ordinal = None, None
        elif view._field_panel == "annotated_regions":
            from ._sequence_change_history_v1.annotations import annotation_path

            path = annotation_path(owned)
            require(
                path is not None,
                "Saved annotation has no original typed annotation location.",
            )
            expected_key, expected_ordinal = (
                f"features_positional.{path[0]}[{path[1]}]",
                path[1],
            )
        elif (
            view._field_panel
            and owned["kind"] == "card"
            and segments[0]["value"] == "sections"
        ):
            expected_key, expected_ordinal = (
                ".".join(
                    segment["value"]
                    for segment in segments[1:]
                    if segment["type"] == "Key"
                ),
                None,
            )
        elif view._field_panel == "quaternary_structure":
            if len(segments) == 2 and segments[1]["type"] == "Record":
                expected_key, expected_ordinal = segments[1]["value"], None
            else:
                require(
                    owned["kind"] == "card"
                    and len(segments) == 5
                    and [s["type"] for s in segments]
                    == ["Key", "Record", "Key", "Key", "Index"]
                    and [segments[i]["value"] for i in (0, 2, 3)]
                    == ["relationship_store", "qualifiers", "assemblies"]
                    and type(segments[4]["value"]) is int,
                    "Saved assembly is not an original typed assembly record.",
                )
                expected_key, expected_ordinal = (
                    f"{segments[1]['value']}:assembly:{segments[4]['value']}",
                    segments[4]["value"],
                )
        elif view._field_panel == "ligand_instances":
            require(
                owned["kind"] == "card"
                and len(segments) == 7
                and [segment["type"] for segment in segments]
                == ["Key", "Record", "Key", "Key", "Index", "Key", "Index"]
                and [segments[index]["value"] for index in (0, 2, 3, 5)]
                == ["relationship_store", "qualifiers", "ligands", "instances"],
                "Saved ligand instance is not bound to an original typed instance location.",
            )
            expected_key = (
                f"{segments[1]['value']}:{segments[4]['value']}:{segments[6]['value']}"
            )
            expected_ordinal = segments[6]["value"]
        elif view._link_panel:
            expected_key, expected_ordinal = str(segments[-1]["value"]), None
        elif segments and segments[-1]["type"] == "Record":
            expected_key = segments[-1]["value"]
            from .card_exploration_labels import structural_explanation

            direct_explanation = (
                isinstance(native, dict)
                and (
                    native.get("basis") == "stored_literal"
                    or structural_explanation(view) is not None
                    or is_explanation()
                )
                and segments[0]["value"] == "source_assertion_store"
            )
            if direct_explanation:
                expected_ordinal = None
            else:
                expected_ordinal = access._record_ordinal(owned)
        elif segments:
            expected_key = segments[-1]["value"]
            expected_ordinal = expected_key if segments[-1]["type"] == "Index" else None
        else:
            expected_key, expected_ordinal = None, None
        require(
            _equal_literal(entry.key, expected_key)
            and _equal_literal(entry.ordinal, expected_ordinal),
            "Saved literal key/original ordinal differs from its typed location.",
        )
        frozen = state["items"][ref]
        checked_item = None
        if (
            reuse_literals
            and entry.location["kind"] in ("card", "result")
            and not (
                isinstance(original, dict)
                and "value" in original
                and "unit" in original
            )
            and not (
                segments
                and segments[0]["value"] == "source_assertion_store"
                and segments[-1]["type"] == "Record"
            )
        ):
            # The decoded bundle and restored views keep these exact objects alive.
            # Each occurrence still verifies its own typed location and ordinal.
            checked_item = (
                id(access._focal),
                id(entry.location),
                id(entry.key),
                id(entry.value),
                id(frozen),
            )
            if checked_item in literal_items:
                continue
        require(
            isinstance(frozen["label"], str)
            and set(frozen) == {"label", "kind", "support", "cells"},
            "Unsupported saved item presentation shape.",
        )
        support = item.support
        require(
            frozen["kind"] == item.kind and equal(frozen["support"], support),
            "Saved item kind/support differs from its original binding.",
        )
        cells = item._cells(tuple(support))
        require(set(cells) == set(frozen["cells"]), "Saved cell membership differs.")
        for column, cell in cells.items():
            expected = _cell_record(item, column, cell)
            # JSON comparison only reads nested values. Keep the independent
            # conversion copy for quantities and detach the top-level edits.
            actual = frozen["cells"][column]
            require(isinstance(actual, dict), "Saved cell must be an object.")
            actual = dict(actual)
            if expected["encoding"] == actual.get("encoding") == "quantity_record":
                actual = deepcopy(actual)
            if column == "label":
                expected["value"] = frozen["label"]
            # Wording is recorded presentation metadata; value, type, state,
            # units and support are independently checked against the capture.
            expected.pop("reason", None)
            actual.pop("reason", None)
            _verify_saved_cell(actual, expected)
        if checked_item is not None and len(literal_items) < 8192:
            literal_items.add(checked_item)


def _verify_profile(view, native, access, target_location):
    from .card_exploration_adapter_v1 import _v1_region_request

    if (
        view._origin is not None
        and view._origin._link_panel
        and view._origin.native_payload.get("rule")
        in (
            "retained_context_links@3",
            "retained_context_links@4",
            "retained_context_links@5",
            "retained_context_links@6",
            "retained_context_links@8",
        )
    ):
        key = (
            "model_context"
            if view._origin.native_payload["rule"]
            in (
                "retained_context_links@4",
                "retained_context_links@5",
                "retained_context_links@6",
                "retained_context_links@8",
            )
            else "annotation_context"
        )
        questions = [
            item._entry.value
            for item in view._origin.items()
            if item._entry.value.get("role") == "question"
        ]
        if view._selection._scientific is not None:
            require(
                len(questions) == 1 and questions[0][key]["state"] == "ready",
                "Structural annotation destination lost its original question.",
            )
            request = questions[0][key]["request"]
            effective, status, _ = _v1_region_request(
                view._explorer, request["options"]
            )
            require(
                status == "ok"
                and equal(
                    view._selection._scientific.options,
                    {
                        key: value
                        for key, value in effective.items()
                        if key != "sequence_ref"
                    },
                )
                and (
                    view.request is None
                    or equal(
                        view.request,
                        {
                            "question": request["question"],
                            "topic": "structures",
                            "options": effective,
                        },
                    )
                ),
                "Structural destination differs from its originating annotation question.",
            )
        elif isinstance(native, dict) and key in native and "link" in native:
            require(
                native["link"] in questions and equal(native[key], native["link"][key]),
                "Unavailable annotation context lost its original question.",
            )
            basis = native[key]
            require(
                basis["state"] != "ready"
                and view._status == basis["state"]
                and view._reason == basis["reason"],
                "Unavailable annotation outcome differs from its recorded basis.",
            )

    if (
        view._request is not None
        and view._request.get("question") == "region_coverage"
        and view._selection._scientific is not None
    ):
        effective, status, _ = _v1_region_request(
            view._explorer, view._request["options"]
        )
        require(
            status == "ok"
            and view._request
            == {
                "question": "region_coverage",
                "topic": "structures",
                "options": effective,
            }
            and view._selection._scientific.options
            == {
                key: value for key, value in effective.items() if key != "sequence_ref"
            },
            "Saved canonical region request differs from its original scope.",
        )
    if (
        isinstance(native, dict)
        and native.get("question") == "region_coverage"
        and target_location["kind"] == "result"
    ):
        effective, status, reason = _v1_region_request(
            view._explorer, native["options"]
        )
        require(
            status != "ok"
            and equal(
                native,
                {
                    "question": "region_coverage",
                    "options": effective,
                    "outcome": {"status": status, "reason": reason},
                },
            ),
            "Saved region prerequisite decision differs.",
        )
        if view.request is not None:
            require(
                view.request
                == {
                    "question": "region_coverage",
                    "topic": "structures",
                    "options": effective,
                },
                "Saved region prerequisite request differs.",
            )
    if view._record_panel == "coverage":
        rows = native.get("native_payload", {}).get("rows", [])
        require(
            equal([entry.value for entry in view._selection._entries], rows),
            "Saved source/area row membership differs.",
        )
    if view._field_panel:
        from ._sequence_change_history_v1.annotations import (
            entries as annotation_entries,
        )
        from .card_exploration_profiles import PANELS, field_entries
        from .card_ligand_instances_v1 import entries as instance_entries
        from .card_protein_source_v1 import TOPICS, entries
        from .card_quaternary_source_v1 import entries as quaternary_entries

        if view._field_panel == "quaternary_structure":
            from .card_quaternary_source_v1 import SCOPE

            require(
                native.get("adapter") == "quaternary_structure_fields@1"
                and native.get("scope") == SCOPE,
                "Original quaternary adapter/scope differs.",
            )

        expected_entries, gaps = (
            (
                quaternary_entries(view._explorer)
                if view._field_panel == "quaternary_structure"
                else annotation_entries(view._explorer)
                if view._field_panel == "annotated_regions"
                else instance_entries(view._explorer)
                if view._field_panel == "ligand_instances"
                else entries(view._explorer, view._field_panel)
                if view._field_panel in TOPICS
                else field_entries(view._explorer, view._field_panel)
            )
            if access.profile == PANELS[view._field_panel][0]
            else ((), [])
        )
        require(
            equal(
                [entry.location for entry in view._selection._entries],
                [entry.location for entry in expected_entries],
            )
            and equal(native["field_gaps"], gaps),
            "Saved field membership/gaps differ from retained fields.",
        )
        require(
            equal(
                native["fields"],
                {entry.key: entry.value for entry in view._selection._entries},
            ),
            "Field presentation differs from original fields.",
        )
    if view._record_panel == "classification":
        identity = access._focal.data["meta"].get("card_id", "")
        subject = (
            identity.removeprefix("sabueso:disease:")
            if identity.startswith("sabueso:disease:")
            else None
        )
        expected = (
            [
                row
                for row in access._focal.data["relationship_store"]
                if row["predicate"] == "subclass_of" and row["subject_ref"] == subject
            ]
            if access.profile == "disease" and subject
            else []
        )
        expected = sorted(expected, key=lambda row: row["id"])
        require(
            equal(native["relationships"], expected),
            "Saved hierarchy membership differs from original relationships.",
        )
    if view._link_panel:
        _verify_links(view)


def _verify_root_support(bundle, root):
    from .card_exploration import CardItem
    from .card_exploration_storage import operation_key, required_views

    for view in required_views(root):
        for entry in view._selection._entries:
            binding = operation_key(CardItem(view, entry))
            require(
                all(
                    binding in bundle["navigation"][kind]
                    for kind in ("explanations", "links")
                ),
                "Required original explanation/link closure is missing.",
            )
    require(
        bundle["capabilities"]["root_machine_selection_ref"] == root._machine_ref,
        "Machine entry selection binding differs.",
    )
    if root._machine_ref is not None:
        require(
            root._machine_ref == root._selection.selection_ref,
            "Root machine selection is not the retained exact request.",
        )


def _verify_support(bundle, nodes):
    from .card_exploration import CardItem
    from .card_exploration_history import _require_matches

    _verify_root_support(bundle, nodes[bundle["root_navigation_ref"]])
    sources = {}
    for view in nodes.values():
        for entry in view._selection._entries:
            item = CardItem(view, entry)
            sources.setdefault((view._explorer.access._focal_key, item.item_ref), item)
    for operation, mappings in bundle["navigation"].items():
        for binding, key in mappings.items():
            focal, item_ref = __import__("json").loads(binding)
            source = sources.get((focal, item_ref))
            require(source is not None, "Saved support references a foreign item.")
            native = nodes[key].native_payload
            if (
                clinical.is_view(source._view)
                or disease.is_view(source._view)
                or variant.is_view(source._view)
                or changes.is_view(source._view)
                or protein.is_view(source._view)
            ):
                continue  # The independent clinical predicates bind every row route.
            if operation == "links":
                require(
                    equal(
                        native.get("source_location"),
                        None if source._view._link_panel else source.payload_location,
                    ),
                    "Original related links belong to a different originating item.",
                )
            if operation == "explanations":
                if source._view._record_panel in (
                    "activity_context",
                    "literature",
                    "bioactivities",
                    "chemical_classification",
                    "ligand_site_comparisons",
                    "quaternary_interpretation",
                    "assembly_generation",
                ):
                    wire = source._view._explorer.access._objects[
                        source._view.result_ref
                    ]
                    _require_matches(
                        native,
                        wire["explanations"][source._entry.key],
                        "site explanation actual item origin",
                    )
                elif source._view._selection._scientific is not None:
                    from .card_exploration_science import _encode

                    require(
                        equal(
                            _encode(native, "structure_explanation"),
                            _encode(
                                source._view._selection._scientific.explanations[
                                    source._entry.key
                                ],
                                "structure_explanation",
                            ),
                        ),
                        "Structural explanation belongs to a different original item.",
                    )
                if source._view._record_panel == "coverage":
                    params = native["rule"]["parameters"]
                    require(
                        params
                        == {
                            "knowledge_area": source._entry.value["area"],
                            "knowledge_source": source._entry.value["source"],
                        },
                        "Coverage explanation belongs to a different original row.",
                    )
                require(
                    native.get("basis") in ("stored_literal", None),
                    "Unsupported scientific explanation.",
                )
                if "support" in native:
                    require(
                        equal(native["support"], source.support),
                        "Explanation support differs from the original item.",
                    )
                if "stored_conflicts" in native:
                    require(
                        equal(native["stored_conflicts"], source._conflicts),
                        "Explanation conflict context differs.",
                    )
                if source._view._field_panel:
                    from .card_exploration_profiles import alternatives

                    for name, value in alternatives(
                        source._view._explorer, source._entry
                    ).items():
                        require(
                            name in native and equal(native[name], value),
                            "Explanation selected/alternative source context differs.",
                        )
                if source._view._link_panel:
                    require(
                        equal(native.get("link"), source._entry.value),
                        "Original link explanation differs.",
                    )
                if "selection_rules" in native:
                    require(
                        equal(
                            native["selection_rules"],
                            source._view._explorer.access._focal.data.get(
                                "selection_rules", {}
                            ),
                        ),
                        "Explanation selection rules differ.",
                    )


def verify_views(bundle, nodes, *, shared_literals=False, _item_refs=None):
    from .card_knowledge_comparison_origins_v1 import verify as verify_access_origins

    verify_access_origins(bundle, nodes)
    with molecule.verification_scope():
        return _verify_views(
            bundle, nodes, set() if shared_literals else None, _item_refs
        )


def _verify_views(bundle, nodes, literal_items, item_refs):
    from .card_exploration_storage import admitted_view

    owned = {id(view) for view in nodes.values()}
    visited, pending = set(), set()

    for root in nodes.values():
        stack = [(root, False)]
        while stack:
            view, complete = stack.pop()
            if view is None or id(view) in visited:
                continue
            if complete:
                pending.remove(id(view))
                visited.add(id(view))
                continue
            require(
                id(view) in owned and id(view) not in pending,
                "Saved view has a cyclic or foreign back context.",
            )
            pending.add(id(view))
            stack.append((view, True))
            stack.extend(((view._origin, False), (view._explorer._origin, False)))
    for key, view in nodes.items():
        record, access = bundle["views"][key], view._explorer.access
        if (
            comparison.is_view(view)
            or comparison.is_context(view)
            or comparison.is_links(view)
        ):
            comparison.verify_view(view, record)
            continue
        if protein.is_view(view) or protein.is_context(view) or protein.is_links(view):
            protein.verify_view(view, record)
            continue
        if changes.is_view(view) or changes.is_context(view) or changes.is_links(view):
            try:
                if not changes.is_view(view) and view._display_request is not None:
                    # Displayed literal source/link context is not a link click.
                    # Keep the independently frozen scientific parent predicate.
                    changes.verify_literal_view(view, record)
                    _verify_display(view, record)
                else:
                    changes.verify_view(view, record)
            except StorageError as error:
                raise StorageError(f"Sequence-change node {key}: {error}") from error
            continue
        if variant.is_view(view) or variant.is_context(view) or variant.is_links(view):
            try:
                variant.verify_view(view, record)
            except StorageError as error:
                raise StorageError(f"Variant tissue node {key}: {error}") from error
            continue
        if disease.is_view(view) or disease.is_context(view) or disease.is_links(view):
            try:
                disease.verify_view(view, record)
            except StorageError as error:
                raise StorageError(
                    f"Disease association node {key}: {error}"
                ) from error
            continue
        if (
            clinical.is_view(view)
            or clinical.is_context(view)
            or clinical.is_links(view)
        ):
            clinical.verify_view(view, record)
            continue
        if molecule.is_view(view):
            require(
                view.result_ref in bundle["scientific_results"]
                and bundle["scientific_results"][view.result_ref]["focal"]
                == record["focal"],
                "Molecule view lost its original focal/order manifest.",
            )
            molecule.verify_view(view, record)
            continue
        if molecule.is_context(view):
            comparison.verify_molecule_context(view, record)
            continue
        from .card_exploration_literature import (
            is_context as is_literature_context,
        )
        from .card_exploration_literature import (
            is_view as is_literature_view,
        )

        if is_literature_view(view):
            require(
                view.result_ref in bundle["scientific_results"]
                and bundle["scientific_results"][view.result_ref]["focal"]
                == record["focal"],
                "Literature view has no original focal manifest.",
            )
            molecule.verify_literature_view(view, record)
            continue
        if is_literature_context(view):
            molecule.verify_literature_context(view, record)
            continue
        if (
            view._link_panel
            and view.native_payload.get("rule") == "literature_context_links@1"
        ):
            molecule.verify_literature_links(view, record)
            continue
        from .card_exploration_bioactivity_v2 import is_context
        from .card_exploration_bioactivity_v2 import is_view as is_bioactivity_view

        if is_bioactivity_view(view):
            require(
                view.result_ref in bundle["scientific_results"]
                and bundle["scientific_results"][view.result_ref]["focal"]
                == record["focal"],
                "Bioactivity view has no original focal manifest.",
            )
            molecule.verify_bioactivity_view(
                comparison.bioactivity_bridge(view), record
            )
            continue
        if is_context(view):
            molecule.verify_bioactivity_context(
                comparison.bioactivity_bridge(view), record
            )
            continue
        from .card_exploration_chemical import is_view as is_chemical_view
        from .card_exploration_chemical import verify_view as verify_chemical_view

        if is_chemical_view(view):
            verify_chemical_view(view, record)
            continue
        if view._component_navigation is not None:
            require(
                view._link_panel
                and view.native_payload.get("rule")
                in (
                    "assembly_component_list_links@1",
                    "assembly_component_detail_links@1",
                ),
                "Component request attached to an unrelated saved view.",
            )
        from .card_structure_context_v2 import verify_destination

        verify_destination(view)
        from .card_structure_context_v3 import (
            verify_destination as verify_current_destination,
        )

        verify_current_destination(view)
        from .card_ligand_component_links_v1 import (
            verify_destination as verify_ligand_component,
        )

        verify_ligand_component(view)
        from .card_exploration_quaternary import is_view as is_quaternary_view
        from .card_exploration_quaternary import verify_view as verify_quaternary_view
        from .card_exploration_sites import FORMAT as SITE_FORMAT
        from .card_exploration_sites import is_view, verify_view

        if is_assembly_view(view):
            require(
                bundle["format"] == "sabueso.card_exploration@35",
                "Assembly findings in this verifier need original format @12.",
            )
            require(
                view.result_ref in bundle["scientific_results"]
                and bundle["scientific_results"][view.result_ref]["focal"]
                == record["focal"],
                "Assembly result has no original focal manifest.",
            )
            verify_assembly_view(view, record)
            continue
        if is_quaternary_view(view):
            require(
                bundle["format"]
                in ("sabueso.card_exploration@4", "sabueso.card_exploration@35"),
                "Quaternary interpretation requires its original saved format.",
            )
            require(
                view.result_ref in bundle["scientific_results"]
                and bundle["scientific_results"][view.result_ref]["focal"]
                == record["focal"],
                "Quaternary result has no manifest or has a foreign capture.",
            )
            verify_quaternary_view(view, record)
            continue
        if is_view(view):
            require(
                bundle["format"]
                in (
                    SITE_FORMAT,
                    "sabueso.card_exploration@4",
                    "sabueso.card_exploration@35",
                ),
                "Site comparison requires its explicit saved format.",
            )
            require(
                view.result_ref in bundle["scientific_results"]
                and bundle["scientific_results"][view.result_ref]["focal"]
                == record["focal"],
                "Site view has no original scientific manifest or has a foreign focal capture.",
            )
            verify_view(view, record)
            continue
        from .card_exploration_science import _encode_view_payload, _encoding

        require(
            record.get("native_encoding", "json") == _encoding(view),
            "Saved native payload/quantity encoding differs.",
        )
        # Reuse the encoding of the independently reconstructed view in the
        # literal request check. Neither comparison uses the other as proof.
        encoded_payload = canonical_json(_encode_view_payload(view))
        require(
            canonical_json(record["native_payload"]) == encoded_payload,
            "Saved native payload/quantity encoding differs.",
        )
        require(
            admitted_view(view),
            "A required scientific historical verifier is unavailable.",
        )
        require(
            view._field_panel
            in (
                None,
                "function",
                "chemistry",
                "properties",
                "definition",
                "identity",
                "sequence",
                "predicted_structures",
                "sites",
                "ligand_instances",
                "annotated_regions",
                "quaternary_structure",
            )
            and view._record_panel in (None, "classification", "coverage"),
            "Unsupported saved profile adapter.",
        )
        resolved_target = access._resolve(
            view._selection._target["location"], _detach_location=False
        )
        native = _verify_request(view, access, resolved_target, encoded_payload)
        _verify_state(
            view,
            record,
            native,
            access,
            resolved_target[1],
            literal_items,
            item_refs=item_refs.get(key) if item_refs is not None else None,
        )
        _verify_display(view, record)
        _verify_profile(view, native, access, resolved_target[1])
    _verify_support(bundle, nodes)
    from .card_exploration_molecule_activity_v2 import verify_roots

    verify_roots(bundle, nodes)


def _verify_literal_metadata_request(view, access, resolved_target, encoded_payload):
    """Original literal predicates after explicit metadata ownership routing.

    Opaque context/native_payload/explanations keys never select scientific
    interpretation. This is @15 behavior; original readers stay unchanged.
    """
    if encoded_payload is None:
        from .card_exploration_science import _encode_view_payload

        encoded_payload = canonical_json(_encode_view_payload(view))
    native, full = resolved_target
    require(
        canonical_json(
            native.get("native_payload", native)
            if view._record_panel == "coverage"
            else native
        )
        == encoded_payload,
        "Saved native payload differs from its original bound node.",
    )
    if full["kind"] == "card":
        require(
            full["card_ref"] == access._focal.pin
            and full["snapshot_id"] == access._focal.snapshot,
            "Saved target belongs to a different focal capture.",
        )
    context = access._resolve(view._selection._context_location)[0]
    require(
        context["context"]["card_ref"] == access._focal.pin
        and context["context"]["snapshot_id"] == access._focal.snapshot,
        "Saved request context differs from its focal capture.",
    )
    request = context["request"]
    require(
        request["operation"] == view._selection._operation
        and request["text_slice"] == view._selection._slice
        and not view._selection._fields,
        "Saved literal request differs.",
    )
    base_ref = _handle(
        "XR_",
        {
            "format": "literal_access_result@1",
            "inputs": sorted(access._captures),
            "request": request,
        },
    )
    require(
        view._selection.selection_ref
        == _handle(
            "XA_",
            {
                "format": "card_access_selection@1",
                "result_ref": base_ref,
                "request": request,
            },
        ),
        "Saved selection identity differs from its exact request.",
    )
    if view.result_ref != base_ref:
        query = access._resolve(request["location"])[0]["query"]
        require(
            view.result_ref
            == _handle(
                "XR_",
                {
                    "format": "literal_human_search@1",
                    "inputs": sorted(access._captures),
                    "focal": access._focal.snapshot,
                    "text": query,
                },
            ),
            "Saved result identity differs from its captured request.",
        )
    from .card_access import _text_slice, _type

    target = view._selection._target
    if view.result_ref == base_ref:
        expected_target = {
            "node_type": _type(native),
            "size": len(native) if isinstance(native, (dict, list, str)) else None,
            "location": target["location"],
            "owner": {
                key: full[key]
                for key in ("card_ref", "snapshot_id", "result_ref")
                if key in full
            },
        }
        require(
            equal(target, expected_target),
            "Saved machine node owner/type binding differs.",
        )
    else:
        require(set(target) == {"location"}, "Saved literal search target differs.")
    require(
        view._selection._operation
        in ("read", "fields", "catalog:topics", "catalog:selections"),
        "Unsupported saved literal operation.",
    )
    text_slice = _text_slice(view._selection._slice)
    if text_slice is not None:
        require(
            isinstance(native, str) and text_slice["stop"] <= len(native),
            "Saved text slice bounds differ.",
        )
    if (
        view.result_ref == base_ref
        and not view._field_panel
        and not view._record_panel
        and not view._link_panel
    ):
        expected_entries = access._children(native, full)
        if view._selection._slice is not None:
            from .card_access import _Entry

            expected_entries = (_Entry(full, None, native),)
        # Explanations may directly expose their original assertion records.
        source_rows = bool(view._selection._entries) and all(
            entry.location["kind"] == "card"
            and entry.location["segments"]
            and entry.location["segments"][0]["value"] == "source_assertion_store"
            for entry in view._selection._entries
        )
        from .card_exploration_labels import structural_explanation

        structural = structural_explanation(view)
        if structural is not None and (source_rows or not view._selection._entries):
            expected_sources = []
            seen = set()
            for row in structural["support"]["source_assertions"]:
                if row["state"] == "present" and row["id"] not in seen:
                    expected_sources.append(row["location"])
                    seen.add(row["id"])
            require(
                equal(
                    [entry.location for entry in view._selection._entries],
                    expected_sources,
                ),
                "Structural explanation assertion membership differs.",
            )
            return native
        direct_explanation = (
            isinstance(native, dict)
            and native.get("basis") == "stored_literal"
            and (
                source_rows
                or (
                    not view._selection._entries
                    and view._origin is not None
                    and (
                        view._origin._field_panel
                        or view._origin._record_panel == "classification"
                    )
                )
            )
        )
        if direct_explanation:
            ids = []
            for proof in native.get("support", []):
                ids.extend(
                    row["id"]
                    for row in proof.get("statements", [])
                    if row["state"] == "present"
                )
            ids.extend(
                row["id"]
                for name in (
                    "alternative_source_assertions",
                    "unclassified_field_source_assertions",
                )
                for row in native.get(name, [])
                if row["state"] == "present"
            )
            ids = list(dict.fromkeys(ids))
            require(
                [entry.key for entry in view._selection._entries] == ids,
                "Explanation assertion membership differs.",
            )
        elif (
            isinstance(native, dict)
            and native.get("question") == "region_coverage"
            and full["kind"] == "result"
            and not view._selection._entries
        ):
            require(
                view._status == native["outcome"]["status"],
                "Recorded region failure differs.",
            )
        elif view._status == "not_saved":
            require(
                not view._selection._entries
                and isinstance(native, dict)
                and native.get("outcome") == "not_saved",
                "Invalid not-saved selection.",
            )
        else:
            require(
                equal(
                    [entry.location for entry in view._selection._entries],
                    [entry.location for entry in expected_entries],
                ),
                "Literal child membership differs from the captured node.",
            )
    elif view.result_ref != base_ref:
        expected = []
        from .card_access import _Entry

        stack = [_Entry(access._card_location(), None, access._focal.data)]
        while stack:
            entry = stack.pop()
            if (
                entry.key is not None and query.casefold() in str(entry.key).casefold()
            ) or (
                not isinstance(entry.value, (list, dict))
                and query.casefold() in str(entry.value).casefold()
            ):
                expected.append(entry.location)
            if isinstance(entry.value, (list, dict)):
                stack.extend(reversed(access._children(entry.value, entry.location)))
        require(
            equal([entry.location for entry in view._selection._entries], expected),
            "Saved literal search membership differs.",
        )
    return native
