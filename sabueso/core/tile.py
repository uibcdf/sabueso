"""Independently readable source subjects with verifiable captured revisions."""

import re
from copy import deepcopy

from sabueso._private.argdigest import arg_digest

from .errors import StorageError
from .snapshot import SNAPSHOT_ID, canonical_json, digest

FORMAT = "sabueso.pdb_entry_tile@1"
PDB_TILE = re.compile(r"sabueso:tile/pdb_entry/pdb:[0-9][A-Z0-9]{3}\Z")
DISEASE_FORMAT = "sabueso.disease_tile@1"
DISEASE_TILE = re.compile(r"sabueso:tile/disease/mondo:MONDO:[0-9]+\Z")
ASSEMBLY_FORMAT = "sabueso.pdb_assembly_tile@1"
PISA_INTERFACE_FORMAT = "sabueso.pdbe_pisa_interface_tile@1"
PREDICTION_CONFIDENCE_FORMAT = "sabueso.prediction_confidence_tile@1"
ASSEMBLY_ID = r"[A-Za-z0-9][A-Za-z0-9_.-]*"
KINDS = {
    FORMAT: "pdb_entry",
    DISEASE_FORMAT: "disease",
    ASSEMBLY_FORMAT: "pdb_assembly",
    PISA_INTERFACE_FORMAT: "interface",
    PREDICTION_CONFIDENCE_FORMAT: "prediction_confidence",
    "sabueso.publication_tile@1": "publication",
    "sabueso.assay_tile@1": "assay",
    "sabueso.clinical_study_tile@1": "clinical_study",
}
PATTERNS = {
    FORMAT: PDB_TILE,
    DISEASE_FORMAT: DISEASE_TILE,
    ASSEMBLY_FORMAT: re.compile(
        rf"sabueso:tile/pdb_assembly/pdb_assembly:[0-9][A-Z0-9]{{3}}:{ASSEMBLY_ID}\Z"
    ),
    PISA_INTERFACE_FORMAT: re.compile(
        rf"sabueso:tile/interface/pdbe_pisa:[0-9][A-Z0-9]{{3}}:{ASSEMBLY_ID}:[1-9][0-9]*\Z"
    ),
    PREDICTION_CONFIDENCE_FORMAT: re.compile(
        r"sabueso:tile/prediction_confidence/(alphafold|alphafold3):[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z"
    ),
    "sabueso.publication_tile@1": re.compile(
        r"sabueso:tile/publication/(pubmed|pmc|doi):[^\s@#]+\Z"
    ),
    "sabueso.assay_tile@1": re.compile(
        r"sabueso:tile/assay/chembl_assay:CHEMBL[0-9]+\Z"
    ),
    "sabueso.clinical_study_tile@1": re.compile(
        r"sabueso:tile/clinical_study/nct:NCT[0-9]{8}\Z"
    ),
}


