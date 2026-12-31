"""Native molecule order and checked placement of source annotations."""

from collections import defaultdict
from gzip import GzipFile
from hashlib import file_digest, sha256
from io import BytesIO
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory
from zlib import error as DeflateError

from depdigest import dep_digest

from sabueso.mappings.uniparc import AMINO_ACIDS, REFERENCE
from sabueso.tools.db._rcsb_entry import revision

from .compound_recognition import COMPOUND_TYPES, NAMED_COMPOUND_TYPES
from .errors import ArgumentError, LibraryNotFoundError


@dep_digest("molsysmt")
def provider():
    import molsysmt

    return molsysmt


def molecule_topology(msm, system):
    return msm.get(
        system,
        element="molecule",
        output_type="dictionary",
        molecule_id=True,
        molecule_type=True,
        entity_index=True,
    )


def topology_signature(msm, system, topology):
    groups = msm.get(
        system,
        element="group",
        output_type="dictionary",
        group_id=True,
        group_name=True,
        chain_index=True,
        molecule_index=True,
    )
    chains = msm.get(system, element="chain", chain_id=True)
    return tuple(tuple(v) for v in (*topology.values(), *groups.values(), chains))


def _selected(msm, system, selection, element):
    result = msm.select(system, selection=selection, element=element)
    if result is None or any(
        not isinstance(i, Integral) or isinstance(i, bool) for i in result
    ):
        raise ArgumentError("Expected one flat native selection.", argument="selection")
    return [int(i) for i in result]


class NativeScope:
    def __init__(
        self,
        system,
        selection,
        *,
        capture_groups,
        assigned_entities=(),
        definitions=(),
        ligand_deck=None,
    ):
        self.msm = provider()
        from molsysmt.native import MolSys

        if not isinstance(system, MolSys):
            raise ArgumentError(
                "Expected a native MolSys.", argument="molecular_system"
            )
        if isinstance(selection, str) and " within " in selection:
            if self.msm.get(system, n_structures=True) != 1:
                raise ArgumentError(
                    "A spatial selection requires a single-frame system.",
                    argument="selection",
                )
        self.indices = _selected(self.msm, system, selection, "molecule")
        self.topology = molecule_topology(self.msm, system)
        self.types = self.topology["molecule_type"]
        self.entities = self.topology["entity_index"]
        self.assigned_entities = frozenset(assigned_entities)
        self.definitions = (
            frozenset(definitions)
            if any(self.types[i] in NAMED_COMPOUND_TYPES for i in self.indices)
            else frozenset()
        )
        self.n_entities = self.msm.get(system, n_entities=True)
        self.selected_groups = (
            frozenset(_selected(self.msm, system, selection, "group"))
            if capture_groups and isinstance(selection, str) and selection != "all"
            else None
        )
        self.ligands = None
        if (
            ligand_deck is not None
            and capture_groups
            and any(self.types[i] == "protein" for i in self.indices)
        ):
            from .ligand_copy_placement import LigandCopies

            self.ligands = LigandCopies(ligand_deck, assigned_entities)

    def check_component(self, index, code=None):
        """Narrow a proposed check once the original model supplies the code."""
        kind = self.types[index]
        if kind in COMPOUND_TYPES:
            return True
        return kind in NAMED_COMPOUND_TYPES and (
            self.entities[index] in self.assigned_entities
            or (bool(self.definitions) if code is None else code in self.definitions)
        )


def _rows(container, category):
    table = container.getObj(category)
    if table is None:
        return []
    return [
        dict(zip(table.getAttributeList(), row, strict=True))
        for row in table.getRowList()
    ]


def _atom_scope(msm, system):
    return msm.get(
        system,
        element="atom",
        output_type="dictionary",
        atom_id=True,
        atom_name=True,
        group_index=True,
        molecule_index=True,
        chain_index=True,
    )


def _reference_position(regions, position):
    positions = {
        r["ref_beg_seq_id"] + position - r["entity_beg_seq_id"]
        for r in regions
        if r["entity_beg_seq_id"] <= position < r["entity_beg_seq_id"] + r["length"]
    }
    return next(iter(positions)) if len(positions) == 1 else None


