"""The shape of the cards Sabueso writes, as key paths (card schema policy, #42).

``python tools/card_shape.py`` compares the shape of cards built from the
fixtures with ``schemas/card_shape_<CARD_SCHEMA_VERSION>.json``; ``--write`` records it.

A shape is every key path a stored card holds, without values: sections, SourceAssertion
and relationship keys (per predicate), their qualifiers and metadata, and quality records.
Raw source content (``asserted_value``), the quantities seal (PyUnitWizard's format) and
the selection rules (versioned apart) are not part of it.

A schema version is fixed once a release publishes it, and a published version has a
frozen card in ``temp_data/frozen_cards/``. For such a version ``--write`` refuses: a
changed shape needs a new ``CARD_SCHEMA_VERSION``.
"""

from __future__ import annotations

import argparse
import json
import sys
import warnings
from pathlib import Path
from typing import Any, Iterator, List

ROOT = Path(__file__).resolve().parents[1]
FROZEN = ROOT / "temp_data" / "frozen_cards"
OPAQUE = {"asserted_value", "normalized_value"}
#: Qualifiers whose keys are data (chain ids), recorded as ``{chain}`` so that a new
#: chain name is not a new shape. Since schema 0.3.5; the 0.3.4 shape lists chains.
CHAIN_KEYED = {
    "observed",
    "author_numbering",
    "secondary_structure",
    "membrane_segments",
}


def _paths(node: Any, prefix: str) -> Iterator[str]:
    if isinstance(node, dict):
        chain_keyed = prefix.endswith(tuple(f"qualifiers.{k}" for k in CHAIN_KEYED))
        for key, value in node.items():
            key = "{chain}" if chain_keyed else key
            here = f"{prefix}.{key}" if prefix else str(key)
            yield here
            if key not in OPAQUE:
                yield from _paths(value, here)
    elif isinstance(node, list):
        for item in node:
            yield from _paths(item, f"{prefix}[]")


def card_shape(data: dict) -> List[str]:
    """The sorted key paths of a stored card (``Card.to_dict()`` output)."""
    paths = set()
    for key in data:
        paths.add(key)
    paths.update(_paths(data.get("meta") or {}, "meta"))
    paths.update(_paths(data.get("sections") or {}, "sections"))
    paths.update(_paths(data.get("quality") or {}, "quality"))
    for entry in (data.get("entities") or {}).values():  # keys are entity refs
        paths.update(_paths(entry, "entities[]"))
    for assertion in data.get("source_assertion_store") or []:
        paths.update(_paths(assertion, "source_assertion_store[]"))
    for relationship in data.get("relationship_store") or []:
        predicate = relationship.get("predicate")
        paths.update(_paths(relationship, f"relationship_store[{predicate}]"))
    return sorted(paths)


def _synthetic_kinetics_card(resolver):
    """Exercise parameter ranges and uncertainties without distributing source data."""
    from tempfile import TemporaryDirectory

    import sabueso
    from tools.sabio_rk_example import entry, write

    with TemporaryDirectory() as directory:
        return sabueso.get_card(
            "P52270",
            resolver=resolver,
            sabio_rk=True,
            sabio_rk_client=write(Path(directory), entry()),
        )


def _synthetic_q_biolip_card(resolver):
    """Cover assembly and residue axes with a synthetic page and export."""
    from tempfile import TemporaryDirectory

    import sabueso
    from tools.q_biolip_example import row, write

    with TemporaryDirectory() as directory:
        return sabueso.get_card(
            "P52270",
            resolver=resolver,
            q_biolip=True,
            q_biolip_client=write(Path(directory), row()),
        )


