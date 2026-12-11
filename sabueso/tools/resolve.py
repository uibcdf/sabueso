"""One entry point for resolution: ``sabueso.resolve(query, **options)`` (uibcdf/sabueso#38).

The query's namespace decides which card tool answers it, and the choice is recorded in
the resolution (``resolution.decision["route"]``):

- small-molecule namespaces (``chembl:``, ``pdb.ligand:``, ``pubchem:``, ``inchikey:``),
  bare ChEMBL ids and standard InChIKeys, and structures (``smiles:``, ``inchi:``, a bare
  ``InChI=``, matched by PubChem, #93) go to ``resolve_molecule_card``;
- disease namespaces (``mondo:``, and those MONDO maps: ``doid:``, ``orphanet:``,
  ``omim:``, ``mesh:``, ``efo:``, ``ncit:``…) go to ``resolve_disease_card`` (#90).
  ``omim:`` and ``mesh:`` also name genes and chemicals: those have no MONDO
  equivalence and are reported as not found;
- UniProt accessions, ``pdb_id:`` queries (including the ``pdb:`` and ``pdbid:``
  aliases), names and other queries go to ``resolve_protein_card``, whose resolver
  reports ambiguity and records its decisions.

``entity_type`` overrides the namespace. Options are passed to the chosen tool; one it
does not take is refused there, never ignored.
"""

from __future__ import annotations

from typing import Any, Tuple

from smonitor import signal

from sabueso._private.argdigest import arg_digest
from sabueso.core.card import Card
from sabueso.core.errors import (
    ArgumentError,
    ConnectorError,
    RecordNotFoundError,
    ResolverError,
)
from sabueso.core.recorda_provenance import (
    record_output,
    recorded_operation,
    resolution_summary,
)
from sabueso.core.source_acquisition import capture_acquisitions
from sabueso.resolver.entity_resolver import (
    PDB_QUERY_NAMESPACES,
    EntityQuery,
    EntityResolution,
)

PROTEIN, SMALL_MOLECULE, DISEASE = "protein", "small_molecule", "disease"


def _route(query: EntityQuery | str, entity_type: str | None) -> Tuple[str, str]:
    """``(entity type, basis)`` for a query."""
    from sabueso.tools.card.small_molecule import _parse
    from sabueso.tools.db.refseq import looks_like_refseq

    identifier = query.identifier if isinstance(query, EntityQuery) else query
    if entity_type in (None, PROTEIN) and looks_like_refseq(identifier):
        return PROTEIN, "namespace:refseq"
    if entity_type is not None:
        return entity_type, "entity_type"
    if isinstance(query, EntityQuery):
        if query.entity_type in (PROTEIN, SMALL_MOLECULE):
            return query.entity_type, "query.entity_type"
        if query.identifier is None:
            return PROTEIN, "name_and_organism"
        query = query.identifier
    if query.partition(":")[0] in PDB_QUERY_NAMESPACES:
        return PROTEIN, "default"
    namespace, _ = _parse(query)
    if namespace is not None:
        return SMALL_MOLECULE, f"namespace:{namespace}"
    from sabueso.tools.db.mondo import normalize

    disease = normalize(query) if ":" in query or "_" in query else None
    if disease is not None:
        return DISEASE, f"namespace:{disease.split(':', 1)[0].lower()}"
    return PROTEIN, "default"


def _curated_anchor(query: EntityQuery, curations: Any) -> Tuple[str, Any, Any] | None:
    """A name a curator anchored to an entry (#55).

    Returns None when no curated name matches, ``("ambiguous", resolution, None)`` when
    the name designates several entries, and ``("resolved", query, record)`` otherwise.
    """
    named = curations.entities_named(query.name)
    if not named:
        return None
    summary = {
        ref: [
            {
                "source_assertion_id": r["source_assertion_id"],
                "publication": r.get("publication"),
                "curator": r.get("curator"),
            }
            for r in records
        ]
        for ref, records in sorted(named.items())
    }
    if len(named) > 1:
        return (
            "ambiguous",
            EntityResolution(
                "ambiguous",
                candidates=[
                    {"entity_ref": ref, "basis": {"curated_name": query.name}}
                    for ref in sorted(named)
                ],
                decision={
                    "query": str(query),
                    "rules": ["curated_name_ambiguous"],
                    "curated_name": {"name": query.name, "designates": summary},
                },
            ),
            None,
        )
    ((ref, _),) = named.items()
    accession = ref.split(":", 1)[1]
    return (
        "resolved",
        EntityQuery(identifier=accession),
        {"name": query.name, "designates": summary},
    )


