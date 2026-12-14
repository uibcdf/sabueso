"""Follow a saved UniProt assertion to its exact entry version using public fixtures."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import sabueso as sab
from sabueso.core.card import Card
from sabueso.tools.db import uniprot


def walkthrough(fixtures, directory):
    store = sab.KnowledgeStore(directory / "history.sqlite")
    for schema in ("0.3.0", "0.3.9"):
        path = fixtures / "frozen_cards" / f"schema_{schema}__P52270.json"
        card = Card.from_dict(json.loads(path.read_bytes()))
        store.save(card)
    change = store.compare_property(card.id, "canonical_sequence")
    assert change["before"]["sources"][0]["version"] is None
    source = change["after"]["sources"][0]
    saved = store.source_assertion(source["source_assertion_ref"])
    assert source["source"] == "UniProt" and source["version"] is not None

    client = uniprot.FixtureUniProtClient(fixtures)
    entry = uniprot.explore_entry(
        source["record"], entry_version=source["version"], client=client
    )
    sequence = uniprot.get_canonical_sequence(entry)
    assert sequence["source_assertion"]["id"] == saved["id"]
    assert sequence["record"]["value"] == saved["asserted_value"]
    print("Saved entry version", entry.section("entry_version"))
    print("Sequence version", entry.section("sequence_version"))

    # Version 119 is an independent choice. The first Card has no version to follow.
    other = uniprot.explore_entry("P52270", entry_version=119, client=client)
    assert other.section("sequence") == entry.section("sequence")
    rows = []
    for capture in (other, entry):
        (row,) = [r for r in capture.section("pdb_references") if r["id"] == "3Q37"]
        print(
            capture.section("entry_date"), capture.original["version"], row["original"]
        )
        rows.append(row)
    return rows


def by_date(fixtures):
    """Check the day on which the UniProt annotation of 3Q37 changed."""
    client = uniprot.FixtureUniProtClient(fixtures)
    reports = []
    for day in ("2026-09-01", "2026-09-02"):
        result = uniprot.get_entry_as_of("P52270", day, client=client)
        assert result["file_status"] == "verified"
        entry = uniprot.UniProtResult(result["entry"])
        (ref,) = [row for row in entry.section("pdb_references") if row["id"] == "3Q37"]
        print(day, result["revision"]["version"], ref["original"])
        reports.append(result)
    return reports


def compare(fixtures):
    """Compare the literal PDB chain annotation and the sequence independently."""
    dates = {
        "before": "2026-09-01",
        "after": "2026-09-02",
        "client": uniprot.FixtureUniProtClient(fixtures),
    }
    chains = uniprot.compare_annotation("P52270", "pdb_chains", pdb_id="3Q37", **dates)
    sequence = uniprot.compare_annotation("P52270", "canonical_sequence", **dates)
    assert chains["value_changed"] is True
    assert sequence["value_changed"] is False
    for side in ("before", "after"):
        (statement,) = chains[side]["source_assertions"]
        print(statement["source"]["version"], statement["source_metadata"]["original"])
    return chains, sequence


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        walkthrough(Path("temp_data"), Path(folder))
        by_date(Path("temp_data"))
        compare(Path("temp_data"))
