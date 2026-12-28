"""Plan and apply explicit source changes to independent UniProt Card revisions."""

from collections import defaultdict
from copy import deepcopy
from inspect import signature

from sabueso._private.argdigest import arg_digest
from sabueso.enrichers import ENRICHERS

from .errors import ArgumentError, StorageError

RULE = "protein_enrichment_scope@1"
# Core annotations are already part of the exact UniProt entry.
CONCEPTS = {
    "canonical_sequence": (),
    "mutation_effects": (),
    "sequence_changes": (),
    "annotated_binding_sites": (),
    "annotated_active_sites": (),
    "catalytic_activity": (),
    "reaction_participants": ("rhea",),
    "reaction_ligand_links": ("rhea", "ligand_sites", "chembl", "bindingdb"),
    "activity_regulation": (),
    "regulatory_relations": ("signor",),
    "activity_regulators": ("signor",),
    "binding_sites": ("ligand_sites",),
    "reported_sites": ("ligand_sites",),
    "site_mutations": ("ligand_sites",),
    "binding_affinities": ("chembl", "bindingdb"),
    "ligand_measurements": ("chembl", "bindingdb"),
    "reported_ligands": ("ligand_sites", "chembl", "bindingdb"),
    "ligand_profiles": ("ligand_sites", "chembl", "bindingdb", "brenda"),
    "ligand_site_links": ("ligand_sites", "chembl", "bindingdb"),
    "ligand_effects": ("ligand_sites", "chembl", "brenda"),
    "enzyme_activity": ("ligand_sites", "chembl", "brenda"),
    "inhibitors": ("chembl", "brenda"),
    "activators": ("chembl", "brenda"),
    "functional_effects": ("ligand_sites", "chembl", "bindingdb", "brenda"),
    "interface_mutations": ("skempi",),
    "enzyme_modulators": ("brenda",),
    "enzyme_kinetics": ("sabio_rk",),
    "kinetic_participants": ("sabio_rk",),
    "road_sites": ("road",),
    "q_biolip_sites": ("q_biolip",),
}
PROVIDERS = {
    e.option: e
    for e in ENRICHERS
    if e.option
    in {
        "ligand_sites",
        "interfaces",
        "family_sites",
        "brenda",
        "signor",
        "q_biolip",
        "road",
        "sabio_rk",
        "rhea",
        "clinvar_records",
        "skempi",
        "predicted_structures",
        "taxonomy",
        "reactome",
    }
}
SOURCES = {
    "chembl": "ChEMBL",
    "bindingdb": "BindingDB",
    "structures": "RCSB PDB",
    **{key: e.source for key, e in PROVIDERS.items()},
}
SELECTORS = {
    (source, PROVIDERS[key].match.get("data") if key in PROVIDERS else None): key
    for key, source in SOURCES.items()
}


@arg_digest()
def _validated(
    *,
    profile=None,
    structures=(),
    ligand_sites=False,
    interfaces=False,
    family_sites=False,
    brenda=False,
    signor=False,
    q_biolip=False,
    road=False,
    rhea=False,
    sabio_rk=False,
    clinvar_records=None,
    clinvar_client=None,
    skempi=False,
    predicted_structures=False,
    taxonomy=False,
    taxonomy_client=None,
    reactome=False,
    reactome_client=None,
    chembl=None,
    bindingdb=None,
    resolver=None,
    rcsb_client=None,
    pdbe_kb_client=None,
    interpro_client=None,
    brenda_client=None,
    signor_client=None,
    q_biolip_client=None,
    road_client=None,
    rhea_client=None,
    sabio_rk_client=None,
    skempi_client=None,
    alphafold_client=None,
    chembl_client=None,
    bindingdb_client=None,
    unichem_client=None,
    skip_digestion=False,
):
    return locals()


def _default_option(key):
    return {} if key in ("chembl", "bindingdb") else True


def _request(options, *, removing=False):
    from sabueso.resolver.loader import load_enrichment_profiles

    from .molecular_query import _properties

    opts = dict(options)
    remove_records = removing and opts.get("clinvar_records") is True
    if remove_records:
        opts.pop("clinvar_records")
    if removing:
        for key in ("bindingdb", "chembl", "structures"):
            if opts.get(key) is True:
                opts[key] = "all" if key == "structures" else {}
    args = {
        k: opts.pop(k)
        for k in signature(_validated).parameters
        if k in opts and k != "skip_digestion"
    }
    if removing and any(k.endswith("_client") or k == "resolver" for k in args):
        raise ArgumentError("Pruning is local. Supply only the scope to remove.")
    valid = _validated(**args)
    if remove_records:
        args["clinvar_records"] = valid["clinvar_records"] = True
    profile = valid["profile"]
    flags = _properties("cards", tuple(CONCEPTS), opts) if opts else ()
    requested, owners = {}, defaultdict(set)
    if profile:
        for key, value in load_enrichment_profiles()[profile]["protein"].items():
            requested[key] = value
            owners[key].add(profile)
    for flag in flags:
        for key in CONCEPTS[flag]:
            requested.setdefault(key, _default_option(key))
            owners[key].add(flag)
    for key in SOURCES:
        if key not in args:
            continue
        value = valid[key]
        if value is False or value is None or value == []:
            requested.pop(key, None)
            owners.pop(key, None)
        else:
            requested[key] = value
            owners[key].add(key)
    if not profile and not flags and not requested:
        raise ArgumentError("Select a protein property, source or profile.")
    if removing and profile == "identity@1":
        if requested:
            raise ArgumentError("Choose a minimal projection or individual removals.")
        for key in SOURCES:
            requested[key] = "all" if key == "structures" else True
            owners[key].add(key)
    if removing and not requested:
        raise ArgumentError(
            "Core UniProt annotations cannot be pruned. Select an optional source."
        )
    return requested, owners, valid


