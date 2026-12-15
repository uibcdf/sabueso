"""Property projections of captured protein effects with item-level support."""

from collections import defaultdict
from copy import deepcopy
from dataclasses import replace

from sabueso._private.argdigest.argument.ligand_deck import digest_ligand_deck

from . import binding_sites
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
from .ligand_report import ligand_report
from .molecular_properties import (
    PropertyAnswer,
    _add_support,
    _card_annotation_list,
    _citations,
    _enzyme_kinetics,
    sequence_changes,
)

ROLES = {"inhibitors": "inhibitor", "activators": "activator"}
MEASUREMENTS = {"binding_affinities", "ligand_measurements"}
LIGANDS = MEASUREMENTS | {"reported_ligands"}
REPORTS = LIGANDS | ROLES.keys() | {"functional_effects", "binding_sites"}


def check_ligand_deck(deck, keys):
    from .errors import ArgumentError

    if deck is not None and REPORTS.isdisjoint(keys):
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

    def report(self, card, pin, key):
        if pin not in self._ligands:
            self._ligands[pin] = ligand_report(card, self.deck)
        if key in LIGANDS or key == "binding_sites":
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
        if key in {"reported_ligands", "functional_effects"}:
            _add_support(protein, dict.fromkeys(_ligand_support(row)), index)
        elif key == "binding_sites":
            refs = dict.fromkeys(row["source_assertion_ids"])
            refs.update(dict.fromkeys(row["reference_assertion_ids"]))
            for overlap in row["overlaps"]:
                if ref := overlap["source_assertion_id"]:
                    refs[ref] = None
            for measurement in row["ligand_measurements"]:
                refs.update(dict.fromkeys(measurement["source_assertion_ids"]))
            _add_support(protein, refs, index)
        else:
            _add_support(protein, row["source_assertion_ids"], index)
        identity = row.get("identity") or identities.get(row.get("ligand_ref"), {})
        for basis in identity.get("support", []):
            for link in basis["deck_links"]:
                _add_support(
                    members[link["member_index"]], link["source_assertion_ids"], index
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
    if key == "binding_sites":
        return [
            r
            for r in rows
            if r["area"]
            not in {
                "relationships.has_bioactivity",
                "annotations.enzyme_kinetics",
                "annotations.enzyme_modulators",
            }
        ]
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
    missed = {
        r["source"]
        for r in card.quality.get("enrichments", [])
        if r.get("status") == "not_queried" and r.get("source")
    }
    incomplete = any(
        c["state"] == "not_queried" and c["source"] in missed for c in coverage
    )
    if key == "functional_effects":
        states.update(report["status"].values())
    if key in ROLES:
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


def read_effect(card, pin, key, *, cite, readings=None):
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
    report = readings.report(card, pin, key)
    if key == "binding_sites":
        rows = binding_sites.binding_sites(card, report)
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
            if key == "ligand_measurements" or measurement["type"] in {"Kd", "Ki"}
        ]
    else:
        rows = report["items"]
    coverage = _coverage(report, key)
    value = report if key == "functional_effects" else rows
    status = _state(card, report, key, value, coverage)
    if (
        key == "binding_sites"
        and status == "known"
        and any(not row["source_assertion_ids"] for row in rows)
    ):
        status = "partial"
    rule = report["rule"]
    if key == "binding_sites":
        rule = binding_sites.RULE
    elif key in MEASUREMENTS:
        rule = f"protein_{key}@1"
    elif key in ROLES:
        rule = RULE
    return PropertyAnswer(
        value if value or status == "not_stated" else None,
        _citations_for(card, pin, readings.deck, key, rows, report) if cite else [],
        status=status,
        coverage=coverage,
        selection_rule=rule,
    )
