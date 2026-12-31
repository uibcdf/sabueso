"""Property projections of captured protein effects with item-level support."""

from collections import defaultdict
from copy import deepcopy
from dataclasses import replace

from sabueso._private.argdigest.argument.ligand_deck import digest_ligand_deck

from . import binding_sites, ligand_effects, site_mutations
from .functional_effects import (
    PARTICIPANT_RULE,
    RULE,
    _change,
    _link_experiment,
    _role_reading,
    _supported_items,
    _verified_status,
    functional_effects,
)
from .ligand_report import ENDPOINT_GROUPS, ligand_report
from .molecular_properties import (
    PropertyAnswer,
    _add_support,
    _card_annotation_list,
    _citations,
    _enzyme_kinetics,
    sequence_changes,
)
from .property_explanation import request_gaps

ROLES = {"inhibitors": "inhibitor", "activators": "activator"}
MEASUREMENTS = {"binding_affinities", "ligand_measurements"}
LIGANDS = MEASUREMENTS | {
    "reported_ligands",
    "reaction_ligand_links",
    "ligand_site_links",
}
SITES = {"binding_sites", "reported_sites", "site_mutations"}
REPORTS = (
    LIGANDS
    | ROLES.keys()
    | SITES
    | {"functional_effects", "ligand_effects", "ligand_profiles", "enzyme_activity"}
)


def check_ligand_deck(deck, keys):
    from .errors import ArgumentError

    if deck is not None and REPORTS.isdisjoint(keys) and "site_effects" not in keys:
        raise ArgumentError(
            "A ligand Deck requires a ligand or activity report property.",
            argument="ligand_deck",
        )
    return digest_ligand_deck(deck)


class EffectReadings:
    """Share a single reading per protein pin for all flags in a query."""

    def __init__(self, deck, *, detach):
        self.deck = digest_ligand_deck(deck)
        if self.deck is not None and detach:
            from .deck import Deck

            self.deck = Deck(
                [c._detached_copy() for c in deck.cards], deepcopy(deck.meta)
            )
        self._ligands = {}
        self._roles = {}
        self._sites = {}
        self._deposits = {}
        self._pdb_inventories = {}

    def pdb_inventory(self, card, pin):
        from .ligand_entry_scope import inventory

        if pin not in self._pdb_inventories:
            self._pdb_inventories[pin] = inventory(card)
        return deepcopy(self._pdb_inventories[pin])

    def sites(self, card, pin, report):
        if pin not in self._sites:
            self._deposits[pin] = {}
            self._sites[pin] = binding_sites.binding_sites(
                card, report, deposits=self._deposits[pin]
            )
        return self._sites[pin]

    def report(self, card, pin, key):
        if pin not in self._ligands:
            self._ligands[pin] = ligand_report(card, self.deck, _pin=pin)
        if key in LIGANDS or key in SITES:
            return self._ligands[pin]
        if key == "functional_effects":
            return functional_effects(card, self.deck, base=self._ligands[pin])
        if pin not in self._roles:
            self._roles[pin] = _role_reading(card, self._ligands[pin])
        return self._roles[pin]


def _mutations(card, pin, cite):
    # Preserve coordinate placement and partial support exactly as for sequence_changes.
    answer = sequence_changes(card, pin, cite=True)
    items = [_change(card, item) for item in _supported_items(answer)]
    disputed = any(
        str(c.get("field")).removesuffix(".value")
        in {"features_positional.natural_variant", "features_positional.mutagenesis"}
        for c in card.quality.get("conflicts", [])
    )
    return replace(
        answer,
        value=items if answer.value is not None else None,
        sources=answer.sources if cite else [],
        status="conflicting" if disputed else answer.status,
        selection_rule=RULE,
    )