def route(row):
    return SELECTORS.get((row.get("source"), row.get("data")))


def _context(card):
    """Use only retained reference inputs needed by these source readers."""
    from .card import CARD_SCHEMA_VERSION
    from .ligand_site_scope import reference

    if card.meta.get("schema_version") != CARD_SCHEMA_VERSION:
        raise StorageError(
            "Migrate the Card to the current schema before changing source scope."
        )
    ref = reference(card)
    if ref["status"] != "comparable":
        raise ArgumentError(
            "An unambiguous UniProt protein Card with a supported sequence is required."
        )
    accession = ref["sequence_ref"].split(":", 1)[1]
    ids = ref["source_assertion_ids"]["identifiers.uniprot"]
    claims = [card.source_assertion_store.get(i) for i in ids]
    primary = [
        c
        for c in claims
        if c["source"]["name"] == "UniProt" and c["source"]["record_id"] == accession
    ]
    if len(primary) != 1:
        raise StorageError("Expected one retained primary UniProt identifier.")
    xrefs = []
    for rel in card.relationships("has_structure"):
        for ident in rel["source_assertion_ids"]:
            claim = card.source_assertion_store.get(ident)
            if (
                claim["source"]["name"] != "UniProt"
                or claim["subject_ref"] != ref["sequence_ref"]
            ):
                continue
            data = claim["asserted_value"]
            if data.get("object_ref") != rel["object_ref"]:
                raise StorageError(
                    "UniProt structure reference differs from its original support."
                )
            xrefs.append(
                {
                    "database": "PDB",
                    "id": rel["object_ref"].split(":", 1)[1],
                    "properties": [
                        {"key": k.title(), "value": v}
                        for k, v in data.items()
                        if k != "object_ref"
                    ],
                }
            )
    checksums = (card.get("sequence.checksums") or {}).get("value") or {}
    return (
        accession,
        primary[0],
        {
            "primaryAccession": accession,
            "sequence": {
                "value": card.get("sequence.primary")["value"],
                "length": ref["length"],
                **{k: checksums[k] for k in ("md5", "crc64") if k in checksums},
            },
            "organism": {
                "taxonId": (card.get("annotations.taxon_id") or {}).get("value")
            },
            "uniProtKBCrossReferences": xrefs,
        },
    )


def _scope(card, options):
    from .terms import TermsProfile

    requested, owners, clients = _request(options)
    anchor, primary, entry = _context(card)
    records = defaultdict(list)
    for row in card.quality.get("enrichments", []):
        records[route(row)].append(row)
    use = (card.quality.get("terms_profile") or {}).get("profile")
    profile = TermsProfile(use) if use else None
    pending, retained, blocked = {}, {}, {}
    for key in SOURCES:
        if key not in requested:
            continue
        value = requested[key]
        rows = records[key]
        if key == "structures":
            ids = (
                [r["id"] for r in entry["uniProtKBCrossReferences"]]
                if value == "all"
                else value
            )
            present = {
                r["structure"]
                for r in rows
                if r.get("structure") and r["status"] not in ("error", "not_queried")
            }
            retained[key] = [i for i in dict.fromkeys(ids) if i in present]
            value = [i for i in dict.fromkeys(ids) if i not in present]
            if not value:
                continue
        elif rows and any(r["status"] not in ("error", "not_queried") for r in rows):
            if (
                value
                and key in {"chembl", "bindingdb", "clinvar_records"}
                and any(r.get("request_options") != value for r in rows)
            ):
                raise ArgumentError(
                    "Use refresh() to change the scope of a captured source.",
                    argument=key,
                )
            retained[key] = [
                r["status"] for r in rows if r["status"] not in ("error", "not_queried")
            ]
            if key not in {"chembl", "rhea"} or len(retained[key]) == len(rows):
                continue
            # Only retry missing targets or reactions with the bounds used for their siblings.
            value = rows[0].get("request_options", value)
        sources = [SOURCES[key]] + (["UniChem"] if key == "bindingdb" else [])
        denied = next((s for s in sources if profile and not profile.admits(s)), None)
        if denied:
            blocked[key] = profile.detail(denied)
        else:
            pending[key] = value
    if {"chembl", "bindingdb"} & pending.keys() and any(
        r.get("source") == "PubChem BioAssay"
        for r in card.quality.get("enrichments", [])
    ):
        raise StorageError(
            "PubChem copies share assay and identity support. Use refresh() for the combined scope."
        )
    targets = (primary.get("source_metadata") or {}).get("chembl_targets")
    extra = []
    if "chembl" in pending and targets is None:
        extra.append("UniProt")
    if "bindingdb" in pending:
        extra.append("UniChem")
    if ("chembl" in pending and records["bindingdb"]) or (
        "bindingdb" in pending and ("chembl" in pending or records["chembl"])
    ):
        extra.append("ChEMBL")
    report = {
        "rule": RULE,
        "card_ref": card.pinned_ref(),
        "requested": requested,
        "acquire": pending,
        "sources": list(dict.fromkeys([SOURCES[k] for k in pending] + extra)),
        "retained": retained,
        "blocked": blocked,
    }
    if blocked:
        report["excluded"] = profile.record()["excluded"]
    return report, owners, clients, (anchor, primary, entry)