def _accession_coverage(observed, expected, regions):
    """Retain two source mappings when every deposited span fits its RCSB counterpart."""
    if not observed or len(observed) != len(expected):
        return None
    if any(type(value) is not int for span in expected for value in span):
        return None
    deposited, rcsb = sorted(observed), sorted(expected)
    for spans in (deposited, rcsb):
        next_entity = next_reference = 1
        for entity, reference, length in spans:
            if entity < next_entity or reference < next_reference or length < 1:
                return None
            next_entity, next_reference = entity + length, reference + length
    for (entity, reference, length), (start, ref_start, total) in zip(
        deposited, rcsb, strict=True
    ):
        offset = entity - start
        if offset != reference - ref_start or offset < 0 or offset + length > total:
            return None
    return {
        "rule": "deposited_accession_coverage@1",
        "scope": "molecule_only",
        "deposited_spans": [
            {"entity_beg_seq_id": entity, "ref_beg_seq_id": ref, "length": length}
            for entity, ref, length in observed
        ],
        "rcsb_spans": regions,
    }


def _axes(container, tile, *, allow_accession_only=False):
    """Read chains whose archive and RCSB reference declarations agree."""
    inventory = tile.source_entry().inventory
    if inventory["status"] != "complete":
        return {}, {}
    references = _rows(container, "struct_ref")
    spans = _rows(container, "struct_ref_seq")
    chains = {r["id"]: str(r["entity_id"]) for r in _rows(container, "struct_asym")}
    axes = {}
    accession_coverage = {}
    for row in inventory["entities"]:
        ids = row.get("uniprot_ids", [])
        if len(ids) != 1:
            continue
        accession = ids[0]
        alignments = [
            a["aligned_regions"]
            for a in row["alignments"]
            if a["reference_database_name"] == "UniProt"
            and a["reference_database_accession"] == accession
        ]
        entity_refs = [r for r in references if str(r["entity_id"]) == row["entity_id"]]
        refs = [
            r
            for r in entity_refs
            if r["db_name"] == "UNP"
            and r["pdbx_db_accession"] == accession
            and r.get("pdbx_db_isoform") in (None, ".", "?")
        ]
        if len(alignments) != 1 or len(refs) != 1:
            continue
        regions = alignments[0]
        reference = refs[0]
        single_accession = len(row["alignments"]) == 1 and all(
            ref is reference
            or (
                ref["db_name"] == "PDB"
                and ref["pdbx_db_accession"] == inventory["entry_id"]
            )
            for ref in entity_refs
        )
        sequence = "".join(reference["pdbx_seq_one_letter_code"].split())
        for instance in row["instances"]:
            label = instance["asym_id"]
            author_ids = instance.get("auth_asym_ids", [])
            if chains.get(label) != row["entity_id"] or len(author_ids) != 1:
                continue
            author = author_ids[0]
            chain_spans = [
                s
                for s in spans
                if s["ref_id"] == reference["id"] and s["pdbx_strand_id"] == author
            ]
            observed = [
                (
                    int(s["seq_align_beg"]),
                    int(s["db_align_beg"]),
                    int(s["seq_align_end"]) - int(s["seq_align_beg"]) + 1,
                )
                for s in chain_spans
                if s["pdbx_db_accession"] == accession
                and str(s["pdbx_PDB_id_code"]).upper() == tile.subject_ref.split(":")[1]
                and int(s["db_align_end"]) - int(s["db_align_beg"])
                == int(s["seq_align_end"]) - int(s["seq_align_beg"])
            ]
            expected = [
                (r["entity_beg_seq_id"], r["ref_beg_seq_id"], r["length"])
                for r in regions
            ]
            if not expected or set(expected) != set(observed):
                if (
                    not allow_accession_only
                    or not single_accession
                    or len(chain_spans) != len(observed)
                ):
                    continue
                if any(
                    value not in (None, ".", "?")
                    for span in chain_spans
                    for key, value in span.items()
                    if key.endswith("_ins_code")
                ):
                    continue
                coverage = _accession_coverage(observed, expected, regions)
                if coverage is None:
                    continue
                accession_coverage[label] = coverage
            axes[label] = (row["entity_id"], accession, author, regions, sequence)
    return axes, accession_coverage


