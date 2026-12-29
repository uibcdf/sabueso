"""SmallMoleculeCards anchored at the standard InChIKey (uibcdf/sabueso#25).

A small molecule is identified by its standard InChIKey: its card id is
``sabueso:small_molecule:inchikey:<key>``. The ChEMBL molecules and PDB chemical
components with that key, and the records UniChem lists for it, are linked to the anchor
with ``same_as`` relationships, each supported by the source that states it
(``sabueso.mappings.molecule_identity``). Only assertions about those records feed the
card's fields (``entity_subjects`` guard).

- ``build_molecule_cards`` builds the cards from records already retrieved. It is shared by
  single-molecule resolution and by the ligand deck of a protein card.
- ``resolve_molecule_card`` resolves one identifier (``chembl:<id>``, ``chebi:<id>``,
  ``pdb.ligand:<code>`` or ``inchikey:<key>``) and builds the card of its molecule.
- ``ligand_deck`` builds the deck of the molecules a protein card refers to; cross it with
  the protein through ``Card.ligands(deck)``.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict, Iterable, List, Tuple

from smonitor import signal

from sabueso._private.argdigest import arg_digest
from sabueso._private.smonitor.outcomes import report_outcomes, report_unanchored
from sabueso.core.aggregator import build_card_from_mapping
from sabueso.core.card import Card, make_card_id
from sabueso.core.deck import Deck
from sabueso.core.errors import (
    ArgumentError,
    ConnectorError,
    NotArchivedError,
    OfflineError,
    RecordNotFoundError,
    SchemaError,
)
from sabueso.core.merge import merge_mapping_results
from sabueso.core.source_acquisition import capture_acquisitions
from sabueso.mappings.brenda import COMPOUND_LIMIT, COMPOUND_RULE, map_compound_identity
from sabueso.mappings.molecule_identity import (
    anchor_ref,
    is_standard_inchikey,
    linked_records,
    map_ccd_identity,
    map_chembl_identity,
    map_pubchem_identity,
    map_unichem_identity,
)
from sabueso.resolver.entity_resolver import EntityResolution

IDENTITY_RULE = "standard_inchikey_anchor"


def molecule_ref(inchikey: str) -> str:
    """Card id of the small molecule with this standard InChIKey."""
    return make_card_id("small_molecule", anchor_ref(inchikey))


def build_molecule_cards(
    chembl: Dict[str, Any] | None = None,
    ccd: Dict[str, Any] | None = None,
    unichem: Iterable[Dict[str, Any]] = (),
    pubchem: Dict[str, Any] | None = None,
    chebi: Dict[str, Any] | None = None,
    brenda: Iterable[Dict[str, Any]] = (),
    *,
    _participant_mappings=(),
) -> Tuple[Dict[str, Card], List[Dict[str, Any]]]:
    """One SmallMoleculeCard per standard InChIKey, from retrieved records.

    ``chembl`` is a ``molecules`` response, ``ccd`` a ``components`` response,
    ``unichem`` a sequence of ``compound`` responses and ``pubchem``
    ``{"retrieved_at", "compounds": {cid: record}}``. ``brenda`` contains
    exact compound responses. Returns ``(cards, unanchored)``:
    cards keyed by InChIKey, and the records that have no standard InChIKey.
    """
    groups: Dict[str, List[Dict[str, Any]]] = {}
    for key, mapping in _participant_mappings:
        groups.setdefault(key, []).append(mapping)
    unanchored: List[Dict[str, Any]] = []
    for cid, record in sorted(((chembl or {}).get("molecules") or {}).items()):
        mapping, key = map_chembl_identity(
            record, chembl.get("retrieved_at", ""), chembl.get("version")
        )
        if key:
            groups.setdefault(key, []).append(mapping)
        else:
            unanchored.append(
                {"ref": f"chembl:{cid}", "reason": "no_standard_inchikey"}
            )
    for code, record in sorted(((ccd or {}).get("components") or {}).items()):
        mapping, key = map_ccd_identity(record, ccd.get("retrieved_at", ""))
        if key:
            groups.setdefault(key, []).append(mapping)
        else:
            unanchored.append(
                {"ref": f"pdb.ligand:{code}", "reason": "no_standard_inchikey"}
            )
    for cid, record in sorted(((pubchem or {}).get("compounds") or {}).items()):
        mapping, key = map_pubchem_identity(record, pubchem.get("retrieved_at", ""))
        if key:
            groups.setdefault(key, []).append(mapping)
        else:
            unanchored.append(
                {"ref": f"pubchem:{cid}", "reason": "no_standard_inchikey"}
            )
    from sabueso.mappings.chebi import map_chebi_identity

    for accession, record in sorted(((chebi or {}).get("compounds") or {}).items()):
        mapping, key = map_chebi_identity(record, chebi.get("retrieved_at", ""))
        if key:
            groups.setdefault(key, []).append(mapping)
        else:
            unanchored.append(
                {
                    "ref": f"chebi:{accession.split(':', 1)[1]}",
                    "reason": "no_standard_inchikey",
                }
            )
    for response in brenda:
        mapping, key, reason = map_compound_identity(response)
        if key:
            groups.setdefault(key, []).append(mapping)
        else:
            unanchored.append(
                {
                    "ref": "brenda.compound:" + response["query"]["compound_id"],
                    "reason": reason,
                    "rule": COMPOUND_RULE,
                    "record": deepcopy(response["record"]),
                }
            )
    # A UniChem-only Card needs an explicit, citable key. Keep the existing
    # field support when a primary compound record already supplies the key.
    primary_keys = set(groups)
    for response in unichem:
        mapping, key = map_unichem_identity(
            response["compound"],
            response.get("retrieved_at", ""),
            include_key=response["compound"].get("standardInchiKey")
            not in primary_keys,
        )
        if key:
            groups.setdefault(key, []).append(mapping)

    cards: Dict[str, Card] = {}
    for key, mappings in sorted(groups.items()):
        merged = merge_mapping_results(mappings)
        subjects = {anchor_ref(key)} | {
            rel["subject_ref"]
            for rel in merged["relationships"]
            if rel["predicate"] == "same_as" and rel["object_ref"] == anchor_ref(key)
        }
        cards[key] = build_card_from_mapping(
            merged,
            meta={"entity_type": "small_molecule"},
            card_id=molecule_ref(key),
            entity_subjects=subjects,
        )
    return cards, unanchored


def single_molecule_card(**records: Any) -> Card:
    """The one card of a molecule built from records of one or more sources.

    Raises ``SchemaError`` when a record has no standard InChIKey, or when the records
    describe more than one molecule: a small molecule card is never built without its
    identity anchor, and never from records that are not the same structure.
    """
    cards, unanchored = build_molecule_cards(**records)
    if unanchored:
        raise SchemaError(
            f"{[u['ref'] for u in unanchored]} have no standard InChIKey: a small "
            "molecule card needs one as its identity anchor"
        )
    if len(cards) != 1:
        raise SchemaError(
            f"The records describe {len(cards)} molecules ({sorted(cards)}), not one"
        )
    return next(iter(cards.values()))


def _parse(identifier: str) -> Tuple[str | None, str | None]:
    value = identifier.strip()
    if value.startswith("InChI="):
        return "inchi", value
    namespace, _, record = value.partition(":")
    if namespace.lower() == "chebi":
        if record.isascii() and record.isdecimal() and not record.startswith("0"):
            return "chebi", f"CHEBI:{record}"
        return "chebi", None
    if record.strip() and namespace.lower() in ("smiles", "inchi"):
        # A structure as given; PubChem says which compound it is (#93).
        return namespace.lower(), record.strip()
    if record and namespace.lower() == "pubchem":
        # A PubChem CID only with its prefix: a bare number could be anything.
        return (
            ("pubchem", record.strip()) if record.strip().isdigit() else (None, value)
        )
    if record and namespace.lower() in ("chembl", "pdb.ligand", "inchikey"):
        namespace = namespace.lower()
        return namespace, record if namespace == "inchikey" else record.upper()
    if value.upper().startswith("CHEMBL"):
        return "chembl", value.upper()
    if is_standard_inchikey(value):
        return "inchikey", value
    return None, value


STRUCTURE_RULE = "pubchem_structure_lookup"


def _structure_match(pubchem_client, notation, structure, decision):
    """The CID PubChem states a structure is, or ``(status, rule)`` (#93)."""
    record = {"notation": notation, "given": structure, "basis": STRUCTURE_RULE}
    decision["structure"] = record
    decision["rules"].append(STRUCTURE_RULE)
    try:
        match = pubchem_client.structure(notation, structure)
    except RecordNotFoundError:
        return "not_found", "structure_not_in_pubchem"
    except ConnectorError as exc:
        decision["detail"] = str(exc)
        return "error", "source_error"
    record["retrieved_at"] = match.get("retrieved_at")
    cids = match.get("cids") or []
    record["cids"] = cids
    if match.get("fault"):
        record["fault"] = match["fault"]
        return "unsupported", "structure_not_readable_by_pubchem"
    if not cids:
        return "not_found", "structure_not_in_pubchem"
    if len(cids) > 1:
        decision["candidates"] = [f"pubchem:{cid}" for cid in cids]
        return "ambiguous", "structure_matches_several_compounds"
    return cids[0]


def _pubchem_client(pubchem_client):
    if pubchem_client is None:
        from sabueso.tools.db.pubchem import OnlinePubChemClient

        pubchem_client = OnlinePubChemClient()
    return pubchem_client


def _clients(chembl_client, ccd_client, unichem_client):
    if chembl_client is None:
        from sabueso.tools.db.chembl import OnlineChEMBLClient

        chembl_client = OnlineChEMBLClient()
    if ccd_client is None:
        from sabueso.tools.db.pdb_ccd import OnlineCCDClient

        ccd_client = OnlineCCDClient()
    if unichem_client is None:
        from sabueso.tools.db.unichem import OnlineUniChemClient

        unichem_client = OnlineUniChemClient()
    return chembl_client, ccd_client, unichem_client


@signal(tags=["api", "small_molecule"])
@arg_digest()
@capture_acquisitions
def resolve_molecule_card(
    identifier: str,
    chembl_client: Any | None = None,
    ccd_client: Any | None = None,
    unichem: bool = True,
    unichem_client: Any | None = None,
    pubchem: bool = False,
    pubchem_client: Any | None = None,
    chebi: bool = False,
    chebi_client: Any | None = None,
    indications: bool = False,
    trials: Dict[str, Any] | None = None,
    clinicaltrials_client: Any | None = None,
    terms: str | None = None,
    skip_digestion: bool = False,
) -> Tuple[Card | None, EntityResolution]:
    """Resolve a small-molecule identifier and build the card of its molecule.

    ``identifier`` is ``chembl:<id>`` (or a bare ChEMBL id), ``pdb.ligand:<code>``,
    ``chebi:<id>`` (only entries stating a standard InChIKey),
    ``pubchem:<cid>``, ``inchikey:<key>`` (or a bare standard InChIKey), or a structure:
    ``smiles:<SMILES>``, ``inchi:<InChI>`` (or a bare ``InChI=…``). With
    ``pubchem=True``, the PubChem compounds UniChem links are retrieved too; a
    ``pubchem:`` identifier always brings its own compound.

    The anchor InChIKey comes from the record named by ``identifier`` (or is the
    identifier itself). A structure is matched by PubChem (``pubchem_structure_lookup``,
    #93): PubChem states which compound it is, and the card is that compound's, anchored
    at the InChIKey PubChem states. Sabueso never computes a key from a structure. A
    structure PubChem does not hold is ``not_found``, one it cannot read is
    ``unsupported``, and one it matches to several compounds is ``ambiguous``.
    Stereochemistry and tautomers are as PubChem handles them: a SMILES without
    stereocentres is matched to the compound with undefined stereochemistry. With ``unichem`` (default), UniChem adds the records other
    resources hold for that structure, and the ChEMBL molecules and PDB components it
    lists are retrieved too. A failure of that expansion never prevents the card; it is
    recorded in ``quality.enrichments``. ``inchikey:`` identifiers need UniChem.

    ``chebi`` adds what ChEBI states about the ChEBI entries UniChem links to the
    structure: their classes, roles (biological, chemical, applications; direct or
    inherited through ChEBI's ontology) and definition (#83). An entry joins the card
    only if the InChIKey ChEBI states for it is the anchor.

    The clinical layer (#81, ``Card.clinical()``): ``indications`` adds ChEMBL's drug
    indications of the card's ChEMBL molecules (``investigated_for``); ``trials`` (e.g.
    ``{}`` or ``{"limit": 50}``) also adds the ClinicalTrials.gov studies those
    indications cite, by NCT id (``tested_in``), and implies ``indications``. Trials are
    never matched to a molecule by name.

    ``terms`` (``"commercial"`` or ``"non_commercial"``) builds the card only from
    sources whose stated terms allow that use (#94); see ``resolve_protein_card``. A
    molecule named by a source the profile excludes is not resolved.
    """
    namespace, record = _parse(identifier)
    decision: Dict[str, Any] = {"query": identifier, "rules": [], "sources": []}

    def outcome(status: str, rule: str) -> Tuple[None, EntityResolution]:
        decision["rules"].append(rule)
        return None, EntityResolution(status=status, decision=decision)

    if namespace is None or record is None:
        return outcome("unsupported", "unsupported_identifier")
    profile, excluded_by_profile = None, []
    if terms is not None:
        from sabueso.core.terms import TermsProfile

        profile = TermsProfile(terms)

    def admitted(source: str) -> bool:
        if profile is None or profile.admits(source):
            return True
        excluded_by_profile.append(
            {
                "source": source,
                "status": "not_queried",
                "detail": profile.detail(source),
            }
        )
        return False

    primary = {
        "chebi": "ChEBI",
        "chembl": "ChEMBL",
        "pdb.ligand": "PDB CCD",
        "pubchem": "PubChem",
        "inchikey": "UniChem",
        "smiles": "PubChem",
        "inchi": "PubChem",
    }[namespace]
    if not admitted(primary):
        decision["terms_profile"] = profile.record()
        return outcome("unsupported", "excluded_by_terms_profile")
    if unichem and not admitted("UniChem"):
        unichem = False
    if pubchem and not admitted("PubChem"):
        pubchem = False
    if chebi and not admitted("ChEBI"):
        chebi = False
    if (indications or trials is not None) and not admitted("ChEMBL"):
        indications, trials = False, None
    if trials is not None and not admitted("ClinicalTrials.gov"):
        trials = None
    if namespace == "inchikey" and not is_standard_inchikey(record):
        return outcome("unsupported", "not_a_standard_inchikey")
    if namespace == "inchikey" and not unichem:
        return outcome("unsupported", "inchikey_requires_unichem")
    if namespace == "inchi" and not record.startswith("InChI="):
        return outcome("unsupported", "not_an_inchi")
    if namespace in ("smiles", "inchi"):
        pubchem_client = _pubchem_client(pubchem_client)
        matched = _structure_match(pubchem_client, namespace, record, decision)
        if isinstance(matched, tuple):
            return outcome(*matched)
        namespace, record = "pubchem", matched
    chembl_client, ccd_client, unichem_client = _clients(
        chembl_client, ccd_client, unichem_client
    )

    chembl_ids = [record] if namespace == "chembl" else []
    codes = [record] if namespace == "pdb.ligand" else []
    chembl = ccd = compounds = None
    if namespace == "pubchem" or pubchem:
        pubchem_client = _pubchem_client(pubchem_client)
    key = record if namespace == "inchikey" else None
    entries = None
    enrichments: List[Dict[str, Any]] = []
    try:
        if namespace == "chebi":
            from sabueso.mappings.chebi import matches_accession
            from sabueso.tools.db.chebi import OnlineChEBIClient

            if chebi_client is None:
                chebi_client = OnlineChEBIClient()
            entries = chebi_client.compounds([record])
            decision["sources"].append({"name": "ChEBI", "records": [record]})
            found = entries.get("compounds")
            if found == {} and entries.get("missing") == [record]:
                return outcome("not_found", "record_not_found")
            if (
                entries.get("missing") != []
                or not isinstance(found, dict)
                or set(found) != {record}
                or not matches_accession(record, found[record])
            ):
                return outcome("error", "chebi_identifier_mismatch")
            decision["primary_accession"] = found[record]["data"]["chebi_accession"]
            # Keep the primary source mapping inside the resolution error boundary.
            cards, _ = build_molecule_cards(chebi=entries)
            if not cards:
                return outcome("unsupported", "no_standard_inchikey")
            (key,) = cards
        if chembl_ids:
            chembl = chembl_client.molecules(chembl_ids)
            decision["sources"].append({"name": "ChEMBL", "records": chembl_ids})
            if not chembl["molecules"]:
                return outcome("not_found", "record_not_found")
        if codes:
            ccd = ccd_client.components(codes)
            decision["sources"].append({"name": "PDB CCD", "records": codes})
            if not ccd["components"]:
                return outcome("not_found", "record_not_found")
        if namespace == "pubchem":
            try:
                response = pubchem_client.compound(record)
            except RecordNotFoundError:
                return outcome("not_found", "record_not_found")
            decision["sources"].append({"name": "PubChem", "records": [record]})
            compounds = {
                "retrieved_at": response["retrieved_at"],
                "compounds": {record: response["record"]},
            }
    except ConnectorError as exc:
        decision["detail"] = str(exc)
        return outcome("error", "source_error")

    if key is None:
        cards, unanchored = build_molecule_cards(chembl, ccd, pubchem=compounds)
        if not cards:
            return outcome("unsupported", "no_standard_inchikey")
        (key,) = cards

    unichem_responses: List[Dict[str, Any]] = []
    if unichem:
        try:
            response = unichem_client.compound(key)
        except RecordNotFoundError:
            if namespace == "inchikey":
                return outcome("not_found", "unichem_not_found")
            enrichments.append({"source": "UniChem", "status": "not_found"})
        except ConnectorError as exc:
            if namespace == "inchikey":
                decision["detail"] = str(exc)
                return outcome("error", "source_error")
            enrichments.append(
                {"source": "UniChem", "status": "error", "detail": str(exc)}
            )
        else:
            unichem_responses.append(response)
            linked = linked_records(response["compound"])
            enrichments.append(
                {
                    "source": "UniChem",
                    "status": "added",
                    "uci": response["compound"].get("uci"),
                    "linked": linked,
                }
            )
            decision["sources"].append({"name": "UniChem", "records": [key]})
            chembl, ccd = _expand(
                chembl_client, ccd_client, chembl, ccd, linked, enrichments
            )
            if pubchem:
                compounds = _expand_pubchem(
                    pubchem_client, compounds, linked, enrichments
                )
            if chebi and namespace != "chebi":
                entries = _expand_chebi(chebi_client, linked, enrichments)

    cards, unanchored = build_molecule_cards(
        chembl, ccd, unichem_responses, pubchem=compounds, chebi=entries
    )
    card = cards.get(key)
    if card is None:
        return outcome("not_found", "no_record_for_inchikey")
    decision["rules"].append(IDENTITY_RULE)
    decision["discrepancies"] = [
        {"ref": rel["subject_ref"], "inchikey": other}
        for other, other_card in cards.items()
        if other != key
        for rel in other_card.relationships("same_as")
    ] + unanchored
    if indications or trials is not None:
        _clinical(card, chembl_client, clinicaltrials_client, trials, enrichments)
    enrichments = excluded_by_profile + enrichments
    if enrichments:
        card.quality["enrichments"] = enrichments
        report_outcomes(enrichments, subject=molecule_ref(key))
    if profile is not None:
        card.quality["terms_profile"] = profile.record()
    resolution = EntityResolution(
        status="resolved",
        entity_ref=molecule_ref(key),
        identity_links=card.relationships("same_as"),
        decision=decision,
    )
    card.quality["entity_resolution"] = {
        "status": resolution.status,
        "entity_ref": resolution.entity_ref,
        "decision": decision,
    }
    return card, resolution


#: Every trial ChEMBL cites, up to a safety ceiling, unless ``trials={"limit": n}``
#: asks for fewer; a cut is reported.
DEFAULT_TRIAL_LIMIT = 5000


def _clinical(card, chembl_client, clinicaltrials_client, trials, enrichments):
    """Add ChEMBL indications and, with ``trials``, the studies they cite (#81)."""
    from sabueso.mappings.clinical import map_indications, map_trials

    molecules = sorted(
        r["subject_ref"].split(":", 1)[1]
        for r in card.relationships("same_as")
        if r["subject_ref"].startswith("chembl:")
    )
    record = {"source": "ChEMBL", "data": "indications", "records": molecules}
    if not molecules:
        enrichments.append({**record, "status": "not_found"})
        return
    try:
        response = chembl_client.indications(molecules)
    except ConnectorError as exc:
        enrichments.append({**record, "status": "error", "detail": str(exc)})
        return
    mapped = map_indications(
        response["indications"],
        response.get("retrieved_at", ""),
        response.get("version"),
    )
    for assertion in mapped["source_assertions"]:
        card.source_assertion_store.add(assertion)
    for relationship in mapped["relationships"]:
        card.relationship_store.add(relationship)
    enrichments.append(
        {
            **record,
            "status": "added" if mapped["relationships"] else "not_found",
            "version": response.get("version"),
            "count": len(mapped["relationships"]),
        }
    )
    if trials is None:
        return
    cited = sorted({nct for _, nct in mapped["citations"]})
    limit = trials.get("limit", DEFAULT_TRIAL_LIMIT)
    wanted = cited[:limit]
    record = {"source": "ClinicalTrials.gov", "records": len(cited)}
    if not wanted:
        enrichments.append({**record, "status": "not_found"})
        return
    try:
        studies = (clinicaltrials_client or _clinicaltrials_client()).studies(wanted)
    except ConnectorError as exc:
        enrichments.append({**record, "status": "error", "detail": str(exc)})
        return
    linked = map_trials(
        mapped["citations"],
        studies["record"],
        wanted,
        studies.get("retrieved_at", ""),
        studies.get("version"),
    )
    for assertion in linked["source_assertions"]:
        card.source_assertion_store.add(assertion)
    for relationship in linked["relationships"]:
        card.relationship_store.add(relationship)
    enrichments.append(
        {
            **record,
            "status": "added" if studies["record"] else "not_found",
            "version": studies.get("version"),
            "count": len(studies["record"]),
            "missing": studies.get("missing") or [],
            "truncated": len(cited) > len(wanted),
            "total_count": len(cited),
        }
    )


def _clinicaltrials_client():
    from sabueso.tools.db.clinicaltrials import OnlineClinicalTrialsClient

    return OnlineClinicalTrialsClient()


def _expand_pubchem(pubchem_client, pubchem, linked, enrichments):
    """Retrieve the PubChem compounds UniChem links (``pubchem=True``)."""
    have = set(((pubchem or {}).get("compounds") or {}).keys())
    wanted = [cid for cid in linked.get("pubchem", []) if cid not in have]
    if not wanted:
        return pubchem
    pubchem = pubchem or {"retrieved_at": None, "compounds": {}}
    found, missing = [], []
    for cid in wanted:
        try:
            response = pubchem_client.compound(cid)
        except RecordNotFoundError:
            missing.append(cid)
            continue
        except ConnectorError as exc:
            enrichments.append(
                {"source": "PubChem", "status": "error", "detail": str(exc)}
            )
            return pubchem
        pubchem["compounds"][cid] = response["record"]
        pubchem["retrieved_at"] = pubchem["retrieved_at"] or response["retrieved_at"]
        found.append(cid)
    enrichments.append(
        {
            "source": "PubChem",
            "status": "added" if found else "not_found",
            "records": sorted(found),
            "missing": missing,
        }
    )
    return pubchem


def _expand(chembl_client, ccd_client, chembl, ccd, linked, enrichments):
    """Retrieve the ChEMBL molecules and PDB components that UniChem links."""
    have_chembl = set(((chembl or {}).get("molecules") or {}).keys())
    have_codes = set(((ccd or {}).get("components") or {}).keys())
    wanted_chembl = sorted(set(linked["chembl"]) | have_chembl)
    wanted_codes = sorted(set(linked["pdb.ligand"]) | have_codes)
    for name, client_call, wanted, have in (
        ("ChEMBL", chembl_client.molecules, wanted_chembl, have_chembl),
        ("PDB CCD", ccd_client.components, wanted_codes, have_codes),
    ):
        if not wanted or set(wanted) == have:
            continue
        try:
            response = client_call(wanted)
        except ConnectorError as exc:
            enrichments.append({"source": name, "status": "error", "detail": str(exc)})
            continue
        field = "molecules" if name == "ChEMBL" else "components"
        found = response.get(field) or {}
        enrichments.append(
            {
                "source": name,
                "status": "added" if found else "not_found",
                "records": sorted(found),
                "missing": response.get("missing", []),
            }
        )
        previous = chembl if name == "ChEMBL" else ccd
        merged = {**response, field: {**((previous or {}).get(field) or {}), **found}}
        if name == "ChEMBL":
            chembl = merged
        else:
            ccd = merged
    return chembl, ccd


STRUCTURE_LIGAND_MODES = ("of_interest", "all")


def _protein_molecule_records(protein_card: Card, structure_ligands: str | None):
    """ChEMBL parent ids, PDB component codes, and the structure ligands left out."""
    if structure_ligands not in (*STRUCTURE_LIGAND_MODES, None, False):
        raise ValueError(
            f"structure_ligands must be one of {STRUCTURE_LIGAND_MODES} or None"
        )
    # A BindingDB monomer, PubChem CID or curated InChIKey is not a
    # ChEMBL molecule identifier. Preserve its original record on the protein.
    parents = {
        rel["qualifiers"].get("parent_molecule") or rel["object_ref"]
        for rel in protein_card.relationships("has_bioactivity")
    }
    chembl_ids = sorted(
        ref.removeprefix("chembl:") for ref in parents if ref.startswith("chembl:")
    )
    seen: Dict[str, Dict[str, Any]] = {}
    for rel in protein_card.relationships("has_structure"):
        for ligand in rel.get("qualifiers", {}).get("ligands") or []:
            if not ligand.get("comp_id"):
                continue
            entry = seen.setdefault(
                ligand["comp_id"], {"structures": set(), "flags": set()}
            )
            entry["structures"].add(rel["object_ref"])
            entry["flags"].add(ligand.get("subject_of_investigation"))
    # Ligands PDBe-KB reports in structures the card has not fetched: the PDB flag is
    # unknown for them unless a fetched structure states it.
    for rel in protein_card.relationships("has_ligand_site"):
        code = rel["object_ref"].split(":", 1)[1]
        if code not in seen:
            seen[code] = {
                "structures": set(rel["qualifiers"].get("structures") or []),
                "flags": {None},
            }
    if not structure_ligands:
        return chembl_ids, [], []
    codes, excluded = [], []
    for code, entry in sorted(seen.items()):
        if structure_ligands == "all" or True in entry["flags"]:
            codes.append(code)
            continue
        excluded.append(
            {
                "ref": f"pdb.ligand:{code}",
                "structures": sorted(entry["structures"]),
                "reason": "not_subject_of_investigation"
                if False in entry["flags"]
                else "subject_of_investigation_unknown",
            }
        )
    return chembl_ids, codes, excluded


def _notes(structure_ligands: str | None) -> List[str]:
    if structure_ligands == "of_interest":
        return [
            "Structure ligands: only those the PDB declares subject of investigation. "
            "A ligand left out is not declared of interest, which does not assert that "
            "it is irrelevant (uibcdf/sabueso#25, item 3)."
        ]
    if structure_ligands == "all":
        return [
            "Structure ligands: all, including those not declared subject of "
            "investigation (often crystallisation additives or ions)."
        ]
    return []


def _record_outcome(name, requested, field, response):
    """Check both the batch keys and the native record IDs before mapping."""
    found = response.get(field)
    if not isinstance(found, dict) or not set(found) <= set(requested):
        raise SchemaError(f"{name} returned an invalid ligand selection.")
    key = "molecule_chembl_id" if name == "ChEMBL" else "id"
    for code, identity in found.items():
        if name == "PDB CCD" and isinstance(identity, dict):
            identity = identity.get("chem_comp")
        if not isinstance(identity, dict) or identity.get(key) != code:
            raise SchemaError(f"{name} ligand record disagrees with its requested ID.")
    missing = sorted(set(requested) - found.keys())
    declared = response.get("missing", missing)
    if (
        not isinstance(declared, (tuple, list))
        or not all(isinstance(code, str) for code in declared)
        or sorted(declared) != missing
    ):
        raise SchemaError(f"{name} returned inconsistent missing ligand IDs.")
    return {
        "source": name,
        "status": "not_found" if not found else "partial" if missing else "added",
        "requested": len(requested),
        "found": len(found),
        "missing": missing,
    }


def _monomer_observations(accepted):
    """Map an identical UniChem compound once and retain each dated lookup."""
    from sabueso.core.snapshot import canonical_json

    responses, by_uci = [], {}
    for ref, result in accepted:
        compound = result["compound"]
        uci = str(compound.get("uci") or "")
        if not uci:
            responses.append(result)
            continue
        if uci not in by_uci:
            by_uci[uci] = {"compound": compound, "lookups": []}
            responses.append(result)
        elif canonical_json(by_uci[uci]["compound"]) != canonical_json(compound):
            raise SchemaError(
                f"UniChem returned different compound records for UCI {uci}. "
                "Keep these observations in separate ligand Decks."
            )
        by_uci[uci]["lookups"].append(
            {"record": ref, "retrieved_at": result.get("retrieved_at", "")}
        )
    shared = [deepcopy(e) for e in by_uci.values() if len(e["lookups"]) > 1]
    return responses, shared


def _selected_monomers(client, monomers):
    """Request exactly the selected monomers, retaining direct UniChem support."""
    from sabueso.mappings.bindingdb import monomer_identity_problem
    from sabueso.tools.db.unichem import _bindingdb_monomers

    accepted, missing, errors, unanchored = [], [], [], []
    for code, result in _bindingdb_monomers(client, monomers):
        ref = "bindingdb:" + code
        if isinstance(result, RecordNotFoundError):
            missing.append(ref)
            continue
        if isinstance(result, ConnectorError):
            errors.append({"record": ref, "detail": str(result)})
            continue
        reason = monomer_identity_problem(
            result.get("compound"), code, result.get("returned_compound_count", 1)
        )
        if reason:
            unanchored.append({"ref": ref, "reason": reason})
        else:
            accepted.append((ref, result))
    responses, shared = _monomer_observations(accepted)
    if len(accepted) == len(monomers):
        status = "added"
    elif responses:
        status = "partial"
    elif errors:
        status = "unavailable"
    else:
        status = "unanchored" if unanchored else "not_found"
    outcome = {
        "source": "UniChem",
        "lookup": "bindingdb_monomer",
        "requested": len(monomers),
        "found": len(accepted),
        **({"shared_compounds": shared} if shared else {}),
        "not_found": missing,
        "errors": errors,
        "status": status,
        "missing": missing
        + [r["ref"] for r in unanchored]
        + [r["record"] for r in errors],
    }
    return responses, unanchored, outcome


def _selected_brenda(client, compounds, sources):
    """Keep empty responses separate from source failures and unresolved structures."""
    from sabueso.tools.db.brenda import get_compound

    responses = []
    for identifier in compounds:
        outcome = {
            "source": "BRENDA",
            "record": f"brenda.compound:{identifier}",
            "rule": COMPOUND_RULE,
        }
        sources.append(outcome)
        try:
            result = get_compound(identifier, client=client)
        except ConnectorError as error:
            outcome.update(status="error", detail=str(error))
            continue
        rows = result["record"]["results"]["bindings"]
        outcome.update(
            status="added" if rows else "not_found",
            count=min(len(rows), COMPOUND_LIMIT),
            truncated=result["truncated"],
            retrieved_at=result["retrieved_at"],
        )
        if rows:
            responses.append(result)
    return responses


def _fetch_compound(provider, identifier, client):
    """Distinguish missing records, skipped lookups and failed requests."""
    try:
        response = provider.get_compound(identifier, client=client)
    except RecordNotFoundError:
        return None, {"status": "not_found"}
    except (NotArchivedError, OfflineError) as error:
        return None, {"status": "not_queried", "detail": str(error)}
    except ConnectorError as error:
        return None, {"status": "error", "detail": str(error)}
    return response, {"retrieved_at": response["retrieved_at"]}


def _selected_sabio(client, participants, sources, verify_pubchem, pubchem_client):
    """Read exactly the requested native records and at most one CID per record."""
    from sabueso.mappings import sabio_compounds as compounds
    from sabueso.tools.db import pubchem, sabio_rk

    mappings, unresolved, cache = [], [], {}
    for identifier in participants:
        ref = compounds.PREFIX + identifier
        response, result = _fetch_compound(sabio_rk, identifier, client)
        origin = {
            "source": sabio_rk.SOURCE,
            "record": ref,
            "rule": compounds.RULE,
            **result,
        }
        sources.append(origin)
        if response is None:
            continue
        origin["sha256"] = response["sha256"]
        cid = compounds.linked_cid(response) if verify_pubchem else None
        if cid is None:
            mapping, key, reason = compounds.map_compound_identity(response)
        else:
            if cid not in cache:
                cache[cid] = _fetch_compound(pubchem, cid, pubchem_client)
            cited, outcome = cache[cid]
            target = {
                "source": "PubChem",
                "record": f"pubchem:{cid}",
                "via": ref,
                **outcome,
            }
            sources.append(target)
            if cited is None:
                reason = "pubchem_" + outcome["status"]
            else:
                try:
                    mapping, key, reason = compounds.map_compound_identity(
                        response, cited
                    )
                except (ConnectorError, SchemaError) as error:
                    target.update(status="error", detail=str(error))
                    reason = "pubchem_error"
                else:
                    target.update(status="added" if key else "unanchored")
                    if reason:
                        target.update(reason=reason)
        if reason:
            origin.update(status="unanchored", reason=reason)
            unresolved.append(
                {
                    "ref": ref,
                    "reason": reason,
                    "rule": compounds.RULE,
                    "sha256": response["sha256"],
                }
            )
        else:
            origin.update(status="added")
            mappings.append((key, mapping))
    return mappings, unresolved


@signal(tags=["api", "small_molecule", "deck"])
@arg_digest()
@capture_acquisitions
def ligand_deck(
    protein_card: Card,
    structure_ligands: str | None = "of_interest",
    chembl_client: Any | None = None,
    ccd_client: Any | None = None,
    unichem: bool = False,
    unichem_client: Any | None = None,
    skip_digestion: bool = False,
    *,
    ligand_refs: str | list[str] | None = None,
    brenda_client: Any | None = None,
    sabio_rk_client: Any | None = None,
    pubchem: bool = False,
    pubchem_client: Any | None = None,
) -> Deck:
    """Deck of the small molecules a protein card refers to, anchored at the InChIKey.

    Molecules come from the card's ``has_bioactivity`` relationships (ChEMBL parent
    molecules) and from the ligands of its structures (PDB chemical components):

    - ``"of_interest"`` (default): only ligands the PDB declares subject of investigation
      in at least one structure (by the depositor, or by RCSB for older entries). The
      others, mostly additives and ions, are listed in
      ``deck.meta["excluded_structure_ligands"]`` with the reason;
    - ``"all"``: every structure ligand;
    - ``None``: no structure ligands.

    Every source outcome and every record without a standard InChIKey are recorded in
    ``deck.meta``. By default the Deck uses only ChEMBL and PDB CCD.

    Supply exact ``ligand_refs`` to request selected ChEMBL forms, CCD components,
    BindingDB monomers, BRENDA compounds or SABIO-RK participants.
    Each ``sabio_rk.compound:<id>`` requires a verified kinetic entry and
    one native compound lookup under the HITS terms. With ``pubchem=True``,
    a missing key can be checked against a single cited CID by exact InChI.
    Each ``brenda.compound:<id>``
    must occur in a verified modulator record and requires one BRENDA
    structure lookup. Each explicit ``bindingdb:<id>`` requires one
    UniChem source lookup. The ``unichem`` option controls additional lookups
    by InChIKey. Tested forms stay separate from parents.
    The structure filter still applies. Unknown or excluded records fail
    before acquisition.
    """
    chembl_ids, codes, excluded_ligands = _protein_molecule_records(
        protein_card, structure_ligands
    )
    selection = {}
    monomers = []
    compounds = []
    participants = [
        ref.split(":", 1)[1]
        for ref in ligand_refs or ()
        if ref.startswith("sabio_rk.compound:")
    ]
    if pubchem and not participants:
        raise ArgumentError(
            "PubChem verification requires explicit SABIO-RK participants."
        )
    if ligand_refs is not None:
        allowed = {f"chembl:{code}" for code in chembl_ids}
        allowed.update(f"pdb.ligand:{code}" for code in codes)
        allowed.update(
            r["object_ref"]
            for r in protein_card.relationships("has_bioactivity")
            if r["object_ref"].startswith(("chembl:", "bindingdb:"))
        )
        compounds = [
            ref.split(":", 1)[1]
            for ref in ligand_refs
            if ref.startswith("brenda.compound:")
        ]
        if compounds:
            from sabueso.core.functional_effects import verified_brenda_compounds

            allowed.update(verified_brenda_compounds(protein_card))
        if participants:
            from sabueso.core.functional_effects import verified_sabio_compounds

            allowed.update(verified_sabio_compounds(protein_card))
        if not set(ligand_refs) <= allowed:
            raise ArgumentError(
                "Select ChEMBL records, BindingDB monomers, verified BRENDA compounds, SABIO-RK participants or eligible CCD components on this protein Card.",
                argument="ligand_refs",
            )
        chembl_ids = [
            ref.split(":", 1)[1] for ref in ligand_refs if ref.startswith("chembl:")
        ]
        codes = [
            ref.split(":", 1)[1] for ref in ligand_refs if ref.startswith("pdb.ligand:")
        ]
        monomers = [
            ref.split(":", 1)[1] for ref in ligand_refs if ref.startswith("bindingdb:")
        ]
        selection = {
            "selection": {
                "rule": "selected_ligand_records@4"
                if participants
                else "selected_ligand_records@3"
                if compounds
                else "selected_ligand_records@2"
                if monomers
                else "selected_ligand_records@1",
                "protein_ref": protein_card.pinned_ref(),
                "records": list(ligand_refs),
                **({"pubchem": pubchem} if participants else {}),
            }
        }
    chembl_client, ccd_client, unichem_client = _clients(
        chembl_client, ccd_client, unichem_client if unichem or monomers else None
    )
    sources: List[Dict[str, Any]] = []
    chembl = ccd = None
    for name, call, requested, field in (
        ("ChEMBL", chembl_client.molecules, chembl_ids, "molecules"),
        ("PDB CCD", ccd_client.components, codes, "components"),
    ):
        if not requested:
            continue
        try:
            response = call(requested)
        except ConnectorError as exc:
            sources.append(
                {"source": name, "status": "error", "requested": len(requested),
                 "detail": str(exc)}
            )  # fmt: skip
            continue
        sources.append(_record_outcome(name, requested, field, response))
        if name == "ChEMBL":
            chembl = response
        else:
            ccd = response

    responses, unresolved = [], []
    if monomers:
        responses, unresolved, outcome = _selected_monomers(unichem_client, monomers)
        sources.append(outcome)

    brenda = _selected_brenda(brenda_client, compounds, sources) if compounds else []
    participant_mappings, unmatched = (
        _selected_sabio(sabio_rk_client, participants, sources, pubchem, pubchem_client)
        if participants
        else ([], [])
    )
    cards, unanchored = build_molecule_cards(
        chembl,
        ccd,
        responses,
        brenda=brenda,
        _participant_mappings=participant_mappings,
    )
    if compounds:
        rejected = {item["ref"]: item["reason"] for item in unanchored}
        for outcome in sources:
            if outcome["source"] == "BRENDA" and outcome["record"] in rejected:
                outcome.update(status="unanchored", reason=rejected[outcome["record"]])
    # A selected monomer already has a UniChem response for its full key.
    queried = {r["compound"]["standardInchiKey"] for r in responses}
    remaining = [key for key in cards if key not in queried]
    if unichem and remaining:
        expanded, not_found, errors = [], [], []
        for key in remaining:
            try:
                expanded.append(unichem_client.compound(key))
            except RecordNotFoundError:
                not_found.append(key)
            except ConnectorError as exc:
                errors.append({"inchikey": key, "detail": str(exc)})
        sources.append(
            {
                "source": "UniChem",
                "status": "added" if expanded else "not_found",
                "found": len(expanded),
                "not_found": not_found,
                "errors": errors,
            }
        )
        cards, unanchored = build_molecule_cards(
            chembl,
            ccd,
            [*responses, *expanded],
            brenda=brenda,
            _participant_mappings=participant_mappings,
        )
    unanchored.extend(unresolved)
    unanchored.extend(unmatched)

    report_outcomes(sources, subject=protein_card.id or "the protein card")
    report_unanchored(unanchored, subject=protein_card.id or "the protein card")
    return Deck(
        [cards[key] for key in sorted(cards)],
        meta={
            # Why each card is here (#58): a ligand of this protein, anchored by rule.
            "membership": {
                cards[key].id: {"ligand_of": protein_card.id, "rule": IDENTITY_RULE}
                for key in sorted(cards)
            },
            "kind": "protein_ligands",
            **selection,
            "protein": protein_card.id,
            "identity_rule": IDENTITY_RULE,
            "sources": sources,
            "unanchored": unanchored,
            "structure_ligands": structure_ligands or None,
            "excluded_structure_ligands": excluded_ligands,
            "notes": _notes(structure_ligands),
        },
    )


def _expand_chebi(chebi_client, linked, enrichments):
    """The ChEBI entries UniChem links to the structure (``chebi=True``, #83). Each
    joins the card only if the InChIKey ChEBI states is the anchor."""
    wanted = [f"CHEBI:{i}" for i in linked.get("chebi") or []]
    record = {"source": "ChEBI", "records": wanted}
    if not wanted:
        enrichments.append(
            {**record, "status": "not_found", "detail": "UniChem links no ChEBI entry"}
        )
        return None
    if chebi_client is None:
        from sabueso.tools.db.chebi import OnlineChEBIClient

        chebi_client = OnlineChEBIClient()
    try:
        response = chebi_client.compounds(wanted)
    except ConnectorError as exc:
        enrichments.append({**record, "status": "error", "detail": str(exc)})
        return None
    found = response.get("compounds") or {}
    enrichments.append(
        {
            **record,
            "status": "added" if found else "not_found",
            "count": len(found),
            **({"missing": response["missing"]} if response.get("missing") else {}),
        }
    )
    return response
