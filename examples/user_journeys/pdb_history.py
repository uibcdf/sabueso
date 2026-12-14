"""Read UniProt and PDB revision histories independently, entirely from fixtures."""

from pathlib import Path

from sabueso.tools import history
from sabueso.tools.db import rcsb, uniprot


def walkthrough(fixtures):
    proteins = uniprot.FixtureUniProtClient(fixtures)
    annotations = []
    for version in (119, 120):
        entry = uniprot.explore_entry("P52270", entry_version=version, client=proteins)
        (row,) = [
            item for item in entry.section("pdb_references") if item["id"] == "3Q37"
        ]
        print("UniProt", version, entry.section("entry_date"), row["original"])
        annotations.append(row["original"])

    # Select the deposit separately. A UniProt entry number cannot select a PDB revision.
    pdb = rcsb.get_entry_version(
        "pdb_id:3Q37",
        "1.3",
        client=rcsb.FixtureRCSBClient(fixtures),
        expected_sha256="d549515401f2605176f01c0600da500099da925eacedcca4fdda93f3a17ae9df",
    )
    print("PDB 3Q37", pdb["history"][-1])
    for row in pdb["record"]["struct_ref_seq"]:
        print(
            "Deposited reference",
            row["pdbx_strand_id"],
            row["pdbx_db_accession"],
            row["db_align_beg"],
            row["db_align_end"],
        )
    return annotations, pdb


def compare(fixtures):
    """Check the 4HHB reference ranges across the release of revision 2.0."""
    report = rcsb.compare_annotation(
        "4HHB",
        "reference_segments",
        accession="P69905",
        before="2020-06-16",
        after="2020-06-17",
        history_revision="2.0",
        client=rcsb.FixtureRCSBClient(fixtures),
    )
    assert report["value_changed"] is True
    for side in ("before", "after"):
        reading = report[side]
        for row in reading["value"]:
            print(
                reading["revision"]["version"],
                row["pdbx_strand_id"],
                "entity",
                row["seq_align_beg"],
                row["seq_align_end"],
                "reference",
                row["db_align_beg"],
                row["db_align_end"],
            )
    return report


def compare_both(fixtures):
    """Which source can document a change between these dates?"""
    report = history.compare_reference(
        "P52270",
        "3Q37",
        before="2026-09-01",
        after="2026-09-02",
        history_revision="1.3",
        uniprot_client=uniprot.FixtureUniProtClient(fixtures),
        rcsb_client=rcsb.FixtureRCSBClient(fixtures),
    )
    for source in ("uniprot", "pdb"):
        result = report[source]
        print(source, result["value_changed"], result["reason"])
    return report


if __name__ == "__main__":
    walkthrough(Path("temp_data"))
    compare(Path("temp_data"))
    compare_both(Path("temp_data"))
