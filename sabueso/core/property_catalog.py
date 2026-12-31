"""Public descriptions assembled from the getter and source planning contracts."""

from .molecular_properties import CCD_PROPERTIES, PROPERTIES, property_names

# These are the origins of retained subjects. A particular answer cites its
# actual records, including any supplied identity links or curations.
_TILE_SOURCES = {
    "pdb_entry": ("RCSB PDB",),
    "pdb_assembly": ("RCSB PDB",),
    "interface": ("PDBePISA",),
    "prediction_confidence": ("AlphaFold DB", "AlphaFold 3"),
    "assay": ("ChEMBL",),
    "publication": ("Europe PMC", "ChEMBL"),
    "clinical_study": ("ClinicalTrials.gov",),
    "disease": ("MONDO",),
}


def _protein(name, info):
    from .card_enrichment import CONCEPTS, SOURCES
    from .effect_properties import MEASUREMENTS, REPORTS, ROLES, SITES
    from .ligand_selection import PROPERTIES as FILTERABLE
    from .tables import _table_description

    info["table"] = _table_description(name)
    if name in FILTERABLE:
        info["optional_inputs"].append("ligand")
    # A provider switch can itself be a getter name (interfaces).
    providers = CONCEPTS.get(name, (name,) if name in SOURCES else None)
    if providers is not None:
        info["enrichment"] = {name: True}
        info["enrichment_sources"] = [SOURCES[key] for key in providers]
        info["enrichment_anchor"] = "UniProt"
    if name in REPORTS or name == "site_effects":
        info["optional_inputs"].append("ligand_deck")
    if PROPERTIES[name].places_ligands:
        info["requirements"].append(
            "For ligand_copies supply a ligand_deck with CCD Cards and the original model. "
            "A contact instance also requires the matching deposit on the protein Card."
        )
    if name in REPORTS:
        if name == "ligand_site_links":
            info["requirements"].append(
                "Supply a ligand_deck with source assertions for both the tested form "
                "and site ligand. Use plan_ligand_deck on detailed output to "
                "select missing ligand_refs by endpoint."
            )
        # Explicit additions outside this flag's normal acquisition. Captures
        # may contain more sources than a single direct lookup would request.
        extra = info["additional_sources"]
        if name not in MEASUREMENTS and name not in ROLES:
            for option in ("structures", "road", "q_biolip"):
                extra[SOURCES[option]] = option
        if name in SITES:
            for option in ("chembl", "bindingdb"):
                extra[SOURCES[option]] = option
        if name in SITES or name in {
            "functional_effects",
            "ligand_effects",
            "ligand_profiles",
            "enzyme_activity",
        }:
            extra[SOURCES["family_sites"]] = "family_sites"
        if name in ROLES or name in {
            "functional_effects",
            "ligand_effects",
            "ligand_profiles",
            "enzyme_activity",
        }:
            extra[SOURCES["sabio_rk"]] = "sabio_rk"
        if (
            name in MEASUREMENTS
            or name in SITES
            or name
            in {
                "reported_ligands",
                "functional_effects",
            }
        ):
            extra["PubChem BioAssay"] = "pubchem_bioassay"

    if name == "supplied_sequence":
        info["requirements"].append("Open the supplied FASTA record as a protein Card.")
        return ["Supplied FASTA"]
    if name == "refseq_accession":
        info["requirements"].append("Open a versioned RefSeq protein record.")
        return ["NCBI RefSeq"]
    if name in {"biological_assemblies", "deposited_ligand_measurements"}:
        info["additional_sources"][SOURCES["structures"]] = "structures"
        info["requirements"].append(
            "Provide a PDB context for direct lookup or select structures on the Card."
        )
        info["direct_sources"].append("RCSB PDB")
        if name == "deposited_ligand_measurements":
            info["requirements"].append(
                "Values describe the deposited component. Each row names the upstream provider. "
                "Contact instances do not identify the assay target or a causal site."
            )
        return ["RCSB PDB"]
    sources = ["UniProt", *info["enrichment_sources"]]
    if providers and "bindingdb" in providers:
        sources.append("UniChem")
    if info["direct"]:
        info["direct_sources"].extend(sources)
    if name in {"name", "organism", "taxon_id", "canonical_sequence"}:
        sources.append("NCBI RefSeq")
    if name == "taxon_id":
        sources.append("Supplied taxon")
    if name == "variant_references":
        sources.append(SOURCES["clinvar_records"])
        info["additional_sources"][SOURCES["clinvar_records"]] = "clinvar_records"
        info["requirements"].append(
            "Supply versioned clinvar_records for this protein."
        )
    if name == "catalytic_comparisons":
        sources.extend((SOURCES["sabio_rk"], "Literature"))
        info["additional_sources"][SOURCES["sabio_rk"]] = "sabio_rk"
        info["requirements"].append(
            "Retain the kinetic records and a curated comparison."
        )
    if name in {"regulatory_relations", "activity_regulators"}:
        info["requirements"].append(
            "SIGNOR requires a primary UniProt accession with taxon 9606, 10090 or 10116."
        )
    if name == "enzyme_activity":
        sources.extend(("Literature", SOURCES["signor"]))
        info["additional_sources"][SOURCES["signor"]] = "signor"
        info["additional_sources"][SOURCES["clinvar_records"]] = "clinvar_records"
        info["additional_sources"][SOURCES["bindingdb"]] = "bindingdb"
        info["requirements"].append(
            "Select kinetic_participants or enzyme_kinetics explicitly for SABIO-RK. "
            "Select activity_regulators or regulatory_relations for SIGNOR. "
            "Catalytic comparisons and deposited site claims require local curation. "
            "A mutation mentioning activity does not specify its direction."
        )
    if name == "ligand_profiles":
        sources.extend(("Literature", "RCSB PDB"))
        info["direct_sources"].append("RCSB PDB")
        info["requirements"].append(
            "Supply a ligand_deck to link different chemical records by exact identity. "
            "Select structures on a Card or use a verified PDB context for entry measurements. "
            "Site effects require reviewed passages. Select enzyme_kinetics for SABIO-RK."
        )
    if name == "reported_sites":
        sources.append("Literature")
        info["requirements"].append(
            "Use structures for deposited contacts and family_sites for InterPro. "
            "Literature engagements require a retained curation."
        )
    if name == "site_effects":
        sources.append("Literature")
        for option in ("structures", "chembl", "bindingdb"):
            sources.append(SOURCES[option])
            info["additional_sources"][SOURCES[option]] = option
        info["requirements"].append(
            "Select structures with deposited ligand instances. Effect claims require curation. "
            "For a linked measurement supply a ligand_deck supporting the tested and deposited forms."
        )
    return sources


