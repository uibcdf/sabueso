"""Review the primary publication of a deposited ligand site without inferring an effect."""

from collections import Counter
from dataclasses import replace

from sabueso._private.argdigest.argument.effect import digest_effect
from sabueso._private.argdigest.argument.ligand_instance import digest_ligand_instance
from sabueso._private.argdigest.argument.pdb_id import digest_pdb_id
from sabueso._private.argdigest.argument.publication import (
    PUBLICATION,
    digest_publication,
)

from .binding_sites import _deposited_contacts
from .curation import curated_id
from .entities import _subject_ref
from .errors import ArgumentError
from .ligand_site_scope import equal
from .molecular_properties import PropertyAnswer, _add_support, _citations
from .source_assertion_store import acquisition_of

RULE = "deposited_site_effects@1"
PREFIX = "site-effect@1:"


def _publication(citation):
    """Prefer the exact PubMed locator when the entry also supplies a DOI."""
    for kind in ("pubmed", "doi"):
        value = (citation or {}).get(kind)
        if value and PUBLICATION.fullmatch(f"{kind}:{value}"):
            return f"{kind}:{value}"
    return None


def _instance(card, site):
    """Only the original deposit supporting these contacts can supply the citation."""
    (structure,) = site["structures"]
    code = site["ligand"]["comp_id"]
    label = site["ligand"]["asym_id"]
    row = dict(
        structure_ref=structure,
        ligand_ref=f"pdb.ligand:{code}",
        asym_id=label,
        relationship_id=site["relationship_id"],
        effects=[],
        source_assertion_ids=[],
        primary_citation=None,
        publication_ref=None,
        deposit_assertion_id=None,
        positions=None,
        residues=None,
        site_status="unverified",
        effect_status="unresolved",
    )
    # binding_sites reproduces the full instance list from the hashed native
    # contact inputs. Keep ambiguous or unidentified copies outside curation.
    keys = site["source_assertion_ids"]
    if not label or len(keys) != 1 or site["contact_status"] != "verified":
        return row
    fact = card.source_assertion_store.get(keys[0])
    raw = fact["asserted_value"]
    citation = raw.get("primary_citation")
    rel = card.relationship_store.get(site["relationship_id"])
    if (
        raw.get("subject_ref") != _subject_ref(card)
        or structure != "pdb:" + fact["source"]["record_id"].upper()
        or not equal(citation, rel["qualifiers"].get("primary_citation"))
    ):
        return row
    row.update(
        site_status="verified",
        effect_status="not_curated",
        primary_citation=citation,
        publication_ref=_publication(citation),
        deposit_assertion_id=keys[0],
        source_assertion_ids=list(
            dict.fromkeys([*keys, *site["reference_assertion_ids"]])
        ),
        **{
            k: site[k]
            for k in (
                "chains",
                "residues",
                "positions",
                "reference",
                "sequence_versions",
                "contact_rule",
            )
        },
    )
    return row


def _select(rows, structure, code, label, publication):
    matches = [
        r
        for r in rows
        if r.get("structure_ref") == structure
        and r["ligand_ref"] == f"pdb.ligand:{code}"
        and r["asym_id"] == label
    ]
    if len(matches) != 1 or matches[0]["site_status"] != "verified":
        raise ArgumentError(
            "Expected one verified ligand instance in a retained PDB entry."
        )
    row = matches[0]
    citation = row["primary_citation"] or {}
    kind, _, value = publication.partition(":")
    if not value or not (
        (kind == "pubmed" and citation.get("pubmed") == value)
        or (
            kind == "doi" and (citation.get("doi") or "").casefold() == value.casefold()
        )
    ):
        raise ArgumentError(
            "The publication must be the entry's primary citation.",
            argument="publication",
        )
    return row


def _refs(row, effect):
    code = row["ligand_ref"].split(":", 1)[1]
    return sorted(
        [
            row["structure_ref"],
            row["ligand_ref"],
            f"{PREFIX}{code}:{row['asym_id']}:{effect}:{row['deposit_assertion_id']}",
        ]
    )


def add(card, pdb_id, ligand_instance, effect, text, publication, curator, locator):
    if not isinstance(locator, str) or not locator.strip():
        raise ArgumentError(
            "Identify the passage reporting this effect at this site.",
            argument="locator",
        )
    # Validate the identity grammar even for callers skipping argument digestion.
    structure = "pdb:" + digest_pdb_id(pdb_id).upper()
    code, label = digest_ligand_instance(ligand_instance)
    effect = digest_effect(effect)
    publication = digest_publication(publication)
    row = _select(
        card.get(site_effects=True) or [], structure, code, label, publication
    )
    return card.add_literature_claim(
        "mechanism",
        text,
        publication,
        curator,
        locator=locator,
        about=_refs(row, effect),
    )