def coordinate_bindings(
    scope,
    system,
    source,
    tiles,
    *,
    capture_groups,
    card_for=None,
    include_components=False,
):
    """Bind the original single-model input to a matching captured PDB entry."""
    if not any(t.kind == "pdb_entry" for t in tiles):
        return {}, "missing_entry_tile"
    msm = scope.msm
    path = Path(source)
    with path.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    container = msm.convert(str(path), to_form="mmcif.PdbxContainers.DataContainer")
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != digest:
            return {}, "coordinate_file_changed"
    return _archive_bindings(
        scope,
        system,
        container,
        digest,
        tiles,
        capture_groups=capture_groups,
        allow_fragment=True,
        check_positions=True,
        card_for=card_for,
        include_components=include_components,
    )


def captured_coordinate_bindings(
    scope,
    system,
    source,
    tiles,
    *,
    capture_groups,
    include_deposited=False,
    include_components=False,
    construct_axis=False,
    card_for=None,
):
    """Check the native system against an archive model held by the Deck."""
    from sabueso.tools.db.rcsb import COORDINATE_REFERENCE_EXPANDED_BYTES

    try:
        with GzipFile(fileobj=BytesIO(source)) as stream:
            data = stream.read(COORDINATE_REFERENCE_EXPANDED_BYTES + 1)
    except (OSError, EOFError, DeflateError):
        return {}, "coordinate_reference_unreadable"
    if len(data) > COORDINATE_REFERENCE_EXPANDED_BYTES:
        return {}, "coordinate_reference_too_large"
    with TemporaryDirectory(prefix="sabueso-coordinate-reference-") as scratch:
        path = Path(scratch) / "reference.bcif"
        path.write_bytes(data)
        container = scope.msm.convert(
            str(path), to_form="mmcif.PdbxContainers.DataContainer"
        )
    return _archive_bindings(
        scope,
        system,
        container,
        sha256(source).hexdigest(),
        tiles,
        capture_groups=capture_groups,
        check_positions=True,
        include_deposited=include_deposited,
        include_components=include_components,
        construct_axis=construct_axis,
        card_for=card_for,
    )


def _same_positions(msm, system, original):
    from numpy import array_equal, isfinite
    from pyunitwizard import get_value

    actual = get_value(msm.get(system, coordinates=True), to_unit="angstrom")
    recorded = get_value(msm.get(original, coordinates=True), to_unit="angstrom")
    return isfinite(actual).all() and array_equal(actual, recorded)


def _fragment_groups(scope, system, original, atoms, parent_atoms):
    """Verify one contiguous extraction of whole protein groups against its parent."""
    msm = scope.msm
    if list(scope.types) != ["protein"] or msm.get(system, n_chains=True) != 1:
        return None, "coordinate_topology_mismatch"
    source_ids = parent_atoms["atom_id"]
    by_id = dict(zip(source_ids, parent_atoms["group_index"], strict=True))
    ids = atoms["atom_id"]
    identifiers = set(ids)
    if (
        len(ids) == 0
        or len(ids) >= len(source_ids)
        or len(by_id) != len(source_ids)
        or len(identifiers) != len(ids)
        or not identifiers.issubset(by_id)
    ):
        return None, "coordinate_atom_scope_mismatch"
    groups = sorted({by_id[i] for i in ids})
    if groups[-1] - groups[0] + 1 != len(groups):
        return None, "fragment_groups_not_contiguous"
    parent_molecules = set(
        msm.get(original, element="group", selection=groups, molecule_index=True)
    )
    if len(parent_molecules) != 1:
        return None, "coordinate_topology_mismatch"
    expected = msm.extract(original, element="group", selection=groups)
    if topology_signature(
        msm, expected, molecule_topology(msm, expected)
    ) != topology_signature(msm, system, scope.topology):
        return None, "coordinate_topology_mismatch"
    if atoms != _atom_scope(msm, expected) or msm.get(
        system, element="atom", atom_type=True
    ) != msm.get(expected, element="atom", atom_type=True):
        return None, "coordinate_atom_scope_mismatch"
    if any(msm.get(system, element="atom", alternate_location=True) or []) or any(
        msm.get(expected, element="atom", alternate_location=True) or []
    ):
        return None, "unsupported_fragment_alternate_locations"
    if not _same_positions(msm, system, expected):
        return None, "coordinate_positions_mismatch"

    return (parent_molecules.pop(), groups), None


