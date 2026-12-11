"""Refresh the queryable property table in the user guide."""

import argparse
from pathlib import Path

from sabueso import list_properties
from sabueso.core.molecular_properties import PROPERTIES

PAGE = Path(__file__).resolve().parents[1] / "docs/content/user/decks.md"
START = "<!-- BEGIN GENERATED PROPERTY CENSUS -->"
END = "<!-- END GENERATED PROPERTY CENSUS -->"


def render_page(page):
    """Replace the generated section while preserving the surrounding guide."""
    before, rest = page.split(f"{START}\n", 1)
    _, after = rest.split(END, 1)
    lines = ["\n"]
    for category, types in list_properties().items():
        label = "Card" if category == "cards" else "Tile"
        for kind, names in types.items():
            lines.append(f"#### `{kind}` {label}s\n\n")
            if label == "Card":
                direct = list_properties(direct=True, card_type=kind)
                flags = ", ".join(f"`{name}`" for name in direct)
                lines.append(f"Available through `sab.get` — {flags or 'none'}.\n\n")
            if names:
                lines.append(
                    "| Property | Default value per subject | Alias | Shortcut |\n"
                    "| --- | --- | --- | --- |\n"
                )
                for name in names:
                    definition = PROPERTIES[name]
                    aliases = ", ".join(f"`{alias}`" for alias in definition.aliases)
                    shortcut = (
                        f"tile.get({name}=True)"
                        if label == "Tile"
                        else definition.shortcut
                    )
                    shortcut = f"`{shortcut}`" if shortcut else ""
                    lines.append(
                        f"| `{name}` | {definition.description} | {aliases}"
                        f" | {shortcut} |\n"
                    )
            else:
                lines.append("The census for this type is empty.\n")
            lines.append("\n")
    return f"{before}{START}\n{''.join(lines)}{END}{after}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write", action="store_true")
    action.add_argument("--check", action="store_true")
    args = parser.parse_args()
    current = PAGE.read_text(encoding="utf-8")
    rendered = render_page(current)
    if args.write:
        PAGE.write_text(rendered, encoding="utf-8")
    elif rendered != current:
        parser.exit(1, "Run python -m tools.property_census --write.\n")


if __name__ == "__main__":
    main()