def _molecule(name, definition, info):
    from .molecule_enrichment import CONCEPTS, SOURCES

    if name == "tested_targets":
        info["optional_inputs"].extend(
            ("target_deck", "source_policy", "chembl_client")
        )
        info["direct_sources"].extend(("PubChem", "UniChem", "ChEMBL"))
        info["requirements"].append(
            "Supply a target_deck containing protein Cards for local measurements or choose "
            "source_policy='acquire_missing' with a verified ChEMBL form."
        )
        return ["ChEMBL", "BindingDB"]
    if name == "logp":
        info["requirements"].append(
            "Compare methods separately. ChEMBL calculates ALogP on the parent compound. "
            "PubChem reports calculated XLogP3."
        )
    provider = CONCEPTS.get(name)
    if provider:
        info["enrichment"] = {name: True}
        info["enrichment_anchor"] = "standard InChIKey"
        info["enrichment_sources"] = [SOURCES[provider]]
    from .compound_tables import CLIENTS, TABLES

    if name in TABLES:
        sources = [table.SOURCE for table in TABLES[name]]
        options = [CLIENTS[table] for table in TABLES[name]]
        if len(options) > 1:
            info["client_options"] = options

        info["additional_sources"]["PubChem"] = "pubchem"
        info["requirements"].append(
            f"Supply {' or '.join(options)} with a PubChem structure client. The same CID and isomeric graph must support the Card and the deposited SMILES."
        )
        if name == "logd":
            info["optional_inputs"].append("ph")
        elif name == "pka":
            sources.append("Literature")
            info["requirements"].append(
                "Supply either client or both. The partition table keeps reported labels and references. "
                "SAMPL7 separates means with standard errors from strict lower bounds. "
                "Neither identifies the dissociating site. The pH filter applies only to logD."
            )
        elif name == "intrinsic_solubility":
            info["requirements"].append(
                "Read the published GSE estimates. No solvent, pH or temperature filter applies."
            )
        elif name == "chemical_stability":
            sources.append("Literature")
            info["requirements"].append(
                "SAMPL7 reports percent remaining. The paper supplies the five-hour exposure, "
                "buffer pH range and qualitative temperature. One endpoint cannot establish a half-life."
            )
        elif name == "kinetic_solubility":
            info["requirements"].append(
                "Read strict thresholds in limit with their relation. A blank KSOL cell supplies no measurement."
            )
        elif name == "caco2_permeability":
            info["requirements"].append(
                "Papp is reported in multiples of 10^-6 cm/s. Read value or limit in cm/s."
            )
        elif name == "caco2_efflux_ratio":
            info["requirements"].append(
                "Use only the reported ratio. Neither a missing ratio nor a reverse permeability is reconstructed."
            )
        elif name == "fraction_unbound":
            info["requirements"].append(
                "Read the unbound percentage and the mouse matrix together. Blank columns supply no result."
            )
        elif name == "microsomal_clearance":
            info["optional_inputs"].append("assay_species")
            info["requirements"].append(
                "Select human, rat or mouse with assay_species or read all three. "
                "Keep mL/min/kg, strict limits, blank cells and reported zeroes distinct. "
                "The release gives no scaling method or half-life."
            )
        info["direct_sources"].extend(("PubChem", *sources))
        return sources
    if definition.client_option:
        info["additional_sources"]["PubChem"] = "pubchem"
        info["requirements"].append(
            "Supply bigsoldb_client and a supported PubChem CID. Direct lookup also accepts a configured mirror."
        )
        info["optional_inputs"].extend(("solvent", "temperature"))
        info["direct_sources"].extend(("PubChem", "BigSolDB"))
        return ["BigSolDB"]
    info["direct_sources"].append("PubChem")
    if definition.linked_source:
        info["direct_sources"].extend(("UniChem", definition.linked_source))
        return [definition.linked_source]
    if provider:
        return [SOURCES[provider]]
    sources = ["PubChem", "ChEMBL"]
    info["additional_sources"]["PubChem"] = "pubchem"
    if name in CCD_PROPERTIES:
        info["direct_sources"].append("PDB CCD")
        sources.append("PDB CCD")
    if name in {"name", "inchikey", "molecular_formula"}:
        sources.append("ChEBI")
        info["additional_sources"]["ChEBI"] = "chebi"
    return sources


