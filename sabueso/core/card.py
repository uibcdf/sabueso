"""Card core implementation (minimal)."""

from __future__ import annotations

import copy
from typing import Any, Dict, List

from sabueso._private.argdigest import arg_digest

from .assembly_requests import DEFAULT_OPERATION_BUDGET
from .bioactivity_target_scope import DEFAULT_TARGET_SCOPE_RULE
from .card_diff import DEFAULT_COMPARISON_RULE
from .ligand_investigation import RULE as DEFAULT_INVESTIGATION_FLAG_RULE
from .measurement_correspondence import DEFAULT_MEASUREMENT_RULE
from .protein_table import LigandTable, ProteinTable, SiteTable
from .quantities import field_node, quantity_columns, seal, to_quantity, verify
from .recorda_provenance import recorded_operation
from .region_requests import DEFAULT_REGION_BUDGET, receiving
from .relationship_store import Relationship, RelationshipStore
from .source_assertion_store import SourceAssertionStore

CARD_SCHEMA_VERSION = "0.3.15"
_FIELD_PATH_OMITTED = object()


def make_card_id(entity_type: str, subject_ref: str) -> str:
    """Stable, location-independent card reference, e.g. ``sabueso:protein:uniprot:P52789``.

    The syntax is provisional: MOLI Architecture 1.0 freezes stable referencability,
    not the identifier format.
    """
    return f"sabueso:{entity_type or 'entity'}:{subject_ref}"


