"""Build Deck occurrences from one declared or represented molecular inventory."""

from collections import Counter
from copy import deepcopy
from numbers import Integral

from sabueso._private.argdigest import arg_digest
from sabueso.core.aggregator import build_card_from_mapping
from sabueso.core.card import make_card_id
from sabueso.core.compound_recognition import (
    CHEMICAL_RULE,
    COMPOUND_TYPES,
    broken_connectivity,
    ccd_code,
    ccd_representation,
    compound_assignment,
    graph_matches,
    identity_support,
    ligand_chemistry,
    ligand_smiles,
    native_graph,
    normalized_smiles,
    pubchem_cid,
    pubchem_representation,
)
from sabueso.core.deck import ENTITY_INVENTORY_KIND, Deck
from sabueso.core.errors import (
    ConnectorError,
    NotArchivedError,
    OfflineError,
    RecordNotFoundError,
    ResponseTooLargeError,
)
from sabueso.core.relationship_store import make_relationship
from sabueso.core.snapshot import canonical_json, digest
from sabueso.core.source_acquisition import capture_acquisitions
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.tools.db import rcsb
from sabueso.tools.resolve import resolve
from sabueso.tools.tile import pdb_tile


class _CapturedRCSB:
    """Serve the build's existing source record to the protein structure mapper."""

    def __init__(self, envelope):
        self._envelope = envelope

    def fetch_structure(self, pdb_id):
        if pdb_id != self._envelope["query"]["pdb_id"]:
            raise RecordNotFoundError(f"The captured entry is not {pdb_id}.")
        return deepcopy(self._envelope["record"]), self._envelope["retrieved_at"]


def _kind(row):
    kind = row["kind"]
    if kind == "polymer" and (row.get("polymer_type") or "").startswith("polypeptide"):
        return "protein"
    if kind in ("protein", "peptide", "small_molecule"):
        return kind
    return "molecular_entity"


def _local_card(scope, row, source, retrieved_at):
    subject = f"local:{scope}:{row['occurrence']}"
    assertion = make_source_assertion(
        "molecular_entity.declaration",
        {
            key: row[key]
            for key in ("entity_id", "kind", "description", "component_id", "instances")
            if key in row
        },
        source,
        subject,
        retrieved_at,
        source_type="database" if source == "RCSB PDB" else "supplied_input",
        subject_ref=subject,
    )
    assertion["source_metadata"] = {"locators": deepcopy(row["locators"])}
    mapping = {"source_assertions": [assertion]}
    kind = _kind(row)
    return build_card_from_mapping(
        mapping,
        meta={"entity_type": kind},
        card_id=make_card_id(kind, subject),
        entity_subjects=[subject],
    )


def _external_query(row):
    accessions = row.get("uniprot_ids", [])
    if len(accessions) == 1:
        return f"uniprot:{accessions[0]}"
    component = row.get("component_id")
    if row["kind"] == "non-polymer" and component:
        return f"pdb.ligand:{component}"
    return None


def _external_card(query, **options):
    try:
        card, resolution = resolve(query, **options)
    except (RecordNotFoundError, ConnectorError) as exc:
        return None, {"status": "unavailable", "reason": str(exc), "query": query}
    return card, {
        "status": "resolved" if card is not None else resolution.status,
        "query": query,
        "reason": "source_assignment"
        if card is not None
        else "external_resolution_incomplete",
        "candidates": resolution.candidates
        or resolution.decision.get("candidates", []),
        **(
            {"structure_match": deepcopy(resolution.decision["structure"])}
            if "structure" in resolution.decision
            else {}
        ),
    }


def _record_deposited_entity(card, row, entry, retrieved_at):
    """Retain the deposited occurrence as support for the molecular link."""
    subject = card.id.split(":", 2)[-1]
    deposit = f"pdb:{entry.accession}"
    declaration = {
        key: deepcopy(row[key])
        for key in ("entity_id", "kind", "component_id", "instances")
    }
    source = make_source_assertion(
        "pdb_entry.deposited_entity",
        declaration,
        "RCSB PDB",
        f"{entry.accession}:{row['entity_id']}",
        retrieved_at,
        subject_ref=deposit,
    )
    source["source_metadata"] = {"locators": deepcopy(row["locators"])}
    card.source_assertion_store.add(source)
    card.relationship_store.add(
        make_relationship(
            subject,
            "observed_in",
            deposit,
            declaration,
            [source["id"]],
        )
    )