def _tile(name, kind, info):
    if kind == "pdb_assembly" and name in {"pisa_summary", "interfaces"}:
        info["requirements"].append("Capture the assembly with pisa=True.")
        return ("PDBePISA",)
    if kind == "prediction_confidence":
        info["requirements"].append("Supply confidence artifacts for the exact model.")
    return _TILE_SOURCES[kind]


def describe(property_name, category=None, kind=None):
    """Resolve aliases and admission through the same contract as the getter."""
    from .molecular_query import _properties

    names = property_names(category, kind) if category else tuple(PROPERTIES)
    if category is None:
        category_for_alias = (
            "tiles"
            if property_name in property_names("tiles", include_aliases=True)
            else "cards"
        )
    else:
        category_for_alias = category
    (name,) = _properties(category_for_alias, names, {property_name: True})
    definition = PROPERTIES[name]
    cards = [
        t for t in definition.card_types if category != "tiles" and kind in (None, t)
    ]
    tiles = [
        t for t in definition.tile_types if category != "cards" and kind in (None, t)
    ]
    info = {
        "name": name,
        "table": None,
        "description": definition.description,
        "aliases": list(definition.aliases),
        "card_types": cards,
        "tile_types": tiles,
        "shortcut": definition.shortcut if cards else f"tile.get({name}=True)",
        "positional": definition.positional,
        "direct": bool(cards and definition.direct),
        "direct_sources": [],
        "enrichment": None,
        "enrichment_anchor": None,
        "enrichment_sources": [],
        "additional_sources": {},
        "client": None
        if definition.client_option in {"effect_readings", "target_lookup"}
        else definition.client_option,
        "requirements": [],
        "optional_inputs": [],
    }
    sources = []
    if "protein" in cards:
        sources.extend(_protein(name, info))
    if "small_molecule" in cards:
        sources.extend(_molecule(name, definition, info))
    if definition.local_capture:
        sources.append("Molecular input")
    for tile_type in tiles:
        sources.extend(_tile(name, tile_type, info))
    if definition.acquire_pdb_entry:
        info["optional_inputs"].append("source_policy")
        info["requirements"].append(
            "Only source_policy='acquire_missing' can open a missing PDB entry during the read."
        )
    info["sources"] = list(dict.fromkeys(sources))
    return info
