"""Replay the human transthyretin comparison from a Sabueso retrieval archive."""

import argparse
from collections import Counter
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

import sabueso as sab

LIGAND = "pdb.ligand:3MI"


def capture():
    """Use the same source requests as the P02766 archive, including tested salts."""
    card = sab.get_card(
        "P02766", structures=["3TCT"], ligand_sites=True, chembl={}, bindingdb={}
    )
    refs = {r["object_ref"] for r in card.relationships("has_ligand_site")}
    for rel in card.relationships("has_bioactivity"):
        refs.add(rel["object_ref"])
        if parent := rel["qualifiers"].get("parent_molecule"):
            refs.add(parent)
    deck = sab.ligand_deck(card, structure_ligands="all", ligand_refs=sorted(refs))
    return card, deck


def review(card, deck):
    profiles = card.get(ligand_profiles=True, ligand_deck=deck, output="both")
    assays = sab.ligand_profile_table(profiles, category="assay")
    print("Direct assay rows", dict(Counter(r["source"] for r in assays)))
    print("Excluded by target scope", len(card.bioactivities()["excluded"]))
    anchored = [r for r in assays if r["identity_status"] == "anchored"]
    print("Distinct tested identities", len({r["anchors"] for r in anchored}))
    print("With site", len({r["anchors"] for r in anchored if r["site"] == "linked"}))
    print("Site status by assay row", dict(Counter(r["site"] for r in assays)))
    for endpoint in ("Kd", "Ki", "IC50", "EC50"):
        rows = [r for r in assays if r["endpoint"] == endpoint]
        exact = [
            r
            for r in rows
            if r["identity_status"] == "anchored"
            and r["relation"] == "="
            and r["value"] is not None
            and r["upper_value"] is None
        ]
        keys = {r["anchors"] for r in exact}
        linked = {r["anchors"] for r in exact if r["site"] == "linked"}
        print(
            endpoint,
            len(rows),
            "rows,",
            len(keys),
            "exact forms,",
            len(linked),
            "with site",
        )

    kd = sab.ligand_profile_table(
        profiles, ligand_ref=LIGAND, category="assay", endpoint="Kd"
    )
    print(kd)
    if not kd:
        raise ValueError("The capture did not resolve any Kd observations for 3MI.")
    context = kd.explain()["assay_context"]
    print(
        "PMIDs", context["supported_pmids"], "Variant labels", context["variant_labels"]
    )
    print(
        "Shared values", dict(Counter(g["identity"] for g in context["shared_values"]))
    )
    for row in kd:
        if row["assay_variant"] or row["pubmed"] in {"27020050", "32124607"}:
            print(
                row["pubmed"], row["source"], row["value"], row["assay_variant"] or "-"
            )
            print(" ", row["assay_description"] or "No assay description supplied")

    # An aggregate can include contacts from other deposits. Read instances separately.
    sites = card.get(reported_sites=True, output="both")
    for row in sab.site_table(sites, ligand_ref=LIGAND):
        site = sites.value[row["site_index"]]
        print(row["source"], row["kind"], row["residue_labels"], row["structures"])
        if site["kind"] == "aggregate":
            print(
                "Recorded in 3TCT",
                [
                    (res["start"], res["end"], obs["chains"])
                    for res in site["recorded_residues"]
                    for obs in res["observed_in"]
                    if obs["structure"] == "pdb:3TCT"
                ],
            )
        elif site["kind"] == "instance":
            print("Ligand instance", site["ligand"]["asym_id"], site["contact_status"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Path to the recorded ttr.sqlite")
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        path = Path(directory)
        archive = sab.RetrievalArchive(copyfile(args.archive, path / "ttr.sqlite"))
        with archive.replaying():
            card, deck = capture()
        store = sab.KnowledgeStore(path / "reading.sqlite")
        reopened = store.load(store.save(card))
        ligands = store.load_deck(store.save_deck(deck, "ligands"))
        if (
            card.pinned_ref() != reopened.pinned_ref()
            or deck.snapshot_id() != ligands.snapshot_id()
        ):
            raise ValueError("The protein or ligand collection changed on reopening.")
        review(reopened, ligands)


if __name__ == "__main__":
    main()
