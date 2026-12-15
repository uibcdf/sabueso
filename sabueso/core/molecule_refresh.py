"""Recover the original molecular seed separately from optional source requests."""

from .errors import StorageError
from .molecule_enrichment import CONCEPTS, RULE, SOURCES, _context, enrich

PRIMARY = {
    "ChEMBL": "chembl",
    "PubChem": "pubchem",
    "PDB CCD": "pdb.ligand",
    "UniChem": "inchikey",
}


def _seed(card):
    anchor, _, _ = _context(card)
    decision = (card.quality.get("entity_resolution") or {}).get("decision") or {}
    for source in decision.get("sources", []):
        namespace = PRIMARY.get(source.get("name"))
        if not namespace:
            continue
        records = source.get("records", [])
        if len(records) != 1:
            break
        identifier = f"{namespace}:{records[0]}"
        if identifier == anchor or any(
            r["subject_ref"] == identifier
            for r in card.relationships("same_as", object_ref=anchor)
        ):
            return identifier
        break
    if decision:
        raise StorageError("Cannot verify the original molecular source record.")
    return None


def restoration_plan(card):
    seed = _seed(card)
    rows = card.quality.get("enrichments", [])
    options = {"unichem": bool(seed and seed.startswith("inchikey:"))}
    report = []
    profile = (card.quality.get("terms_profile") or {}).get("profile")
    if profile:
        options["terms"] = profile
    for i, record in enumerate(rows):
        source, kind = record["source"], record.get("data")
        status = "restored"
        detail = ""
        if kind == RULE:
            option = next(k for k, s in SOURCES.items() if s == source)
            status = "dependent_request"
            detail = (
                "Restore separately after verifying the original molecular identity."
            )
        elif source == "ChEMBL" and kind == "indications":
            option = "indications"
            options[option] = True
        elif source == "ClinicalTrials.gov":
            option = "trials"
            status = "requires_override"
            detail = "The trial limit was not recorded"
        elif source in ("UniChem", "PubChem", "ChEBI"):
            option = source.lower()
            options[option] = True
        elif source in ("ChEMBL", "PDB CCD") and kind is None:
            option = "unichem"
            status = "dependent_request"
        else:
            raise StorageError(
                "Unknown molecular source request. Keep the original pin."
            )
        report.append(
            dict(
                source=source,
                data=kind,
                option=option,
                record_indices=[i],
                original_statuses=[record["status"]],
                status=status,
                basis=RULE if kind == RULE else "molecular_source_record",
                detail=detail,
                unrecorded_parameters=[],
            )
        )
    return options, report


def _ligand(card, clients):
    """Re-read just the original CCD and ChEMBL records of a ligand Deck member."""
    from sabueso.resolver.entity_resolver import EntityResolution
    from sabueso.tools.card.small_molecule import _clients, single_molecule_card

    chembl, ccd, unichem = _clients(
        clients.get("chembl_client"),
        clients.get("ccd_client"),
        clients.get("unichem_client"),
    )
    additions = {
        ident
        for r in card.quality.get("enrichments", [])
        if r.get("data") == RULE
        for ident in r["source_assertion_ids"]
    }
    original = [
        f
        for f in card.source_assertion_store.to_list()
        if f["field_path"] == "relationships.same_as" and f["id"] not in additions
    ]
    groups = {}
    for fact in original:
        groups.setdefault(fact["source"]["name"], []).append(
            fact["source"]["record_id"]
        )
    if not groups or not groups.keys() <= {"PDB CCD", "ChEMBL", "UniChem"}:
        raise StorageError("The original ligand records cannot be recovered.")
    records = {}
    for name, key, field, reader in (
        ("ChEMBL", "chembl", "molecules", chembl.molecules),
        ("PDB CCD", "ccd", "components", ccd.components),
    ):
        if name in groups:
            response = reader(groups[name])
            if set(response[field]) != set(groups[name]):
                raise StorageError(
                    "The ligand response did not retain the original record set."
                )
            records[key] = response
    if "UniChem" in groups:
        records["unichem"] = [unichem.compound(card.id.split(":")[-1])]
    result = single_molecule_card(**records)
    return result, EntityResolution(status="resolved", entity_ref=result.id)


def refresh(card, restored, options, curations):
    import sabueso

    seed = _seed(card)
    rows = [r for r in card.quality.get("enrichments", []) if r.get("data") == RULE]
    clients = {
        k: v
        for k, v in options.items()
        if k in {f"{name}_client" for name in (*SOURCES, "ccd")}
    }
    active = {
        v: True
        for row in rows
        for v in row["requested_for"]
        if v in CONCEPTS or v in {"unichem", "chebi", "pubchem"}
    }
    if rows and set(options) - set(clients) - {
        "terms",
        "clinicaltrials_client",
        "trials",
        "indications",
    }:
        raise StorageError(
            "Use prune or enrich to change incremental molecular scope before refreshing."
        )
    if seed is None:
        if set(options) - set(clients) or curations is not None:
            raise StorageError(
                "Refresh exact ligand records with their original source clients only."
            )
        result, resolution = _ligand(card, clients)
    else:
        result, resolution = sabueso.resolve(
            seed, curations=curations, **{**restored, **options}
        )
    if result is None or result.id != card.id:
        raise StorageError(
            "Refreshing the molecular record did not reproduce its standard InChIKey."
        )
    if active:
        result = enrich(result, {**active, **clients})
    resolution.identity_links = result.relationships("same_as")
    return result, resolution