def _organism_fits(card: Card, organism: Any) -> bool:
    if organism is None:
        return True

    def value(path: str) -> Any:
        node = card.get(path)
        return node.get("value") if isinstance(node, dict) else None

    if isinstance(organism, int) or str(organism).isdigit():
        return value("annotations.taxon_id") == int(organism) or False
    name = str(organism).casefold()
    return (value("annotations.organism") or "").casefold() == name or name in {
        t.casefold() for t in value("annotations.lineage") or []
    }


@signal(tags=["api"])
@arg_digest()
@capture_acquisitions
def resolve(
    query: EntityQuery | str,
    entity_type: str | None = None,
    profile: str | None = None,
    curations: Any = None,
    skip_digestion: bool = False,
    extractions: Any = None,
    **options: Any,
) -> Tuple[Card | None, EntityResolution]:
    """Resolve ``query`` and build the card of its entity: ``(card, resolution)``.

    ``card`` is None when the query does not resolve to one entity; the resolution says
    why (``status`` and ``decision``). See the module docstring for the routing.

    ``profile`` names a versioned set of options, e.g. ``"structural_baseline@1"``
    (``sabueso/resolver/enrichment_profiles.json``). Options passed explicitly override
    it, and ``resolution.decision["profile"]`` records the name, the options it gave and
    those overridden.

    ``curations`` (a ``CurationStore`` or the path of one) applies the curated literature
    assertions recorded for the entity, with their outcomes recomputed against the
    fresh sources (``card.quality["curation_store"]``).

    ``extractions`` (an ``ExtractionStore`` or its path) explicitly reuses original
    literal-rule results for the exact UniProt subject, preserving original support
    and detached attribution. It does not run an extractor or human curation.

    Inside ``RetrievalArchive.recording()``, every answer the build receives is
    archived, and the card lists them (``card.quality["retrievals"]``, #100).

    A request asked again (a transient failure, or an unreadable answer) is listed per
    source and reason in ``card.quality["retries"]`` (#97).
    """
    from sabueso.tools.db import _archive, _http, _mirror

    mode = _archive.active()
    with _http.noting_retries() as retried:
        if mode is None:
            card, resolution = _resolve(query, entity_type, profile, curations, options)
            if card is not None and _mirror.active() is not None:
                _not_asked(card)
        else:
            with _archive.collecting() as made:
                card, resolution = _resolve(
                    query, entity_type, profile, curations, options
                )
            if card is not None:
                card.quality["retrievals"] = _archive.manifest(mode, made)
                _not_asked(card)
    if card is not None and retried:
        card.quality["retries"] = _http.retries_summary(retried)
    if card is not None and extractions is not None:
        extractions.apply(card)
    return card, resolution


@recorded_operation("sabueso.get_card")
@signal(tags=["api"])
@arg_digest()
def get_card(
    query: EntityQuery | str | None = None,
    *,
    name: str | None = None,
    organism: int | str | None = None,
    entity_type: str | None = None,
    profile: str | None = None,
    curations: Any = None,
    skip_digestion: bool = False,
    extractions: Any = None,
    return_recorda: bool = False,
    **options: Any,
) -> Card | Tuple[Card, Any]:
    """Build one molecular Card from an identifier or a supported name.

    Pass an identifier such as ``"P52270"`` or an ``EntityQuery``. To search
    UniProt by a recorded protein name or short name, pass both ``name`` and
    ``organism`` (a scientific name or an NCBI taxonomy ID). The options are those
    of :func:`resolve`.

    Set ``return_recorda=True`` to return ``(card, operation_record)`` using
    Recorda. The operation joins an active Recorda session automatically.

    If no Card can be built, raise a Sabueso error with the status, decision and
    any candidates in ``error.extra["resolution"]`` when resolution was run.
    Use ``get_tile`` for a database entry or a disease and ``get_deck`` for a PDB
    entry's molecular inventory.
    """
    if query is None:
        if name is None or organism is None:
            raise ArgumentError("Provide query or both name and organism.")
        if entity_type not in (None, PROTEIN):
            raise ArgumentError("A name and organism search resolves a protein.")
        query = EntityQuery(name=name, organism=organism)
    elif name is not None or organism is not None:
        raise ArgumentError("Choose either query or the name and organism pair.")

    kind, _ = _route(query, entity_type)
    if kind == DISEASE:
        raise ResolverError("Use get_tile() to obtain a disease record.")

    card, resolution = resolve(
        query,
        entity_type=entity_type,
        profile=profile,
        curations=curations,
        extractions=extractions,
        skip_digestion=skip_digestion,
        **options,
    )
    record_output("resolution", resolution_summary, card, resolution)
    if card is not None:
        return card

    error_type, message = {
        "not_found": (RecordNotFoundError, "No molecular record matched the query."),
        "error": (ConnectorError, "A source failed during Card resolution."),
        "resolved": (
            ResolverError,
            "The query resolved to a PDB entry. Use get_tile() for the entry or "
            "get_deck() for its molecular inventory.",
        ),
    }.get(
        resolution.status,
        (ResolverError, f"Card resolution returned {resolution.status}."),
    )
    error = error_type(message, extra={"resolution": resolution.to_dict()})
    error.acquisition_trace = resolution.acquisition_trace
    raise error


