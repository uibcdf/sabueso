"""Complete chemical support for a pair of public TIM readings without network access."""

import json
import socket
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import sabueso as sab
from sabueso.core.deck import Deck
from sabueso.tools.db import brenda, chembl, pdb_ccd, unichem

from .tim_comparison import comparison_inputs


def complete(reading, fixtures, clients):
    # Enzyme compounds are separate from tested forms and site components.
    enzyme = reading.plan_ligand_deck(ligand_scope="enzyme")
    compounds = reading.enrich_ligand_deck(
        plan=enzyme, brenda_client=brenda.FixtureBrendaClient(fixtures)
    )
    first = reading.with_ligand_deck(compounds)
    assert first.plan_ligand_deck(ligand_scope="enzyme")["counts"] == {
        "anchored": 1,
        "unanchored": 3,
    }

    plan = first.plan_ligand_deck()
    assert plan["counts"] == {"anchored": 3, "pending": 306}
    print("Requested records", plan["records_by_source"], flush=True)
    support = first.enrich_ligand_deck(plan=plan, **clients)
    second = first.with_ligand_deck(support)
    pending = second.plan_ligand_deck()
    assert pending["counts"] == {"anchored": 296, "not_found": 13}
    assert pending["acquire"] is None
    print("After first assay and site pass", pending["counts"], flush=True)

    # Retry just the eight records available in the supplemental captures.
    extra = fixtures / "tim_comparison"
    inventory = json.loads(
        (fixtures.parent / "devguide/sources/fixture_delivery.json").read_text()
    )
    refs = ["chembl:CHEMBL5172018"]
    for row in inventory["files"]:
        path = fixtures.parent / row["path"]
        if path.parent == extra / "pdb_ccd":
            assert sha256(path.read_bytes()).hexdigest() == row["sha256"]
            refs.append(f"pdb.ligand:{path.stem}")
    assert len(refs) == 8
    retry = second.plan_ligand_deck(ligand_refs=refs, retry=True)
    assert set(retry["acquire"]["ligand_refs"]) == set(refs)
    updated = second.enrich_ligand_deck(
        plan=retry,
        chembl_client=chembl.FixtureChEMBLClient(fixtures / "rhea"),
        ccd_client=pdb_ccd.FixtureCCDClient(extra),
    )
    return second.with_ligand_deck(updated)


def inspect(reading):
    final = reading.plan_ligand_deck()
    assert final["counts"] == {"anchored": 304, "not_found": 5}
    missing = {
        ref for ref, row in final["records"].items() if row["status"] == "not_found"
    }
    assert missing == {f"bindingdb:{i}" for i in range(50664044, 50664049)}
    print("No mapping returned by UniChem", sorted(missing))
    for role, counts in (
        ("subject", (272, 272, 510, 510, 6)),
        ("comparator", (17, 22, 18, 23, 10)),
    ):
        coverage = final["coverage"][role]
        assays, sites = coverage["measurements"], coverage["sites"]
        print(role, "assay coverage", assays, "site coverage", sites)
        assert (
            assays["anchored_records"],
            assays["records"],
            assays["anchored_observations"],
            assays["observations"],
            sites["anchored_records"],
        ) == counts
        assert sites["records"] == sites["anchored_records"]
    # Shared chemical identity does not imply comparable assays or equivalent sites.
    shared = [
        r
        for r in reading.comparison["ligands"]["profiles"]
        if r["subject"] and r["comparator"]
    ]
    assert len(shared) == 2
    profiles = {
        role: reading.get(role=role, ligand_profiles=True) for role in final["coverage"]
    }
    for row in shared:
        print("Shared form", row["anchor"])
        for role, values in profiles.items():
            (i,) = row[role]
            profile = values[i]
            print(
                role,
                profile["records"],
                len(profile["binding_sites"]),
                "site observations",
            )
            if "pdb.ligand:GOL" in profile["records"]:
                assert profile["binding_sites"] and not row["endpoints"]
            else:
                assert {e["endpoint"]: e["scope"] for e in row["endpoints"]} == {
                    "IC50": "both",
                    "Inhibition": "subject_only",
                }
            for endpoint in row["endpoints"]:
                for pointer in endpoint[role]:
                    assert pointer["profile_index"] == i
                    assay = profile["ligand_measurements"][pointer["measurement_index"]]
                    print(
                        assay["molecule_ref"],
                        assay["type"],
                        assay["relation"],
                        assay["normalized"],
                        (assay["document_record"] or {}).get("pubmed"),
                    )


def run(store, fixtures):
    tc, human = comparison_inputs(fixtures)
    clients = dict(
        chembl_client=chembl.FixtureChEMBLClient(fixtures),
        ccd_client=pdb_ccd.FixtureCCDClient(fixtures),
        unichem_client=unichem.FixtureUniChemClient(fixtures),
    )
    ligands = sab.ligand_deck(
        tc,
        ligand_refs=["pdb.ligand:BTS", "chembl:CHEMBL1161789", "bindingdb:50597989"],
        **clients,
    )
    question = sab.KnowledgeQuery(
        "P52270",
        "P60174",
        aspects=["ligand_sites", "bioactivities", "sequence_features"],
        constraints={"bioactivity_sources": ["ChEMBL", "BindingDB"]},
    )
    original = question.capture(
        deck=Deck([ligands.cards[0], human, tc]),
        ligand_deck=ligands,
        ligand_profiles=True,
        reported_sites=True,
    )
    before = original.save(store, "coverage")
    enriched = complete(original, fixtures, clients)
    after = enriched.save(store, "coverage")
    initial = store.load_reading(before)
    reopened = store.load_reading(after)
    assert initial.snapshot_id() == original.snapshot_id() != reopened.snapshot_id()
    assert initial.packet.snapshot_id() == reopened.packet.snapshot_id()
    assert (
        initial.role_indices
        == reopened.role_indices
        == {"subject": [2], "comparator": [1]}
    )
    assert reopened.ligand_changes == enriched.ligand_changes
    assert len(reopened.acquisitions["ligand_deck"]) == 6
    assert len(initial.acquisitions["ligand_deck"]) == 1
    inspect(reopened)


if __name__ == "__main__":
    with (
        TemporaryDirectory() as directory,
        patch.object(socket.socket, "connect", side_effect=AssertionError("network")),
    ):
        run(sab.KnowledgeStore(Path(directory) / "coverage.sqlite"), Path("temp_data"))