def _record_reference_names(card, graph):
    """Retain names explicitly attached to the Card's UniProt subject."""
    accession = (card.get("identifiers.uniprot") or {}).get("value")
    canonical = (card.get("names.canonical_name") or {}).get("value")
    if not accession:
        return
    field = card.get("names.synonyms") or {}
    values = list(field.get("value", ()))
    ids = list(field.get("source_assertion_ids", ()))
    original_count = len(ids)
    for entity_index, entity in enumerate(
        graph["record"].get("polymer_entities") or []
    ):
        for reference_index, native in enumerate(entity.get("uniprots") or []):
            if (native.get("rcsb_uniprot_container_identifiers") or {}).get(
                "uniprot_id"
            ) != accession:
                continue
            node = (native.get("rcsb_uniprot_protein") or {}).get("name") or {}
            name = node.get("value")
            if not isinstance(name, str) or not name.strip() or name == canonical:
                continue
            value = {"name": name, "kind": "alternative_name"}
            assertion = make_source_assertion(
                "names.synonyms",
                value,
                "RCSB PDB",
                f"{graph['query']['pdb_id']}:{entity_index}:{accession}",
                graph["retrieved_at"],
                subject_ref=f"uniprot:{accession}",
            )
            assertion["source_metadata"] = {
                "record_path": [
                    "polymer_entities",
                    entity_index,
                    "uniprots",
                    reference_index,
                    "rcsb_uniprot_protein",
                    "name",
                ],
                "native_name": deepcopy(node),
            }
            identifier = card.source_assertion_store.add(assertion)
            if value not in values:
                values.append(value)
            if identifier not in ids:
                ids.append(identifier)
    if len(ids) != original_count:
        card.set("names.synonyms", values, ids)


