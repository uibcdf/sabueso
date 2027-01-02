"""Synthetic variants on a public protein and assay fixture, with network disabled."""

import socket
from copy import deepcopy

import pytest

import sabueso as sab
from sabueso.core.errors import ArgumentError
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import chembl


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(socket.socket, "connect", lambda *_: pytest.fail("network"))


def capture(*, label="H96A", changes=True, chain=True, related_tiles=(), **overrides):
    """Exercise the public route with a labelled synthetic change and chain."""
    protein, _ = FixtureUniProtClient().fetch_entry("P52270")
    sequence = protein["sequence"]["value"]
    assert sequence[95] == "H"

    def feature(kind, start, end):
        return {
            "type": kind,
            "location": {
                "start": {"value": start, "modifier": "EXACT"},
                "end": {"value": end, "modifier": "EXACT"},
            },
        }

    class Protein(FixtureUniProtClient):
        def fetch_entry(self, accession):
            raw = deepcopy(protein)
            raw["features"] = [
                dict(
                    feature("Natural variant", 96, 96),
                    featureId="VAR_000001",
                    alternativeSequence={
                        "originalSequence": "H",
                        "alternativeSequences": ["A"],
                    },
                ),
                dict(
                    feature("Mutagenesis", 96, 96),
                    alternativeSequence={
                        "originalSequence": "H",
                        "alternativeSequences": ["G"],
                    },
                ),
            ]
            if chain:
                raw["features"].append(feature("Chain", 21, len(sequence)))
            return raw, "synthetic"

    class Assay(chembl.FixtureChEMBLClient):
        def bioactivities(self, target, **options):
            data = super().bioactivities(target, **options)
            activity = next(
                r for r in data["activities"] if r["activity_id"] == 24815544
            )
            activity.update(
                assay_variant_mutation=label, assay_description="synthetic H76A"
            )
            record = data["assays"][activity["assay_chembl_id"]]
            record["variant_sequence"] = {
                "accession": "P52270",
                "mutation": label,
                "sequence": sequence[:95] + "A" + sequence[96:],
                **overrides,
            }
            return dict(data, activities=[activity], total_count=1)

    card = sab.get_card(
        "P52270", resolver=EntityResolver(Protein()), chembl={}, chembl_client=Assay()
    )
    question = sab.KnowledgeQuery("P52270", aspects=["identity"])
    return question.capture(
        card,
        ligand_profiles=True,
        canonical_sequence=True,
        sequence_changes=changes,
        related_tiles=related_tiles,
    )


def test_compare_the_synthetic_assay_on_both_deposited_chains():
    from sabueso.tools.db import rcsb

    tile = sab.get_tile(
        "1TCD", rcsb_client=rcsb.FixtureRCSBClient("temp_data/rcsb_structural_context")
    )
    reading = capture(related_tiles=[tile])
    rows = reading.assay_constructs()
    (row,) = rows
    assert row["variant_status"] == "sequence_match"
    assert row["status"] == "different_residue"
    assert row["deposited_residues"] == ("A H94", "B H94")
    assert row["entry_ref"] == tile.pinned_ref()
    report = rows.explain()["inputs"][0]["construct_report"]
    for chain in row["deposited_chains"]:
        assert chain["assay_residue"] == "A" and chain["observed"]
        assert (
            report["chains"][chain["chain_index"]]["label_asym_id"]
            == chain["label_asym_id"]
        )
        assert any(d["reference_position"] == 96 for d in chain["differences"])
    assert "H94" in repr(rows) and "<table" in rows._repr_html_()
    (unverified,) = capture(related_tiles=[tile], sequence="short").assay_constructs()
    assert unverified["status"] == "unverified_assay"
    assert all(c["differences"] is None for c in unverified["deposited_chains"])


def test_verified_single_replacement_and_chain_numbering(tmp_path):
    initial = capture()
    store = sab.KnowledgeStore(tmp_path / "variants.sqlite")
    saved = store.load_reading(initial.save(store, "variants"))
    rows = saved.assay_variants(assay_variant="H96A")
    (row,) = rows
    assert row["status"] == "sequence_match" and row["reference_position"] == 96
    assert row["assay_description"] == "synthetic H76A"
    assert row["chain_labels"] == ("H76A",) and row["feature_ids"] == ("VAR_000001",)
    assert row["chains"][0]["statements"][0]["asserted_value"]["type"] == "Chain"
    assert row["changes"][0]["value"]["kind"] == "natural_variant"
    assert (
        saved.source_assertion(row["changes"][0]["sources"][0])["source"]["name"]
        == "UniProt"
    )
    assert (
        saved.source_assertion(row["reference_sources"][0])["asserted_value"][95] == "H"
    )
    source = next(
        c for c in row["sources"] if c.assertion_id == row["assay_assertion_id"]
    )
    assert (
        saved.source_assertion(source)["asserted_value"]["variant_sequence"]
        == row["variant_sequence"]
    )
    assert "H76A" in repr(rows) and "<table" in rows._repr_html_()
    assert rows.explain()["variant_statuses"] == {"sequence_match": 1}
    assert not saved.assay_variants(assay_variant="H76A")
    assert saved.snapshot_id() == initial.snapshot_id()


def test_optional_annotations_and_missing_chain():
    (row,) = capture(changes=False, chain=False).assay_variants()
    assert row["status"] == "sequence_match" and row["change_status"] == "not_captured"
    assert not row["changes"] and not row["chains"]
    (row,) = capture().assay_variants(assay_description="synthetic")
    assert row["reference_position"] == 96


@pytest.mark.parametrize(
    "options,reason",
    [
        ({"accession": "P60174"}, "different_accession"),
        ({"mutation": "H96G"}, "mutation_labels_disagree"),
        ({"sequence": "short"}, "full_sequence_required"),
        ({"label": "H96A;E168D"}, "single_substitution_required"),
        ({"label": "A96M"}, "reference_residue_disagrees"),
        ({"label": "H96G"}, "variant_sequence_disagrees"),
        ({"label": "H999A"}, "reference_residue_disagrees"),
    ],
)
def test_unsupported_or_conflicting_records_retain_the_original(options, reason):
    (row,) = capture(**options).assay_variants()
    assert row["reason"] == reason and row["reference_position"] is None
    assert row["variant_sequence"] and not row["chains"] and not row["changes"]


def test_no_additional_change_can_pass_as_the_same_substitution():
    sequence = capture().assay_variants()[0]["variant_sequence"]["sequence"]
    (row,) = capture(sequence="A" + sequence[1:]).assay_variants()
    assert (
        row["status"] == "conflicting" and row["reason"] == "variant_sequence_disagrees"
    )


def test_missing_property_and_missing_label():
    reading = capture(label=None, mutation=None)
    (row,) = reading.assay_variants()
    assert row["status"] == "unsupported" and row["reference_position"] is None
    question = sab.KnowledgeQuery("P52270", aspects=["identity"])
    missing = question.capture(reading.proteins["subject"], ligand_profiles=True)
    with pytest.raises(ArgumentError, match="canonical_sequence"):
        missing.assay_variants()
