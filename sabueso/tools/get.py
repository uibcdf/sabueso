"""Public direct property lookup from molecular inputs or identifying clues."""

from copy import deepcopy
from dataclasses import replace
from functools import cache

from smonitor import signal

from sabueso._private.argdigest import arg_digest
from sabueso._private.argdigest.argument.hints import digest_hints
from sabueso.core import molecular_query_native as native
from sabueso.core.compound_recognition import (
    assess_copy,
    compound_assignment,
    compound_requested,
    native_graph,
)
from sabueso.core.deposited_compounds import original_components
from sabueso.core.direct_query_chemistry import CompoundLookup
from sabueso.core.direct_query_model import deposited_model, model_context
from sabueso.core.direct_query_protein import (
    DEPOSIT_PROPERTIES,
    ProteinLookup,
    read_source,
    source_failure,
)
from sabueso.core.errors import (
    ArgumentError,
    ConnectorError,
    RecordNotFoundError,
)
from sabueso.core.molecular_properties import (
    PROPERTIES,
    PropertyAnswer,
    SourceCitation,
    property_names,
)
from sabueso.core.molecular_query import (
    UNSET,
    _conditions,
    _properties,
    _query_assignments,
    _query_options,
    _selection,
)
from sabueso.core.quaternary_properties import deposited_assemblies
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.tools.db import rcsb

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
    unichem_client,
    chembl_client,
    chebi_client,
    ccd_client,
    bigsoldb_client,
    partition_client,
    sampl7_client,
    openadmet_client,
    pdbe_kb_client,
    brenda_client,
    signor_client,
    road_client,
    q_biolip_client,
    sabio_rk_client,
    rhea_client,
    bindingdb_client,
    skempi_client,
    ligand_deck,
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
    def project(key, answer):
        return deepcopy(
            getattr(answer, {"value": "value", "source": "sources"}[output])
            if output != "both"
            else replace(answer, property_name=key)
        )

    columns = {key: [project(key, row[key]) for row in rows] for key in keys}
    if scalar:
        columns = {key: col[0] for key, col in columns.items()}
    payload = columns[keys[0]] if len(keys) == 1 else columns
    return (indices, payload) if return_indices else payload


def _incompatible():
    return PropertyAnswer(status="not_applicable")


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


def _assigned_protein(protein, key, accession, binding, tile, row, scope):
    coordinate = binding["coordinate"]
    if coordinate and key == "uniprot_accession" and not protein.hints:
        answer = _deposited_accession(accession, coordinate, tile, row)
    else:
        answer = protein.assigned(
            key,
            accession,
            structure_ref=tile.subject_ref if coordinate else None,
            entry_tile=tile if coordinate else None,
        )
    if answer.value and PROPERTIES[key].positional:
        canonical = (
            protein.assigned("canonical_sequence", accession).value
            if coordinate is not None
            else None
        )
        card = (
            protein.profile_card(accession, tile)
            if key == "ligand_profiles" and coordinate
            else None
        )
        answer = native.place_property(
            key, answer, binding, scope, canonical, card=card
        )
    details = dict(binding)
    if coordinate is not None:
        details["coordinate"] = native.coordinate_summary(coordinate)
    return replace(answer, binding={**details, **(answer.binding or {})})


def _compound_cells(
    compound, scope, system, binding, declaration, read_ccd, context_error
):
    index = binding["molecule_index"]
    details = {
        key: binding[key]
        for key in (
            "molecule_index",
            "entity_index",
            "molecule_type",
            "assignment",
            "coordinate_status",
        )
    }
    if not compound.needed:
        return compound.properties(None, details)
    cid, code, problem = compound_assignment(binding["assignment"])
    if problem:
        return compound.unresolved(
            PropertyAnswer(status="unassigned", reason=problem),
            details,
        )
    details.update(
        assess_copy(
            native_graph(scope.msm, system, index),
            declaration=declaration,
            assigned=binding["assignment"] is not None,
        )
    )
    if details.get("reason"):
        return compound.unresolved(
            context_error
            or PropertyAnswer(status="unassigned", reason=details["reason"]),
            details,
        )
    if "deposited_component" in details:
        if code and code != declaration["component_id"]:
            return compound.unresolved(
                PropertyAnswer(status="ambiguous", reason="conflicting_assignments"),
                details,
            )
        return compound.assigned_component(
            declaration["component_id"],
            None,
            details,
            read_ccd,
            declaration=declaration,
            cid=cid,
        )
    smiles = details["input_smiles"]
    if code:
        return compound.assigned_component(code, smiles, details, read_ccd)
    return compound.properties(smiles, details, cid)


