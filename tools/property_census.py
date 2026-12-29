"""Refresh the queryable property table in the user guide."""

import argparse
from pathlib import Path

from sabueso import describe_property, list_properties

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
            if names:
                scope = {"card_type" if label == "Card" else "tile_type": kind}
                if label == "Card":
                    lines.append(
                        "| Property | Default value per subject | Direct sources | Enrichment by flag | Shortcut |\n"
                        "| --- | --- | --- | --- | --- |\n"
                    )
                else:
                    lines.append(
                        "| Property | Default value per subject | Sources |\n| --- | --- | --- |\n"
                    )
                for name in names:
                    info = describe_property(name, **scope)
                    flags = ", ".join(f"`{key}`" for key in (name, *info["aliases"]))
                    row = [flags, info["description"]]
                    if label == "Card":
                        added = ", ".join(info["enrichment_sources"])
                        if info["enrichment"] and not added:
                            added = "Core"
                        if info["client"]:
                            options = info.get("client_options", [info["client"]])
                            added = "Supply " + " or ".join(
                                f"`{option}`" for option in options
                            )
                        row.extend(
                            [
                                ", ".join(info["direct_sources"]) or "—",
                                added or "—",
                                f"`{info['shortcut']}`" if info["shortcut"] else "",
                            ]
                        )
                    else:
                        row.append(", ".join(info["sources"]))
                    lines.append("| " + " | ".join(row) + " |\n")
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