def _resolve(card, rows, claim, token):
    key = claim["source_assertion_id"]
    fact = card.source_assertion_store.get(key)
    subject = _subject_ref(card)
    if (
        not claim["curator"]
        or not claim["locator"]
        or not claim["locator"].strip()
        or not claim["curator"].strip()
        or not claim["text"].strip()
        or fact["id"] != key
        or fact["subject_ref"] != subject
        or fact["source"]["type"] != "literature"
        or fact["source"]["name"] != "Literature"
        or fact["field_path"] != "literature.claims"
        or acquisition_of(fact)["method"] != "curation"
        or key
        != curated_id(
            claim["publication"],
            "literature.claims",
            fact["asserted_value"],
            claim["locator"],
            subject,
        )
    ):
        raise ArgumentError("Unsupported site effect statement.")
    (structure,) = (ref for ref in claim["about"] if ref.startswith("pdb:"))
    code, label, effect, _ = token.removeprefix(PREFIX).split(":", 3)
    row = _select(
        rows, structure, code, label, digest_publication(claim["publication"])
    )
    if claim["about"] != _refs(row, digest_effect(effect)):
        raise ArgumentError("The cited deposit or ligand instance changed.")
    return row, effect


def _inventory(card, rows, deposits):
    """A requested entry can have no sites, or be missing its original inputs."""
    seen = Counter(
        row["deposit_assertion_id"] for row in rows if row["site_status"] == "verified"
    )
    for rel in card.relationships("has_structure"):
        if not any(
            (card.source_assertion_store.get(key) or {}).get("source", {}).get("name")
            == "RCSB PDB"
            for key in rel["source_assertion_ids"]
        ):
            continue
        ref = rel["id"]
        if ref not in deposits:
            deposits[ref] = list(_deposited_contacts(card, rel))
        entry = dict(
            structure_ref=rel["object_ref"],
            status="unverified",
            source_assertion_ids=[],
        )
        if len(deposits[ref]) == 1 and rel["subject_ref"] == _subject_ref(card):
            key, grouped, scope = deposits[ref][0]
            states = Counter(r["state"] for r in scope)
            count = sum(
                bool(instance["contacts"])
                for group in grouped.values()
                for instance in group
            )
            complete = scope and not states["not_retained"] and count == seen[key]
            entry.update(
                status="verified" if complete else "partial",
                source_assertion_ids=[key],
                neighbor_states=dict(states),
                instances=count,
            )
        yield entry


def read(card, pin, sites, report, deposits, *, cite):
    """Return each instance, with any reviewed statements and unmatched claims."""
    from .effect_properties import _state

    rows = [
        _instance(card, site)
        for site in sites
        if site["source"] == "RCSB PDB" and site["kind"] == "instance"
    ]
    unresolved = []
    locators = {}
    for claim in card.claims("mechanism")["items"]:
        token = next(
            (v for v in claim["about"] if isinstance(v, str) and v.startswith(PREFIX)),
            None,
        )
        if not token:
            continue
        key = claim["source_assertion_id"]
        try:
            row, effect = _resolve(card, rows, claim, token)
        except (ArgumentError, ValueError, TypeError, KeyError, AttributeError):
            unresolved.append(
                dict(
                    site_status="unresolved",
                    effect_status="unresolved",
                    reason="site_effect_support_unverified",
                    claim=claim,
                    effects=[],
                    source_assertion_ids=[key],
                )
            )
            continue
        row["effects"].append(dict(effect=effect, claim=claim))
        row["effect_status"] = "curated"
        row["source_assertion_ids"].append(key)
        locators[key] = claim["locator"]

    inventory = list(_inventory(card, rows, deposits))
    rows.extend(unresolved)
    coverage = [
        dict(c, deposits=inventory)
        for c in report["coverage"]
        if c["area"] == "relationships.has_structure (entry details)"
    ]
    status = _state(card, report, "site_effects", rows, coverage)
    incomplete = (
        any(r["site_status"] != "verified" for r in rows)
        or any(e["status"] != "verified" for e in inventory)
        or any(c["state"] == "known" and not inventory for c in coverage)
    )
    if status != "conflicting" and incomplete:
        status = "partial"
    sources = []
    if cite:
        support = {}
        for i, row in enumerate(rows):
            _add_support(support, row["source_assertion_ids"], i)
        # An entry with no contacts can still support the scope of an empty answer.
        for entry in inventory:
            for key in entry["source_assertion_ids"]:
                support.setdefault(key, [])
        for citation in _citations(card.source_assertion_store, support, pin):
            if citation.assertion_id in locators:
                citation = replace(citation, locator=locators[citation.assertion_id])
            sources.append(citation)
    return PropertyAnswer(
        rows if rows or status == "not_stated" else None,
        sources,
        status=status,
        coverage=coverage,
        selection_rule=RULE,
    )
