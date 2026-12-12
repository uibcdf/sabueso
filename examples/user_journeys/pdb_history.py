"""Read UniProt and PDB revision histories independently, entirely from fixtures."""

from pathlib import Path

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


if __name__ == "__main__":
    walkthrough(Path("temp_data"))