def _build_pdb_deck(query, rcsb_client, uniprot_client, ccd_client):
    from sabueso.resolver import EntityResolver

    client = rcsb_client
    if client is None and isinstance(query, str):
        client = rcsb.OnlineRCSBClient()
    entry = (
        query
        if isinstance(query, rcsb.EntryResult)
        else rcsb.explore_entry(query, scope="deposited", client=client)
    )
    inventory = entry.inventory
    graph, *_ = entry.sources
    tile = pdb_tile(entry)
    tile_ref = tile.pinned_ref()
    scope = digest(
        canonical_json(
            [
                entry.accession,
                inventory["revision"] or graph["record"],
                inventory["status"],
            ]
        )
    )
    resolver = EntityResolver(uniprot_client, rcsb_client=_CapturedRCSB(graph))
    resolved = {}
    cards = []
    rows = inventory.pop("entities")
    for position, row in enumerate(rows):
        row["occurrence"] = position
        external = _external_query(row)
        if external and external not in resolved:
            options = (
                {"resolver": resolver, "structures": [entry.accession]}
                if external.startswith("uniprot:")
                else {"ccd_client": ccd_client, "unichem": False}
            )
            resolved[external] = _external_card(external, **options)
            if external.startswith("uniprot:") and resolved[external][0] is not None:
                _record_reference_names(resolved[external][0], graph)
        if external:
            card, outcome = resolved[external]
        else:
            outcome = {
                "status": "ambiguous"
                if len(row.get("uniprot_ids", ())) > 1
                else "local",
                "reason": "several_deposited_assignments"
                if len(row.get("uniprot_ids", ())) > 1
                else "no_external_assignment",
                "candidates": row.get("uniprot_ids", []),
            }
            card = None
        if card is None:
            card = _local_card(scope, row, "RCSB PDB", graph["retrieved_at"])
        if (
            external is None
            or not external.startswith("uniprot:")
            or outcome["status"] != "resolved"
        ):
            _record_deposited_entity(card, row, entry, graph["retrieved_at"])
        row["resolution"] = outcome
        cards.append(card)
    for row, card in zip(rows, cards, strict=True):
        row["card_ref"] = card.pinned_ref()
        row["tile_ref"] = tile_ref
    deck = Deck(
        cards,
        meta={
            "kind": ENTITY_INVENTORY_KIND,
            "entity_inventory": {
                **inventory,
                "input": "pdb_entry",
                "origin": tile_ref,
                "rows": rows,
                "member_occurrences": list(range(len(rows))),
            },
            "tiles": {tile_ref: tile.to_dict()},
        },
    )

    # A requested component definition can be checked independently of
    # UniProt availability. Ordinary component-only reads stay lightweight.
    def needs_reference(row, card):
        if row["resolution"]["status"] != "resolved":
            return False
        if len(row.get("uniprot_ids", ())) == 1:
            return True
        code = row.get("component_id")
        return bool(code) and any(
            "ccd_definition" in card.source_assertion_store.get(ref)["asserted_value"]
            for ref in identity_support(f"pdb.ligand:{code}", card)
        )

    fetch_reference = getattr(client, "fetch_coordinate_reference", None)
    if (
        fetch_reference is not None
        and inventory["status"] == "complete"
        and tile.revision is not None
        and any(
            needs_reference(row, card) for row, card in zip(rows, cards, strict=True)
        )
    ):
        try:
            reference = fetch_reference(entry.accession)
        except NotArchivedError:
            deck._coordinate_reference_status = "coordinate_reference_not_archived"
        except OfflineError:
            deck._coordinate_reference_status = "coordinate_reference_offline"
        except ResponseTooLargeError:
            deck._coordinate_reference_status = "coordinate_reference_too_large"
        except (ConnectorError, RecordNotFoundError):
            deck._coordinate_reference_status = "coordinate_reference_unavailable"
        else:
            if (
                isinstance(reference, bytes)
                and 0 < len(reference) <= rcsb.COORDINATE_REFERENCE_BYTES
            ):
                deck._coordinate_reference = reference
            elif isinstance(reference, bytes) and reference:
                deck._coordinate_reference_status = "coordinate_reference_too_large"
            else:
                deck._coordinate_reference_status = "coordinate_reference_unreadable"
    return deck


def _native_inventory(molsys, msm):
    from sabueso.core.molecular_query_native import protein_sequence

    # Keep one row per entity even if reassignment left an empty index.
    ids, names, kinds, chains, molecules = msm.get(
        molsys,
        element="entity",
        selection=list(range(msm.get(molsys, n_entities=True))),
        entity_id=True,
        entity_name=True,
        entity_type=True,
        chain_index=True,
        molecule_index=True,
    )
    chain_ids, chain_names = msm.get(
        molsys, element="chain", chain_id=True, chain_name=True
    )
    molecule_ids, molecule_names, molecule_kinds = msm.get(
        molsys,
        element="molecule",
        molecule_id=True,
        molecule_name=True,
        molecule_type=True,
    )
    all_ids = Counter(str(value) for value in ids if value not in (None, "", ".", "?"))
    rows = []
    for index, (entity_id, name, kind, indices, molecule_indices) in enumerate(
        zip(ids, names, kinds, chains, molecules, strict=True)
    ):
        ident = str(entity_id) if entity_id not in (None, "", ".", "?") else None
        kind = str(kind) if kind is not None else "unknown"
        instances = []
        for ci in indices:
            if not isinstance(ci, Integral):
                continue
            selection = f"entity_index == {index} and chain_index == {ci}"
            instance = {
                "asym_id": str(chain_ids[ci]) if chain_ids[ci] is not None else None,
                "auth_asym_ids": [str(chain_names[ci])]
                if chain_names[ci] is not None
                else [],
                "chain_index": int(ci),
            }
            group_ids, group_names = msm.get(
                molsys,
                element="group",
                selection=selection,
                group_id=True,
                group_name=True,
            )
            instance["groups"] = [
                {"id": str(gid), "name": str(gn)}
                for gid, gn in zip(group_ids, group_names, strict=True)
            ]
            if kind in ("protein", "peptide") and len(group_ids):
                sequence = protein_sequence(msm, molsys, group_names)
                if sequence:
                    instance["observed_sequence"] = sequence
                    instance["sequence_rule"] = "molsysmt_ordered_chain_groups@1"
                else:
                    instance["sequence_projection"] = {
                        "status": "unavailable",
                        "reason": "no_lossless_sequence_projection",
                    }
            instances.append(instance)
        rows.append(
            {
                "occurrence": index,
                "entity_id": ident,
                "entity_id_status": "missing"
                if ident is None
                else "repeated"
                if all_ids[ident] != 1
                else "stated",
                "kind": kind,
                "description": str(name) if name is not None else None,
                "instances": instances,
                "molecule_instances": [
                    {
                        "index": int(mi),
                        "id": molecule_ids[mi],
                        "name": molecule_names[mi],
                        "type": molecule_kinds[mi],
                    }
                    for mi in molecule_indices
                    if isinstance(mi, Integral)
                ],
                "locators": [
                    {"representation": "molsys_topology", "entity_index": index}
                ],
            }
        )
    return rows


