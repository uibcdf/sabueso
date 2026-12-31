"""Select one tested chemical form without transferring a parent's observations."""

from dataclasses import replace

from sabueso._private.argdigest.argument.ligand import digest_ligand
from sabueso._private.argdigest.argument.ligand_deck import digest_ligand_deck

from .deck import Deck
from .errors import ArgumentError
from .ligand_observations import _identity_index, _site_record
from .ligand_report import _identity_links

PROPERTIES = {
    "ligand_profiles",
    "ligand_measurements",
    "binding_affinities",
    "ligand_site_links",
    "binding_sites",
    "reported_sites",
    "enzyme_activity",
    "ligand_effects",
    "inhibitors",
    "activators",
    "reported_ligands",
}


def check(keys, ligand):
    if ligand is not None and (not keys or not set(keys) <= PROPERTIES):
        raise ArgumentError(
            argument="ligand",
            reason="select only ligand, binding site or enzyme activity properties",
        )


def prepare(ligand, deck):
    """A Card adds its own verified records. Never use a name or a parent ID."""
    ligand = digest_ligand(ligand)
    if ligand is None or isinstance(ligand, str):
        return ligand, deck
    single = Deck([ligand])
    if not _identity_links(single, include_bindingdb=True):
        raise ArgumentError(
            argument="ligand", reason="the Card needs a supported chemical identity"
        )
    if deck is None:
        deck = single
    elif not any(
        c.pinned_ref() == ligand.pinned_ref() for c in digest_ligand_deck(deck).cards
    ):
        raise ArgumentError(
            argument="ligand",
            reason="use the actual member of the supplied ligand Deck",
        )
    return ligand.id.removeprefix("sabueso:small_molecule:"), deck


def _records(key, row):
    if key in {"binding_sites", "reported_sites"}:
        return [row.get("site_ligand_ref") or _site_record(row)]
    if key in {"ligand_profiles", "reported_ligands"}:
        return row["records"]
    return [row.get("molecule_ref") or row.get("ligand_ref")]


def remap(sources, indices):
    """Keep support on the returned axis, including non-item coverage citations."""
    positions = {original: i for i, original in enumerate(indices)}
    for source in sources:
        if not source.item_indices:
            yield source
        elif selected := tuple(
            positions[i] for i in source.item_indices if i in positions
        ):
            yield replace(source, item_indices=selected)


class LigandSelection:
    def __init__(self, card, deck, ligand):
        self.ligand = ligand
        links, anchors = _identity_index(card, deck)
        self.conflicts = {r for r in links if len(anchors[r]) > 1}
        self.deck_pin = deck.snapshot_id() if deck is not None else None
        target = {ligand} if ligand.startswith("inchikey:") else anchors[ligand]
        self.records = {ligand}
        if len(target) == 1:
            self.records.update(r for r in links if anchors[r].intersection(target))
        self.anchor = next(iter(target)) if len(target) == 1 else None
        self.support = {r: links[r] for r in sorted(self.records) if r in links}

    def select(self, key, answer):
        rows = answer.value or []
        indices = []
        excluded = []
        for i, row in enumerate(rows):
            records = _records(key, row)
            if not self.records.intersection(records):
                continue
            if self.conflicts.intersection(records) or (
                (row.get("identity") or {}).get("status") == "conflicting"
            ):
                excluded.append(i)
            else:
                indices.append(i)
        scope = {
            "rule": "tested_ligand_selection@1",
            "requested": self.ligand,
            "anchor": self.anchor,
            "ligand_deck_snapshot": self.deck_pin,
            "identity_support": self.support,
            "input_status": answer.status,
            "input_reason": answer.reason,
            "records": sorted(self.records),
            "input_count": len(rows),
            "selected_indices": indices,
            "conflicting_indices": excluded,
        }
        status, reason = answer.status, answer.reason
        if excluded:
            status, reason = (
                ("partial" if indices else "conflicting"),
                "conflicting_ligand_identity",
            )
        elif rows and not indices:
            reason = "no_matching_ligand_in_capture"
            if status == "known":
                status = "not_stated"
        return replace(
            answer,
            value=[rows[i] for i in indices] if answer.value is not None else None,
            sources=list(remap(answer.sources, indices)),
            binding={**(answer.binding or {}), "ligand_selection": scope},
            status=status,
            reason=reason,
        )