def _protein_cells(protein, keys, scope, system, binding, tile, row, context_error):
    kind = binding["molecule_type"]
    coordinate = binding["coordinate"]
    assignment = binding["assignment"]
    accession, problem = native.protein_assignment(assignment, coordinate)
    details = dict(binding)
    if coordinate is not None:
        details["coordinate"] = native.coordinate_summary(coordinate)
    if kind != "protein":
        answer = (
            _incompatible()
            if kind not in ("unknown", None)
            else PropertyAnswer(
                status="unassigned", reason="protein_identity_unverified"
            )
        )
    elif problem:
        answer = PropertyAnswer(
            status="ambiguous"
            if problem == "conflicting_assignments"
            else "unassigned",
            reason=problem,
        )
    elif row and len(row.get("uniprot_ids", ())) > 1:
        answer = PropertyAnswer(
            status="ambiguous",
            reason="several_deposited_reference_segments",
            binding={
                "deposited_entity": row["entity_id"],
                "references": row["alignments"],
            },
        )
    elif accession:
        return {
            key: _assigned_protein(protein, key, accession, binding, tile, row, scope)
            for key in keys
        }
    elif context_error is not None:
        answer = context_error
    elif row and row.get("uniprot_ids"):
        answer = PropertyAnswer(
            status="unassigned", reason="deposited_reference_unverified"
        )
    else:
        sequence, names = native.protein_observation(
            scope, system, binding["molecule_index"]
        )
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
    deposit_keys = [key for key in keys if key in DEPOSIT_PROPERTIES]
    entry_measurements = None
    proteins = [
        key
        for key in keys
        if "protein" in PROPERTIES[key].card_types and key not in DEPOSIT_PROPERTIES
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
        }
        column = {}
        for key in deposit_keys:
            row = deposited.get(index)
            if scope.types[index] != "protein":
                column[key] = _incompatible()
            elif not tile or not row:
                column[key] = context_error or PropertyAnswer(
                    status="not_queried",
                    reason=reason or DEPOSIT_PROPERTIES[key],
                )
            elif key == "biological_assemblies":
                column[key] = deposited_assemblies(
                    tile, row["coordinate_label_asym_id"]
                )
            else:
                # The entry is shared. Never assign its endpoints to a copy.
                if entry_measurements is None:
                    entry_measurements = tile.get(
                        deposited_ligand_measurements=True, output="both"
                    )
                column[key] = entry_measurements
        if compound.keys and compound_requested(
            scope.types[index], binding["assignment"], components.get(index)
        ):
            column.update(
                _compound_cells(
                    compound,
                    scope,
                    system,
                    binding,
                    components.get(index),
                    read_ccd,
                    context_error,
                )
            )
        remaining = [key for key in proteins if key not in column]
        if remaining:
            column.update(
                _protein_cells(
                    protein,
                    remaining,
                    scope,
                    system,
                    binding,
                    tile,
                    deposited.get(index),
                    context_error,
                )
            )
        for key in keys:
            if key not in column:
                column[key] = _incompatible()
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
    unichem_client=None,
    chembl_client=None,
    chebi_client=None,
    ccd_client=None,
    bigsoldb_client=None,
    partition_client=None,
    sampl7_client=None,
    openadmet_client=None,
    ph=None,
    assay_species=None,
    solvent=None,
    temperature=None,
    pdbe_kb_client=None,
    brenda_client=None,
    signor_client=None,
    road_client=None,
    q_biolip_client=None,
    sabio_rk_client=None,
    rhea_client=None,
    bindingdb_client=None,
    skempi_client=None,
    ligand_deck=None,
    ligand=None,
    store=None,
    skip_digestion=False,
    **flags,
):
    """Read named properties directly from a molecular input or identifying clues.

    One Boolean property flag returns one column. A molecular input preserves
    the MolSysMT selection's order and repeated molecule indices. Name and taxon
    clues alone return one answer per property. Use output="both" for supporting
    statements, unresolved candidates and source coverage. Filter solubility
    and molar_solubility by solvent name or by an exact temperature or
    inclusive pair of temperatures with units. Supply partition_client for
    logd and partition_coefficients. Only logd uses ph (one value or inclusive
    bounds). For pka supply partition_client, sampl7_client or both.
    Supply sampl7_client for intrinsic_solubility estimates or
    chemical_stability percentages with exposure conditions and
    openadmet_client for kinetic_solubility, microsomal_clearance,
    caco2_permeability, caco2_efflux_ratio and fraction_unbound.
    Only microsomal_clearance uses assay_species (human, rat or mouse).
    Requests for ChEMBL and ChEBI
    properties follow UniChem links after PubChem identity verification.
    A PDB input or a native system with coordinate_source can identify a
    deposited ligand through its CCD record. Inspect deposited_component
    and chemical_check in the detailed binding for the scope of that link.
    Request interface_mutations for paired SKEMPI interface measurements.
    Request enzyme_modulators to read BRENDA roles after protein identification.
    Request regulatory_relations or activity_regulators for SIGNOR once
    the primary UniProt accession and a supported organism are known.
    Inhibitors and activators request BRENDA and ChEMBL. Ligand measurements
    and affinities request ChEMBL and BindingDB with identity lookups.
    Binding sites request PDBe-KB and the UniProt annotations. Use reported_sites
    for the same lookup with catalytic annotations and residue labels. Reported
    ligands combine PDBe-KB with the assay sources. Request ligand_profiles
    to include BRENDA roles and read sites, assays and explicit effects by
    exact ligand, including measurements from a verified input entry.
    Request ligand_site_links
    to compare the exact tested records against independent sites using a
    supplied ligand_deck. Include CCD Cards in this Deck to check ligand_copies
    against the original model. Request ligand_effects
    for explicit roles with their own measurements from ChEMBL or roles from
    BRENDA and independent site observations from PDBe-KB. The functional_effects
    report combines ligand and role requests. Request enzyme_activity
    for UniProt regulation and activity mentions alongside ligand_effects.
    Request SKEMPI separately.
    Include kinetic_participants or enzyme_kinetics
    explicitly to include SABIO-RK in a direct lookup.
    Request q_biolip_sites for assembly sites attributed to a single accession.
    Request reaction_participants for the Rhea records linked by UniProt.
    Request reaction_ligand_links to compare those participants with PDBe-KB,
    ChEMBL and BindingDB. Supply ligand_deck for cross-database identities.
    Request enzyme_kinetics for SABIO-RK entries under the HITS terms for
    internal non-commercial research. Check each experimental construct.
    Request road_sites to read the ROAD nonredundant table (14.5 MB online).
    For direct protein reports such as ligand_site_links, supply a KnowledgeStore
    or its path as store to retain the exact supporting protein Cards. Save a
    supplied ligand Deck separately under the name of your choice.
    """
    keys = _properties("cards", property_names("cards", direct=True), flags)
    filters = _conditions(keys, solvent, temperature, ph, assay_species)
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
        unichem_client,
        chembl_client,
        chebi_client,
        ccd_client,
        bigsoldb_client,
        partition_client,
        sampl7_client,
        openadmet_client,
        pdbe_kb_client,
        brenda_client,
        signor_client,
        road_client,
        q_biolip_client,
        sabio_rk_client,
        rhea_client,
        bindingdb_client,
        skempi_client,
        ligand_deck,
        skip_digestion=skip_digestion,
    )
    from sabueso.core.effect_properties import REPORTS, check_ligand_deck
    from sabueso.core.ligand_selection import check, prepare

    check(keys, ligand)
    ligand, ligand_deck = prepare(ligand, ligand_deck)

    if store is not None:
        from sabueso._private.argdigest.argument.store import digest_store

        if not set(keys) <= REPORTS:
            raise ArgumentError(
                argument="store",
                reason="Use store with direct protein report properties.",
            )
        store = digest_store(store, caller=__name__ + ".get")

    effect_options = dict(
        store=store,
        keys=keys,
        signor_client=signor_client,
        rhea_client=rhea_client,
        ligand_deck=check_ligand_deck(ligand_deck, keys),
        ligand=ligand,
        chembl_client=chembl_client,
        bindingdb_client=bindingdb_client,
        skempi_client=skempi_client,
        unichem_client=unichem_client,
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
            brenda_client,
            road_client,
            q_biolip_client,
            sabio_rk_client,
            **effect_options,
        )
        row = {
            key: (
                PropertyAnswer(
                    status="not_queried",
                    reason=DEPOSIT_PROPERTIES[key],
                )
                if key in DEPOSIT_PROPERTIES
                else protein.candidates(key, protein.clues(), {"hints": hints})
                if "protein" in PROPERTIES[key].card_types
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
        msm,
        hints,
        uniprot_client,
        uniparc_client,
        sequence_references,
        pdbe_kb_client,
        brenda_client,
        road_client,
        q_biolip_client,
        sabio_rk_client,
        **effect_options,
    )
    compound = CompoundLookup(
        keys if form in (NATIVE, PDB, SMILES) else (),
        pubchem_client,
        bigsoldb_client,
        filters,
        partition_client=partition_client,
        sampl7_client=sampl7_client,
        openadmet_client=openadmet_client,
        unichem_client=unichem_client,
        chembl_client=chembl_client,
        chebi_client=chebi_client,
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
    definitions = getattr(ccd_client, "definitions", ())
    scope = native.NativeScope(
        system,
        select,
        capture_groups=positional,
        assigned_entities=assignments or (),
        ligand_deck=ligand_deck
        if any(PROPERTIES[k].places_ligands for k in keys)
        else None,
        definitions=definitions
        if isinstance(definitions, (set, frozenset, tuple, list))
        else (),
    )
    if assignments and any(i >= scope.n_entities for i in assignments):
        raise ArgumentError("Entity index out of range.", argument="entity_assignments")
    coords = {}, {}, None, None
    failure = None
    protein_keys = [key for key in keys if "protein" in PROPERTIES[key].card_types]
    check_components = compound.needed and any(
        scope.check_component(i) for i in scope.indices
    )
    if (
        (protein_keys and any(scope.types[i] == "protein" for i in scope.indices))
        or (check_components and coordinate_source is not None)
    ) and (deposit is not None or coordinate_source is not None):
        try:
            coords = model_context(
                scope,
                system,
                client,
                deposit=deposit,
                coordinate_source=coordinate_source,
                positional=positional,
                include_components=check_components and coordinate_source is not None,
                card_for=protein.card_for
                if any(key not in DEPOSIT_PROPERTIES for key in protein_keys)
                else None,
            )
        except (ConnectorError, RecordNotFoundError, OSError) as exc:
            failure = source_failure(exc)
    components = (
        original_components(scope, system, *deposit)
        if deposit is not None and check_components
        else {i: row for i, row in coords[0].items() if "component_id" in row}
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
    accession = native.primary_accession(system) if form == UNIPROT else None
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
    if form == SMILES:
        text = system.removeprefix("smiles:")
        row = compound.properties(text, {"input_smiles": text, "molecule_index": 0})
        return indices, {
            key: row[key] if key in row else _incompatible() for key in keys
        }
    for key in keys:
        if "protein" not in PROPERTIES[key].card_types:
            row[key] = _incompatible()
        elif key in DEPOSIT_PROPERTIES:
            row[key] = PropertyAnswer(
                status="not_queried", reason=DEPOSIT_PROPERTIES[key]
            )
        elif accession is not None:
            row[key] = protein.assigned(key, accession)
        else:
            sequence = native.protein_sequence(msm, topology)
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