def _build_molsys_deck(
    molsys,
    uniprot_client,
    uniparc_client,
    pubchem_client,
    ccd_client,
    entity_assignments,
    sequence_references,
):
    from uuid import uuid4
    from weakref import ref

    from depdigest import dep_digest

    from sabueso.core.molecular_query_native import (
        molecule_topology,
        topology_signature,
    )

    @dep_digest("molsysmt")
    def provider():
        import molsysmt as msm

        return msm

    msm = provider()
    rows = _native_inventory(molsys, msm)
    atom_groups = {}
    for atom_index, entity_index in enumerate(
        msm.get(molsys, element="atom", entity_index=True)
    ):
        if isinstance(entity_index, Integral):
            atom_groups.setdefault(entity_index, []).append(atom_index)
    if set(entity_assignments or {}) - set(range(len(rows))):
        from sabueso.core.errors import ArgumentError

        raise ArgumentError(
            "An assignment refers to an entity outside the input.",
            argument="entity_assignments",
        )
    capture = uuid4().hex
    cards = []
    candidate_cards = {}
    for row in rows:
        card, outcome = _native_resolution(
            molsys,
            msm,
            row,
            uniprot_client,
            uniparc_client,
            pubchem_client,
            ccd_client,
            entity_assignments,
            sequence_references,
            atom_groups.get(row["occurrence"], []),
            candidate_cards,
        )
        if card is None:
            card = _local_card(capture, row, "Molecular input", "supplied")
        row["resolution"] = outcome
        row["card_ref"] = card.pinned_ref()
        cards.append(card)
    deck = Deck(
        cards,
        meta={
            "kind": ENTITY_INVENTORY_KIND,
            "entity_inventory": {
                "input": "molsys",
                "scope": "represented",
                "capture": capture,
                "origin": None,
                "status": "complete",
                "rows": rows,
                "member_occurrences": list(range(len(rows))),
            },
            **({"candidate_cards": candidate_cards} if candidate_cards else {}),
        },
    )
    signature = topology_signature(msm, molsys, molecule_topology(msm, molsys))
    try:
        deck._native_query_input = (ref(molsys), signature)
    except TypeError:
        # Other native forms can be read through an explicit assignment.
        pass
    return deck