def _local_fragment_binding(parent, parent_molecule, groups):
    # Resolve ambiguity on the parent axis before projecting to local indices.
    local_indices = {group: index for index, group in enumerate(groups)}
    placements = {}
    outside = set()
    for position, location in parent["groups"].items():
        if location is None:
            placements[position] = None
        elif location[0] in local_indices:
            placements[position] = (local_indices[location[0]], 0)
        else:
            outside.add(position)
    return {
        **parent,
        "rule": "pdb_coordinate_fragment_correspondence@1",
        "parent_molecule_index": int(parent_molecule),
        "parent_group_range": [int(groups[0]), int(groups[-1])],
        "groups": placements,
        "outside_fragment": outside,
    }


def _archive_bindings(
    scope,
    system,
    container,
    digest,
    tiles,
    *,
    capture_groups,
    check_positions=False,
    original=None,
    include_deposited=False,
    include_components=False,
    allow_fragment=False,
    construct_axis=False,
    card_for=None,
):
    msm = scope.msm
    entries = _rows(container, "entry")
    revisions = _rows(container, "pdbx_audit_revision_history")
    if len(entries) != 1 or not revisions:
        return {}, "coordinate_revision_unavailable"
    entry = f"pdb:{str(entries[0]['id']).upper()}"
    latest = revision(max(revisions, key=lambda x: int(x["ordinal"])))
    matches = {
        t.pinned_ref(): t
        for t in tiles
        if t.kind == "pdb_entry"
        and t.subject_ref == entry
        and latest is not None
        and tuple(t.revision or ()) == latest
    }
    if len(matches) != 1:
        return {}, "entry_revision_mismatch" if not matches else "ambiguous_entry_tile"
    tile = next(iter(matches.values()))
    atoms = _rows(container, "atom_site")
    if not atoms or {str(r["pdbx_PDB_model_num"]) for r in atoms} != {"1"}:
        return {}, "unsupported_coordinate_model"
    from .deposited_alternates import UNLABELLED, check_active_observations

    alternate = any(row["label_alt_id"] not in UNLABELLED for row in atoms)
    if alternate and not check_positions:
        return {}, "alternate_locations_require_coordinate_verification"
    if msm.get(system, n_structures=True) != 1:
        return {}, "coordinate_scope_mismatch"
    if original is None:
        original = msm.convert(container, get_missing_bonds=not check_positions)
    different_topology = original is not system and topology_signature(
        msm, original, molecule_topology(msm, original)
    ) != topology_signature(msm, system, scope.topology)
    if different_topology and not allow_fragment:
        return {}, "coordinate_topology_mismatch"
    native = _atom_scope(msm, system)
    original_atoms = native if original is system else _atom_scope(msm, original)
    fragment = None
    if different_topology:
        fragment, reason = _fragment_groups(
            scope, system, original, native, original_atoms
        )
        if reason:
            return {}, reason
        native = original_atoms
    by_id = {str(row["id"]): row for row in atoms}
    if len(by_id) != len(atoms):
        return {}, "coordinate_atom_scope_mismatch"
    rule = (
        "pdb_captured_coordinate_correspondence@1"
        if check_positions
        else "pdb_coordinate_correspondence@1"
    )
    if alternate:
        if any(
            native[field] != original_atoms[field]
            for field in native
            if field != "atom_id"
        ):
            return {}, "coordinate_atom_scope_mismatch"
        # A fragment has already been checked against the default extraction.
        # Verify the complete parent inventory, including sites outside it.
        reason = check_active_observations(
            msm,
            original if fragment is not None else system,
            original,
            native["atom_id"],
            original_atoms["atom_id"],
            by_id,
        )
        if reason is not None:
            return {}, reason
        rule = "pdb_captured_alternate_coordinate_correspondence@1"
    else:
        if (
            native != original_atoms
            or len(native["atom_id"]) != len(atoms)
            or set(native["atom_id"]) != by_id.keys()
        ):
            return {}, "coordinate_atom_scope_mismatch"
        if (
            check_positions
            and original is not system
            and fragment is None
            and not _same_positions(msm, system, original)
        ):
            return {}, "coordinate_positions_mismatch"

    if construct_axis:
        # Read label_seq_id only after verifying every original atom and position.
        # UniProt alignments may contain gaps or refer to another accession.
        from .construct_coordinates import deposited_groups
        from .construct_query import _same_declarations

        header = tile.source_entry().sources[1]["record"]["categories"]
        if not _same_declarations(container, header):
            return {}, "coordinate_declaration_mismatch"
        return deposited_groups(native, by_id, tile), None
    axes, accession_coverage = _axes(
        container, tile, allow_accession_only=include_deposited and not capture_groups
    )
    copy_owners = {label: set() for label in accession_coverage}
    atom_groups = defaultdict(list)
    labels = defaultdict(set)
    for atom_id, molecule, group, chain in zip(
        native["atom_id"],
        native["molecule_index"],
        native["group_index"],
        native["chain_index"],
        strict=True,
    ):
        row = by_id[atom_id]
        label = row["label_asym_id"]
        if label in copy_owners:
            copy_owners[label].add(molecule)
        if molecule is None or (fragment is not None and molecule != fragment[0]):
            continue
        labels[molecule].add(label)
        if capture_groups and label in axes:
            atom_groups[molecule].append((row, group, chain))

    projections_by_label = {}
    if card_for is not None:
        from .construct_query import projections

        indices = {fragment[0]} if fragment is not None else set(scope.indices)
        selected = {
            next(iter(names)): index
            for index, names in labels.items()
            if index in indices
            and len(names) == 1
            and (fragment is not None or scope.types[index] == "protein")
        }
        # Simple accession matches need no additional record. A gapped
        # construct may need the exact Card even for a molecule-only read.
        if not capture_groups:
            selected = {
                label: index for label, index in selected.items() if label not in axes
            }
        if selected:
            projections_by_label = projections(
                tile, container, native, by_id, selected, card_for
            )

    bindings = {}
    for molecule, local_labels in labels.items():
        if len(local_labels) != 1:
            continue
        label = next(iter(local_labels))
        projection = projections_by_label.get(label)
        if projection and projection["status"] == "verified":
            bindings[molecule] = {
                **projection,
                "rule": rule,
                "tile_ref": tile.pinned_ref(),
                "file_sha256": digest,
                "entry": entry,
                "entry_revision": latest,
                "label_asym_id": label,
            }
            continue
        if label not in axes or (
            label in copy_owners
            and (
                copy_owners[label] != {molecule}
                or scope.types[molecule] not in {"protein", "peptide"}
            )
        ):
            if include_deposited:
                bindings[molecule] = {"label_asym_id": label, "identifier": None}
            continue
        ent, accession, author, regions, sequence = axes[label]
        groups = defaultdict(set)
        native_positions = defaultdict(set)
        for raw, group, chain in atom_groups[molecule]:
            deposited_position = raw["label_seq_id"]
            if (
                group is None
                or chain is None
                or str(raw["label_entity_id"]) != ent
                or raw["auth_asym_id"] != author
                or (
                    not isinstance(deposited_position, Integral)
                    and not str(deposited_position).isdigit()
                )
            ):
                continue
            position = _reference_position(regions, int(deposited_position))
            if position is None:
                continue
            # Include the full author locator to detect collisions and insertion codes.
            locator = (str(raw["auth_seq_id"]), str(raw["pdbx_PDB_ins_code"]))
            groups[position].add((int(group), int(chain), locator))
            native_positions[int(group)].add(position)
        bindings[molecule] = {
            "identifier": f"uniprot:{accession}",
            **(
                {"accession_coverage": accession_coverage[label]}
                if label in accession_coverage
                else {}
            ),
            "rule": rule,
            "tile_ref": tile.pinned_ref(),
            "file_sha256": digest,
            "entry": entry,
            "entry_revision": latest,
            "label_asym_id": label,
            "entity_id": ent,
            "reference_sequence": sequence,
            "groups": {
                position: next(iter(values))[:2]
                if len(values) == 1
                and len(native_positions[next(iter(values))[0]]) == 1
                else None
                for position, values in groups.items()
            },
        }
        if projection:
            # An accession may still be known when the residue axis is unsafe.
            bindings[molecule]["projection_failure"] = projection
            bindings[molecule]["groups"] = {}
    if fragment is not None:
        parent_molecule, groups = fragment
        if parent_molecule not in bindings:
            return {}, "fragment_reference_unverified"
        return {
            0: _local_fragment_binding(
                bindings[parent_molecule], parent_molecule, groups
            )
        }, None
    if check_positions and (
        include_components or (scope.ligands and scope.ligands.has_cards)
    ):
        from .deposited_compounds import component_checks

        args = scope, system, original, container, digest, native, by_id, tile
        try:
            components = component_checks(
                *args,
                include_selected=include_components,
                partners=scope.ligands,
            )
            if scope.ligands:
                scope.ligands.capture(scope, system, tile, components)
        except LibraryNotFoundError:
            if not scope.ligands:
                raise
            # Preserve the protein reading if only the optional partner check
            # needs RDKit. Independently requested compounds keep their own gate.
            scope.ligands.unavailable = "ligand_chemistry_unavailable"
            components = component_checks(*args) if include_components else {}
        # The partner search must never widen the subject selection or enable
        # an unnamed ion or lipid in an unrelated compound query.
        if include_components:
            bindings.update(
                {
                    i: components[i]
                    for i in scope.indices
                    if i in components
                    and scope.check_component(i, components[i]["component_id"])
                }
            )
    return bindings, None


