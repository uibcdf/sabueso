"""Read reviewed site claims and their explicitly selected source records."""

from collections import Counter, defaultdict
from dataclasses import replace

from sabueso._private.argdigest.argument.effect import digest_effect
from sabueso._private.argdigest.argument.ligand_instance import digest_ligand_instance
from sabueso._private.argdigest.argument.measurement_ref import digest_measurement_ref
from sabueso._private.argdigest.argument.mutation_ref import digest_mutation_ref
from sabueso._private.argdigest.argument.pdb_id import digest_pdb_id
from sabueso._private.argdigest.argument.publication import (
    PUBLICATION,
    digest_publication,
)

from .binding_sites import _deposited_contacts
from .curation import curated_id
from .entities import _subject_ref
from .errors import ArgumentError, ConnectorError
from .ligand_site_scope import equal
from .molecular_properties import PropertyAnswer, _add_support, _citations
from .site_effect_context import MEASUREMENT, MUTATION, SiteContext
from .source_assertion_store import acquisition_of

RULE = "deposited_site_effects@1"
PREFIX = "site-effect@1:"
LINKED_RULE = "deposited_site_effects@2"
LINKED_PREFIX = "site-effect@2:"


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


def _select(rows, structure, code, label):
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
    return matches[0]


def _primary(row, publication):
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


def _refs(row, effect, context_refs):
    code = row["ligand_ref"].split(":", 1)[1]
    prefix = LINKED_PREFIX if context_refs else PREFIX
    return sorted(
        [
            row["structure_ref"],
            row["ligand_ref"],
            f"{prefix}{code}:{row['asym_id']}:{effect}:{row['deposit_assertion_id']}",
            *context_refs,
        ]
    )


def _instances(card, sites):
    return [
        _instance(card, site)
        for site in sites
        if site["source"] == "RCSB PDB" and site["kind"] == "instance"
    ]


def add(
    card,
    pdb_id,
    ligand_instance,
    effect,
    text,
    publication,
    curator,
    locator,
    *,
    measurement_ref,
    mutation_ref,
    ligand_deck,
):
    from .effect_properties import EffectReadings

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
    if measurement_ref is None and ligand_deck is not None:
        raise ArgumentError(
            "Supply a ligand Deck only with a measurement.", argument="ligand_deck"
        )
    digest_measurement_ref(measurement_ref, caller="Card.add_site_effect")
    digest_mutation_ref(mutation_ref)
    readings = EffectReadings(ligand_deck, detach=False)
    pin = card.pinned_ref()
    report = readings.report(card, pin, "binding_sites")
    rows = _instances(card, readings.sites(card, pin, report))
    row = _select(rows, structure, code, label)
    context = SiteContext(card, pin, readings.deck, report)
    _, context_refs = context.select(row, publication, measurement_ref, mutation_ref)
    if not context_refs:
        _primary(row, publication)
    return card.add_literature_claim(
        "mechanism",
        text,
        publication,
        curator,
        locator=locator,
        about=_refs(row, effect, context_refs),
    )


def _resolve(card, rows, claim, token, context):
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
    _, code, label, effect, _ = token.split(":", 4)
    row = _select(rows, structure, code, label)
    publication = digest_publication(claim["publication"])
    if token.startswith(LINKED_PREFIX):

        def selector(prefix):
            return next(
                (
                    v.removeprefix(prefix)
                    for v in claim["about"]
                    if v.startswith(prefix)
                ),
                None,
            )

        data, refs = context.select(
            row, publication, selector(MEASUREMENT), selector(MUTATION)
        )
    else:
        _primary(row, publication)
        data, refs = {}, []
    if claim["about"] != _refs(row, digest_effect(effect), refs):
        raise ArgumentError("The cited deposit or ligand instance changed.")
    return row, dict(effect=effect, claim=claim, **data)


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


def _attach(rows, context):
    """Keep each unsupported passage separately, even when a second one resolves."""
    linked = False
    unresolved = []
    locators = {}
    for claim in context.card.claims("mechanism")["items"]:
        token = next(
            (
                v
                for v in claim["about"]
                if isinstance(v, str) and v.startswith((PREFIX, LINKED_PREFIX))
            ),
            None,
        )
        if not token:
            continue
        key = claim["source_assertion_id"]
        linked |= token.startswith(LINKED_PREFIX)
        try:
            row, effect = _resolve(context.card, rows, claim, token, context)
        except (
            ArgumentError,
            ConnectorError,
            ValueError,
            TypeError,
            KeyError,
            AttributeError,
        ):
            needs_deck = context.deck is None and any(
                isinstance(v, str) and v.startswith(MEASUREMENT) for v in claim["about"]
            )
            unresolved.append(
                dict(
                    site_status="unresolved",
                    effect_status="unresolved",
                    reason="ligand_deck_required"
                    if needs_deck
                    else "site_effect_support_unverified",
                    claim=claim,
                    effects=[],
                    source_assertion_ids=[key],
                )
            )
            continue
        row["effects"].append(effect)
        row["effect_status"] = "curated"
        locators[key] = claim["locator"]
    return linked, unresolved, locators


def _index_support(rows, linked):
    """Separate each statement's support from the union for its site."""
    members = defaultdict(dict)
    for index, row in enumerate(rows):
        shared = row["source_assertion_ids"]
        all_ids = dict.fromkeys(shared)
        for effect in row["effects"]:
            support = [
                *shared,
                effect["claim"]["source_assertion_id"],
                *effect.get("measurement", {}).get("source_assertion_ids", ()),
                *effect.get("mutation", {}).get("source_assertion_ids", ()),
            ]
            if linked:
                effect["source_assertion_ids"] = list(dict.fromkeys(support))
            all_ids.update(dict.fromkeys(support))
            for record in effect.get("identity", {}).get("support", ()):
                for link in record["deck_links"]:
                    _add_support(
                        members[link["member_index"]],
                        link["source_assertion_ids"],
                        index,
                    )
        row["source_assertion_ids"] = list(all_ids)
    return members


def read(card, pin, sites, report, deposits, *, deck, cite):
    """Return each instance, with any reviewed statements and unmatched claims."""
    from .effect_properties import _state

    rows = _instances(card, sites)
    context = SiteContext(card, pin, deck, report)
    linked, unresolved, locators = _attach(rows, context)
    members = _index_support(rows, linked)
    inventory = list(_inventory(card, rows, deposits))
    rows.extend(unresolved)
    coverage = [
        dict(c, deposits=inventory)
        for c in report["coverage"]
        if c["area"] == "relationships.has_structure (entry details)"
    ]
    incomplete = (
        any(r["site_status"] != "verified" for r in rows)
        or any(e["status"] != "verified" for e in inventory)
        or any(c["state"] == "known" and not inventory for c in coverage)
    )
    coverage.extend(context.coverage())
    status = _state(card, report, "site_effects", rows, coverage)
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
        for member, support in members.items():
            molecule = deck.cards[member]
            indices = {
                key: list(dict.fromkeys(items)) for key, items in support.items()
            }
            sources.extend(
                _citations(
                    molecule.source_assertion_store, indices, molecule.pinned_ref()
                )
            )
    return PropertyAnswer(
        rows if rows or status == "not_stated" else None,
        sources,
        status=status,
        coverage=coverage,
        binding={"ligand_deck_snapshot": report["ligand_deck_snapshot"]}
        if linked and deck is not None
        else None,
        selection_rule=LINKED_RULE if linked else RULE,
    )