def _native_resolution(
    molsys,
    msm,
    row,
    uniprot_client,
    uniparc_client,
    pubchem_client,
    ccd_client,
    entity_assignments,
    sequence_references,
    atom_indices,
    candidate_cards,
):
    from sabueso.core.molecular_query_native import protein_assignment
    from sabueso.resolver import EntityResolver
    from sabueso.tools.sequence import find_protein_candidates

    assignment = (entity_assignments or {}).get(row["occurrence"])
    if assignment is not None:
        protein = row["kind"] in ("protein", "peptide")
        if protein:
            accession, problem = protein_assignment(assignment, None)
        else:
            cid, code, problem = compound_assignment(assignment)
        if problem or not row["molecule_instances"]:
            return None, {
                "status": "local",
                "reason": problem or "missing_molecule_membership",
                "query": assignment["identifier"],
                "assignment": deepcopy(assignment),
            }
        if protein:
            card, result = _external_card(
                f"uniprot:{accession}",
                resolver=EntityResolver(uniprot_client),
            )
        else:
            query = f"pdb.ligand:{code}" if code else f"pubchem:{cid}"
            card, result = _external_card(
                query,
                pubchem_client=pubchem_client,
                ccd_client=ccd_client,
                unichem=False,
            )
            if card:
                card, result = _checked_assignment(
                    msm, molsys, row, query, card, result, candidate_cards
                )
        return card, {**result, "assignment": deepcopy(assignment)}

    outcome = {"status": "local", "reason": "no_independent_molecular_assignment"}
    if row["kind"] in ("protein", "peptide"):
        if sequence_references:
            outcome["alignment_candidates"] = _alignment_candidates(
                msm, row, sequence_references
            )
        reports = {}
        for instance in row["instances"]:
            sequence = instance.get("observed_sequence")
            if uniparc_client is not None and sequence and sequence not in reports:
                reports[sequence] = find_protein_candidates(
                    sequence,
                    uniparc_client=uniparc_client,
                    uniprot_client=uniprot_client,
                )
        if uniparc_client is not None:
            outcome["sequence_candidates"] = list(reports.values())
    if row["kind"] in COMPOUND_TYPES and atom_indices:
        return _native_ligand(
            molsys,
            msm,
            row["molecule_instances"],
            atom_indices,
            pubchem_client,
            outcome,
            candidate_cards,
        )
    return None, outcome


def _alignment_candidates(msm, row, references):
    from sabueso.core.sequence_alignment import measurements

    catalogue = {
        "entries": len(references),
        "digest": digest(
            canonical_json(
                {
                    accession: {
                        "source": record["source"],
                        "sequence": record["sequence"],
                        "record": record.get("record"),
                        "version": record.get("version"),
                    }
                    for accession, record in references.items()
                }
            )
        ),
    }
    comparisons = []
    for instance in row["instances"]:
        query = instance.get("observed_sequence")
        if not query:
            continue
        candidates = []
        for accession, reference in references.items():
            sequence = reference["sequence"]
            aligned_query, aligned_reference = msm.topology.get_sequence_alignment(
                f"amino_acids_1:{query}",
                reference_molecular_system=f"amino_acids_1:{sequence}",
            )
            candidates.append(
                {
                    "accession": accession,
                    "source": reference["source"],
                    "record": reference.get("record") or accession,
                    "version": reference.get("version"),
                    **measurements(query, sequence, aligned_query, aligned_reference),
                }
            )
        candidates.sort(
            key=lambda hit: (
                -hit["matches"],
                -hit["paired"] / hit["reference_length"],
                hit["accession"],
            )
        )
        comparisons.append(
            {
                "chain_index": instance["chain_index"],
                "rule": "native_chain_alignment_candidates@1",
                "scope": "supplied_reference_collection",
                "catalogue": catalogue,
                "candidates": candidates,
            }
        )
    return comparisons


def _copy_checks(msm, system, copies):
    checks = []
    for molecule in copies:
        index = molecule["index"]
        details, gap = native_graph(msm, system, index)
        checks.append(
            {
                "molecule_index": index,
                "chemical_check": gap,
                "normalized_smiles": None,
                **details,
            }
        )
    return checks


def _checked_assignment(msm, system, row, identifier, card, result, candidate_cards):
    """An explicit assignment can bridge missing orders, never a contradictory copy."""
    support = identity_support(identifier, card)
    code = ccd_code(identifier)
    checks = _copy_checks(msm, system, row["molecule_instances"])
    evidence = None
    reason = None if support else "unsupported_compound_assignment"
    for check in checks:
        if (
            broken_connectivity(check["chemistry"])
            or check["chemical_check"] == "invalid_smiles"
        ):
            reason = check["chemical_check"]
        elif check["chemical_check"] is None:
            if evidence is None:
                evidence = (
                    ccd_representation(card, code)
                    if code
                    else pubchem_representation(card)
                )
            if not graph_matches(
                evidence, check["normalized_smiles"], cid=pubchem_cid(identifier)
            ):
                reason = "source_chemical_representation_not_verified"
    result.update(assignment_source_assertion_ids=list(support), chemical_checks=checks)
    if evidence:
        result["chemical_reference"] = evidence
    if reason:
        pin = card.pinned_ref()
        candidate_cards.setdefault(pin, card.to_dict())
        return None, {
            **result,
            "status": "local",
            "reason": reason,
            "candidate_card_ref": pin,
        }
    return card, result