def plan(card, options):
    if card.meta.get("entity_type") == "small_molecule":
        from .molecule_enrichment import plan as molecule_plan

        return molecule_plan(card, options)[0]
    return deepcopy(_scope(card, options)[0])


def _original_scope(card, key):
    """Recover the initial one-shot request without rewriting a saved Card."""
    decision = (card.quality.get("entity_resolution") or {}).get("decision") or {}
    profile = decision.get("profile") or {}
    if key in profile.get("options", {}) and key not in profile.get("overridden", []):
        return {profile["name"]}
    return {key}


def scope(card, row):
    return set(row.get("requested_for") or _original_scope(card, route(row)))


def set_scope(card, row, owners):
    if owners == _original_scope(card, route(row)):
        row.pop("requested_for", None)
    else:
        row["requested_for"] = sorted(owners)


def carry_scope(previous, refreshed, overrides):
    """A refresh keeps the reasons for unchanged requests, including shared ones."""
    original = {
        (route(r), r.get("structure")): scope(previous, r)
        for r in previous.quality.get("enrichments", [])
        if route(r)
    }
    for row in refreshed.quality.get("enrichments", []):
        key = route(row)
        names = original.get((key, row.get("structure")))
        if key and names and key not in overrides:
            set_scope(refreshed, row, names)


def _store(options):
    from sabueso._private.argdigest.argument.store import digest_store

    return digest_store(options.pop("store", None))


def _save(store, card, result):
    if store is not None:
        store.save(card, note="before changing enrichment scope")
        store.save(result, note="after changing enrichment scope")
    return result


def enrich(card, options):
    from .card_enrichment_sources import acquire

    store = _store(options)
    if card.meta.get("entity_type") == "small_molecule":
        from .molecule_enrichment import enrich as molecule_enrich

        return _save(store, card, molecule_enrich(card, options))
    report, owners, clients, context = _scope(card, options)
    result = deepcopy(card)
    result._acquisition_trace = None
    for row in result.quality.get("enrichments", []):
        key = route(row)
        if key in report["retained"]:
            if key != "structures" or row.get("structure") in report["retained"][key]:
                set_scope(result, row, scope(result, row) | owners[key])
    if report["acquire"] or report["blocked"]:
        acquire(result, report, owners, clients, context)
    return _save(store, card, result)


def prune(card, options):
    from .card_pruning import project

    store = _store(options)
    if card.meta.get("entity_type") == "small_molecule":
        from .molecule_enrichment import prune as molecule_prune

        return _save(store, card, molecule_prune(card, options))
    requested, owners, args = _request(options, removing=True)
    if args["profile"] == "identity@1" and any(
        route(row) is None for row in card.quality.get("enrichments", [])
    ):
        raise StorageError(
            "Some sources on this Card do not support a minimal projection. Select specific removals."
        )
    _, _, entry = _context(card)
    result = deepcopy(card)
    result._acquisition_trace = None
    removed = set()
    kept = []
    for row in result.quality.get("enrichments", []):
        key = route(row)
        if key not in requested or (
            key == "structures"
            and requested[key] != "all"
            and row.get("structure") not in requested[key]
        ):
            kept.append(row)
            continue
        if (
            key == "clinvar_records"
            and requested[key] is not True
            and requested[key] != row.get("request_options")
        ):
            raise ArgumentError(
                "Remove the full ClinVar record selection or use clinvar_records=True."
            )
        remaining = scope(result, row) - owners[key]
        if remaining and key not in owners[key]:
            set_scope(result, row, remaining)
            kept.append(row)
        else:
            removed.add((key, row.get("structure")))
    if removed:
        project(result, removed, entry, kept)
    return _save(store, card, result)
