"""Build or reopen an independently readable PDB entry Tile."""

from sabueso._private.argdigest import arg_digest
from sabueso.core.errors import (
    ArgumentError,
    ConnectorError,
    RecordNotFoundError,
    ResolverError,
)
from sabueso.core.quantities import quantity_node
from sabueso.core.source_acquisition import capture_acquisitions
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.core.tile import DISEASE_FORMAT, FORMAT, Tile
from sabueso.mappings.rcsb_structures import map_structure_entities
from sabueso.tools.db import rcsb


def pdb_tile(entry):
    return _pdb_tile(entry)


def verify_pdb_tile(tile, entry):
    """Reproduce the original pin using the producer of the known contact rule.

    The recorded label is an input to reconstruction. Every other field,
    including all applications of the rule, must match the original capture.
    """
    from sabueso.mappings.rcsb_ligand_contacts_v1 import RULE

    version = None
    for row in tile.relationships():
        if "derivation" not in row:
            continue
        rule = row["derivation"]
        if not isinstance(rule, dict) or rule.get("rule") != RULE:
            return False
        recorded = rule.get("sabueso_version")
        if not isinstance(recorded, str) or not recorded.strip():
            return False
        if version is not None and recorded != version:
            return False
        version = recorded
    rebuilt = _pdb_tile(entry, producer_version=version)
    return rebuilt.pinned_ref() == tile.pinned_ref()


def _pdb_tile(entry, *, producer_version=None):
    from sabueso.tools._pdb_assembly_tiles import assembly_links

    sources = [
        source
        for source in entry.sources
        if source["kind"] in ("entry", "entry_header") and "kind" not in source["query"]
    ]
    graph, *_ = sources
    inventory = entry.inventory
    native = graph["record"]
    subject = f"pdb:{entry.accession}"
    source_time = graph["retrieved_at"]
    mapping = map_structure_entities(
        native, source_time, _producer_version=producer_version
    )
    assertions = {row["id"]: row for row in mapping["source_assertions"]}
    fields = {}
    values = {
        "methods": (
            [row["method"] for row in native.get("exptl") or [] if row.get("method")],
            ["exptl"],
        ),
        "resolution": (
            [
                quantity_node(value, "angstrom")
                for value in (native.get("rcsb_entry_info") or {}).get(
                    "resolution_combined"
                )
                or []
            ],
            ["rcsb_entry_info", "resolution_combined"],
        ),
        "citation": (native.get("rcsb_primary_citation"), ["rcsb_primary_citation"]),
        "deposition": (native.get("rcsb_accession_info"), ["rcsb_accession_info"]),
        "assemblies": (native.get("assemblies"), ["assemblies"]),
    }
    if "rcsb_binding_affinity" in native:
        # A Tile can have zero, one or many protein mappings. Cite the
        # entry once, independently of any protein, even for explicit null.
        from sabueso.core.deposited_measurements import TILE_FIELD, tile_inputs

        values[TILE_FIELD] = (tile_inputs(native), [])
    for name, (value, path) in values.items():
        if value is None or value == []:
            continue
        assertion = make_source_assertion(
            f"pdb_entry.{name}",
            value,
            "RCSB PDB",
            entry.accession,
            source_time,
            subject_ref=subject,
        )
        assertion["source_metadata"] = {
            "record_path": path,
            "entry_revision": inventory["revision"],
        }
        assertions[assertion["id"]] = assertion
        fields[name] = {"value": value, "source_assertion_ids": [assertion["id"]]}
    relationships = mapping["relationships"]
    if "assemblies" in fields:
        relationships.extend(
            assembly_links(entry.accession, inventory["revision"], fields["assemblies"])
        )
    return Tile(
        {
            "format": FORMAT,
            "id": f"sabueso:tile/pdb_entry/{subject}",
            "subject_ref": subject,
            "revision": inventory["revision"],
            "fields": fields,
            "inventory": inventory,
            "source_records": sources,
            "source_assertions": list(assertions.values()),
            "relationships": relationships,
        }
    )


def disease_tile(card, *, retain_card_context=False):
    """Convert an existing captured disease Card into a separately citable Tile."""
    stored = card.to_dict()
    claims = stored["source_assertion_store"]
    card_context = (
        {
            key: value
            for key, value in stored.items()
            if key not in {"sections", "source_assertion_store", "relationship_store"}
        }
        if retain_card_context
        else None
    )
    fields = {}

    def visit(prefix, values):
        for key, value in values.items():
            path = f"{prefix}.{key}" if prefix else key
            if isinstance(value, dict):
                if "value" in value and value.get("source_assertion_ids"):
                    fields[path] = value
                else:
                    visit(path, value)

    visit("", stored["sections"])
    subject = card.id.removeprefix("sabueso:disease:")
    versions = sorted(
        {
            row["source"]["version"]
            for row in claims
            if row["source"].get("version") is not None
        }
    )
    return Tile(
        {
            "format": DISEASE_FORMAT,
            "id": f"sabueso:tile/disease/{subject}",
            "subject_ref": subject,
            "revision": versions or None,
            "fields": fields,
            "source_assertions": claims,
            "relationships": stored["relationship_store"],
            "card_schema_version": stored["meta"]["schema_version"],
            "sections": stored["sections"],
            **({"original_card_context": card_context} if card_context else {}),
        }
    )


@capture_acquisitions
@arg_digest()
def get_tile(
    tile_input,
    rcsb_client=None,
    mondo_client=None,
    store=None,
    source_result=None,
    europepmc_client=None,
    clinicaltrials_client=None,
    skip_digestion=False,
):
    """Open a source subject or reopen a typed reference from a store."""
    from sabueso.core.card import Card
    from sabueso.tools.card.disease import resolve_disease_card
    from sabueso.tools.db.mondo import normalize

    if isinstance(tile_input, Tile):
        return tile_input
    if isinstance(tile_input, rcsb.EntryResult):
        return pdb_tile(tile_input)
    if isinstance(tile_input, Card):
        return disease_tile(tile_input, retain_card_context=True)
    if tile_input.startswith("sabueso:tile/"):
        if store is None:
            raise ArgumentError(
                "A Tile reference needs its capture store.", argument="store"
            )
        return store.load_tile(tile_input)
    from sabueso.tools._linked_tiles import chembl_tile, publication_tile, study_tile

    if source_result is not None:
        return chembl_tile(tile_input, source_result)
    if tile_input.lower().startswith(("pubmed:", "pmc:", "doi:")):
        return publication_tile(tile_input, europepmc_client)
    if tile_input.lower().startswith("nct"):
        return study_tile(tile_input, clinicaltrials_client)
    if normalize(tile_input) is not None:
        card, result = resolve_disease_card(tile_input, mondo_client=mondo_client)
        if card is not None:
            return disease_tile(card)
        if result.status == "not_found":
            raise RecordNotFoundError(
                f"MONDO has no stated disease identity for {tile_input}."
            )
        if result.status == "error":
            raise ConnectorError("The disease source could not be read.")
        raise ResolverError(
            f"Disease Tile resolution returned {result.status}.",
            extra={"decision": result.decision, "candidates": result.candidates},
        )
    entry = rcsb.explore_entry(tile_input, scope="deposited", client=rcsb_client)
    return pdb_tile(entry)