def _native_ligand(
    molsys, msm, copies, selection, pubchem_client, outcome, candidate_cards
):
    if len(copies) > 1 and pubchem_client is not None:
        # A repeated molecule is not a disconnected multicomponent compound.
        checks = _copy_checks(msm, molsys, copies)
        outcome["chemical_checks"] = checks
        graphs = {check["normalized_smiles"] for check in checks}
        if None in graphs:
            return None, {**outcome, "reason": "insufficient_chemical_state"}
        if len(graphs) != 1:
            return None, {**outcome, "reason": "conflicting_copy_representations"}
        normalized = graphs.pop()
        chemistry = checks[0]["chemistry"]
    else:
        chemistry, incomplete = ligand_chemistry(molsys, msm, selection)
        outcome["chemistry"] = chemistry
        if incomplete:
            return None, {**outcome, "reason": "insufficient_chemical_state"}
        if pubchem_client is None:
            return None, {**outcome, "reason": "compound_lookup_not_requested"}
        try:
            descriptor = ligand_smiles(molsys, msm, selection)
        except (ValueError, TypeError, RuntimeError, NotImplementedError) as exc:
            return None, {
                **outcome,
                "reason": "chemical_representation_unavailable",
                "detail": type(exc).__name__,
            }
        normalized = normalized_smiles(descriptor)
    if not normalized:
        return None, {**outcome, "reason": "chemical_representation_unavailable"}
    card, candidate = _external_card(
        "smiles:" + normalized, pubchem_client=pubchem_client, unichem=False
    )
    if card is None:
        return None, {
            **outcome,
            "reason": "no_verified_compound_match",
            "candidate": candidate,
        }
    evidence = pubchem_representation(card)
    pin = card.pinned_ref()
    canonical = evidence["normalized_smiles"] if evidence else None
    comparison = {
        "rule": CHEMICAL_RULE,
        "input": "smiles:" + normalized,
        "reference": "smiles:" + canonical if canonical else None,
        "source_assertions": [
            pin + "#" + identifier
            for identifier in (evidence or {}).get("source_assertion_ids", ())
        ],
        "status": "unavailable"
        if canonical is None
        else "equal"
        if normalized == canonical
        else "different",
    }
    outcome["chemical_comparison"] = comparison
    outcome["candidate"] = candidate
    if set(chemistry["bond_order_origins"]) - {"explicit"}:
        reason = "bond_order_origin_unassessed"
    elif chemistry["field_status"]["formal_charge"] != "present":
        reason = "insufficient_chemical_state"
    elif comparison["status"] != "equal" or not comparison["source_assertions"]:
        reason = "source_chemical_representation_not_verified"
    else:
        return card, {
            **outcome,
            "status": "resolved",
            "reason": "verified_source_chemical_representation",
        }
    candidate_cards.setdefault(pin, card.to_dict())
    return None, {**outcome, "reason": reason, "candidate_card_ref": pin}


@capture_acquisitions
@arg_digest()
def get_deck(
    deck_input,
    rcsb_client=None,
    uniprot_client=None,
    ccd_client=None,
    uniparc_client=None,
    pubchem_client=None,
    entity_assignments=None,
    sequence_references=None,
    skip_digestion=False,
):
    """Build one Card per entity from a PDB accession or native MolSys."""
    if isinstance(deck_input, (str, rcsb.EntryResult)):
        return _build_pdb_deck(deck_input, rcsb_client, uniprot_client, ccd_client)
    return _build_molsys_deck(
        deck_input,
        uniprot_client,
        uniparc_client,
        pubchem_client,
        ccd_client,
        entity_assignments,
        sequence_references,
    )