def _synthetic_road_card(resolver):
    """Exercise optional site columns without distributing the provider table."""
    import csv
    from hashlib import sha256
    from tempfile import TemporaryDirectory
    from unittest.mock import patch

    import sabueso
    from sabueso.mappings import road
    from sabueso.tools.db.road import FixtureROADClient

    row = dict.fromkeys(road.COLUMNS, "")
    row.update(
        ID="9ZZZ_X501XYZ",
        source_pdb="9ZZZ",
        ligand_code="X.501:XYZ",
        binding_site="X.5A",
        functional_site_res="X.7",
        chains_in_site="X",
        nearby_ions="X.502:ZN",
        uniprot_ac="P52270",
        site_category="orthosteric",
        min_dist="2",
        avg_dist="4",
        median_dist="3",
        pdb_resolution="1.5",
    )
    with TemporaryDirectory() as directory:
        path = Path(directory) / "synthetic.csv"
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=road.COLUMNS)
            writer.writeheader()
            writer.writerow(row)
        with patch.multiple(
            road,
            REVISION="synthetic",
            N_SITES=1,
            SHA256=sha256(path.read_bytes()).hexdigest(),
        ):
            return sabueso.get_card(
                "P52270",
                resolver=resolver,
                road=True,
                road_client=FixtureROADClient(path),
            )


