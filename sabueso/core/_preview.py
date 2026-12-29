"""Small, local Python and notebook views over retained Sabueso subjects."""

from html import escape

from .errors import SabuesoError

_MEMBERS = 5


def _text(value, limit=88):
    """Keep one line per item, including for pasted labels and source text."""
    value = str(value)
    line = "".join(c if c.isprintable() else " " for c in value[:limit])
    return " ".join(line.split()) + ("…" if len(value) > limit else "")


def _reference(ref):
    namespace, _, key = ref.partition(":")
    if namespace == "mondo" and key.startswith("MONDO:"):
        return key
    if namespace == "local":
        return "Local entity"
    if namespace == "supplied_fasta":
        return "Supplied FASTA"
    prefix = {
        "pdb": "PDB",
        "uniprot": "UniProt",
        "refseq": "RefSeq",
        "inchikey": "InChIKey",
    }.get(namespace)
    return f"{prefix} {key}" if prefix else ref


def _kind(kind):
    return {"pdb_entry": "PDB entry", "pdb_assembly": "PDB assembly"}.get(
        kind, kind.replace("_", " ").capitalize()
    )


def _value(subject, name):
    """Use only the selected local readers, with their original support checks."""
    from .molecular_properties import PROPERTIES

    answer = PROPERTIES[name].reader(subject, None, cite=False)
    if answer.status == "known":
        return answer.value


def _identity(card):
    from .source_assertion_store import assertion_value

    kind = card.meta.get("entity_type") or "entity"
    ref = (card.id or "").removeprefix(f"sabueso:{kind}:")
    name = None
    if ref.startswith("local:"):
        # Avoid copying every group of every chain to show a local name.
        declarations = [
            assertion_value(item)
            for item in card.source_assertion_store.find_by_field(
                "molecular_entity.declaration"
            )
            if item.get("subject_ref") == ref
        ]
        if len(declarations) == 1:
            name = declarations[0].get("description") or declarations[0].get(
                "component_id"
            )
    elif ref.startswith("supplied_fasta:"):
        name = card.quality.get("supplied_reference", {}).get("record_id")
    elif card.get("names.canonical_name.value"):
        name = _value(card, "name")
    return _kind(kind), _reference(ref), name


def _protein_scope(card):
    from .knowledge_state import _protein_enrichment_row, _protein_enrichments

    # Count retained annotations, including those without a named ligand.
    # Counting sites or mapping them onto a model requires an explicit query.
    annotations = []
    for feature in ("binding_site", "active_site"):
        node = card.get(f"features_positional.{feature}") or {}
        values = node.get("value")
        if isinstance(values, list) and values and node.get("source_assertion_ids"):
            annotations.append(f"{feature.replace('_', ' ')} ({len(values)})")
    if annotations:
        yield "Stored annotations", " · ".join(annotations)

    labels = {
        "relationships.has_ligand_site": "Ligand contacts",
        "relationships.has_bioactivity": "Bioactivity",
    }
    groups = {}
    for area, source, match in _protein_enrichments():
        if area in labels:
            row, _ = _protein_enrichment_row(
                card.quality.get("enrichments") or [], area, source, match
            )
            groups.setdefault((labels[area], row["state"]), []).append(source)
    for (label, state), sources in groups.items():
        yield label, f"{', '.join(sources)} · {state.replace('_', ' ')}"


def _card(card):
    kind, ref, name = _identity(card)
    supplied = (card.id or "").startswith("sabueso:protein:supplied_fasta:")
    rows = []
    if name:
        rows.append(("Record" if supplied else "Name", name))
    action = "card.knowledge_state()"
    if card.get("annotations.organism.value"):
        organism = _value(card, "organism")
        if organism:
            rows.append(("Organism", organism))
    if card.meta.get("entity_type") == "protein":
        flag = "supplied_sequence" if supplied else "canonical_sequence"
        path = "sequence.supplied.value" if supplied else "sequence.primary.value"
        if card.get(path):
            sequence = _value(card, flag)
            if sequence:
                rows.append(
                    (
                        "Supplied sequence" if supplied else "Canonical sequence",
                        f"{len(sequence)} aa",
                    )
                )
                action = f"card.get({flag}=True)"
        if (card.id or "").startswith("sabueso:protein:uniprot:"):
            rows.extend(_protein_scope(card))
    elif card.meta.get("entity_type") == "small_molecule":
        if card.get("properties.physchem.formula.value"):
            formula = _value(card, "molecular_formula")
            if formula:
                rows.append(("Formula", formula))
                action = "card.get(molecular_formula=True)"
    if card.quality.get("conflicts"):
        rows.append(("Conflicts", len(card.quality["conflicts"])))
        action = "card.knowledge_state()"
    rows.append(("Source assertions", len(card.source_assertion_store.store)))
    return ("Card", kind, ref), rows, (action, "card.list_properties()")