def primary_accession(identifier):
    """Normalize an explicit UniProt primary accession without stripping a version."""
    if not isinstance(identifier, str):
        return None
    prefix, sep, key = identifier.strip().partition(":")
    if sep and prefix.lower() not in ("uniprot", "uniprot_id"):
        return None
    accession = (key if sep else prefix).upper()
    match = REFERENCE.fullmatch(accession)
    return accession if match and not (match["revision"] or match["isoform"]) else None


def protein_assignment(assignment, coordinate):
    """A verified coordinate and a primary accession must agree when both are given."""
    assigned = primary_accession((assignment or {}).get("identifier"))
    declared = primary_accession((coordinate or {}).get("identifier"))
    if declared and assigned and declared != assigned:
        return None, "conflicting_assignments"
    if assignment and not assigned:
        return None, "unsupported_protein_assignment"
    return declared or assigned, None


def protein_sequence(msm, system, groups=None):
    from molsysmt._private.smonitor import ArgumentError as ProviderArgumentError

    names = (
        groups
        if groups is not None
        else msm.get(system, element="group", group_name=True)
    )
    if not names or any(not isinstance(name, str) or len(name) != 3 for name in names):
        return None
    codes = "".join(names)
    try:
        sequence = msm.convert("amino_acids_3:" + codes, to_form="string:amino_acids_1")
    except (ProviderArgumentError, KeyError, ValueError):
        return None
    sequence = sequence.removeprefix("amino_acids_1:")
    if not sequence or len(sequence) != len(names) or set(sequence) - AMINO_ACIDS:
        return None
    restored = msm.convert("amino_acids_1:" + sequence, to_form="string:amino_acids_3")
    if restored.removeprefix("amino_acids_3:").upper() == codes.upper():
        return sequence
    return None