def _interface_mutations(card, pin, cite):
    """Read a complete SKEMPI row, keeping its comparator and partner scope."""
    from .interface_mutations import FIELD, _ddg
    from .interface_mutations import RULE as DDG_RULE
    from .ligand_site_scope import reference
    from .quantities import is_quantity_node, to_quantity

    answer = _card_annotation_list(card, pin, cite=True, path=FIELD)
    canonical = reference(card)
    items = _supported_items(answer)
    for item in items:
        positions = {
            m["location"]["start"]
            for m in item.get("mutations", [])
            if m.get("on") == "this_protein" and "location" in m
        }
        item["positions"] = (
            sorted(positions)
            if positions and canonical["status"] == "comparable"
            else None
        )
        item["publication_ref"] = item.pop("reference", None)
        item["reference"] = canonical["sequence_ref"] if item["positions"] else None
        item["effect_scope"] = "complex_binding"
        item["comparison_scope"] = "whole_mutation_set"
        item.update(_ddg(item))
        if "ddg" in item:
            item["ddg_rule"] = DDG_RULE
        for field in ("ddg", "temperature"):
            if field in item:
                item[field] = to_quantity(item[field])
        for field in ("affinity", "kinetics", "thermodynamics"):
            block = item.get(field, {})
            for key, value in block.items():
                if is_quantity_node(value):
                    block[key] = to_quantity(value)
    return replace(
        answer,
        value=items if answer.value is not None else None,
        sources=answer.sources if cite else [],
        selection_rule="protein_interface_mutations@1",
    )


def _participants(card, pin, cite):
    answer = _enzyme_kinetics(card, pin, cite=True)
    items = _supported_items(answer)
    for item in items:
        _link_experiment(card, item)
    return replace(
        answer,
        value=items if answer.value is not None else None,
        sources=answer.sources if cite else [],
        status=_verified_status(items, answer.status),
        selection_rule=PARTICIPANT_RULE,
    )


def _ligand_support(item):
    for field in (
        "sites",
        "engagements",
        "structures",
        "measurements",
        "road_sites",
        "q_biolip_sites",
    ):
        for row in item.get(field, []):
            yield from row["source_assertion_ids"]
    for row in item["annotations"]:
        if row["source_assertion_id"]:
            yield row["source_assertion_id"]


def _site_support(site):
    yield from site["source_assertion_ids"]
    yield from site["reference_assertion_ids"]
    for overlap in site["overlaps"]:
        if ref := overlap["source_assertion_id"]:
            yield ref
    for measurement in site.get("ligand_measurements", []):
        yield from measurement["source_assertion_ids"]


def _citations_for(card, pin, deck, key, rows, report):
    """Keep protein and ligand Card citations on their respective capture pins."""
    protein = {}
    members = defaultdict(dict)
    # A ChEMBL action cites the assay. Its ligand reference can also rely
    # on the chemical identity links supplied by a separate ligand Deck.
    identities = (
        {item["ligand_ref"]: item["identity"] for item in report["items"]}
        if deck is not None and key in ROLES
        else {}
    )
    for index, row in enumerate(rows):
        records = row["binding_sites"] if key == "site_mutations" else [row]
        if key in {"reported_ligands", "functional_effects"}:
            _add_support(protein, dict.fromkeys(_ligand_support(row)), index)
        elif key in {"ligand_effects", "reaction_ligand_links", "ligand_site_links"}:
            refs = (
                [] if key == "ligand_site_links" else list(row["source_assertion_ids"])
            )
            for measurement in row.get("ligand_measurements", ()):
                refs.extend(measurement["source_assertion_ids"])
            for site in row["binding_sites"]:
                refs.extend(_site_support(site))
            _add_support(protein, dict.fromkeys(refs), index)
        elif key in SITES:
            refs = []
            if key == "site_mutations":
                refs.extend(row["source_assertion_ids"])
                refs.extend(row["reference_assertion_ids"])
                refs.extend(s["source_assertion_id"] for s in row["functional_sites"])
            for site in records:
                refs.extend(_site_support(site))
            _add_support(protein, dict.fromkeys(refs), index)
        else:
            _add_support(protein, row["source_assertion_ids"], index)
        for record in records:
            identity = record.get("identity") or identities.get(
                record.get("ligand_ref"), {}
            )
            for basis in identity.get("support", []):
                for link in basis["deck_links"]:
                    _add_support(
                        members[link["member_index"]],
                        link["source_assertion_ids"],
                        index,
                    )
    if key == "functional_effects":
        for field in (
            "sequence_changes",
            "activity_regulation",
            "catalytic_activity",
            "enzyme_kinetics",
            "enzyme_modulators",
            "q_biolip_polymer_sites",
        ):
            for item in report.get(field, []):
                protein.update(dict.fromkeys(item["source_assertion_ids"]))
        for site in report["annotated_sites"]:
            if ref := site["source_assertion_id"]:
                protein[ref] = None
        protein = dict.fromkeys(protein)
    sources = _citations(card.source_assertion_store, protein, pin)
    for index, ids in members.items():
        molecule = deck.cards[index]
        if key == "functional_effects":
            ids = dict.fromkeys(ids)
        else:
            ids = {ref: tuple(dict.fromkeys(indices)) for ref, indices in ids.items()}
        sources.extend(
            _citations(molecule.source_assertion_store, ids, molecule.pinned_ref())
        )
    return sources