#: Details of requests that were not made, by the reason (#100).
NOT_ASKED = {
    "Not in the retrieval archive": "not_in_archive",
    "Not asked: working offline": "offline",
}


def _not_asked(card: Card) -> None:
    """A source that was not asked (its answer not in the archive being replayed, or
    working offline) is not_queried with the reason, never an error of the source or an
    absence (#100)."""
    for record in card.quality.get("enrichments") or []:
        detail = str(record.get("detail") or "")
        for marker, reason in NOT_ASKED.items():
            if record.get("status") == "error" and detail.startswith(marker):
                record["status"] = "not_queried"
                record["reason"] = reason


def _resolve(
    query: EntityQuery | str,
    entity_type: str | None,
    profile: str | None,
    curations: Any,
    options: dict,
) -> Tuple[Card | None, EntityResolution]:
    kind, basis = _route(query, entity_type)
    applied = None
    if profile is not None:
        from sabueso.resolver.loader import load_enrichment_profiles

        given = dict(load_enrichment_profiles()[profile].get(kind) or {})
        applied = {
            "name": profile,
            "options": given,
            "overridden": sorted(set(given) & set(options)),
        }
        options = {**given, **options}
    if basis == "namespace:refseq":
        from sabueso.tools.card.refseq import resolve_protein_card

        if profile is not None or curations is not None:
            raise ArgumentError(
                "RefSeq Cards take exact source inputs instead of UniProt enrichment profiles."
            )
        identifier = query.identifier if isinstance(query, EntityQuery) else query
        card, resolution = resolve_protein_card(identifier, **options)
        if (
            card is not None
            and isinstance(query, EntityQuery)
            and query.organism is not None
            and not _organism_fits(card, query.organism)
        ):
            resolution.status = "not_found"
            resolution.decision["rules"].append("refseq_organism_mismatch")
            card = None
        tool = "resolve_refseq_protein_card"
    elif kind == DISEASE:
        from sabueso.tools.card.disease import resolve_disease_card

        identifier = query.identifier if isinstance(query, EntityQuery) else query
        card, resolution = resolve_disease_card(identifier, **options)
        tool = "resolve_disease_card"
    elif kind == SMALL_MOLECULE:
        from sabueso.tools.card.small_molecule import resolve_molecule_card

        identifier = query.identifier if isinstance(query, EntityQuery) else query
        if identifier is None:
            card, resolution = (
                None,
                EntityResolution(
                    status="unsupported",
                    decision={
                        "query": str(query),
                        "rules": ["small_molecule_needs_an_identifier"],
                    },
                ),
            )
        else:
            card, resolution = resolve_molecule_card(identifier, **options)
        tool = "resolve_molecule_card"
    else:
        from sabueso.tools.card.protein import resolve_protein_card

        anchored = (
            _curated_anchor(query, curations)
            if basis == "name_and_organism" and curations is not None
            else None
        )
        if anchored is not None and anchored[0] == "ambiguous":
            card, resolution = None, anchored[1]
        else:
            target = anchored[1] if anchored else query
            card, resolution = resolve_protein_card(target, **options)
            if anchored:
                resolution.decision["curated_name"] = anchored[2]
                resolution.decision.setdefault("rules", []).insert(0, "curated_name")
                if card is not None and not _organism_fits(card, query.organism):
                    # The curated name designates an entry of another organism: it
                    # does not answer this query, and the search decides.
                    card, resolution = resolve_protein_card(query, **options)
                    resolution.decision["rules"].insert(
                        0, "curated_name_other_organism"
                    )
        tool = "resolve_protein_card"
    resolution.decision["route"] = {"entity_type": kind, "tool": tool, "basis": basis}
    if applied is not None:
        resolution.decision["profile"] = applied
    if card is not None:
        # The card says how it was built, also once stored and read back.
        card.quality.setdefault("entity_resolution", {})["decision"] = (
            resolution.decision
        )
    if curations is not None and card is not None:
        curations.apply(card)
    return card, resolution
