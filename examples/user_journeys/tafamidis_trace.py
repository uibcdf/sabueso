"""Follow one tafamidis measurement from a direct query to saved source support."""

import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

import ackredit

import sabueso as sab
from devtools.verify_shared_data import shared_data_root

from .ttr_ligands import LIGAND, focused


def trace(archive, directory):
    store = sab.KnowledgeStore(directory / "ttr.sqlite")
    # Work on a copy. The original capture remains available for future replay.
    age = datetime.now(timezone.utc) - datetime(2026, 12, 29, tzinfo=timezone.utc)
    with sab.attribution() as run, archive.reusing(age + timedelta(days=1)):
        protein = sab.get_card(
            "P02766", chembl={}, bindingdb={"ligand_ref": "bindingdb:50197883"}
        )
        deck = focused(protein, archive)
        direct = sab.get(
            "P02766",
            ligand_site_links=True,
            ligand_deck=deck,
            output="both",
            store=store,
        )
    (answer,) = direct
    assert answer.subject_ref.startswith(protein.id + "@sha256:")
    assert answer.binding["ligand_deck_snapshot"] == deck.snapshot_id()
    rows = sab.ligand_table(answer, endpoint="Kd")
    (assay,) = [r for r in rows if r["activity_id"] == 16761942]
    assert assay["pubmed_supported"] and assay["pubmed"] == "27020050"
    assert any(
        source.capture_ref == answer.subject_ref
        and source.assertion_id == assay["activity_assertion_id"]
        for source in answer.sources
    )

    pin = answer.subject_ref
    deck_pin = store.save_deck(deck, "tafamidis")
    fresh = store.load(pin)
    assert fresh.pinned_ref() == pin
    ligands = store.load_deck(deck_pin)
    assert ligands.snapshot_id() == deck.snapshot_id()
    profiles = fresh.ligand_profile_table(
        ligand_deck=ligands, ligand_ref=LIGAND, category="assay", endpoint="Kd"
    )
    assert len(profiles) == 30
    (original,) = [
        r for r in profiles if r["relationship_id"] == assay["relationship_id"]
    ]
    assert original["activity_assertion_id"] == assay["activity_assertion_id"]
    assert original["source_assertion_ids"] == assay["source_assertion_ids"]
    assert original["value"] == assay["normalized"]
    assert original["pubmed"] == assay["pubmed"]
    fact = store.source_assertion(f"{pin}#{original['activity_assertion_id']}")
    activity = fact["asserted_value"]["activity"]
    assert activity["activity_id"] == original["activity_id"]
    assert activity["molecule_chembl_id"] == "CHEMBL2103837"
    document = activity["document_chembl_id"]
    assert (
        str(fact["source_metadata"]["chembl_document"]["pubmed_id"])
        == original["pubmed"]
    )

    # Ackredit describes the source operations. The scientific pin identifies
    # the assertion independently of the runtime that produced it.
    acquisitions = run.acquisitions
    assert not any(r["network_attempts"] for r in acquisitions)
    checks = []
    receipts = []
    for record in acquisitions:
        if record["source"] != "ChEMBL" or document not in record.get("documents", {}):
            continue
        assert str(record["documents"][document]["pubmed_id"]) == original["pubmed"]
        attribution = ackredit.Attribution.from_dict(record["provider"]["attribution"])
        receipt = attribution.to_dict()
        (citation,) = [
            gap["citation_id"]
            for gap in record["bibliography_gaps"]
            if gap.get("document_id") == document
        ]
        assert any(item["id"] == citation for item in receipt["items"])
        assert any(
            use["item_id"] == citation
            and "measurement_primary_citation" in use["roles"]
            for use in receipt["uses"]
        )
        checks.append(citation)
        receipts.append(receipt)
    assert len(checks) >= 2 and len(set(checks)) == 1
    saved = directory / "reading.json"
    saved.write_text(
        json.dumps(
            {
                "card": pin,
                "deck": deck_pin,
                "relationship": original["relationship_id"],
                "assertion": f"{pin}#{original['activity_assertion_id']}",
                "document": document,
                "citation": checks[0],
                "attribution": receipts,
            }
        )
    )
    result = json.loads(saved.read_text())
    assert store.source_assertion(result["assertion"]) == fact
    assert store.load_deck(result["deck"]).snapshot_id() == deck.snapshot_id()
    for receipt in result["attribution"]:
        restored = ackredit.Attribution.from_dict(receipt).to_dict()
        assert any(item["id"] == result["citation"] for item in restored["items"])
    print("Source access", Counter(record["access"] for record in acquisitions))
    print("Direct reading", answer.subject_ref, "Stored Card", pin)
    print(original["source_readout"], "PMID", original["pubmed"], document, checks[0])
    print(
        "Complex descriptions",
        len(profiles.review_assays(assay_description="amyloid beta")),
    )
    print(
        "Variant disagreement",
        len(profiles.review_assays(assay_variant="V50M", assay_description="V30M")),
    )
    assert len(profiles.review_assays(assay_description="amyloid beta")) == 2
    assert (
        len(profiles.review_assays(assay_variant="V50M", assay_description="V30M")) == 3
    )
    return profiles


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        path = Path(folder)
        archive = sab.RetrievalArchive(
            copyfile(
                shared_data_root() / "sources/ttr-ligands-2026-12-29/ttr.sqlite",
                path / "input.sqlite",
            )
        )
        trace(archive, path)