def protein_observation(scope, system, index):
    """Project this copy only when its ordered group names round-trip."""
    (groups,) = scope.msm.get(
        system, element="molecule", selection=[index], group_index=True
    )
    names = scope.msm.get(system, element="group", selection=groups, group_name=True)
    return protein_sequence(scope.msm, system, names), names


def observed_protein_sequence(scope, system, index):
    try:
        sequence = scope.msm.convert(
            system,
            selection=f"molecule_index == {index}",
            to_form="string:amino_acids_1",
        )
    except (ValueError, TypeError, KeyError):
        return None
    if isinstance(sequence, str) and set(sequence) <= set("ACDEFGHIKLMNOPQRSTUVWY"):
        return sequence or None
    return None


def coordinate_summary(coordinate):
    """Public source references and selection scope for a detailed property answer."""
    return {
        key: value
        for key, value in coordinate.items()
        if key not in {"groups", "outside_fragment", "reference_sequence"}
    }


def place_property(key, answer, binding, scope, canonical, *, card=None):
    """Project detached annotations only against the verified sequence of this copy."""
    from copy import deepcopy
    from dataclasses import replace

    from .molecular_properties import PROPERTIES

    coordinate = binding.get("coordinate")
    if coordinate is not None and canonical != coordinate["reference_sequence"]:
        binding = {**binding, "coordinate": None}
    definition = PROPERTIES[key]
    rows = deepcopy(answer.value)
    partners = scope.ligands if definition.places_ligands else None
    conflicts = partners.conflicts(card) if partners else ()
    results = []
    for index, row in enumerate(rows):
        if partners and (
            key == "ligand_site_links"
            or (
                key in {"ligand_effects", "enzyme_activity"}
                and row["effect_scope"] == "assay_action"
            )
        ):
            row["ligand_copies"] = partners.measured(row, binding, conflicts)
            results.append((index, row["ligand_copies"]))
        for item in definition.positional_items(row):
            place(item, binding, binding["molecule_index"], scope.selected_groups)
            if item.get("contact_rule") == "rcsb_ligand_contacts@1":
                from .ligand_contact_placement import contact_placements

                item["contact_placements"] = contact_placements(item, binding, card)
                if partners:
                    item["ligand_copies"] = partners.instance(item, binding, conflicts)
                    results.append((index, item["ligand_copies"]))
    sources = (
        partners.citations(answer.sources, results)
        if results and answer.sources
        else answer.sources
    )
    return replace(answer, value=rows, sources=sources)


