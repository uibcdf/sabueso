"""Read two archived TcTIM Cards without contacting a provider."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import sabueso as sab
from sabueso.core.card import Card


def walkthrough(fixtures, directory):
    store = sab.KnowledgeStore(directory / "history.sqlite")
    # The order below describes local saves of public fixtures.
    for schema in ("0.3.0", "0.3.9"):
        path = fixtures / "frozen_cards" / f"schema_{schema}__P52270.json"
        card = Card.from_dict(json.loads(path.read_bytes()))
        store.save(card, note=path.name)

    sequence = store.compare_property(card.id, "canonical_sequence")
    print("Sequence changed", sequence["value_changed"])
    print("Supporting assertions changed", sequence["assertions_changed"])
    for side in ("before", "after"):
        reading = sequence[side]
        source = reading["sources"][0]
        original = store.source_assertion(source["source_assertion_ref"])
        assert original["asserted_value"] == reading["value"]
        version = source["version"] or "unrecorded"
        print(
            f"{side} (save {reading['revision']}) | {source['source']} {source['record']} "
            f"entry version {version} | sequence version {source['sequence_version']} "
            f"| {len(reading['value'])} residues"
        )

    assemblies = store.compare_property(card.id, "biological_assemblies")
    print("Assembly coverage changed", assemblies["coverage_changed"])
    print("Assembly value changed", assemblies["value_changed"], assemblies["reason"])
    for side in ("before", "after"):
        reading = assemblies[side]
        gaps = [
            row["subject"] for row in reading["coverage"] if row["status"] != "known"
        ]
        print(side, reading["status"], "unresolved entries", gaps)
    return sequence, assemblies


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        walkthrough(Path("temp_data"), Path(folder))
