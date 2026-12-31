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


def focused(card, archive):
    """Use the retained source-31 lookup, which explicitly identifies all three records."""
    with archive.replaying():
        result = sab.ligand_deck(
            card, structure_ligands=None, ligand_refs="bindingdb:50197883"
        )
    (molecule,) = result.cards
    refs = {r["subject_ref"] for r in molecule.relationships("same_as")}
    if not {LIGAND, "chembl:CHEMBL2103837", "bindingdb:50197883"} <= refs:
        raise ValueError("The captured UniChem record lacks a required identifier.")
    return result


def verify_focused(card, full, selected):
    """Compare the scientific rows while preserving each Deck's own provenance."""
    options = dict(ligand_ref=LIGAND, category="assay", endpoint="Kd")
    baseline = card.ligand_profile_table(ligand_deck=full, **options)
    reading = card.get(ligand_profiles=True, ligand_deck=selected, output="both")
    rows = sab.ligand_profile_table(reading, **options)
    if len(rows) != 30 or len(baseline) != len(rows):
        raise ValueError("Expected 30 Kd records across both providers.")
    # The selected reading has its own membership, coverage and profile indices.
    context = {
        "profile_index",
        "ligand_deck_snapshot",
        "reading_status",
        "reading_reason",
        "identity_assertion_ids",
    }
    for expected, actual in zip(baseline, rows, strict=True):
        # A single UniChem lookup supports all three identifiers. The full
        # Deck also supplies independent ChEMBL and CCD identity statements.
        support = set(actual["identity_assertion_ids"].split("; "))
        if not actual["identity_assertion_ids"] or not support <= set(
            expected["identity_assertion_ids"].split("; ")
        ):
            raise ValueError("The identity support was not retained in the full Deck.")
        if any(expected[k] != actual[k] for k in expected.keys() - context):
            raise ValueError(f"Different assay context for {actual['relationship_id']}")
        if not actual["activity_assertion_id"] or not actual["source_assertion_ids"]:
            raise ValueError("The focused reading lost source support.")
    if baseline.explain()["assay_context"] != rows.explain()["assay_context"]:
        raise ValueError("Different assay comparison.")
    # For an exact local reading, keep the complete original Card.
    anchor = rows[0]["anchors"]
    retained = full.filter(lambda c: c.id == f"sabueso:small_molecule:{anchor}")
    (molecule,) = retained.cards
    if molecule.pinned_ref() != next(
        c.pinned_ref() for c in full.cards if c.id == molecule.id
    ):
        raise ValueError("The retained molecular Card changed.")
    local = card.ligand_profile_table(ligand_deck=retained, **options)
    if len(local) != len(baseline) or any(
        a["identity_assertion_ids"] != b["identity_assertion_ids"]
        or any(a[k] != b[k] for k in a.keys() - context)
        for a, b in zip(baseline, local, strict=True)
    ):
        raise ValueError("The retained Card failed to reproduce the original evidence.")
    return rows


def verify_readouts(card, deck):
    """Match source numbers and interpretation by relationship, including raw units."""
    tested = card.ligand_table(ligand_deck=deck)
    profiles = card.ligand_profile_table(ligand_deck=deck, category="assay")
    by_id = {r["relationship_id"]: r for r in profiles}
    if len(by_id) != len(profiles) or len(tested) != len(by_id):
        raise ValueError("The assay tables disagree on membership.")
    counts = Counter()
    for row in tested:
        other = by_id.pop(row["relationship_id"])
        for key in (
            "source_readout",
            "reported_value",
            "reported_unit",
            "result_status",
            "source_assertion_ids",
            "pubmed",
            "activity_assertion_id",
        ):
            if row[key] != other[key]:
                raise ValueError(f"Different {key} for {row['relationship_id']}")
        if row["result_status"] == "unsupported_unit":
            if row["normalized"] is not None or other["value"] is not None:
                raise ValueError("An unconverted assay acquired a normalized value.")
            counts[row["type"], row["reported_unit"]] += 1
            fact = card.source_assertion_store.get(row["activity_assertion_id"])
            raw = fact["asserted_value"]["activity"]
            if (
                float(raw["standard_value"]) != row["reported_value"]
                or raw.get("standard_units") != row["reported_unit"]
            ):
                raise ValueError("The reported number differs from the source.")
    return counts


def verify_instances(store, pin):
    """A source assertion plus a component and asym ID locates one contact set."""
    card = store.load(pin)
    rows = card.site_table(ligand_ref=LIGAND)
    sites = card.get(reported_sites=True, output="both")
    instances = [r for r in rows if r["kind"] == "instance"]
    if {r["asym_id"] for r in instances} != {"C", "D"} or len(instances) != 2:
        raise ValueError("Expected two separate deposited instances.")
    for row in instances:
        fact = store.source_assertion(row["source_ref"])
        if fact["source"]["record_id"] != "3TCT":
            raise ValueError("Unexpected instance source.")
        site = sites.value[row["site_index"]]
        if site["ligand"]["asym_id"] != row["asym_id"] or not site["residues"]:
            raise ValueError("The instance locator did not recover the contacts.")
        print("3TCT", row["asym_id"], site["positions"], row["source_ref"])
    return instances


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
    print(kd.review_assays(pubmed=27020050))
    print(kd.review_assays(pubmed=32124607))
    for row in kd.review_assays():
        if row["assay_variant"]:
            print(row["pubmed"], row["value"], row["assay_variant"])
            print(" ", row["assay_description"])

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
        pin = store.save(card)
        reopened = store.load(pin)
        ligands = store.load_deck(store.save_deck(deck, "ligands"))
        if (
            card.pinned_ref() != reopened.pinned_ref()
            or deck.snapshot_id() != ligands.snapshot_id()
        ):
            raise ValueError("The protein or ligand collection changed on reopening.")
        review(reopened, ligands)
        verify_instances(store, pin)
        print("Unconverted source readings", verify_readouts(reopened, ligands))
        selected = focused(reopened, archive)
        print("Focused Kd rows", len(verify_focused(reopened, ligands, selected)))


if __name__ == "__main__":
    main()