def fixture_cards() -> List[dict]:
    """Cards built from the offline fixtures, covering every kind of stored content."""
    sys.path.insert(0, str(ROOT))
    import sabueso
    from sabueso.resolver import (
        EntityResolver,
        FixtureRCSBClient,
        FixtureUniProtClient,
    )
    from sabueso.tools.db.alphafold import FixtureAlphaFoldClient
    from sabueso.tools.db.bindingdb import FixtureBindingDBClient
    from sabueso.tools.db.brenda import FixtureBrendaClient
    from sabueso.tools.db.chembl import FixtureChEMBLClient
    from sabueso.tools.db.clinicaltrials import FixtureClinicalTrialsClient
    from sabueso.tools.db.clinvar import FixtureClinVarClient
    from sabueso.tools.db.diseases import FixtureDISEASESClient
    from sabueso.tools.db.europepmc import FixtureEuropePMCClient
    from sabueso.tools.db.gnomad import FixtureGnomADClient
    from sabueso.tools.db.gtex import FixtureGTExClient
    from sabueso.tools.db.interpro import FixtureInterProClient
    from sabueso.tools.db.medgen import FixtureMedGenClient
    from sabueso.tools.db.mondo import FixtureMONDOClient
    from sabueso.tools.db.ncbi_taxonomy import FixtureNCBITaxonomyClient
    from sabueso.tools.db.open_targets import FixtureOpenTargetsClient
    from sabueso.tools.db.orphadata import FixtureOrphadataClient
    from sabueso.tools.db.pdb_ccd import FixtureCCDClient
    from sabueso.tools.db.pdbe_kb import FixturePDBeKBClient
    from sabueso.tools.db.phi_base import FixturePHIBaseClient
    from sabueso.tools.db.pubchem import create_compound_card_from_file
    from sabueso.tools.db.pubchem_bioassay import FixturePubChemBioAssayClient
    from sabueso.tools.db.reactome import FixtureReactomeClient
    from sabueso.tools.db.refseq import FixtureRefSeqClient
    from sabueso.tools.db.rhea import FixtureRheaClient
    from sabueso.tools.db.signor import FixtureSignorClient
    from sabueso.tools.db.skempi import FixtureSKEMPIClient
    from sabueso.tools.db.stringdb import FixtureStringClient
    from sabueso.tools.db.unichem import FixtureUniChemClient
    from sabueso.tools.db.uniref import FixtureUniRefClient

    data = str(ROOT / "temp_data")
    resolver = EntityResolver(
        FixtureUniProtClient(data), rcsb_client=FixtureRCSBClient(data)
    )
    chembl = FixtureChEMBLClient(data)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        tctim, _ = sabueso.resolve(
            "P52270",
            resolver=resolver,
            profile="structural_baseline@1",
            # Pinned to the RCSB fixtures of release 0.4.0, so that adding a fixture
            # later does not change the fixed shape of a published schema (the profile
            # alone would fetch every structure UniProt lists).
            structures=["1SUX", "1TCD", "2OMA", "3Q37", "4HHP"],
            chembl_client=chembl,
            pdbe_kb_client=FixturePDBeKBClient(data),
            interpro_client=FixtureInterProClient(data),
            predicted_structures=True,
            alphafold_client=FixtureAlphaFoldClient(data),
            taxonomy=True,
            taxonomy_client=FixtureNCBITaxonomyClient(data),
            bindingdb={},
            bindingdb_client=FixtureBindingDBClient(data),
            brenda=True,
            brenda_client=FixtureBrendaClient(data),
            rhea=True,
            rhea_client=FixtureRheaClient(data, version="2026_04"),
            unichem_client=FixtureUniChemClient(data),
            pubchem_bioassay=True,
            pubchem_bioassay_client=FixturePubChemBioAssayClient(data),
            uniref=True,  # UniRef clusters and clustered_with (0.3.9, #103)
            uniref_client=FixtureUniRefClient(data),
        )
        # HsTIM also with OMA's orthologs (0.3.8).
        from sabueso.tools.db.oma import FixtureOMAClient

        hstim, _ = sabueso.resolve(
            "P60174",
            resolver=resolver,
            oma={},
            oma_client=FixtureOMAClient(data),
            signor=True,
            signor_client=FixtureSignorClient(data),
            structures=["1HTI", "1KLG", "4UNK"],
            chembl={},
            chembl_client=chembl,
            string={},
            string_client=FixtureStringClient(data),
            diseases={"channels": ["knowledge", "experiments", "textmining"]},
            diseases_client=FixtureDISEASESClient(data),
            open_targets={},
            open_targets_client=FixtureOpenTargetsClient(data),
            orphadata=True,
            orphadata_client=FixtureOrphadataClient(data),
            reactome=True,
            reactome_client=FixtureReactomeClient(data),
            clinvar={},
            clinvar_records=["VCV000012470.2"],
            clinvar_client=FixtureClinVarClient(data),
            gnomad={},
            exon_usage=True,  # gnomAD's pext (0.3.8, #102)
            gnomad_client=FixtureGnomADClient(data),
            gtex=True,  # GTEx's tissue terms (0.3.10, #102)
            gtex_client=FixtureGTExClient(data),
            medgen=True,
            medgen_client=FixtureMedGenClient(data),
            disease_identity=True,
            mondo_client=FixtureMONDOClient(data),
            europepmc={},
            europepmc_client=FixtureEuropePMCClient(data),
        )
        hstim.add_literature_assertion(
            "features_positional.natural_variant",
            {
                "start": 105,
                "substitution": {"original": "E", "alternatives": ["D"]},
                "description": "curated for the shape",
            },
            "pubmed:18562316",
            "shape",
            locator="Title",
            quote="shape",
            eco_code="ECO:0000269",
            curated_at="2026-09-24",
        )
        hstim.add_literature_assertion(
            "properties.physchem.logp", 1.0, "pubmed:1", "shape", method="shape"
        )
        hstim.add_literature_relationship(
            "interacts_with", "uniprot:Q00001", {"method": "shape"}, "pubmed:1", "shape"
        )
        hstim.add_literature_bioactivity(
            {"inchikey": "XBNHRNFODJOFRU-UHFFFAOYSA-N", "records": ["chembl:CHEMBL1"]},
            "IC50",
            "33 uM",
            "pubmed:1",
            "shape",
            "direct",
            assay_description="shape",
        )
        hstim.add_literature_bioactivity(
            {"inchikey": "XBNHRNFODJOFRU-UHFFFAOYSA-N", "records": ["chembl:CHEMBL1"]},
            "Ki",
            "10 uM",
            "pubmed:1",
            "shape",
            "direct",
            upper_value="20 uM",
            uncertainty={
                "kind": "ci",
                "lower": "8 uM",
                "upper": "12 uM",
                "level": 0.95,
                "n": 3,
            },
        )
        hstim.add_literature_bioactivity(
            {"inchikey": "XBNHRNFODJOFRU-UHFFFAOYSA-N", "records": ["chembl:CHEMBL1"]},
            "Kd",
            "12 nM",
            "pubmed:1",
            "shape",
            "direct",
            uncertainty={"kind": "sd", "value": "3 nM"},
        )
        hstim.add_literature_claim(
            "interface", "shape", "pubmed:1", "shape", about=["residues:14"]
        )
        # Biological context (#60): every key of each curated field.
        for field_path, item in (
            (
                "annotations.stage_expression",
                {
                    "stage": "s",
                    "observation": "o",
                    "host": "h",
                    "method": "m",
                    "level": "l",
                    "note": "n",
                },
            ),
            (
                "annotations.essentiality",
                {
                    "method": "m",
                    "phenotype": "p",
                    "stage": "s",
                    "host": "h",
                    "condition": "c",
                    "call": "c",
                    "note": "n",
                },
            ),
            (
                "annotations.accessibility",
                {
                    "compartment": "c",
                    "exposure": "e",
                    "stage": "s",
                    "host": "h",
                    "method": "m",
                    "note": "n",
                },
            ),
            (
                "annotations.metabolic_role",
                {
                    "pathway": "p",
                    "role": "r",
                    "stage": "s",
                    "host": "h",
                    "method": "m",
                    "note": "n",
                },
            ),
        ):
            hstim.add_literature_assertion(field_path, item, "pubmed:1", "shape")
        hstim.add_literature_engagement(
            {"inchikey": "XBNHRNFODJOFRU-UHFFFAOYSA-N", "records": ["chembl:CHEMBL1"]},
            [{"position": 12, "residue": "N"}],
            "covalent",
            "pubmed:1",
            "shape",
            covalent_residue=12,
            method="shape",
        )
        # Synthetic, explicitly supplied mentions exercise original extraction
        # intake and alternative fragment locations (0.3.12); no article is fetched.
        for fragment in ("UniProt:P60174", "α UniProtKB:P60174"):
            hstim.add_literature_extraction(
                sabueso.extract_literature_mentions(
                    fragment, "P60174", "pubmed:1", "Synthetic shape fragment"
                )
            )
        # Bind a public bibliographic projection to a labelled synthetic fragment;
        # this does not assert that the article contains the synthetic text.
        from sabueso.tools.db.europepmc import get_article

        hstim.add_literature_extraction(
            sabueso.extract_literature_mentions(
                "UniProt:P60174",
                "P60174",
                "pubmed:40832834",
                "Synthetic shape fragment",
                article_metadata=get_article(
                    "pubmed:40832834", client=FixtureEuropePMCClient(data)
                ),
            )
        )
        molecule, _ = sabueso.resolve(
            "pdb.ligand:BTS",
            chembl_client=chembl,
            ccd_client=FixtureCCDClient(data),
            unichem_client=FixtureUniChemClient(data),
        )
        compound = create_compound_card_from_file(
            ROOT / "temp_data" / "5978.json", "2026-09-24"
        )
        # A pathogen protein with PHI-base phenotypes, alone and on a host (0.3.6).
        pathogen, _ = sabueso.resolve(
            "Q4QGX0",
            resolver=resolver,
            phi_base=True,
            phi_base_client=FixturePHIBaseClient(data),
        )
        # A drug with its indications and the trials they cite (0.3.6).
        drug, _ = sabueso.resolve(
            "chembl:CHEMBL110",
            chembl_client=chembl,
            ccd_client=FixtureCCDClient(data),
            unichem_client=FixtureUniChemClient(data),
            trials={},
            clinicaltrials_client=FixtureClinicalTrialsClient(data),
        )
        # Vincristine with ChEBI's classes, roles and definition (0.3.8).
        from sabueso.tools.db.chebi import FixtureChEBIClient

        vincristine, _ = sabueso.resolve(
            "chembl:CHEMBL90555",
            chembl_client=chembl,
            ccd_client=FixtureCCDClient(data),
            unichem_client=FixtureUniChemClient(data),
            chebi=True,
            chebi_client=FixtureChEBIClient(data),
        )
        # Barnase with SKEMPI's interface mutations, placed through 1BRS (0.3.7).
        barnase, _ = sabueso.resolve(
            "P00648",
            resolver=resolver,
            structures=["1BRS"],
            skempi=True,
            skempi_client=FixtureSKEMPIClient(data),
            terms="commercial",  # built under a terms profile (#94)
        )
        # STK16 with KLIFS's classification, structures and pocket, placed through
        # 2BUJ (0.3.8).
        from sabueso.tools.db.klifs import FixtureKLIFSClient

        kinase, _ = sabueso.resolve(
            "O75716",
            resolver=resolver,
            structures=["2BUJ"],
            klifs={},
            klifs_client=FixtureKLIFSClient(data),
        )
        # GPR52 with GPCRdb's classification, segments, residues and structures (0.3.8).
        from sabueso.tools.db.gpcrdb import FixtureGPCRdbClient
        from sabueso.tools.db.sabdab import FixtureSAbDabClient

        receptor, _ = sabueso.resolve(
            "Q9Y2T5",
            resolver=resolver,
            structures=["6LI0"],  # membrane segments (OPM, PDBTM) through RCSB
            sabdab=True,  # antibody complexes (0.3.8)
            sabdab_client=FixtureSAbDabClient(data),
            gpcrdb={},
            gpcrdb_client=FixtureGPCRdbClient(data),
        )
        # A disease card, resolved from an Orphanet id through MONDO (0.3.7).
        disease, _ = sabueso.resolve("ORPHA:868", mondo_client=FixtureMONDOClient(data))
        located, _ = sabueso.resolve(
            "P60174",
            resolver=resolver,
            europepmc={"article_ids": ["PMC:PMC12400196", "MED:18562316"]},
            europepmc_client=FixtureEuropePMCClient(data),
        )
    refseq_data = Path(data) / "refseq_context"
    refseq_card = sabueso.get_card(
        "refseq:XP_628120.1",
        refseq_client=FixtureRefSeqClient(refseq_data),
        pdb_entry=sabueso.get_tile(
            "pdb_id:3KRS", rcsb_client=FixtureRCSBClient(refseq_data)
        ),
        uniprot_client=FixtureUniProtClient(refseq_data / "uniprot"),
    )
    cards = (
        located,
        _synthetic_kinetics_card(resolver),
        _synthetic_q_biolip_card(resolver),
        _synthetic_road_card(resolver),
        refseq_card,
        sabueso.get_protein_card_from_fasta(
            ">example\nMASK*\n",
            record_id="example",
            source_ref="synthetic:shape",
            source_release="1",
            artifact_sha256="a" * 64,
            taxon_id=1,
        ),
        tctim,
        hstim,
        molecule,
        compound,
        pathogen,
        drug,
        barnase,
        disease,
        vincristine,
        kinase,
        receptor,
    )
    # Exercise an actual bounded refresh as well as ordinary builds. Native
    # content is unchanged; the new acquisition records its restoration basis.
    bounded, _ = sabueso.resolve(
        "P52270",
        resolver=resolver,
        uniref=True,
        uniref_client=FixtureUniRefClient(data),
        bindingdb={"cutoff": 25000, "limit": 5000},
        bindingdb_client=FixtureBindingDBClient(data),
        unichem_client=FixtureUniChemClient(data),
    )
    bounded, _ = sabueso.refresh_card(
        bounded,
        resolver=resolver,
        uniref_client=FixtureUniRefClient(data),
        bindingdb_client=FixtureBindingDBClient(data),
        unichem_client=FixtureUniChemClient(data),
    )
    parameterized, _ = sabueso.resolve(
        "P60174",
        resolver=resolver,
        oma={"limit": 5000, "rel_type": "1:1", "taxa": [9606, 353153]},
        oma_client=FixtureOMAClient(data),
        string={"required_score": 900, "limit": 5000},
        string_client=FixtureStringClient(data),
    )
    # Explicit synthetic source scope covers optional native molecule labels in
    # every mapped feature field; no public record is claimed to state them.
    from sabueso.core.aggregator import build_card_from_mapping
    from sabueso.mappings.uniprot import _FEATURES, map_protein

    native_scope = build_card_from_mapping(
        map_protein(
            {
                "primaryAccession": "P52270",
                "sequence": {"value": "M" * 10, "length": 10},
                "features": [
                    {
                        "type": kind,
                        "description": "Explicit synthetic shape annotation",
                        "molecule": "Explicit synthetic noncanonical molecule",
                        "location": {
                            "start": {"value": 2, "modifier": "EXACT"},
                            "end": {"value": 4, "modifier": "EXACT"},
                        },
                    }
                    for kind in sorted(_FEATURES)
                ],
            },
            "explicit synthetic shape input",
        ),
        meta={"entity_type": "protein"},
    )
    # Separate current public capture: published fixtures and their statements
    # stay unchanged while optional native assembly-generation inputs get shape.
    assembly_capture = str(ROOT / "temp_data" / "rcsb_assembly_generation")
    native_assembly, _ = sabueso.resolve(
        "P52270",
        resolver=EntityResolver(
            FixtureUniProtClient(data),
            rcsb_client=FixtureRCSBClient(assembly_capture),
        ),
        structures=["2V5B"],
    )
    # Actual public native model, distinct from the prediction-API fixtures.
    # Shape generation uses the optional ModelCIF parser; Card reading does not.
    from sabueso.mappings.alphafold_modelcif_reference_v1 import (
        FIELDS,
        map_modelcif_reference_context,
    )
    from sabueso.mappings.uniprot import map_protein
    from sabueso.tools.db.alphafold_modelcif import (
        FixtureAlphaFoldModelCIFClient,
        get_modelcif_metadata,
    )

    native_inputs = ROOT / "temp_data" / "alphafold_archive"
    native_response = get_modelcif_metadata(
        "Q8WZ42",
        client=FixtureAlphaFoldModelCIFClient(
            native_inputs / "AF-Q8WZ42-F2-model_v6.cif.gz",
            retrieved_at="2026-11-05",
        ),
    )
    # Only this new input's shape; unrelated titin annotations are not schema
    # changes introduced by native model intake. Full Card integration has its
    # own actual-reference regression in the owning source module.
    original_reference = json.loads((native_inputs / "uniprot/Q8WZ42.json").read_text())
    reference_rows = [
        row
        for row in map_protein(original_reference, "2026-11-05")["source_assertions"]
        if row["field_path"] in FIELDS
    ]
    native_mapping = map_modelcif_reference_context(
        native_response, "Q8WZ42", "2026-11-05", input_assertions=reference_rows
    )
    native_mapping["source_assertions"] += reference_rows
    native_model = build_card_from_mapping(
        native_mapping,
        meta={"entity_type": "protein"},
    )
    return [
        c.to_dict()
        for c in (
            *cards,
            bounded,
            parameterized,
            native_scope,
            native_assembly,
            sabueso.get_card(
                "P52270",
                resolver=EntityResolver(
                    FixtureUniProtClient(data),
                    rcsb_client=FixtureRCSBClient(ROOT / "temp_data" / "rcsb_affinity"),
                ),
                structures=["1SUX", "1TCD"],
            ),
            native_assembly.enrich(
                binding_sites=True, pdbe_kb_client=FixturePDBeKBClient(data)
            ),
            sabueso.get_card(
                "chembl:CHEMBL90555", chembl_client=chembl, unichem=False
            ).enrich(
                chemical_classes=True,
                unichem_client=FixtureUniChemClient(data),
                chebi_client=FixtureChEBIClient(data),
            ),
            native_model,
        )
    ]