def _coverage(report, key):
    rows = report["coverage"]
    if key == "functional_effects":
        return rows
    if key == "ligand_effects":
        return [
            r
            for r in rows
            if r["area"] != "relationships.has_bioactivity" or r["source"] == "ChEMBL"
        ]
    if key in SITES:
        excluded = {"annotations.enzyme_kinetics", "annotations.enzyme_modulators"}
        if key in {"binding_sites", "reported_sites"}:
            excluded.add("relationships.has_bioactivity")
        return [r for r in rows if r["area"] not in excluded]
    if key in ROLES:
        return [
            r
            for r in rows
            if r["area"]
            in {"annotations.enzyme_kinetics", "annotations.enzyme_modulators"}
            or (
                r["source"] == "ChEMBL" and r["area"] == "relationships.has_bioactivity"
            )
        ]
    if key in MEASUREMENTS:
        return [r for r in rows if r["area"] == "relationships.has_bioactivity"]
    return [
        r
        for r in rows
        if r["area"]
        in {
            "relationships.has_bioactivity",
            "features_positional.binding_site",
            "relationships.has_ligand_site",
            "relationships.has_structure (entry details)",
            "relationships.engages",
            "annotations.road_sites",
            "annotations.q_biolip_sites",
        }
    ]


def _state(card, report, key, rows, coverage):
    states = {c["state"] for c in coverage}
    # An explicitly requested response missing from replay is different
    # from an optional provider the caller never selected.
    incomplete = any(
        gap["status"] == "not_queried" for gap in request_gaps(card, coverage)
    )
    if key == "functional_effects":
        states.update(report["status"].values())
    if key in ROLES or key in {"ligand_effects", "ligand_profiles"}:
        states.update(
            report["status"][name] for name in ("enzyme_kinetics", "enzyme_modulators")
        )
    if "conflicting" in states:
        return "conflicting"
    if incomplete and (rows or states & {"known", "not_stated"}):
        return "partial"
    if "partial" in states or ("unavailable" in states and rows):
        return "partial"
    if "unavailable" in states:
        return "unavailable"
    if rows:
        return "known"
    if states & {"not_stated", "known"}:
        return "not_stated"
    return "not_queried" if "not_queried" in states else "unknown_coverage"


def _site_mutations(card, pin, readings, cite):
    changes = _mutations(card, pin, cite)
    report = readings.report(card, pin, "site_mutations")
    if report["ligand_deck_snapshot"] is not None:
        changes = replace(
            changes, binding={"ligand_deck_snapshot": report["ligand_deck_snapshot"]}
        )
    coverage = changes.coverage + _coverage(report, "site_mutations")
    if not changes.value:
        return replace(changes, coverage=coverage, selection_rule=site_mutations.RULE)
    rows = site_mutations.compare(
        card, changes.value, readings.sites(card, pin, report), report
    )
    status = _state(card, report, "site_mutations", rows, coverage)
    if changes.status == "conflicting" or report["canonical_reference"]["reason"] in {
        "conflicting_canonical_inputs",
        "conflicting_canonical_source_values",
        "invalid_or_conflicting_canonical_revision",
    }:
        status = "conflicting"
    elif status == "known" and (
        changes.status != "known"
        or any(row["site_comparison"]["status"] != "computed" for row in rows)
    ):
        status = "partial"
    return PropertyAnswer(
        rows,
        _citations_for(card, pin, readings.deck, "site_mutations", rows, report)
        if cite
        else [],
        status=status,
        coverage=coverage,
        selection_rule=site_mutations.RULE,
        binding=changes.binding,
    )


