"""Public direct property lookup from molecular inputs or identifying clues."""

from copy import deepcopy
from dataclasses import replace
from functools import cache

from smonitor import signal

from sabueso._private.argdigest import arg_digest
from sabueso._private.argdigest.argument.hints import digest_hints
from sabueso.core import molecular_query_native as native
from sabueso.core.direct_query_chemistry import (
    ccd_structure,
    compound_reading,
    native_smiles,
    normalized_smiles,
)
from sabueso.core.direct_query_model import (
    deposited_components,
    deposited_model,
    model_context,
)
from sabueso.core.direct_query_protein import (
    ProteinLookup,
    primary_accession,
    protein_sequence,
    read_source,
    source_failure,
)
from sabueso.core.errors import (
    ArgumentError,
    ConnectorError,
    RecordNotFoundError,
    StorageError,
)
from sabueso.core.molecular_properties import (
    PROPERTIES,
    PropertyAnswer,
    SourceCitation,
    property_names,
)
from sabueso.core.molecular_query import (
    UNSET,
    _properties,
    _query_assignments,
    _query_options,
    _selection,
)
from sabueso.core.quaternary_properties import deposited_assemblies
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.tools.db import rcsb
from sabueso.tools.db._mirror import client_for

PDB = "string:pdb_id"
UNIPROT = "string:uniprot_id"
SMILES = "string:smiles"
NATIVE = "molsysmt.MolSys"
SEQUENCES = ("string:amino_acids_1", "string:amino_acids_3")


@arg_digest()
def _options(
    molecular_system,
    hints,
    entity_assignments,
    coordinate_source,
    sequence_references,
    rcsb_client,
    uniprot_client,
    uniparc_client,
    pubchem_client,
    ccd_client,
    bigsoldb_client,
    pdbe_kb_client,
    skip_digestion=False,
):
    return (
        molecular_system,
        hints,
        entity_assignments,
        coordinate_source,
        sequence_references,
    )


def _form(msm, system):
    if isinstance(system, str):
        prefix, sep, value = system.partition(":")
        if sep and prefix.lower() in {"pdb_id", "pdb", "pdbid"}:
            system = "pdb_id:" + rcsb.pdb_accession(system)
    from molsysmt._private.smonitor import ArgumentError as ProviderArgumentError

    try:
        form = msm.get_form(system)
    except (ProviderArgumentError, ValueError, TypeError) as exc:
        raise ArgumentError(
            "Unsupported molecular input.", argument="molecular_system"
        ) from exc
    if form not in (PDB, UNIPROT, SMILES, NATIVE, *SEQUENCES):
        raise ArgumentError("Unsupported molecular form.", argument="molecular_system")
    return system, form


def _output(keys, rows, indices, scalar, output, return_indices):
    def project(answer):
        return deepcopy(
            getattr(answer, {"value": "value", "source": "sources"}[output])
            if output != "both"
            else answer
        )

    columns = {key: [project(row[key]) for row in rows] for key in keys}
    if scalar:
        columns = {key: col[0] for key, col in columns.items()}
    payload = columns[keys[0]] if len(keys) == 1 else columns
    return (indices, payload) if return_indices else payload


def _incompatible():
    return PropertyAnswer(status="not_applicable")


def _smiles_read(lookup, text, cid=None):
    if isinstance(lookup, PropertyAnswer):
        return lookup, {}
    normalized = normalized_smiles(text) if text is not None else None
    if normalized is None and text is not None:
        return PropertyAnswer(status="unassigned", reason="invalid_smiles"), {}
    if cid is None and normalized is None:
        return PropertyAnswer(
            status="unassigned", reason="chemical_representation_unavailable"
        ), {}
    result = lookup(normalized, cid)
    if isinstance(result, PropertyAnswer):
        return result, {}
    return result


def _pubchem_cid(assignment):
    prefix = "pubchem:"
    identifier = (assignment or {}).get("identifier", "")
    cid = identifier.removeprefix(prefix)
    if (
        identifier.startswith(prefix)
        and cid.isascii()
        and cid.isdecimal()
        and int(cid) > 0
    ):
        return cid
    return None


def _compound_lookup(pubchem_client, bigsoldb_client):
    if bigsoldb_client is None:
        try:
            bigsoldb_client = client_for("bigsoldb")
        except (StorageError, OSError, ValueError) as exc:
            return PropertyAnswer(status="unavailable", reason=str(exc))
    if bigsoldb_client is None:
        return PropertyAnswer(status="not_queried", reason="BigSolDB_not_configured")

    @cache
    def read(method, identifier):
        return read_source(method, identifier, client=pubchem_client)

    by_cid = {}

    def measurements(cid, card):
        if cid not in by_cid:
            by_cid[cid] = PROPERTIES["solubility"].reader(
                card, card.pinned_ref(), cite=True, client=bigsoldb_client
            )
        return by_cid[cid]

    @cache
    def lookup(normalized, cid):
        return read_source(compound_reading, read, normalized, measurements, cid=cid)

    return lookup