def current_shape() -> List[str]:
    return sorted({p for card in fixture_cards() for p in card_shape(card)})


def shape_file(version: str) -> Path:
    return ROOT / "schemas" / f"card_shape_{version}.json"


def published(version: str) -> bool:
    return any(FROZEN.glob(f"schema_{version}__*.json"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true", help="record the shape")
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT))
    from sabueso.core.card import CARD_SCHEMA_VERSION

    shape = current_shape()
    # The cards are built from fixtures, some of them declared cuts of a larger answer
    # (temp_data/NOTICE.md): their truncation warnings are expected.
    print(
        "note: truncation warnings above come from fixtures that are declared cuts "
        "(temp_data/NOTICE.md)"
    )
    path = shape_file(CARD_SCHEMA_VERSION)
    if args.write:
        if published(CARD_SCHEMA_VERSION) and path.exists():
            print(
                f"Card schema {CARD_SCHEMA_VERSION} is published (a frozen card exists): "
                "its shape is fixed. Bump CARD_SCHEMA_VERSION instead (#42)."
            )
            return 1
        path.write_text(
            json.dumps(
                {"schema_version": CARD_SCHEMA_VERSION, "paths": shape}, indent=1
            )
            + "\n",
            encoding="utf-8",
        )
        print(f"wrote {path.relative_to(ROOT)} ({len(shape)} paths)")
        return 0
    stored = json.loads(path.read_text(encoding="utf-8"))["paths"]
    added = sorted(set(shape) - set(stored))
    removed = sorted(set(stored) - set(shape))
    if added or removed:
        print("Card shape changed:", {"added": added, "removed": removed})
        return 1
    print(f"OK: cards match the recorded shape of schema {CARD_SCHEMA_VERSION}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