class Card:
    """Resolved knowledge about a single entity, linked to its SourceAssertions."""

    def __repr__(self):
        from ._preview import render

        return render(self)

    def _repr_html_(self):
        from ._preview import render

        return render(self, html=True)

    def __init__(
        self,
        meta: Dict[str, Any] | None = None,
        sections: Dict[str, Any] | None = None,
        source_assertion_store: SourceAssertionStore
        | List[Dict[str, Any]]
        | None = None,
        selection_rules: Dict[str, Any] | None = None,
        quality: Dict[str, Any] | None = None,
        relationship_store: RelationshipStore | List[Dict[str, Any]] | None = None,
        entities: Dict[str, Any] | None = None,
    ) -> None:
        self.meta = meta or {}
        # A card always states its schema; a stored card keeps the one it was written with.
        self.meta.setdefault("schema_version", CARD_SCHEMA_VERSION)
        self.sections = sections or {}
        # Top-level keys of a newer schema this version does not know: kept, never
        # dropped, so saving the card again does not lose them (#42).
        self.unknown_stored: Dict[str, Any] = {}
        # Resolved identities (anchor -> records), the stored part of the glossary of
        # entities; the rest of the glossary is derived from relationships (#52).
        self.entity_identities: Dict[str, Dict[str, Any]] = {
            key: {
                "entity_type": entry.get("entity_type"),
                "records": list(entry.get("records") or []),
                "resolved": entry["identity"],
            }
            for key, entry in (entities or {}).items()
            if entry.get("identity")
        }
        if not isinstance(source_assertion_store, SourceAssertionStore):
            source_assertion_store = SourceAssertionStore(source_assertion_store)
        self.source_assertion_store = source_assertion_store
        if not isinstance(relationship_store, RelationshipStore):
            relationship_store = RelationshipStore(relationship_store)
        self.relationship_store = relationship_store
        self.selection_rules = selection_rules or {}
        self.quality = quality or {}
        self._original_glossary = None
        self._legacy_conflict_seal = False
        self._acquisition_trace = None
        self._literature_intake_traces = []

    @property
    def literature_intake_traces(self) -> List[Dict[str, Any]]:
        """Original intake/reuse events, detached from scientific serialization.

        Save separately, or retain original results in an ExtractionStore. Readers
        return an empty list; stored support alone cannot recreate execution credit.
        """
        from copy import deepcopy

        return deepcopy(self._literature_intake_traces)

    @arg_digest()
    def add_literature_extraction(
        self, extraction: Dict[str, Any], skip_digestion: bool = False
    ) -> Dict[str, Any]:
        """Intake an original literal-rule result for this exact UniProt subject.

        Original assertions, occurrence offsets and tool/configuration are retained.
        The returned runtime event reuses original attribution without re-extraction.
        Migrate an older card explicitly first. This is never human curation.
        """
        from .literature_extraction import add_extraction

        return add_extraction(self, extraction)

    @property
    def acquisition_trace(self) -> Dict[str, Any] | None:
        """Original runtime source access, detached from the scientific card payload.

        Save it beside the card. Payload-only readers return None and perform no
        acquisition or attribution. Coverage is explicit in the trace.
        """
        from copy import deepcopy

        return deepcopy(self._acquisition_trace)

    @property
    def id(self) -> str | None:
        """Stable card reference (``meta.card_id``), independent of storage location."""
        return self.meta.get("card_id")

    @arg_digest()
    def access(self, related_cards=(), skip_digestion=False):
        """Capture this Card for bounded, source-free literal machine access.

        Provides literal discovery/read, typed locations, bounded pages, raw
        export and the first captured protein structures selection/explanation.
        Saved exploration and broader scientific adapters remain pending.
        """
        from .card_access import CardAccess

        return CardAccess(self, related_cards)

    @arg_digest()
    def explore(self, related_cards=(), skip_digestion=False):
        """Capture this Card for readable, source-free exploration.

        Start with ``overview()`` or ``topics()``; use ``inspect()`` for complete
        stored content and ``access`` for bounded machine reading of the capture.
        """
        from .card_exploration import CardExplorer

        return CardExplorer(self, related_cards)

    def snapshot_id(self) -> str:
        """Content address of this exact card state, ``sha256:<hex>`` (#7).

        Any change to what the card stores changes it; see ``sabueso.core.snapshot``.
        """
        from .snapshot import snapshot_id

        return snapshot_id(self.to_dict())

    def pinned_ref(self) -> str:
        """``<card_id>@<snapshot_id>``: a reference to this exact state (provisional form,
        uibcdf/moli#3)."""
        from .errors import StorageError
        from .snapshot import pinned_ref

        if not self.id:
            raise StorageError("A card without meta.card_id cannot be referenced.")
        return pinned_ref(self.id, self.snapshot_id())

    def relationships(
        self, predicate: str | None = None, object_ref: str | None = None
    ) -> List[Relationship]:
        """Relationships carried by this card, optionally filtered."""
        return self.relationship_store.find(predicate=predicate, object_ref=object_ref)

    @arg_digest()
    def get_residue(
        self,
        position: int,
        *,
        sequence: str = "canonical",
        skip_digestion: bool = False,
    ) -> Dict[str, Any]:
        """Read stored annotations at a 1-based canonical sequence position.

        Each item retains its actual SourceAssertions. No sequence alignment,
        structure projection, acquisition or prediction is performed.
        """
        from .residues import residue_view

        return residue_view(self, position)

    @arg_digest()
    def get_residues(
        self, *, sequence: str = "canonical", skip_digestion: bool = False
    ) -> List[Dict[str, Any]]:
        """Read every position of the stored canonical sequence."""
        from .residues import residues_view

        return residues_view(self)

    @arg_digest()
    def residue_knowledge(
        self,
        position: int,
        *,
        sequence_ref: str = "canonical",
        source_assertions: List[Dict[str, Any]] | None = None,
        skip_digestion: bool = False,
    ) -> Dict[str, Any]:
        """Read supported type references, positional tracks and source regions.

        ``residue_knowledge@1`` retains independent values, source sequence scope
        and exact input support. Supplied assertions are read without card intake,
        acquisition or prediction. Noncanonical sequences must be explicitly
        declared in the original assertion metadata; no alignment is performed.
        """
        from .residue_knowledge import residue_knowledge

        return residue_knowledge(self, position, sequence_ref, source_assertions)

    @arg_digest()
    def residue_composition(
        self,
        residues: List[int],
        *,
        sequence_ref: str = "canonical",
        source_assertions: List[Dict[str, Any]] | None = None,
        skip_digestion: bool = False,
    ) -> Dict[str, Any]:
        """Summarize an explicit set of positions on one identified sequence axis.

        ``residue_set_composition@1`` counts each position once and retains
        ambiguous types in the denominator. Original sequence support and input
        revisions remain explicit. Selection is caller-declared, not a cavity
        membership assertion; no geometry, alignment or source query is performed.
        """
        from .residue_composition import residue_composition

        return residue_composition(self, residues, sequence_ref, source_assertions)

    @arg_digest()
    def refseq_structure_references(
        self,
        *,
        mmdb_client=None,
        uniprot_client=None,
        alphafold_client=None,
        skip_digestion=False,
    ):
        """Look up structural references for this exact RefSeq protein version.

        Return a detached report of NCBI MMDB links and UniProtKB pointers.
        Read AlphaFold DB model metadata only for one unambiguous explicit
        pointer. Leave the Card, PDB Tiles and model files untouched.
        """
        from .refseq_structures import structure_references

        return structure_references(self, mmdb_client, uniprot_client, alphafold_client)

    @receiving
    @arg_digest()
    def pdb_entries(self, skip_digestion=False, *, related_tiles=()):
        """Read captured PDB associations and bind any explicitly supplied entry Tiles."""
        from .errors import ArgumentError

        pins = {}
        for tile in related_tiles:
            if tile.kind != "pdb_entry":
                raise ArgumentError("PDB associations require entry Tiles.")
            pin = tile.pinned_ref()
            if tile.subject_ref in pins and pins[tile.subject_ref] != pin:
                raise ArgumentError("Supply one captured revision per PDB entry.")
            pins[tile.subject_ref] = pin
        results = []
        card_ref = self.pinned_ref()
        for relationship in self.relationships():
            if relationship["predicate"] not in ("has_structure", "observed_in"):
                continue
            if relationship["object_ref"].startswith("pdb:"):
                results.append(
                    {
                        "entry_ref": relationship["object_ref"],
                        **(
                            {"tile_ref": pins[relationship["object_ref"]]}
                            if relationship["object_ref"] in pins
                            else {}
                        ),
                        "relationship": copy.deepcopy(relationship),
                        "support": [
                            card_ref + "#" + identifier
                            for identifier in relationship.get(
                                "source_assertion_ids", ()
                            )
                        ],
                    }
                )
        return results

    @recorded_operation("sabueso.Card.find_in")
    @arg_digest()
    def find_in(
        self,
        molecular_system,
        *,
        oligomeric_state=None,
        output="value",
        match_by="deposited",
        sequence_criteria=None,
        structure_ref=None,
        limit=12,
        rcsb_client=None,
        skip_digestion=False,
        return_recorda=False,
    ):
        """Locate verified copies or represented oligomers in a loaded MolSys.

        Return groups of zero-based molecule indices in native order. Use
        ``output="both"`` for the match status and its support. ``match_by`` selects
        deposited evidence, local sequence compatibility, or deposited evidence
        followed by sequence comparison when needed. ``sequence_criteria`` controls
        the identity and coverage fractions. ``structure_ref`` and ``limit`` scope
        the deposited lookup.

        Set ``return_recorda=True`` to return the requested output with its
        Recorda operation view. The operation joins an active session automatically.
        """
        from .card_find_in import find_in

        return find_in(
            self,
            molecular_system,
            oligomeric_state,
            output,
            match_by,
            sequence_criteria,
            structure_ref,
            limit,
            rcsb_client,
        )

    @receiving
    @arg_digest()
    def structures(
        self,
        include_fragments: bool = False,
        region: Any = None,
        skip_digestion: bool = False,
        *,
        region_budget=DEFAULT_REGION_BUDGET,
    ) -> Dict[str, Any]:
        """Protein-centric view of this card's experimental structures.

        ``region`` (UniProt positions and ``[begin, end]`` ranges) adds, per chain, the
        region's residues without coordinates. Declaration admission requires an
        exact focal subject; ``unplaced`` retains the original records and reasons.
        Separate ``coordinate_scope`` checks original reference/mapping support;
        unknown comparisons preserve their originals and have no complete chains.
        ``region_budget`` bounds raw input terms and distinct requested positions
        (default 100,000). A positive integer raises the budget; explicit None
        removes this workload ceiling while preserving scientific validation.
        """
        from .structures import structures_view

        return structures_view(
            self,
            include_fragments=include_fragments,
            region=region,
            region_budget=region_budget,
        )

    @arg_digest()
    def bioactivities(
        self,
        include_indirect: bool = False,
        thresholds: Dict[str, Any] | None = None,
        skip_digestion: bool = False,
        *,
        classification_rule: str = "bioactivity_class@4",
        measurement_rule: str = DEFAULT_MEASUREMENT_RULE,
        target_scope_rule: str = DEFAULT_TARGET_SCOPE_RULE,
    ) -> Dict[str, Any]:
        """Molecule-centric measured activities with an explicit interpretation.

        Default ``bioactivity_class@4`` requires an interval to fit one band and
        does not infer potency or compound dose from single-point assay text.
        Select explicit ``@3`` to replay the original interpretation.
        Default grouping @2 joins declared copies with unambiguous originals.
        A group of copies alone has an inconclusive summary. Individual values
        remain visible. Use ``measurement_rule="measurement_identity@1"`` to
        reproduce the earlier grouping and copy-only fallback.
        Default target scope @2 requires a unique original mapped directly
        to this protein for a declared copy. Inspect ``excluded`` for reasons
        or use ``include_indirect=True`` for all retained rows. Explicit
        ``target_scope_rule="bioactivity_target_scope@1"`` uses the old filter.
        """
        from .bioactivities import bioactivities_view

        return bioactivities_view(
            self,
            include_indirect=include_indirect,
            thresholds=thresholds,
            classification_rule=classification_rule,
            measurement_rule=measurement_rule,
            target_scope_rule=target_scope_rule,
        )

    @arg_digest()
    def explain_measurement(
        self,
        measurement_ref: str,
        skip_digestion: bool = False,
        *,
        measurement_rule: str = DEFAULT_MEASUREMENT_RULE,
    ) -> Dict[str, Any]:
        """Explain a stored ``REL_`` record's group or an ``MG_`` group at this card pin.

        ``measurement_group_explanation@1`` retains the grouping rule, actual joins,
        ambiguity and exact source support. It reads without acquisition or mutation.
        Default measurement @2 uses explanation @2, with possible correspondence,
        unresolved-copy context and explicit comparison/counting limits.
        """
        from .bioactivity_explanation import explain_measurement

        return explain_measurement(
            self, measurement_ref, measurement_rule=measurement_rule
        )

    @arg_digest()
    def explain_bioactivity(
        self,
        molecule_ref: str,
        include_indirect: bool = False,
        thresholds: Dict[str, Any] | None = None,
        skip_digestion: bool = False,
        *,
        classification_rule: str = "bioactivity_class@4",
        measurement_rule: str = DEFAULT_MEASUREMENT_RULE,
        target_scope_rule: str = DEFAULT_TARGET_SCOPE_RULE,
    ) -> Dict[str, Any]:
        """Explain an exact molecule item from ``bioactivities()`` at this card pin.
        Pass the same classification, measurement and target-scope policies as the view.
        Default target scope @2 uses ``bioactivity_explanation@4`` and reports
        a known excluded item as ``outside_scope`` with its original support.
        The explanation keeps units, thresholds, group voters and source links.
        Explicit target scope @1 retains the earlier explanation formats.
        This does not resolve another identifier or explain a ligand deck/site.
        """
        from .bioactivity_explanation import explain_bioactivity

        return explain_bioactivity(
            self,
            molecule_ref,
            include_indirect,
            thresholds,
            classification_rule=classification_rule,
            measurement_rule=measurement_rule,
            target_scope_rule=target_scope_rule,
        )

    @arg_digest()
    def add_literature_assertion(
        self,
        field_path: str,
        value: Any,
        publication: str,
        curator: str,
        locator: str | None = None,
        quote: str | None = None,
        method: str | None = None,
        eco_code: str | None = None,
        curated_at: str | None = None,
        skip_digestion: bool = False,
    ) -> Dict[str, Any]:
        """Record what a publication states about one of this card's fields.

        ``publication`` is ``pubmed:<id>`` or ``doi:<doi>``; ``locator`` says where
        (figure, table, page) and ``quote`` is an optional short excerpt. The assertion
        is compared with what other sources state, never given priority, and never
        discarded; a difference is recorded in ``quality.conflicts`` and warned about.
        Returns the curation record (``outcome``: new, corroborates, differs,
        not_comparable or not_compared). See ``sabueso.core.curation``.
        """
        from sabueso._private.smonitor.outcomes import report_curated_disagreement

        from .curation import add_literature_assertion

        record = add_literature_assertion(
            self,
            field_path,
            value,
            publication,
            curator,
            locator=locator,
            quote=quote,
            method=method,
            eco_code=eco_code,
            curated_at=curated_at,
        )
        if record["outcome"] == "differs":
            report_curated_disagreement(self.id or "", field_path, publication)
        return record

    @arg_digest()
    def add_literature_relationship(
        self,
        predicate: str,
        object_ref: str,
        qualifiers: Dict[str, Any] | None,
        publication: str,
        curator: str,
        locator: str | None = None,
        quote: str | None = None,
        eco_code: str | None = None,
        curated_at: str | None = None,
        skip_digestion: bool = False,
    ) -> Dict[str, Any]:
        """Record a relationship a publication states, e.g. an interaction or the
        residues at an interface. It merges with the same relationship from other
        sources; qualifiers it states differently are kept as conflicts and warned
        about. See ``sabueso.core.curation``."""
        from sabueso._private.smonitor.outcomes import report_curated_disagreement

        from .curation import add_literature_relationship

        record = add_literature_relationship(
            self,
            predicate,
            object_ref,
            qualifiers,
            publication,
            curator,
            locator=locator,
            quote=quote,
            eco_code=eco_code,
            curated_at=curated_at,
        )
        if record["outcome"] == "differs":
            report_curated_disagreement(self.id or "", record["field"], publication)
        return record

    @arg_digest()
    def add_literature_bioactivity(
        self,
        molecule: Any,
        measurement_type: str,
        value: Any,
        publication: str,
        curator: str,
        target_assignment: str,
        relation: str = "=",
        assay_description: str | None = None,
        locator: str | None = None,
        quote: str | None = None,
        eco_code: str | None = None,
        curated_at: str | None = None,
        upper_value: Any = None,
        uncertainty: Dict[str, Any] | None = None,
        skip_digestion: bool = False,
    ) -> Dict[str, Any]:
        """Record a bioactivity a publication reports, e.g. an IC50 read in a table.

        ``molecule`` is a small-molecule card, an identifier Sabueso resolves
        (``chembl:``, ``pubchem:``, ``pdb.ligand:``, ``inchikey:``) or a recorded identity
        ``{"inchikey", "records"}``; the measurement keeps the InChIKey and every linked
        record. ``value`` has its unit (``"33 uM"``, ``"45 %"``, a quantity).
        ``target_assignment`` says whether it was measured on this protein ("direct") or
        an ortholog ("homology"). It is compared with ChEMBL's measurements of the same
        publication, never given priority. See ``sabueso.core.curation``.

        A range ("10-20 uM") is ``value="10 uM", upper_value="20 uM"``. A stated
        uncertainty is ``uncertainty={"kind": "sd", "value": "3 nM", "n": 3}`` (also
        ``"sem"`` or ``"unspecified"`` for a bare "±"), or ``{"kind": "ci", "lower": ...,
        "upper": ..., "level": 0.95}`` (#37).
        """
        from sabueso._private.smonitor.outcomes import report_curated_disagreement

        from .curation import add_literature_bioactivity

        record = add_literature_bioactivity(
            self,
            molecule,
            measurement_type,
            value,
            publication,
            curator,
            target_assignment,
            relation=relation,
            assay_description=assay_description,
            locator=locator,
            quote=quote,
            eco_code=eco_code,
            curated_at=curated_at,
            upper_value=upper_value,
            uncertainty=uncertainty,
        )
        if record["outcome"] == "differs":
            report_curated_disagreement(self.id or "", record["field"], publication)
        return record

    @arg_digest()
    def add_literature_claim(
        self,
        topic: str,
        text: str,
        publication: str,
        curator: str,
        about: List[str] | None = None,
        locator: str | None = None,
        quote: str | None = None,
        eco_code: str | None = None,
        curated_at: str | None = None,
        skip_digestion: bool = False,
    ) -> Dict[str, Any]:
        """Record a claim a publication makes that fits no structured field (#43).

        ``topic`` is one of ``curation.CLAIM_TOPICS``; ``about`` lists what the claim
        is about (``"chembl:CHEMBL123"``, ``"pdb:1SUX"``, ``"residues:14,96"``). A
        claim is kept with its provenance and listed by topic, but never compared:
        whether two texts agree needs a reader. Its outcome is ``not_compared``.
        """
        item = {"topic": topic, "text": text}
        if about:
            item["about"] = list(about)
        return self.add_literature_assertion(
            "literature.claims",
            item,
            publication,
            curator,
            locator=locator,
            quote=quote,
            eco_code=eco_code,
            curated_at=curated_at,
        )

    @arg_digest()
    def add_site_effect(
        self,
        *,
        pdb_id,
        ligand_instance,
        effect,
        text,
        publication,
        curator,
        locator,
        measurement_ref=None,
        mutation_ref=None,
        ligand_deck=None,
        skip_digestion=False,
    ):
        """Record a reviewed effect statement about a deposited ligand site.

        Select (CCD code, label asym ID) in a retained PDB entry. Cite its
        primary paper or a paper attached to every specified record.
        For a measurement, pass its relationship_id and a ligand_deck
        supporting both chemical records. For a change, pass its single
        UniProt assertion ID. The curator verifies the passage explicitly
        relates the complete selected observations to this instance.
        Like add_literature_claim, this changes the current Card.
        """
        from .site_effects import add

        return add(
            self,
            pdb_id,
            ligand_instance,
            effect,
            text,
            publication,
            curator,
            locator,
            measurement_ref=measurement_ref,
            mutation_ref=mutation_ref,
            ligand_deck=ligand_deck,
        )

    @arg_digest()
    def add_catalytic_comparison(
        self,
        *,
        reference_parameter,
        variant_parameter,
        text,
        publication,
        curator,
        locator,
        skip_digestion=False,
    ):
        """Record a publication's explicit comparison of two retained kinetic parameters.

        Each selector is (SABIO-RK entry ID, zero-based parameter index).
        As with add_literature_claim, this curation changes the current Card.
        """
        from .catalytic_comparisons import add

        return add(
            self,
            reference_parameter,
            variant_parameter,
            text,
            publication,
            curator,
            locator,
        )

    @arg_digest()
    def claims(
        self, topic: str | None = None, skip_digestion: bool = False
    ) -> Dict[str, Any]:
        """Curated free-text claims, by topic, with their provenance (#43)."""
        node = self.get("literature.claims") or {}
        items = []
        for sa_id in node.get("source_assertion_ids") or []:
            sa = self.source_assertion_store.get(sa_id) or {}
            value = sa.get("asserted_value") or {}
            if topic is not None and value.get("topic") != topic:
                continue
            curation = (sa.get("source_metadata") or {}).get("curation") or {}
            items.append(
                {
                    "topic": value.get("topic"),
                    "text": value.get("text"),
                    "about": value.get("about") or [],
                    "publication": (sa.get("source") or {}).get("record_id"),
                    "locator": curation.get("locator"),
                    "quote": curation.get("quote"),
                    "curator": curation.get("curator"),
                    "curated_at": curation.get("curated_at"),
                    "source_assertion_id": sa_id,
                    "outcome": "not_compared",
                }
            )
        by_topic: Dict[str, int] = {}
        for item in items:
            by_topic[item["topic"]] = by_topic.get(item["topic"], 0) + 1
        return {"items": items, "topics": dict(sorted(by_topic.items()))}

    @arg_digest()
    def add_literature_engagement(
        self,
        molecule: Any,
        residues: Any,
        mechanism: str,
        publication: str,
        curator: str,
        covalent_residue: int | None = None,
        method: str | None = None,
        locator: str | None = None,
        quote: str | None = None,
        eco_code: str | None = None,
        curated_at: str | None = None,
        skip_digestion: bool = False,
    ) -> Dict[str, Any]:
        """Record the residues a publication says a compound acts on, and how (#61).

        ``residues`` are UniProt positions of this entry, or ``{"position", "residue"}``
        checked against its sequence. ``mechanism`` is one of ``curation.MECHANISMS``;
        a covalent engagement names its ``covalent_residue``. ``method`` says how the
        paper showed it (e.g. "mass spectrometry", "mutagenesis"). It is compared with
        the ligand sites observed in structures; see ``sabueso.core.curation``.
        """
        from .curation import add_literature_engagement

        return add_literature_engagement(
            self,
            molecule,
            residues,
            mechanism,
            publication,
            curator,
            covalent_residue=covalent_residue,
            method=method,
            locator=locator,
            quote=quote,
            eco_code=eco_code,
            curated_at=curated_at,
        )

    @receiving
    @arg_digest()
    def table(
        self, view: str, skip_digestion: bool = False, **options: Any
    ) -> List[Dict[str, Any]]:
        """Read a view as flat rows with its original quantities.

        Options go to the view, e.g. ``card.table("ligands", deck=deck)``,
        ``card.table("ligand_profiles", endpoint="Km", construct="Wildtype")``,
        ``card.table("ligand_site_links", endpoint="affinity")`` or
        ``card.table("site_mutations", effect="activity")``.
        Convert the rows to a DataFrame with ``sabueso.to_dataframe``.
        """
        from .tables import card_table

        return card_table(self, view, **options)

    @arg_digest()
    def predicted_structures(
        self, *, include_confidence=False, skip_digestion=False
    ) -> Dict[str, Any]:
        """Predicted models (AlphaFold DB), apart from experimental structures (#57)."""
        from .structures import predicted_structures_view

        result = predicted_structures_view(self)
        if include_confidence:
            from .predicted_structures import confidence_link

            for item in result["items"]:
                item["confidence_tile"] = confidence_link(self, item)
        return result

    def knowledge_state(self) -> Dict[str, Any]:
        """Per area and source: known, conflicting, not stated, not queried or
        unavailable (#56). See ``sabueso.core.knowledge_state``."""
        from .knowledge_state import knowledge_state

        return knowledge_state(self)

    @arg_digest()
    def annotation_support(
        self, field_path: str, skip_digestion: bool = False
    ) -> Dict[str, Any]:
        """Read the support for each stored declaration at a literal field path.

        For example, ``annotation_support("annotations.subunit")`` returns
        source-bound ECO interpretations, molecule scopes and dependency keys.
        Shared keys identify references. They establish no experiment count.
        No source is contacted and the Card remains unchanged.
        """
        from .annotation_support import annotation_support

        return annotation_support(self, field_path)

    @arg_digest()
    def explain_knowledge_state(
        self,
        knowledge_area: str | None = None,
        knowledge_source: str | None = None,
        skip_digestion: bool = False,
    ) -> Dict[str, Any]:
        """Explain stored state rows at this card's pin (``knowledge_state_explanation@1``).

        Optional selectors match exact area/source names. Preserve classification
        inputs, selected and alternative support, conflicts and query outcomes.
        Reports of absence or unqueried areas never become negative assertions.
        No acquisition, card mutation or new execution credit occurs.
        """
        from .knowledge_state_explanation import explain_knowledge_state

        return explain_knowledge_state(self, knowledge_area, knowledge_source)

    def entities(self) -> Dict[str, Any]:
        """The glossary of molecular entities this card mentions, each once (#52).

        Only mapping qualifiers supply names or additional references. Unsupported
        original qualifier context stays in the relationships for literal inspection;
        explicit endpoints and independently stated identities retain their meaning.
        The glossary does not establish absence of other molecular entities.
        """
        from .entities import build_entities

        return build_entities(self)

    def entity(self, ref: str) -> Dict[str, Any] | None:
        """The glossary entry of the entity a record belongs to, with its key."""
        from .entities import resolve_ref

        key, entry = resolve_ref(self, ref)
        return None if entry is None else {"key": key, **entry}

    def register_identity(
        self,
        anchor: str,
        records: List[str],
        entity_type: str,
        resolved: Dict[str, Any],
    ) -> None:
        """Record that ``records`` name the entity anchored at ``anchor``."""
        known = self.entity_identities.setdefault(
            anchor, {"entity_type": entity_type, "records": [], "resolved": resolved}
        )
        known["records"] = sorted(set(known["records"]) | set(records))

    def literature(self) -> Dict[str, Any]:
        """The publications that support statements on this card, and what for."""
        from .literature import literature_view

        return literature_view(self)

    def clinical(self) -> Dict[str, Any]:
        """A molecule's indications (ChEMBL) and the trials they cite
        (ClinicalTrials.gov), as the sources state them (#81)."""
        from .clinical import clinical_view

        return clinical_view(self)

    def chemical_classification(self) -> Dict[str, Any]:
        """Original chemical classes and direct/inherited roles with source support.

        Returns a detached native reading. Source roles do not establish target
        activity, mechanism or therapeutic effect; missing context stays unknown.
        """
        from .chemical_classification import chemical_classification

        return chemical_classification(self)

    @arg_digest()
    def explain(
        self, source_assertion_ids: Any, skip_digestion: bool = False
    ) -> List[Dict[str, Any]]:
        """Where each SourceAssertion comes from (#91): the source, its record, release
        and retrieval, what it asserts and about which subject, and how it entered
        (``acquisition``, #92; curation metadata, when curated). The end of every "why
        is this here?"."""
        from .source_assertion_store import acquisition_of

        # Built with a retrieval archive (#100): the answers each source gave this build.
        answers: Dict[str, List[str]] = {}
        for record in (self.quality.get("retrievals") or {}).get("records") or []:
            answers.setdefault(record.get("source"), []).append(record["ref"])
        out = []
        for sa_id in source_assertion_ids:
            sa = self.source_assertion_store.get(sa_id)
            if sa is None:
                out.append({"id": sa_id, "found": False})
                continue
            source = sa.get("source") or {}
            out.append(
                {
                    "id": sa_id,
                    "found": True,
                    "field_path": sa.get("field_path"),
                    "subject_ref": sa.get("subject_ref"),
                    "source": source.get("name"),
                    "record": source.get("record_id"),
                    "version": source.get("version"),
                    "retrieved_at": sa.get("retrieved_at"),
                    "asserted_value": sa.get("asserted_value"),
                    "acquisition": acquisition_of(sa),
                    **(
                        {
                            "retrievals": {
                                "basis": "source_in_build",
                                "refs": answers.get(source.get("name"), []),
                            }
                        }
                        if answers
                        else {}
                    ),
                    **(
                        {"source_metadata": sa["source_metadata"]}
                        if sa.get("source_metadata")
                        else {}
                    ),
                }
            )
        return out

    @arg_digest()
    def explain_literature(
        self, publication_ref: str, skip_digestion: bool = False
    ) -> Dict[str, Any]:
        """Explain a publication's stored links, statement support and structure
        context (``literature_explanation@1``). Read a historical card from the store
        first to explain its pin. Missing links are ``not_on_card``, never absence
        in the article. This operation does not fetch or select knowledge."""
        from .literature_explanation import explain_literature

        return explain_literature(self, publication_ref)

    def acquisition(self) -> Dict[str, Any]:
        """How the card's statements entered (#92), counted by method and source:
        imported from a database, curated from a publication, or extracted from a text
        by a named tool or model. A database that states how it obtained its record
        (e.g. DISEASES's text-mining channel) is counted under ``origins`` too.
        Statements stored before acquisition was recorded are ``not_recorded``."""
        from .source_assertion_store import acquisition_of

        methods: Dict[str, Dict[str, int]] = {}
        origins: Dict[str, Dict[str, int]] = {}
        extractors: Dict[tuple, int] = {}
        for sa in self.source_assertion_store.to_list():
            record = acquisition_of(sa)
            source = (sa.get("source") or {}).get("name") or "unknown"
            by_source = methods.setdefault(record["method"], {})
            by_source[source] = by_source.get(source, 0) + 1
            if record.get("origin"):
                by_origin = origins.setdefault(record["origin"], {})
                by_origin[source] = by_origin.get(source, 0) + 1
            if record.get("tool"):
                key = (
                    record["method"],
                    record["tool"],
                    record.get("version"),
                    bool(record.get("validated_by")),
                )
                extractors[key] = extractors.get(key, 0) + 1
        return {
            "methods": {m: dict(sorted(s.items())) for m, s in sorted(methods.items())},
            "origins": {o: dict(sorted(s.items())) for o, s in sorted(origins.items())},
            "extractions": [
                {
                    "method": m,
                    "tool": t,
                    "version": v,
                    "validated": validated,
                    "count": n,
                }
                for (m, t, v, validated), n in sorted(extractors.items())
            ],
        }

    @arg_digest()
    def terms(self, use: str, skip_digestion: bool = False) -> Dict[str, Any]:
        """What the sources of this card's knowledge state about ``use``: verdicts,
        obligations, attribution, and what remains without restricted or unknown
        sources (``terms_propagation@1``, #29). Not legal advice."""
        from .terms import terms_report

        return terms_report([self], use)

    @arg_digest()
    def diseases(
        self, grouping_rule: str = "disease_grouping@3", skip_digestion: bool = False
    ) -> Dict[str, Any]:
        """The diseases every source states for this protein, grouped by MONDO term
        through every stored identity path (``disease_grouping@3``), with explicit
        identifier coverage (``disease_identity_coverage@1``). Conflicting targets
        remain ungrouped. Explicit ``grouping_rule`` selectors ``@1`` and ``@2``
        retain the historical lookup and path rules, including their limitations.
        """
        from .diseases import diseases_view

        return diseases_view(self, grouping_rule)

    @arg_digest()
    def explain_disease(
        self,
        disease_ref: str,
        skip_digestion: bool = False,
        *,
        grouping_rule: str = "disease_grouping@3",
    ) -> Dict[str, Any]:
        """Explain a MONDO disease group through its pinned statements and stored
        identity/hierarchy support and exact request-record context
        (``disease_group_explanation@3``). Explicit grouping rules ``@1`` and
        ``@2`` retain their historical explanations. Reads the
        current card or a loaded historical pin, without acquisition or mutation.
        Ungrouped statements are whole-card context, never inferred absence.
        """
        from .disease_explanation import explain_disease

        return explain_disease(self, disease_ref, grouping_rule)

    def interface_mutations(self) -> Dict[str, Any]:
        """Mutations at the interfaces of this protein's complexes and their binding
        changes, as SKEMPI states them, each with ΔΔG under ``binding_ddg@1`` (#83)."""
        from .interface_mutations import interface_mutations_view

        return interface_mutations_view(self)

    @arg_digest()
    def variant_tissue_usage(
        self,
        threshold: float = 0.1,
        skip_digestion: bool = False,
        *,
        usage_rule: str = "pext_at_variant@2",
    ) -> Dict[str, Any]:
        """Each population variant with the share of its gene's expression, per GTEx
        tissue, that includes its position (gnomAD's pext), under ``pext_at_variant@2``
        (#102). Build the card with ``gnomad={}`` and ``exon_usage=True``; with
        ``gtex=True`` too, each tissue's ontology term (``tissue_terms``).
        Inside ``sabueso.attribution()``, the execution is retained separately in
        ``run.operations``; scientific output and plain readers stay unchanged."""
        from .scoped_tissue_usage import check_arguments, variant_view
        from .tissue_usage import variant_tissue_usage_view

        check_arguments(threshold, usage_rule, kind="variant")
        from .comparative_operations import run
        from .tissue_usage import REGIONS, TERMS, VARIANTS

        view = (
            variant_tissue_usage_view
            if usage_rule == "pext_at_variant@1"
            else variant_view
        )
        return run(
            "variant_tissue_usage",
            lambda: view(self, threshold),
            [("subject", self, [VARIANTS, REGIONS, TERMS])],
            {"threshold": threshold, "usage_rule": usage_rule},
        )

    def sequence_differences(self, other: "Card") -> Dict[str, Any]:
        """The positions where this card's sequence and ``other``'s differ, when both
        have the same length, under ``equal_length_positions@1`` (#103). Nothing is
        aligned, and no identity follows from it. An explicit attribution context
        retains this execution in ``run.operations`` without changing the output."""
        from .comparative_operations import run
        from .sequences import sequence_differences_view

        return run(
            "sequence_differences",
            lambda: sequence_differences_view(self, other),
            [
                ("subject", self, ["sequence.primary"]),
                ("comparator", other, ["sequence.primary"]),
            ],
        )

    @arg_digest()
    def isoform_tissue_usage(
        self,
        threshold: float = 0.1,
        skip_digestion: bool = False,
        *,
        usage_rule: str = "isoform_exon_usage@3",
    ) -> Dict[str, Any]:
        """Per UniProt isoform: UniProt's tissue-specificity statements restricted to
        it, and the tissues expressing its own coding bases (gnomAD's pext), under
        ``isoform_exon_usage@3`` (#138). An isoform without known exons says why, and
        own bases say whether every isoform's exons were known. Build the card with
        ``exon_usage=True``; with ``gtex=True`` too, each tissue's ontology term.
        An explicit attribution context retains this execution in ``run.operations``;
        stored tissue-specificity statements remain separate from selected fields."""
        from .scoped_tissue_usage import check_arguments, isoform_view
        from .tissue_usage import isoform_tissue_usage_view

        check_arguments(threshold, usage_rule, kind="isoform")
        from .comparative_operations import run
        from .tissue_usage import (
            EXONS,
            ISOFORMS,
            REGIONS,
            TERMS,
            TISSUE_TEXT,
            TRANSCRIPTS,
        )

        view = (
            isoform_tissue_usage_view
            if usage_rule == "isoform_exon_usage@2"
            else isoform_view
        )
        return run(
            "isoform_tissue_usage",
            lambda: view(self, threshold),
            [
                (
                    "subject",
                    self,
                    [ISOFORMS, EXONS, REGIONS, TRANSCRIPTS, TISSUE_TEXT, TERMS],
                )
            ],
            {"threshold": threshold, "usage_rule": usage_rule},
        )

    @arg_digest()
    def explain_sequence_differences(
        self, other: "Card", skip_digestion: bool = False
    ) -> Dict[str, Any]:
        """Explain the existing sequence comparison at both exact card pins.

        Preserve selected sequences, alternatives and source support under
        ``sequence_differences_explanation@1``. Equal integer positions establish
        neither residue correspondence nor entity identity; no alignment occurs.
        """
        from .comparative_explanation import explain_sequence_differences

        return explain_sequence_differences(self, other)

    @arg_digest()
    def explain_variant_tissue_usage(
        self,
        threshold: float = 0.1,
        skip_digestion: bool = False,
        *,
        usage_rule: str = "pext_at_variant@2",
    ) -> Dict[str, Any]:
        """Explain genomic variant/pext joins at this pin, with original support.

        ``variant_tissue_usage_explanation@2`` records genomic scope, every
        intersecting input, conflicts and missing tissue values. Explicit historical
        ``usage_rule="pext_at_variant@1"`` retains explanation @1. The cutoff is in [0, 1]
        and says nothing about pathogenicity. No source access or credit occurs.
        """
        from .comparative_explanation import explain_variant_tissue_usage

        return explain_variant_tissue_usage(self, threshold, usage_rule)

    @arg_digest()
    def explain_isoform_tissue_usage(
        self,
        threshold: float = 0.1,
        skip_digestion: bool = False,
        *,
        usage_rule: str = "isoform_exon_usage@3",
    ) -> Dict[str, Any]:
        """Explain isoform CDS subtraction and pext inputs at this exact card pin.

        ``isoform_tissue_usage_explanation@2`` retains missing transcript/exon
        support and incomplete own-base coverage. Source labels are preserved
        separately from verified native release identity and runtime attribution.
        """
        from .comparative_explanation import explain_isoform_tissue_usage

        return explain_isoform_tissue_usage(self, threshold, usage_rule)

    @arg_digest()
    def oligomer(
        self,
        skip_digestion: bool = False,
        *,
        agreement_rule: str = "interface_site_agreement@3",
    ) -> Dict[str, Any]:
        """Source-stated assemblies/interfaces and a versioned position comparison.

        Default ``@3`` preserves all subject-bound declarations and compares every
        self-interface/family pair only after exact canonical coordinate admission.
        Explicit ``@1`` and ``@2`` reproduce their historical interpretations.
        """
        from .oligomer import oligomer_view

        return oligomer_view(self, agreement_rule)

    @arg_digest()
    def explain_oligomer(
        self,
        skip_digestion: bool = False,
        *,
        agreement_rule: str = "interface_site_agreement@3",
    ) -> Dict[str, Any]:
        """Explain the complete oligomer view at this exact card pin.

        ``oligomer_explanation@3`` retains all actual partner and agreement inputs,
        source assemblies, selected/competing support and missing inputs. Readers
        fetch nothing, change no stored knowledge and add no acquisition credit.
        """
        from .oligomer_explanation import explain_oligomer

        return explain_oligomer(self, agreement_rule)

    @arg_digest()
    def compare_constructs(
        self,
        pdb_entry,
        *,
        structure_references=None,
        molecular_system=None,
        coordinate_source=None,
        operation_budget=DEFAULT_OPERATION_BUDGET,
        skip_digestion=False,
    ):
        """Check each deposited construct against this exact protein Card.

        Supply a captured PDB entry Tile. RefSeq Cards also require their
        detached refseq_structure_references() report. To check coordinate
        groups supply both a native MolSys and its local .bcif.gz file.
        Occurrence chain_index values address the returned chains list.
        This operation is local and leaves both inputs unchanged.
        """
        from .construct_comparison import compare_constructs

        return compare_constructs(
            self,
            pdb_entry,
            structure_references,
            molecular_system,
            coordinate_source,
            operation_budget,
        )

    @arg_digest()
    def assembly_candidates(
        self,
        structure_ref=None,
        *,
        rcsb_client=None,
        operation_budget=DEFAULT_OPERATION_BUDGET,
        assembly_claims=(),
        skip_digestion=False,
    ):
        """Read source-declared occurrences by biological assembly of this protein."""
        from .assembly_candidates import assembly_candidates

        return assembly_candidates(
            self, structure_ref, rcsb_client, operation_budget, assembly_claims
        )

    @arg_digest()
    def assembly_generation(
        self,
        structure_ref: str | None = None,
        relationship_id: str | None = None,
        *,
        expand_operations: bool = False,
        expand_occurrences: bool = False,
        operation_budget: int | None = DEFAULT_OPERATION_BUDGET,
        generation_rule: str = "rcsb_assembly_generation@4",
        skip_digestion: bool = False,
    ) -> Dict[str, Any]:
        """Inspect original RCSB generator plans without fetching source data.

        ``rcsb_assembly_generation@4`` plans source component/operation
        declaration occurrences and binds source-stated entry operator and
        component IDs. Polymer instance records and ligand-neighbor references
        retain distinct bases; author labels never substitute for label-asym IDs,
        preserving every original assertion, parent and generator occurrence.
        Missing/ambiguous references and conflicting descriptors stay explicit.
        Opt in to ``generation_rule="rcsb_assembly_generation@5"`` to also bind
        explicitly coherent original nonpolymer entity/instance records. Missing
        native context stays incomplete; author labels never supply identity.
        The default remains ``@4``. Human/agent exploration also accepts explicit
        ``@5`` options with its independent original saved interpretation; earlier
        adapters and saved files retain their original meanings.
        Select ``generation_rule="rcsb_assembly_generation@1"`` for unchanged
        syntax-only reading, ``@2`` for unchanged operator-only binding, or ``@3``
        for component-key binding without occurrence plans.
        By default expressions stay compact.
        Explicit ``expand_operations=True`` materializes source-order operation
        tuples only after the whole requested expansion and conservative ID-text
        bound pass ``operation_budget``
        (100,000 by default); source/operator/component work is bounded in either mode. Raise
        that positive integer or deliberately pass None to remove the ceiling.
        Explicit ``expand_occurrences=True`` also delivers the declared component
        positions combined with operation tuples, after whole-request count/text
        preflight. Repeated declarations remain separate source occurrences.
        Products apply right to left. Tuples are declarations, not proven physical
        copies, assembly contacts or geometry. Original source inputs stay on the
        Card; this new native analysis is not a saved scientific-reader format.
        """
        from .assembly_requests import generation_rule as validate_rule
        from .errors import ArgumentError

        rule = validate_rule(generation_rule)
        if type(expand_occurrences) is not bool:
            raise ArgumentError(
                "expand_occurrences requires a boolean.", argument="expand_occurrences"
            )
        if rule in ("rcsb_assembly_generation@4", "rcsb_assembly_generation@5"):
            if rule == "rcsb_assembly_generation@5":
                from .assembly_generation_v5 import generation
            else:
                from .assembly_generation_v4 import generation

            return generation(
                self,
                structure_ref,
                relationship_id,
                expand_operations,
                operation_budget,
                expand_occurrences,
            )
        if expand_occurrences:
            raise ArgumentError(
                'expand_occurrences requires generation_rule="rcsb_assembly_generation@4" or "rcsb_assembly_generation@5".',
                argument="expand_occurrences",
            )
        if rule == "rcsb_assembly_generation@1":
            from .assembly_generation_v1 import generation
        elif rule == "rcsb_assembly_generation@2":
            from .assembly_generation_v2 import generation
        else:
            from .assembly_generation_v3 import generation

        return generation(
            self, structure_ref, relationship_id, expand_operations, operation_budget
        )

    @arg_digest()
    def functional_effects(
        self,
        ligand_deck: Any | None = None,
        *,
        skip_digestion: bool = False,
    ) -> Dict[str, Any]:
        """Read changes, activity regulation and explicit inhibitor or activator roles.

        Includes the local ligand report. Inspect ``by_role`` by source and
        ``enzyme_kinetics`` for participant links within each experiment.
        Change descriptions retain their complete context. No polarity,
        equivalent constructs or shared ligand identities are inferred.
        """
        from .functional_effects import functional_effects

        return functional_effects(self, ligand_deck)

    @arg_digest()
    def plan_ligand_deck(
        self,
        *,
        ligand_deck=None,
        endpoint=None,
        ligand_refs=None,
        skip_digestion=False,
    ) -> Dict[str, Any]:
        """Preview the missing chemical records for a protein's site comparisons.

        Optionally select an endpoint or exact tested forms and supply an
        existing ligand Deck. Fetch records explicitly with ligand_deck or
        enrich_ligand_deck.
        """
        return self.proteins.plan_ligand_deck(
            ligand_deck=ligand_deck, endpoint=endpoint, ligand_refs=ligand_refs
        )

    def enrich_ligand_deck(self, ligand_deck, **options):
        """Supplement tested forms, BRENDA compounds or SABIO-RK participants.

        See `sabueso.enrich_ligand_deck` for source clients and request scope.
        """
        from .ligand_enrichment import enrich_ligand_deck

        return enrich_ligand_deck(self, ligand_deck, **options)

    @arg_digest()
    def ligand_profile_table(
        self,
        *,
        ligand_deck=None,
        ligand=None,
        ligand_ref=None,
        endpoint=None,
        construct=None,
        composition=None,
        site=None,
        category=None,
        skip_digestion=False,
    ) -> LigandTable:
        """Filter ligand profiles by identity, observation, construct and site availability."""
        from .ligand_profile_table import ligand_profile_table

        reading = self.proteins.ligand_profiles(
            ligand_deck=ligand_deck, ligand=ligand, output="both"
        )
        return ligand_profile_table(
            reading,
            ligand_ref=ligand_ref,
            endpoint=endpoint,
            construct=construct,
            composition=composition,
            site=site,
            category=category,
        )

    @arg_digest()
    def ligand_table(
        self,
        *,
        ligand_deck=None,
        ligand=None,
        endpoint=None,
        site=None,
        presence=None,
        skip_digestion=False,
    ) -> LigandTable:
        """Read direct measurements and independent sites as flat rows.

        Use a bound query's ``proteins.ligand_table()`` for native copy checks.
        """
        from .ligand_table import ligand_table

        reading = self.proteins.ligand_site_links(
            ligand_deck=ligand_deck, ligand=ligand, output="both"
        )
        return ligand_table(reading, endpoint=endpoint, site=site, presence=presence)

    @arg_digest()
    def site_table(
        self,
        *,
        site=None,
        position=None,
        ligand_ref=None,
        ligand_deck=None,
        ligand=None,
        skip_digestion=False,
    ) -> SiteTable:
        """Filter reported sites by category, canonical position or exact source ligand."""
        from .site_table import site_table

        reading = self.proteins.reported_sites(
            ligand_deck=ligand_deck, ligand=ligand, output="both"
        )
        return site_table(reading, site=site, position=position, ligand_ref=ligand_ref)

    @arg_digest()
    def enzyme_activity_table(
        self,
        *,
        category=None,
        ligand_deck=None,
        ligand=None,
        skip_digestion=False,
    ) -> ProteinTable:
        """Read retained enzyme activity observations, optionally by category.

        Try ``category="inhibitor"`` for declared roles or ``"mutation"``
        for whole sequence features mentioning activity. Use
        ``proteins.enzyme_activity(output="both")`` for full context and coverage.
        """
        from .enzyme_activity_table import enzyme_activity_table

        reading = self.proteins.enzyme_activity(
            ligand_deck=ligand_deck, ligand=ligand, output="both"
        )
        return enzyme_activity_table(reading, category=category)

    @arg_digest()
    def mutation_table(
        self,
        *,
        site=None,
        effect=None,
        position=None,
        ligand_deck=None,
        skip_digestion=False,
    ) -> ProteinTable:
        """Tabulate changes by site overlap and literal topics such as activity.

        Each row preserves the full description, including conditions and negations.
        Use ``proteins.site_mutations(output="both")`` for details and coverage.
        """
        from .mutation_table import mutation_table

        reading = self.proteins.site_mutations(ligand_deck=ligand_deck, output="both")
        return mutation_table(reading, site=site, effect=effect, position=position)

    @arg_digest()
    def ligand_report(
        self,
        ligand_deck: Any | None = None,
        *,
        skip_digestion: bool = False,
    ) -> Dict[str, Any]:
        """Read reported sites, actions and direct-target measurements by ligand.

        Read only retained records. Optionally supply the result of
        ``sabueso.ligand_deck(card, structure_ligands="all")`` to connect
        chemical records through supported identities. A tested compound
        need not bind. Missing site links describe only this reading.
        When requested, enzyme_kinetics retains SABIO-RK experiments at
        construct scope independently of tested compound identities.
        If BRENDA roles were requested, enzyme_modulators lists their
        original records separately from the chemical identity groups.
        Q-BioLiP sites preserve both numbering axes and relevance flags.
        Polymer ligands are listed separately in q_biolip_polymer_sites.
        ROAD sites retain PDB-numbered ligand instances and geometric classes
        on each matching CCD record, independently of assay action.
        """
        from .ligand_report import ligand_report

        return ligand_report(self, ligand_deck)

    @arg_digest()
    def ligand_sites(
        self,
        *,
        investigation_flag_rule: str | None = DEFAULT_INVESTIGATION_FLAG_RULE,
        skip_digestion: bool = False,
    ) -> Dict[str, Any]:
        """Residues each ligand contacts, next to the protein's annotated sites.

        The default ``ligand_investigation_flag@1`` groups retained entity
        declarations. Select ``ligand_investigation_flag@2`` for retained RCSB
        instance scores, or ``None`` for the legacy projection.
        """
        from .ligand_sites import ligand_sites_view

        return ligand_sites_view(self, investigation_flag_rule=investigation_flag_rule)

    @arg_digest()
    def explain_ligand_site(
        self,
        ligand_site_ref: str,
        skip_digestion: bool = False,
        *,
        investigation_flag_rule: str | None = DEFAULT_INVESTIGATION_FLAG_RULE,
    ) -> Dict[str, Any]:
        """Explain a native site relationship's class and contacts at this card pin.

        The explanation retains selected annotations, their support and the
        source locations, conflicts and unknown inputs of the selected flag rule.
        """
        from .ligand_explanation import explain_ligand_site

        return explain_ligand_site(
            self, ligand_site_ref, investigation_flag_rule=investigation_flag_rule
        )

    @arg_digest()
    def ligands(
        self,
        deck: Any,
        include_indirect: bool = False,
        thresholds: Dict[str, Any] | None = None,
        skip_digestion: bool = False,
        *,
        counting_rule: str = "ligand_measurement_count@2",
        classification_rule: str = "bioactivity_class@4",
        measurement_rule: str = DEFAULT_MEASUREMENT_RULE,
        target_scope_rule: str = DEFAULT_TARGET_SCOPE_RULE,
        investigation_flag_rule: str | None = DEFAULT_INVESTIGATION_FLAG_RULE,
    ) -> Dict[str, Any]:
        """This protein crossed with a deck of SmallMoleculeCards (``ligand_deck``).

        ``bioactivity.measurements`` counts distinct included groups and ``records``
        counts source records. Explicit ``counting_rule="ligand_measurement_count@1"``
        reproduces the legacy measurement counter; the stored cards stay unchanged.
        Pass the same ``measurement_rule`` as the activity view; group counts do
        not establish independent experiments under either policy.
        Default target scope @2 retains exclusions and original assignments.
        Use the same ``target_scope_rule`` for the activity and ligand views.
        Group investigation flags with entity declarations by default.
        """
        from .ligands import ligands_view

        return ligands_view(
            self,
            deck,
            include_indirect,
            thresholds,
            counting_rule=counting_rule,
            classification_rule=classification_rule,
            measurement_rule=measurement_rule,
            target_scope_rule=target_scope_rule,
            investigation_flag_rule=investigation_flag_rule,
        )

    @arg_digest()
    def explain_ligand(
        self,
        molecule_ref: str,
        deck: Any,
        include_indirect: bool = False,
        thresholds: Dict[str, Any] | None = None,
        skip_digestion: bool = False,
        *,
        counting_rule: str = "ligand_measurement_count@2",
        classification_rule: str = "bioactivity_class@4",
        measurement_rule: str = DEFAULT_MEASUREMENT_RULE,
        target_scope_rule: str = DEFAULT_TARGET_SCOPE_RULE,
        investigation_flag_rule: str | None = DEFAULT_INVESTIGATION_FLAG_RULE,
    ) -> Dict[str, Any]:
        """Explain this protein's crossing with an exact molecule card id in a deck.

        The explanation retains protein/molecule pins, source-stated
        identities, measured classes, structural/site support and deck membership.
        It records exact counted group/record ids and the selected counting rule.
        The selected flag rule and target scope retain their own input diagnostics.
        Duplicate members remain explicit; no identifier resolution or acquisition occurs.
        """
        from .ligand_explanation import explain_ligand

        return explain_ligand(
            self,
            molecule_ref,
            deck,
            include_indirect,
            thresholds,
            counting_rule=counting_rule,
            classification_rule=classification_rule,
            measurement_rule=measurement_rule,
            target_scope_rule=target_scope_rule,
            investigation_flag_rule=investigation_flag_rule,
        )

    @arg_digest()
    def compare_ligands(
        self,
        deck: Any,
        other: "Card",
        other_deck: Any,
        include_indirect: bool = False,
        thresholds: Dict[str, Any] | None = None,
        skip_digestion: bool = False,
        *,
        counting_rule: str = "ligand_measurement_count@2",
        classification_rule: str = "bioactivity_class@4",
        measurement_rule: str = DEFAULT_MEASUREMENT_RULE,
        target_scope_rule: str = DEFAULT_TARGET_SCOPE_RULE,
        investigation_flag_rule: str | None = DEFAULT_INVESTIGATION_FLAG_RULE,
    ) -> Dict[str, Any]:
        """Molecules related to this protein and to ``other``, side by side.

        The selected classification, measurement and target-scope policies apply
        to both sides. Default target scope @2 keeps each side's source diagnostics.
        """
        from .ligands import compare_ligands

        return compare_ligands(
            self,
            deck,
            other,
            other_deck,
            include_indirect,
            thresholds,
            counting_rule=counting_rule,
            classification_rule=classification_rule,
            measurement_rule=measurement_rule,
            target_scope_rule=target_scope_rule,
            investigation_flag_rule=investigation_flag_rule,
        )

    @arg_digest()
    def compare_knowledge(
        self,
        other: "Card",
        residue_map: Dict[int, int] | None = None,
        skip_digestion: bool = False,
        *,
        comparison_rule: str = DEFAULT_COMPARISON_RULE,
    ) -> Dict[str, Any]:
        """What this card and ``other`` both state, what only one states, and what they
        state differently (#59). Both Cards must have the same molecular type.
        Protein positional features are compared only through
        ``residue_map`` ({position here: position in other}, e.g. from a MolSysMT
        alignment). The default ``card_knowledge_diff@2`` retains typed values,
        units, sources, ambiguous candidates and exact supplied map pairs.
        Use ``comparison_rule="card_knowledge_diff@1"`` for the legacy result
        format. See ``sabueso.core.card_diff``."""
        from .card_diff import compare_knowledge

        return compare_knowledge(
            self, other, residue_map, comparison_rule=comparison_rule
        )

    def get(self, field_path: str = _FIELD_PATH_OMITTED, **options: Any) -> Any:
        """Read a literal field path or request a scientific property by keyword."""
        if field_path is _FIELD_PATH_OMITTED:
            from .molecular_query import get

            return get(self, **options)
        if options:
            from .errors import ArgumentError

            raise ArgumentError("Use a literal field path or a scientific request.")
        cur = self.sections
        for key in field_path.split("."):
            if not isinstance(cur, dict) or key not in cur:
                return None
            cur = cur[key]
        return cur

    def plan_enrichment(self, **options):
        """Preview retained and missing sources without acquiring anything."""
        from .card_enrichment import plan

        return plan(self, options)

    def enrich(self, **options):
        """Return a new Card with the missing parts of an explicit request.

        Use property flags, a profile or source options. Keep the returned Card.
        The original Card and any Deck holding it remain unchanged.
        """
        from .card_enrichment import enrich

        return enrich(self, options)

    def prune(self, **options):
        """Return a lighter Card without the selected optional sources.

        This is a local projection. The input and its saved snapshots are unchanged.
        """
        from .card_enrichment import prune

        return prune(self, options)

    def refresh(self, **options):
        """Reacquire the recorded sources, applying overrides, and return a new Card."""
        from .card_enrichment import _store
        from .migration import refresh_card

        return refresh_card(self, store=_store(options), **options)[0]

    @arg_digest()
    def describe_property(self, property_name):
        """Describe a getter for this Card type without reading its contents."""
        from .property_catalog import describe

        return describe(property_name, "cards", self.meta.get("entity_type") or "")

    @arg_digest()
    def list_properties(self, *, include_aliases=False):
        """Return the scientific getter names for this Card's declared type."""
        from .molecular_properties import property_names

        return property_names(
            "cards", self.meta.get("entity_type") or "", include_aliases=include_aliases
        )

    @property
    def proteins(self):
        """Read protein properties with the same scalar shape as Card.get."""
        from .molecular_query import ProteinQueries

        return ProteinQueries(self)

    @property
    def small_molecules(self):
        """Read small-molecule properties with the same scalar shape as Card.get."""
        from .molecular_query import SmallMoleculeQueries

        return SmallMoleculeQueries(self)

    def query(self, **options):
        """Capture this Card for repeated scientific property reads."""
        from .molecular_query import MolecularQuery

        return MolecularQuery(self, **options)

    def set(self, field_path: str, value: Any, source_assertion_ids: List[str]) -> None:
        cur = self.sections
        parts = field_path.split(".")
        for key in parts[:-1]:
            if key not in cur or not isinstance(cur[key], dict):
                cur[key] = {}
            cur = cur[key]
        cur[parts[-1]] = field_node(field_path, value, source_assertion_ids)

    def quantity(self, field_path: str) -> Any:
        """The field's value as a PyUnitWizard quantity (session's default form).

        Raises SchemaError when the field holds no quantity.
        """
        return to_quantity(self.get(field_path))

    def quantity_columns(self, template: str) -> Dict[str, Any]:
        """Every quantity at ``template`` as array quantities, one per stored unit.

        ``template`` names a column as the seal does, without list indices, e.g.
        ``relationships.has_structure.resolution`` or
        ``relationships.has_bioactivity.measurement.normalized``. Values keep their stored
        order (relationships by id). Units are never mixed or converted: a column holding
        nanomolar and percent returns both, keyed by unit.
        """
        return quantity_columns(
            {
                "sections": self.sections,
                "relationship_store": self.relationship_store.to_list(),
            },
            template,
        )

    @arg_digest()
    def extract(
        self, field_paths: List[str], skip_digestion: bool = False
    ) -> Dict[str, Any]:
        """``{field_path: node}``; a single path is one field, not its characters."""
        return {fp: self.get(fp) for fp in field_paths}

    def list_fields(self) -> List[str]:
        out: List[str] = []

        def walk(prefix: str, obj: Any) -> None:
            if isinstance(obj, dict):
                for k, v in obj.items():
                    path = f"{prefix}.{k}" if prefix else k
                    out.append(path)
                    walk(path, v)

        walk("", self.sections)
        return out

    def _content(self):
        return {
            "meta": self.meta,
            "sections": self.sections,
            "source_assertion_store": self.source_assertion_store.to_list(),
            "relationship_store": self.relationship_store.to_list(),
            "selection_rules": self.selection_rules,
            "quality": self.quality,
            "entities": self.entities(),
            **self.unknown_stored,
        }

    def _stored_content(self):
        """Retain the original projection only while the whole state is unchanged."""
        data = self._content()
        if self._original_glossary is not None:
            from .snapshot import snapshot_id

            current, original = self._original_glossary
            if snapshot_id(data) == current:
                data.pop("entities")
                data.update(original)
        return data

    def to_dict(self) -> Dict[str, Any]:
        """Return detached Card content with a complete quantity seal."""
        data = copy.deepcopy(self._stored_content())
        data["quantities"] = seal(data)
        return data

    def _detached_copy(self):
        """Reopen in-memory content without carrying runtime acquisition credit."""
        pin = (
            self.pinned_ref()
            if self._original_glossary is not None and self.id
            else None
        )
        return Card.from_dict(self.to_dict(), expected_ref=pin)

    def to_json(self, path: str) -> None:
        from sabueso.tools.card.storage import save_card_json

        save_card_json(self, path)

    @arg_digest()
    def to_notebook(
        self,
        path=".",
        *,
        title=None,
        mode="full",
        language="en",
        include_code=True,
        include_card_snapshot=False,
        skip_digestion=False,
    ):
        """Write an offline notebook report of this exact card snapshot."""
        from sabueso.tools.card.notebook import write_notebook

        return write_notebook(
            self,
            path,
            title=title,
            mode=mode,
            language=language,
            include_code=include_code,
            include_card_snapshot=include_card_snapshot,
        )

    def to_sqlite(
        self, path: str, table: str = "cards", id_field: str | None = None
    ) -> None:
        from sabueso.tools.card.storage import save_card_sqlite

        save_card_sqlite(self, path, table=table, id_field=id_field)

    @classmethod
    def from_dict(cls, data: Dict[str, Any], *, expected_ref=None) -> "Card":
        """Rebuild a Card, including its SourceAssertionStore, from ``to_dict()`` output.

        The card's schema version is checked first (``sabueso.core.schema_version``): a
        card of another schema line is refused, and one of a newer version of this line is
        read with a warning. A legacy conflict quantity outside the original seal
        or a glossary produced by historical coercion requires a previously saved
        whole-Card pin. Never derive that pin from the input being checked.
        """
        from sabueso._private.argdigest.argument.expected_ref import digest_expected_ref

        from .errors import StorageError
        from .snapshot import pinned_ref, snapshot_id

        # The card owns its content: later changes to ``data`` do not reach it.
        data = copy.deepcopy(dict(data))
        if expected_ref is not None:
            digest_expected_ref(expected_ref, caller="sabueso.core.card.Card.from_dict")
            if (
                pinned_ref((data.get("meta") or {}).get("card_id"), snapshot_id(data))
                != expected_ref
            ):
                raise StorageError("The stored Card does not match the expected pin.")
        return cls._restore(data, expected_ref)

    @classmethod
    def _restore(cls, data, expected_ref):
        """Read owned data after the caller has verified any supplied pin."""
        from .errors import StorageError
        from .schema_version import check_card_schema
        from .snapshot import pinned_ref, snapshot_id

        newer = check_card_schema(data.get("meta"), CARD_SCHEMA_VERSION)
        legacy_seal = verify(
            data,
            data.pop("quantities", None),
            pinned_original=expected_ref is not None and not newer,
        )
        known = {
            "meta",
            "sections",
            "source_assertion_store",
            "relationship_store",
            "selection_rules",
            "quality",
            "entities",
        }
        card = cls(**{k: v for k, v in data.items() if k in known})
        card._legacy_conflict_seal = legacy_seal
        card.unknown_stored = {k: v for k, v in data.items() if k not in known}
        if not newer:
            card._admit_glossary(data, expected_ref)
        if (
            expected_ref is not None
            and pinned_ref(card.id, snapshot_id(card._stored_content())) != expected_ref
        ):
            raise StorageError("Rebuilding the Card changed its expected pin.")
        if newer:
            from sabueso._private.smonitor.outcomes import report_newer_schema

            report_newer_schema(card.id or "", card.meta["schema_version"])
        return card

    def _admit_glossary(self, data, expected_ref):
        from .entities import ORIGINAL_GLOSSARY_RULE, build_entities
        from .errors import StorageError
        from .snapshot import canonical_json, snapshot_id

        if "entities" not in data:
            if self.meta["schema_version"] == "0.3.0":
                self._original_glossary = (snapshot_id(self._content()), {})
            return
        stored = data["entities"]
        if stored == self.entities():
            return
        if expected_ref is None:
            raise StorageError(
                "The stored entity glossary differs from the typed projection. Historical replay requires the original Card pin."
            )
        try:
            original = build_entities(self, rule=ORIGINAL_GLOSSARY_RULE)
        except (AttributeError, ValueError, TypeError) as error:
            raise StorageError(
                "Cannot reproduce the original entity glossary."
            ) from error
        if canonical_json(stored) != canonical_json(original):
            raise StorageError(
                "The stored entity glossary matches neither supported rule."
            )
        self._original_glossary = (snapshot_id(self._content()), {"entities": stored})

    @classmethod
    def from_json(cls, path: str, *, expected_ref=None) -> "Card":
        from sabueso.tools.card.storage import _read_card_json

        return cls.from_dict(_read_card_json(path), expected_ref=expected_ref)

    @classmethod
    def from_sqlite(
        cls,
        path: str,
        table: str = "cards",
        card_id: str | None = None,
        *,
        expected_ref=None,
    ) -> "Card | None":
        from sabueso.tools.card.storage import _read_card_sqlite

        data = _read_card_sqlite(path, table=table, card_id=card_id)
        if data is None:
            return None
        return cls.from_dict(data, expected_ref=expected_ref)

    def to_deck(self) -> Any:
        from .deck import Deck

        return Deck([self])

    def compare(self, other: "Card", fields: List[str] | None = None) -> Dict[str, Any]:
        """``{field_path: {"self": node, "other": node}}``; ``fields`` as in ``extract``."""
        mine = self.extract([] if fields is None else fields)
        theirs = other.extract(list(mine))
        return {fp: {"self": mine[fp], "other": theirs[fp]} for fp in mine}

    @arg_digest()
    def expand(
        self,
        predicate: Any,
        limit: int = 50,
        options: Dict[str, Dict[str, Any]] | None = None,
        terms: str | None = None,
        skip_digestion: bool = False,
    ) -> Any:
        """Deck of the entities this card relates to by ``predicate``
        (``relationship_expansion@1``, #91); see ``sabueso.expand``."""
        from sabueso.tools.navigate import _expand

        return _expand([self], predicate, limit, options or {}, terms)