def _deposited_accession(accession, coordinate, tile, row):
    entry = tile.subject_ref.split(":", 1)[1]
    record_id = f"{entry}:{row['entity_id']}"
    native_source = tile.source_entry().sources[0]
    assertion = make_source_assertion(
        "identifiers.uniprot",
        accession,
        "RCSB PDB",
        record_id,
        native_source["retrieved_at"],
        subject_ref=tile.subject_ref,
    )
    citation = SourceCitation(
        "RCSB PDB",
        record_id,
        assertion["id"],
        tile.pinned_ref(),
        locator=deepcopy(row["locators"]),
        revision=coordinate["entry_revision"],
    )
    assertion["source"]["version"] = coordinate["entry_revision"]
    assertion["source_metadata"] = {"locators": citation.locator}
    return PropertyAnswer(
        accession, [citation], "known", binding={"assignment_assertion": assertion}
    )


def _assigned_protein(protein, key, accession, binding, tile, row):
    coordinate = binding["coordinate"]
    if coordinate and key == "uniprot_accession" and not protein.hints:
        answer = _deposited_accession(accession, coordinate, tile, row)
    else:
        answer = protein.assigned(
            key, accession, structure_ref=tile.subject_ref if coordinate else None
        )
    if answer.value and PROPERTIES[key].positional:
        value = deepcopy(answer.value)
        verified = coordinate
        if (
            coordinate
            and protein.assigned("canonical_sequence", accession).value
            != coordinate["reference_sequence"]
        ):
            verified = None
        for item in value:
            native.place(
                item,
                {**binding, "coordinate": verified},
                binding["molecule_index"],
                binding["selected_groups"],
            )
        answer = replace(answer, value=value)
    details = {k: v for k, v in binding.items() if k != "selected_groups"}
    if coordinate is not None:
        details["coordinate"] = native.coordinate_summary(coordinate)
    return replace(answer, binding={**details, **(answer.binding or {})})


def _compound_cell(compound, scope, system, binding, declaration, read_ccd):
    if binding["molecule_type"] not in ("small molecule", "unknown", None):
        return _incompatible()
    index = binding["molecule_index"]
    details = {
        key: binding[key] for key in ("molecule_index", "entity_index", "assignment")
    }
    if isinstance(compound, PropertyAnswer):
        return replace(compound, binding=details)
    cid = _pubchem_cid(binding["assignment"])
    smiles, chemistry, gap = native_smiles(scope, system, index)
    details.update(chemistry=chemistry, input_smiles=smiles)
    if (
        gap
        and declaration
        and not chemistry.get("crossing_bonds")
        and not chemistry.get("invalid_bonds")
    ):
        smiles, capture = ccd_structure(read_ccd, declaration)
        details.update(deposited_component=declaration, **capture)
        if isinstance(smiles, PropertyAnswer):
            return replace(smiles, binding=details)
        details["input_smiles"] = smiles
    elif gap and (
        cid is None or chemistry.get("crossing_bonds") or chemistry.get("invalid_bonds")
    ):
        return PropertyAnswer(status="unassigned", reason=gap, binding=details)
    answer, verified = _smiles_read(compound, smiles, cid)
    return replace(answer, binding={**details, **verified})


def _protein_cells(protein, keys, scope, system, binding, tile, row, context_error):
    kind = binding["molecule_type"]
    coordinate = binding["coordinate"]
    assignment = binding["assignment"]
    accession = primary_accession((assignment or {}).get("identifier"))
    declared = primary_accession(coordinate["identifier"]) if coordinate else None
    details = {k: v for k, v in binding.items() if k != "selected_groups"}
    if coordinate and "outside_fragment" in coordinate:
        details["coordinate"] = native.coordinate_summary(coordinate)
    if kind != "protein":
        answer = (
            _incompatible()
            if kind not in ("unknown", None)
            else PropertyAnswer(
                status="unassigned", reason="protein_identity_unverified"
            )
        )
    elif declared and accession and declared != accession:
        answer = PropertyAnswer(status="ambiguous", reason="conflicting_assignments")
    elif row and len(row.get("uniprot_ids", ())) > 1:
        answer = PropertyAnswer(
            status="ambiguous",
            reason="several_deposited_reference_segments",
            binding={
                "deposited_entity": row["entity_id"],
                "references": row["alignments"],
            },
        )
    elif declared or accession:
        return {
            key: _assigned_protein(
                protein, key, declared or accession, binding, tile, row
            )
            for key in keys
        }
    elif context_error is not None:
        answer = context_error
    else:
        (groups,) = scope.msm.get(
            system,
            element="molecule",
            selection=[binding["molecule_index"]],
            group_index=True,
        )
        names = scope.msm.get(
            system, element="group", selection=groups, group_name=True
        )
        sequence = protein_sequence(scope.msm, system, names)
        if sequence:
            result = protein.exact(sequence)
            return {key: protein.candidates(key, result, details) for key in keys}
        answer = PropertyAnswer(
            status="unassigned",
            reason="no_lossless_sequence_projection",
            binding={"observed_groups": names},
        )
    answer = replace(answer, binding={**details, **(answer.binding or {})})
    return dict.fromkeys(keys, answer)