def place(item, binding, molecule, selected_groups):
    coord = binding.get("coordinate")
    positions = item["positions"]
    if positions is None:
        item["placements"] = [{"status": "unmapped", "molecule_index": molecule}]
        return
    placements = []
    for position in positions:
        row = {
            "reference_position": position,
            "molecule_index": molecule,
            "chain_index": None,
            "group_index": None,
            "status": "unmapped",
        }
        if coord is not None and item["reference"] == coord["identifier"]:
            groups = coord["groups"]
            if failure := coord.get("projection_failure"):
                row["reason"] = failure["reason"]
                if failure["status"] == "ambiguous":
                    row["status"] = "ambiguous"
            elif position in coord.get("outside_fragment", ()):
                row["status"] = "outside_fragment"
            elif position not in groups:
                row["status"] = "unrepresented"
            elif groups[position] is None:
                row["status"] = "ambiguous"
            else:
                group, chain = groups[position]
                row["chain_index"] = chain
                if selected_groups is None or group in selected_groups:
                    row.update(group_index=group, status="placed")
                else:
                    row["status"] = "outside_selection"
            row["rule"] = coord["rule"]
            if "construct" in coord:
                from .construct_query import explain

                explain(row, coord["construct"])
        placements.append(row)
    item["placements"] = placements