def _deck(deck):
    from .card import Card

    cards = deck._cards
    inventory = deck.meta.get("entity_inventory") or {}
    context = ""
    if inventory.get("entry_id"):
        context = f"PDB {inventory['entry_id']} · deposited"
    elif inventory.get("input") == "molsys":
        context = "Molecular system"
    positions = inventory.get("member_occurrences", [])
    rows = []
    if inventory.get("status") and inventory["status"] != "complete":
        rows.append(("Inventory", inventory["status"]))
    for index, card in enumerate(cards[:_MEMBERS]):
        if not isinstance(card, Card):
            rows.append((f"[{index}]", type(card).__name__))
            continue
        kind, ref, name = _identity(card)
        parts = [ref, name]
        position = positions[index] if index < len(positions) else None
        if position is not None:
            row = inventory["rows"][position]
            if "molecule_instances" in row:
                count = len(row["molecule_instances"])
                parts.append(f"{count} molecule{'s' if count != 1 else ''}")
            elif row.get("kind") == "polymer" and row.get("instances"):
                count = len(row["instances"])
                parts.append(f"{count} deposited chain{'s' if count != 1 else ''}")
            status = row.get("resolution", {}).get("status")
            if status and status not in ("resolved", "local"):
                parts.append(status)
        rows.append(
            (f"[{index}] {kind}", " · ".join(_text(v, 48) for v in parts if v) or "—")
        )
    if len(cards) > _MEMBERS:
        rows.append(("More Cards", len(cards) - _MEMBERS))
    actions = ["deck.cards[0]"] if cards else []
    if (deck.meta.get("origin_tile_ref") or inventory.get("origin")) in deck.meta.get(
        "tiles", {}
    ):
        actions.append("deck.tile()")
    actions.append("deck.list_properties()")
    return (
        ("Deck", context, f"{len(cards)} Card{'s' if len(cards) != 1 else ''}"),
        rows,
        actions,
    )


def _tile(tile):
    from .molecular_properties import property_names

    doc = tile._document
    rows = []
    if tile.kind == "pdb_entry":
        methods = _value(tile, "experimental_methods")
        if methods:
            rows.append(("Method", ", ".join(methods)))
    elif tile.kind in ("disease", "publication", "clinical_study", "assay"):
        key = {"disease": "name", "assay": "assay_organism"}.get(tile.kind, "title")
        value = _value(tile, key)
        if value:
            rows.append((_kind(key), value))
    rows.append(
        (
            "Source assertions",
            len(doc["source_assertions"])
            + len(doc.get("additional_source_assertions", [])),
        )
    )
    rows.append(("Relationships", len(doc["relationships"])))
    names = property_names("tiles", tile.kind)
    actions = (f"tile.get({names[0]}=True)", "tile.list_properties()")
    ref = (
        tile.subject_ref.removeprefix("pdb:")
        if tile.kind == "pdb_entry"
        else _reference(tile.subject_ref)
    )
    return ("Tile", _kind(tile.kind), ref), rows, actions


def _catalogue(subject):
    """List type capabilities separately from the current capture's values."""
    from .card import Card
    from .molecular_properties import PROPERTIES, property_names
    from .tile import Tile

    if isinstance(subject, Card):
        kind = subject.meta.get("entity_type")
        names = property_names("cards", kind) if kind else ()
        variable = "card"
    elif isinstance(subject, Tile):
        names = property_names("tiles", subject.kind)
        variable = "tile"
    else:
        return ""
    if not names:
        return ""
    entries = "".join(
        f'<li style="margin-bottom:.75em"><code>{escape(name)}</code><br>'
        f"{escape(PROPERTIES[name].description)}</li>"
        for name in sorted(names)
    )
    return (
        '<details style="margin-top:.6em">'
        f'<summary style="cursor:pointer">Browse properties for this type ({len(names)})</summary>'
        "<p>Values depend on the records and inputs available. Check requirements with "
        f'<code>{variable}.describe_property("{escape(names[0])}")</code>.</p>'
        '<ul style="list-style:none;padding:0;max-height:20em;overflow:auto" tabindex="0">'
        f"{entries}</ul></details>"
    )


def render(subject, *, html=False):
    """Render the same bounded reading in both formats, even inside a debugger."""
    from .card import Card
    from .deck import Deck

    try:
        build = (
            _card
            if isinstance(subject, Card)
            else _deck
            if isinstance(subject, Deck)
            else _tile
        )
        labels, items, actions = build(subject)
        title = " · ".join(_text(label) for label in labels if label)
        rows = [(_text(label), _text(value, 150)) for label, value in items]
        catalogue = _catalogue(subject) if html else ""
    except (AttributeError, IndexError, KeyError, TypeError, ValueError, SabuesoError):
        title, rows, actions = f"{type(subject).__name__} · Preview unavailable", [], []
        catalogue = ""
    if not html:
        width = max((len(key) for key, _ in rows), default=0)
        lines = [title, *(f"  {key:<{width}}  {value}" for key, value in rows)]
        if actions:
            lines.append("  " + "    ".join(actions))
        return "\n".join(lines)
    body = "".join(
        f'<tr><th scope="row" style="text-align:left">{escape(key)}</th>'
        f'<td style="text-align:left">{escape(value)}</td></tr>'
        for key, value in rows
    )
    hints = " ".join(f"<code>{escape(action)}</code>" for action in actions)
    return (
        '<div style="border-left:3px solid #358782;padding:.3em 1em;overflow-wrap:anywhere">'
        f"<strong>{escape(title)}</strong>"
        + (
            f'<table style="font-size:inherit;margin:.5em 0"><tbody>{body}</tbody></table>'
            if body
            else ""
        )
        + f'<div style="display:flex;flex-wrap:wrap;gap:.6em">{hints}</div>{catalogue}</div>'
    )