def _native_rows(
    system,
    scope,
    keys,
    protein,
    compound,
    assignments,
    coordinates,
    context_error,
    components,
    read_ccd,
):
    bindings, deposited, tile, reason = coordinates
    assemblies_requested = "biological_assemblies" in keys
    proteins = [
        key
        for key in keys
        if PROPERTIES[key].direct_route == "protein" and key != "biological_assemblies"
    ]
    rows = {}
    for index in scope.indices:
        if index in rows:
            yield rows[index]
            continue
        entity = scope.entities[index]
        binding = {
            "molecule_index": index,
            "entity_index": int(entity) if entity is not None else None,
            "molecule_type": scope.types[index],
            "hints": protein.hints,
            "assignment": (assignments or {}).get(entity),
            "coordinate": bindings.get(index),
            "coordinate_status": reason,
            "selected_groups": scope.selected_groups,
        }
        column = {}
        if assemblies_requested:
            row = deposited.get(index)
            if scope.types[index] != "protein":
                assembly = _incompatible()
            elif tile and row:
                assembly = deposited_assemblies(tile, row["coordinate_label_asym_id"])
            else:
                assembly = context_error or PropertyAnswer(
                    status="not_queried",
                    reason=reason or "explicit_pdb_assembly_context_required",
                )
            column["biological_assemblies"] = assembly
        if compound is not None:
            column["solubility"] = _compound_cell(
                compound, scope, system, binding, components.get(index), read_ccd
            )
        if proteins:
            column.update(
                _protein_cells(
                    protein,
                    proteins,
                    scope,
                    system,
                    binding,
                    tile,
                    deposited.get(index),
                    context_error,
                )
            )
        rows[index] = column
        yield column