class Tile:
    """One detached, source-backed record and its molecular associations."""

    def __repr__(self):
        from ._preview import render

        return render(self)

    def _repr_html_(self):
        from ._preview import render

        return render(self, html=True)

    def __init__(self, document):
        self._document = deepcopy(document)
        pattern = PATTERNS.get(self._document["format"])
        if pattern is None or not pattern.fullmatch(self.id):
            raise StorageError("Unsupported Tile format or identity.")
        if self.id != f"sabueso:tile/{self.kind}/{self.subject_ref}":
            raise StorageError("Tile subject and identity differ.")
        if self.kind == "pdb_assembly":
            from .pisa_tile import validate_pisa_tile

            validate_pisa_tile(self._document)
        elif self.kind == "interface":
            from .pisa_interface import validate_interface

            validate_interface(self._document)
        assertions = self._document["source_assertions"]
        additional = self._document.get("additional_source_assertions", [])
        ids = {row["id"] for row in assertions}
        additional_ids = {row["id"] for row in additional}
        if additional and (
            self.kind != "disease"
            or len(additional_ids) != len(additional)
            or ids & additional_ids
        ):
            raise StorageError("Invalid additional disease Tile source assertions.")
        field_ids = ids | additional_ids
        for records, available in (
            (self._document["fields"].values(), field_ids),
            (self._document["relationships"], ids),
        ):
            for record in records:
                refs = record.get("source_assertion_ids")
                if not refs or not set(refs) <= available:
                    raise StorageError(
                        "Tile item lacks its required source assertions."
                    )

    @property
    def id(self):
        return self._document["id"]

    @property
    def subject_ref(self):
        return self._document["subject_ref"]

    @property
    def kind(self):
        return KINDS[self._document["format"]]

    @property
    def revision(self):
        return deepcopy(self._document["revision"])

    @property
    def fields(self):
        return deepcopy(self._document["fields"])

    @property
    def inventory(self):
        return deepcopy(self._document.get("inventory"))

    def _disease_card(self):
        """Adapt a disease Tile to the existing disease source-support engine."""
        from .card import Card
        from .errors import ArgumentError

        if self.kind != "disease":
            raise ArgumentError("Expected a disease Tile.")
        source = self._document
        card_id = f"sabueso:disease:{self.subject_ref}"
        if "original_card_context" in source:
            card = Card.from_dict(
                {
                    **source["original_card_context"],
                    "sections": source["sections"],
                    "source_assertion_store": source["source_assertions"],
                    "relationship_store": source["relationships"],
                }
            )
            if (
                card.id != card_id
                or card.meta["entity_type"] != "disease"
                or card.meta["schema_version"] != source["card_schema_version"]
            ):
                raise StorageError(
                    "Original disease Card context differs from its Tile."
                )
            return card
        return Card(
            meta={
                "entity_type": "disease",
                "card_id": card_id,
                "schema_version": source["card_schema_version"],
            },
            sections=deepcopy(source["sections"]),
            source_assertion_store=deepcopy(source["source_assertions"]),
            relationship_store=self.relationships(),
        )

    def source_entry(self):
        """Reconstruct the original source reading from a PDB Tile."""
        from sabueso.tools.db._rcsb_entry import EntryResult

        graph, *sources = self._document["source_records"]
        header = sources[0] if sources else None
        return EntryResult(graph, header, self.inventory["reason"], scope="deposited")

    def construct_differences(self):
        """Read original construct differences on a pinned PDB entry's native axes."""
        from .deposited_construct import construct_differences

        return construct_differences(self)

    @property
    def source_assertions(self):
        return deepcopy(
            self._document["source_assertions"]
            + self._document.get("additional_source_assertions", [])
        )

    def relationships(self):
        """Return the original associations in their asserted direction."""
        return deepcopy(self._document["relationships"])

    def pinned_ref(self):
        return f"{self.id}@{digest(canonical_json(self._document))}"

    def to_dict(self):
        return {**deepcopy(self._document), "pin": self.pinned_ref()}

    def get(self, **options):
        """Read named properties of this Tile, optionally with their sources."""
        from .molecular_query import get

        return get(self, **options)

    @arg_digest()
    def describe_property(self, property_name):
        """Describe a getter for this Tile kind."""
        from .property_catalog import describe

        return describe(property_name, "tiles", self.kind)

    @arg_digest()
    def list_properties(self, *, include_aliases=False):
        """Return the scientific getter names for this Tile's kind."""
        from .molecular_properties import property_names

        return property_names("tiles", self.kind, include_aliases=include_aliases)

    def query(self, **options):
        """Capture this Tile for repeated scientific property reads."""
        from .molecular_query import MolecularQuery

        return MolecularQuery(self, **options)

    @arg_digest()
    def assembly(
        self,
        assembly_id,
        skip_digestion=False,
        *,
        pisa=False,
        pisa_client=None,
        assembly_claims=(),
    ):
        """Open an assembly declaration from this exact PDB entry capture."""
        from sabueso.tools._pdb_assembly_tiles import assembly_tile

        tile = assembly_tile(self, assembly_id)
        if assembly_claims:
            from sabueso.core.assembly_corroboration import corroborate_from_entry

            tile = corroborate_from_entry(self, tile, assembly_id, assembly_claims)
        if pisa:
            from .pisa_tile import with_pisa

            return with_pisa(tile, pisa_client)
        return tile

    @arg_digest()
    def interface(self, interface_id, *, skip_digestion=False):
        """Select a numbered PDBePISA interface from this captured assembly offline."""
        from sabueso._private.argdigest.argument.interface_id import digest_interface_id

        from .pisa_interface import select_interface

        return select_interface(
            self,
            digest_interface_id(interface_id, caller="sabueso.core.tile.interface"),
        )

    @arg_digest()
    def eppic_candidates(self, eppic_annotations, *, skip_digestion=False):
        """Find compatible asymmetric-unit partners for a PDBePISA interface.

        Pass the result of eppic.get_annotations for the same PDB entry.
        This local check preserves independent method calls, areas and IDs.
        A candidate establishes neither identical contacts nor residue mappings.
        """
        from .interface_correspondence import eppic_candidates

        return eppic_candidates(self, eppic_annotations)

    @arg_digest()
    def compare_eppic_residues(
        self,
        eppic_annotations,
        eppic_residues,
        eppic_sequences,
        *,
        pdb_entry,
        protein_card,
        skip_digestion=False,
    ):
        """Compare reported residue burial locally on one UniProt Card.

        Supply the annotation, selected interface residue and sequence
        responses from EPPIC, the original PDB entry Tile and a protein
        Card. Each partner keeps its own verified and unmatched rows.
        """
        from .interface_residues import compare_residues

        return compare_residues(
            self,
            eppic_annotations,
            eppic_residues,
            eppic_sequences,
            pdb_entry,
            protein_card,
        )

    @arg_digest()
    def review_interface(
        self,
        eppic_annotations,
        eppic_residues,
        eppic_sequences,
        *,
        pdb_entry,
        protein_card,
        skip_digestion=False,
    ):
        """Review a selected PISA interface with EPPIC and mapped protein observations.

        The overlap is positional on the same reference. Mutational effects
        stay on their source constructs, irrespective of the overlapping copy.
        """
        from .protein_regions import review_interface

        comparison = self.compare_eppic_residues(
            eppic_annotations,
            eppic_residues,
            eppic_sequences,
            pdb_entry=pdb_entry,
            protein_card=protein_card,
        )
        return review_interface(self, pdb_entry, protein_card, comparison)

    @arg_digest()
    def plddt(self, chain_id, *, region=None, skip_digestion=False):
        """Read pLDDT on the source atom or coordinate-residue axis."""
        from sabueso._private.argdigest.argument.chain_id import digest_chain_id

        from .prediction_confidence import confidence_plddt

        return confidence_plddt(self, digest_chain_id(chain_id), region)

    @arg_digest()
    def pae(
        self,
        path,
        chain_pair,
        *,
        aligned_region=None,
        predicted_region=None,
        max_encoded_bytes=32 * 1024**2,
        max_decoded_bytes=32 * 1024**2,
        operation_budget=100_000,
        skip_digestion=False,
    ):
        """Read an ordered block from the exact PAE artifact pinned by this Tile."""
        from sabueso._private.argdigest.argument.chain_pair import digest_chain_pair
        from sabueso._private.argdigest.argument.max_decoded_bytes import (
            digest_max_decoded_bytes,
        )
        from sabueso._private.argdigest.argument.max_encoded_bytes import (
            digest_max_encoded_bytes,
        )
        from sabueso._private.argdigest.argument.operation_budget import (
            digest_operation_budget,
        )
        from sabueso._private.argdigest.argument.path import digest_path

        from .prediction_confidence import pae_block

        return pae_block(
            self,
            digest_path(path),
            digest_chain_pair(chain_pair),
            aligned_region,
            predicted_region,
            digest_max_encoded_bytes(max_encoded_bytes),
            digest_max_decoded_bytes(max_decoded_bytes),
            digest_operation_budget(operation_budget),
        )

    @arg_digest()
    def interface_confidence(self, chain_pair, *, skip_digestion=False):
        """Read source-declared chain-pair metrics in the requested order."""
        from sabueso._private.argdigest.argument.chain_pair import digest_chain_pair

        from .prediction_confidence import interface_confidence

        return interface_confidence(self, digest_chain_pair(chain_pair))

    @arg_digest()
    def save_reading(
        self,
        path,
        related_tiles=(),
        *,
        compression="gzip",
        overwrite=False,
        skip_digestion=False,
    ):
        """Save an Explorer reading with explicitly supplied, source-linked Tiles."""
        from sabueso.explorer._tile_session import save_tile_reading

        return save_tile_reading(
            self, path, related_tiles, compression=compression, overwrite=overwrite
        )

    @classmethod
    def from_dict(cls, stored):
        """Read and verify a capture without consulting any source."""
        try:
            document = dict(stored)
            pin = document.pop("pin")
            tile = cls(document)
            if pin != tile.pinned_ref():
                raise StorageError("Tile capture does not match its pin.")
            return tile
        except (AttributeError, KeyError, TypeError, ValueError) as exc:
            raise StorageError("Malformed saved Tile.") from exc


def tile_reference(ref):
    subject, marker, pin = ref.partition("@")
    if (
        not any(pattern.fullmatch(subject) for pattern in PATTERNS.values())
        or marker
        and not SNAPSHOT_ID.fullmatch(pin)
    ):
        raise StorageError("Malformed Tile reference.")
    return subject, pin or None