def read_effect(card, pin, key, *, cite, readings=None):
    if key == "variant_references":
        from .variant_references import read

        return read(card, pin, cite=cite)
    if key == "catalytic_comparisons":
        from .catalytic_comparisons import read

        return read(card, pin, cite=cite)
    if key == "mutation_effects":
        return _mutations(card, pin, cite)
    if key == "kinetic_participants":
        return _participants(card, pin, cite)
    if key == "interface_mutations":
        return _interface_mutations(card, pin, cite)
    readings = readings or EffectReadings(None, detach=False)
    if key == "enzyme_activity":
        from .enzyme_activity import read

        return read(card, pin, readings, cite=cite)
    if key == "ligand_site_links":
        from .ligand_site_links import read

        return read(card, pin, readings, cite=cite)
    if key == "ligand_profiles":
        from .ligand_profiles import read

        return read(card, pin, readings, cite=cite)
    if key == "reaction_ligand_links":
        from .reaction_ligands import read

        return read(card, pin, readings, cite=cite)
    if key == "site_effects":
        from .site_effects import read

        report = readings.report(card, pin, "binding_sites")
        sites = readings.sites(card, pin, report)
        return read(
            card,
            pin,
            sites,
            report,
            readings._deposits[pin],
            deck=readings.deck,
            cite=cite,
        )
    if key == "site_mutations":
        return _site_mutations(card, pin, readings, cite)
    report = readings.report(card, pin, key)
    if key in {"binding_sites", "reported_sites"}:
        rows = readings.sites(card, pin, report)
        if key == "reported_sites":
            rows = binding_sites.reported_sites(card, report, rows)
    elif key == "ligand_effects":
        from .ligand_site_links import link_compound_sites

        sites = readings.sites(card, pin, report)
        rows = ligand_effects.read(card, report, sites)
        linked_roles = link_compound_sites(card, readings.deck, report, sites, rows)
    elif key in ROLES:
        rows = report["by_role"][ROLES[key]]
    elif key in MEASUREMENTS:
        rows = [
            {
                **measurement,
                "ligand_ref": ligand["ligand_ref"],
                "identity": ligand["identity"],
            }
            for ligand in report["items"]
            for measurement in ligand["measurements"]
            if key == "ligand_measurements"
            or measurement["type"] in ENDPOINT_GROUPS["affinity"]
        ]
    else:
        rows = report["items"]
    coverage = _coverage(report, key)
    value = report if key == "functional_effects" else rows
    # Site coverage alone says nothing about the presence of a declaration.
    state_coverage = (
        _coverage(report, "inhibitors")
        if key == "ligand_effects" and not rows
        else coverage
    )
    status = _state(card, report, key, value, state_coverage)
    if (
        key == "ligand_effects"
        and status != "conflicting"
        and (
            ligand_effects.has_unsupported_action(report)
            or any(
                r["site_status"] in {"conflicting_identity", "unverified", "partial"}
                for r in rows
            )
        )
    ):
        status = "partial" if rows else "unavailable"
    if (
        key in {"binding_sites", "reported_sites"}
        and status == "known"
        and any(not row["source_assertion_ids"] for row in rows)
    ):
        status = "partial"
    rule = report["rule"]
    if key == "binding_sites":
        rule = binding_sites.RULE
    elif key == "reported_sites":
        rule = binding_sites.REPORTED_RULE
    elif key == "ligand_effects":
        rule = (
            ligand_effects.PARTICIPANT_RULE
            if "SABIO-RK" in linked_roles
            else ligand_effects.COMPOUND_RULE
            if linked_roles
            else ligand_effects.RULE
        )
    elif key in MEASUREMENTS:
        rule = f"protein_{key}@1"
    elif key in ROLES:
        rule = RULE
    reason = None
    if (
        key == "reported_ligands"
        and not rows
        and any(
            site["kind"] == "binding_site" and site.get("source_assertion_id")
            for site in report["annotated_sites"]
        )
    ):
        # Every accepted annotation identifier would already have a ligand row.
        reason = "binding_annotations_without_ligand_identity"
    elif (
        key == "binding_affinities"
        and not rows
        and any(item["measurements"] for item in report["items"])
    ):
        reason = "no_kd_or_ki_in_retained_measurements"
    return PropertyAnswer(
        value if value or status == "not_stated" else None,
        _citations_for(card, pin, readings.deck, key, rows, report) if cite else [],
        status=status,
        coverage=coverage,
        reason=reason,
        selection_rule=rule,
        binding={"ligand_deck_snapshot": report["ligand_deck_snapshot"]}
        if key == "reported_sites" and report["ligand_deck_snapshot"] is not None
        else None,
    )