@signal(tags=["api", "property"])
def get(
    molecular_system=None,
    *,
    hints=None,
    selection=UNSET,
    return_indices=False,
    output="value",
    entity_assignments=None,
    coordinate_source=None,
    sequence_references=None,
    rcsb_client=None,
    uniprot_client=None,
    uniparc_client=None,
    pubchem_client=None,
    ccd_client=None,
    bigsoldb_client=None,
    pdbe_kb_client=None,
    skip_digestion=False,
    **flags,
):
    """Read named properties directly from a molecular input or identifying clues.

    One Boolean property flag returns one column. A molecular input preserves
    the MolSysMT selection's order and repeated molecule indices. Name and taxon
    clues alone return one answer per property. Use output="both" for supporting
    statements, unresolved candidates and source coverage.
    """
    keys = _properties("cards", property_names("cards", direct=True), flags)
    output, return_indices = _query_options(
        output, return_indices, skip_digestion=skip_digestion
    )
    system, hints, assignments, coordinate_source, sequence_references = _options(
        molecular_system,
        hints,
        entity_assignments,
        coordinate_source,
        sequence_references,
        rcsb_client,
        uniprot_client,
        uniparc_client,
        pubchem_client,
        ccd_client,
        bigsoldb_client,
        pdbe_kb_client,
        skip_digestion=skip_digestion,
    )
    hints = digest_hints(hints)
    assignments = _query_assignments(assignments, skip_digestion=skip_digestion)
    select = "all" if selection is UNSET else _selection(selection)
    if system is None:
        if set(hints) != {"name", "taxon_id"}:
            raise ArgumentError(
                "Supply a molecular input or both protein clues.", argument="hints"
            )
        if (
            selection is not UNSET
            or return_indices
            or assignments
            or coordinate_source is not None
        ):
            raise ArgumentError(
                "Selection, indices and assignments require a molecular input."
            )
        protein = ProteinLookup(
            None,
            hints,
            uniprot_client,
            uniparc_client,
            sequence_references,
            pdbe_kb_client,
        )
        row = {
            key: (
                PropertyAnswer(
                    status="not_queried",
                    reason="explicit_pdb_assembly_context_required",
                )
                if key == "biological_assemblies"
                else protein.candidates(key, protein.clues(), {"hints": hints})
                if PROPERTIES[key].direct_route == "protein"
                else _incompatible()
            )
            for key in keys
        }
        return _output(keys, [row], None, True, output, return_indices)

    msm = native.provider()
    system, form = _form(msm, system)
    if form != NATIVE and (assignments or coordinate_source is not None):
        raise ArgumentError(
            "Independent assignments require a native molecular system."
        )
    if select == []:
        return _output(keys, [], [], False, output, return_indices)
    protein = ProteinLookup(
        msm, hints, uniprot_client, uniparc_client, sequence_references, pdbe_kb_client
    )
    compound = (
        _compound_lookup(pubchem_client, bigsoldb_client)
        if "solubility" in keys
        else None
    )
    if form not in (NATIVE, PDB):
        indices, row = _single_input(msm, system, form, select, keys, protein, compound)
        return _output(
            keys, [row for _ in indices], indices, False, output, return_indices
        )

    deposit = None
    client = rcsb_client or rcsb.OnlineRCSBClient()
    if form == PDB:
        system, container, checksum = deposited_model(
            msm, client, rcsb.pdb_accession(system)
        )
        deposit = container, checksum
    positional = any(PROPERTIES[key].positional for key in keys)
    scope = native.NativeScope(system, select, capture_groups=positional)
    if assignments and any(i >= scope.n_entities for i in assignments):
        raise ArgumentError("Entity index out of range.", argument="entity_assignments")
    coords = {}, {}, None, None
    failure = None
    protein_requested = any(PROPERTIES[key].direct_route == "protein" for key in keys)
    if (
        scope.indices
        and protein_requested
        and (deposit is not None or coordinate_source is not None)
    ):
        try:
            coords = model_context(
                scope,
                system,
                client,
                deposit=deposit,
                coordinate_source=coordinate_source,
                positional=positional,
            )
        except (ConnectorError, RecordNotFoundError, OSError) as exc:
            failure = source_failure(exc)
    components = (
        deposited_components(scope, system, *deposit)
        if deposit is not None and callable(compound) and scope.indices
        else {}
    )

    @cache
    def read_ccd(method, identifiers):
        return read_source(method, identifiers, client=ccd_client)

    rows = list(
        _native_rows(
            system,
            scope,
            keys,
            protein,
            compound,
            assignments,
            coords,
            failure,
            components,
            read_ccd,
        )
    )
    return _output(keys, rows, scope.indices, False, output, return_indices)


def _single_input(msm, system, form, selection, keys, protein, compound):
    topology = None
    accession = primary_accession(system) if form == UNIPROT else None
    if form in SEQUENCES:
        topology = msm.convert(system, to_form="molsysmt.Topology")
    if selection == "all":
        indices = [0]
    elif isinstance(selection, list):
        if any(index != 0 for index in selection):
            raise ArgumentError("Molecule index out of range.", argument="selection")
        indices = selection
    else:
        if topology is None and accession is not None:
            envelope = protein.entry(accession, required=True)
            sequence = (envelope["record"].get("sequence") or {}).get("value")
            if not isinstance(sequence, str) or not sequence:
                raise ConnectorError(
                    f"UniProt {accession} did not supply the sequence needed for this selection."
                )
            topology = msm.convert(
                "amino_acids_1:" + sequence,
                to_form="molsysmt.Topology",
            )
        elif topology is None:
            topology = msm.convert(system, to_form="molsysmt.MolSys")
            if msm.get(topology, n_molecules=True) != 1:
                raise ArgumentError("Use molecule index 0 for a multicomponent SMILES.")
        indices = native._selected(msm, topology, selection, "molecule")
    row = {}
    if not indices:
        return indices, row
    for key in keys:
        if form == SMILES and PROPERTIES[key].direct_route == "compound":
            text = system.removeprefix("smiles:")
            answer, binding = _smiles_read(compound, text)
            row[key] = replace(
                answer, binding={**binding, "input_smiles": text, "molecule_index": 0}
            )
        elif form == SMILES or PROPERTIES[key].direct_route == "compound":
            row[key] = _incompatible()
        elif key == "biological_assemblies":
            row[key] = PropertyAnswer(
                status="not_queried", reason="explicit_pdb_assembly_context_required"
            )
        elif accession is not None:
            row[key] = protein.assigned(key, accession)
        else:
            sequence = protein_sequence(msm, topology)
            row[key] = (
                protein.candidates(
                    key,
                    protein.exact(sequence),
                    {"molecule_index": 0, "hints": protein.hints},
                )
                if sequence
                else PropertyAnswer(
                    status="unassigned",
                    reason="no_lossless_sequence_projection",
                    binding={
                        "observed_groups": msm.get(
                            topology, element="group", group_name=True
                        )
                    },
                )
            )
    return indices, row
