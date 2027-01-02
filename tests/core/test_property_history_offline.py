"""One Card property over saved revisions, without acquisition (Forgejo #14)."""

import runpy
import socket
import sqlite3
import zlib
from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core import knowledge_store
from sabueso.core.card import Card
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.core.source_assertion_store import make_source_assertion

ID = "sabueso:protein:synthetic:one"
FIELD = "sequence.primary"
DATA = Path("temp_data")


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def refuse(*args, **kwargs):
        pytest.fail("A stored property must not contact a provider")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)


@pytest.fixture
def store(tmp_path):
    return sab.KnowledgeStore(tmp_path / "history.sqlite")


def protein(value="MASK", *, release="r1", retrieved="2025-01-02", identifier=ID):
    card = Card(meta={"card_id": identifier, "entity_type": "protein"})
    if value is not None:
        assertion = make_source_assertion(FIELD, value, "Test source", "1", retrieved)
        assertion["source"]["version"] = release
        key = card.source_assertion_store.add(assertion)
        card.set(FIELD, value, [key])
    return card


def test_cited_record_must_match_the_saved_statement(store, monkeypatch):
    from dataclasses import replace

    store.save(protein())
    get = Card.get

    def changed(self, *args, **kwargs):
        answer = get(self, *args, **kwargs)
        if kwargs.get("output") != "both":
            return answer
        return replace(
            answer, sources=[replace(answer.sources[0], record_id="foreign")]
        )

    monkeypatch.setattr(Card, "get", changed)
    with pytest.raises(StorageError, match="cited assertion"):
        store.compare_property(ID, "canonical_sequence")


def test_previous_and_latest_with_unrelated_intervening_saves(store, monkeypatch):
    first = store.save(protein())
    store.save(protein(identifier="sabueso:protein:synthetic:two"))
    last = store.save(protein("TEST"), note="second observation")
    assert store.save(protein("TEST")) == last
    rows = store.history(ID)
    assert [r["revision"] for r in rows] == [1, 3]
    reader = sab.KnowledgeStore(store.path)
    monkeypatch.setattr(reader, "save", lambda *a: pytest.fail("Unexpected write"))
    change = reader.compare_property(ID, "canonical_sequences")
    assert change["property"] == "canonical_sequence"
    assert change["rule"]["rule"] == "stored_property_comparison@1"
    assert change["rule"]["inputs"] == [first, last]
    assert change["value_changed"] and change["assertions_changed"]
    assert change["coverage_changed"] is False
    assert change["after"]["note"] == "second observation"
    for i, (side, value) in enumerate((("before", "MASK"), ("after", "TEST"))):
        result = change[side]
        assert result["ref"] == rows[i]["ref"]
        assert result["status"] == "known" and result["value"] == value
        (source,) = result["sources"]
        (ref,) = change["assertion_changes"]["only_" + side]
        assert ref == source["source_assertion_ref"]
        assert ref.startswith(result["ref"] + "#SA_Test source_")
        assert source["source"] == "Test source" and source["record"] == "1"
        assert reader.source_assertion(ref)["asserted_value"] == value
    assert (
        reader.compare_property(ID, "canonical_sequence", before=1, after=3)
        == reader.compare_property(ID, "canonical_sequence", before=first, after=last)
        == change
    )
    change["before"]["sources"].clear()
    assert reader.compare_property(ID, "canonical_sequence")["before"]["sources"]
    assert reader.history(ID) == rows


def test_same_assertion_different_read_time_release_and_native_metadata(store):
    first = store.save(protein())
    reread = store.save(protein(retrieved="2025-02-03"))
    seen = store.compare_property(ID, "canonical_sequence")
    assert seen["value_changed"] is seen["assertions_changed"] is False
    (pair,) = seen["assertion_changes"]["retrieval_only"]
    assert pair["before"].startswith(first + "#") and pair["after"].startswith(
        reread + "#"
    )
    assert seen["after"]["sources"][0]["retrieved_at"] == "2025-02-03"
    current = protein(release="r2", retrieved="2025-03-04")
    key = current.get(FIELD)["source_assertion_ids"][0]
    current.source_assertion_store.get(key)["source_metadata"] = {"sequence_version": 7}
    last = store.save(current)
    change = store.compare_property(ID, "canonical_sequence")
    assert change["assertions_changed"] and change["value_changed"] is False
    assert change["coverage_changed"] is False
    (updated,) = change["assertion_changes"]["updated"]
    assert updated == {
        "before": f"{reread}#{key}",
        "after": f"{last}#{key}",
        "fields": ["source", "source_metadata"],
    }
    assert not change["assertion_changes"]["retrieval_only"]
    assert change["before"]["sources"][0]["version"] == "r1"
    after = change["after"]["sources"][0]
    assert (after["version"], after["sequence_version"]) == ("r2", 7)
    assert after["entry_revision"] is None
    assert store.compare_property(ID, "canonical_sequence", after=reread) == seen


def test_local_cutoffs_are_independent_of_source_time(store, monkeypatch):
    clock = iter(["2026-05-01T23:59:59+00:00", "2026-05-02T00:00:01+00:00"])
    monkeypatch.setattr(knowledge_store, "_now", lambda: next(clock))
    first = store.save(protein())
    last = store.save(protein("TEST"))
    exact = store.compare_property(
        ID,
        "canonical_sequence",
        before="2026-05-01T17:59:59-06:00",
        after=date(2026, 5, 2),
    )
    assert exact["before"]["ref"] == first and exact["after"]["ref"] == last
    assert exact["before"]["stored_at"] == "2026-05-01T23:59:59+00:00"
    assert exact["before"]["sources"][0]["retrieved_at"] == "2025-01-02"
    same = store.compare_property(
        ID,
        "canonical_sequence",
        before=datetime(2026, 5, 2, tzinfo=timezone.utc),
        after=last,
    )
    assert same == exact
    missing = store.compare_property(ID, "canonical_sequence", before="2025-01-02")
    assert missing["before"] is None and missing["after"]["ref"] == last
    assert missing["reason"] == "nothing_stored_by_then"
    assert (
        missing["value_changed"]
        is missing["assertions_changed"]
        is missing["coverage_changed"]
        is None
    )
    empty = store.compare_property(ID, "canonical_sequence", after="2025-01-02")
    assert empty["after"] is empty["before"] is None
    assert empty["rule"]["inputs"] == []
    only = store.compare_property(ID, "canonical_sequence", after="2026-05-01")
    assert only["reason"] == "no_previous_revision" and only["before"] is None
    assert only["after"]["ref"] == first
    with pytest.raises(ArgumentError):
        store.compare_property(ID, "molecular_weight", after="2025-01-02")


def test_source_silence_is_distinct_from_an_unknown_history_and_an_unrelated_edit(
    store,
):
    card = protein(None)
    store.save(card)
    card.quality["entity_resolution"] = {
        "decision": {"sources": [{"name": "UniProt", "record": "synthetic"}]}
    }
    store.save(card)
    report = store.compare_property(ID, "canonical_sequence")
    assert report["before"]["status"] == "unknown_coverage"
    assert report["after"]["status"] == "not_stated"
    assert report["coverage_changed"] and report["value_changed"] is None
    assert report["after"]["coverage"][0]["source"] == "UniProt"
    assert not report["after"]["sources"]
    assert report["assertions_changed"] is False
    card.set("names.preferred", "unrelated", [])
    store.save(card)
    report = store.compare_property(ID, "canonical_sequence")
    assert report["coverage_changed"] is report["assertions_changed"] is False
    assert report["value_changed"] is None


def test_repeated_snapshot_needs_an_explicit_save_number(store):
    first = store.save(protein())
    store.save(protein("TEST"))
    assert store.save(protein()) == first
    with pytest.raises(ArgumentError, match="revision number"):
        store.compare_property(ID, "canonical_sequence", before=first)
    result = store.compare_property(ID, "canonical_sequence", before=1, after=3)
    assert result["value_changed"] is result["assertions_changed"] is False
    assert result["rule"]["inputs"] == [first, first]
    assert result["before"]["revision"] == 1 and result["after"]["revision"] == 3
    assert store.compare_property(ID, "canonical_sequence")["value_changed"]


def test_missing_unsupported_and_conflicting_are_not_a_changed_value(store):
    store.save(protein(None))
    card = protein(None)
    card.set(FIELD, "MASK", [])
    store.save(card)
    unknown = store.compare_property(ID, "canonical_sequence")
    assert unknown["before"]["status"] == "unknown_coverage"
    assert unknown["after"]["status"] == "unavailable"
    assert unknown["after"]["reason"] == "support_not_recorded"
    assert unknown["value_changed"] is None and unknown["coverage_changed"]
    assert unknown["assertions_changed"] is False
    card = protein()
    store.save(card)
    original = card.get(FIELD)["source_assertion_ids"][0]
    conflict = card.source_assertion_store.add(
        make_source_assertion(FIELD, "TEST", "Other", "2", "2025-01-03")
    )
    card.quality["conflicts"] = [
        {
            "field": FIELD,
            "values": ["MASK", "TEST"],
            "source_assertion_ids": [[original], [conflict]],
        }
    ]
    last = store.save(card)
    diff = store.compare_property(ID, "canonical_sequence")
    assert diff["reason"] == "two_known_values_required"
    assert diff["value_changed"] is None and diff["after"]["status"] == "conflicting"
    assert diff["after"]["value"] is None and not diff["after"]["sources"]
    assert [x["value"] for x in diff["after"]["alternatives"]] == ["MASK", "TEST"]
    assert (
        diff["after"]["alternatives"][1]["sources"][0]["source_assertion_ref"]
        == f"{last}#{conflict}"
    )
    assert diff["assertion_changes"]["only_after"] == [f"{last}#{conflict}"]
    assert not diff["assertion_changes"]["only_before"]


@pytest.mark.parametrize("skip", [True, False])
def test_refuse_unbound_properties_and_ambiguous_revision_requests(store, skip):
    first = store.save(protein())
    last = store.save(protein("TEST"))
    foreign = store.save(protein(identifier="sabueso:protein:synthetic:another"))
    for bad in (0, -1, True, 1.0, [], {}, ID, "yesterday", first + "#SA_item"):
        with pytest.raises(ArgumentError):
            store.compare_property(
                ID, "canonical_sequence", before=bad, skip_digestion=skip
            )
    for bad in (
        "canonical_sequnce",
        "sequence",
        "molecular_weight",
        "output",
        "",
        True,
        None,
        [],
    ):
        with pytest.raises(ArgumentError):
            store.compare_property(ID, bad, skip_digestion=skip)
    for bad in (foreign, 3, 99):
        with pytest.raises(StorageError):
            store.compare_property(
                ID, "canonical_sequence", after=bad, skip_digestion=skip
            )
    for a, b in ((last, first), (2, 1), ("2026-03-01", "2026-02-01")):
        with pytest.raises(ArgumentError):
            store.compare_property(
                ID, "canonical_sequence", before=a, after=b, skip_digestion=skip
            )
    with pytest.raises(ArgumentError):
        store.compare_property(first, "canonical_sequence", skip_digestion=skip)
    with pytest.raises(StorageError):
        store.compare_property(
            "sabueso:protein:synthetic:missing",
            "canonical_sequence",
            skip_digestion=skip,
        )


def test_tampered_historical_snapshot_never_falls_back_to_head(store):
    store.save(protein())
    store.save(protein("TEST"))
    with closing(sqlite3.connect(store.path)) as conn, conn:
        conn.execute("UPDATE sa_rows SET body=? WHERE rid=1", (zlib.compress(b"{}"),))
    with pytest.raises(StorageError, match="changed outside Sabueso"):
        store.compare_property(ID, "canonical_sequence")


def test_quantity_and_never_requested_client_property(store):
    import pyunitwizard as puw

    from sabueso.tools.db import pubchem

    compound, _ = sab.resolve(
        "pubchem:3717450",
        pubchem_client=pubchem.FixturePubChemClient(DATA),
        unichem=False,
    )
    pin = store.save(compound)
    diff = store.compare_property(compound.id, "molecular_weight", before=pin)
    assert diff["value_changed"] is False
    assert puw.get_value(diff["after"]["value"], to_unit="dalton") == 825.0
    missing = store.compare_property(compound.id, "solubility", before=pin)
    assert missing["before"]["status"] == "not_queried"
    assert missing["value_changed"] is None


def test_real_tctim_local_saves_gain_assembly_coverage_without_sequence_change(
    tmp_path,
):
    example = runpy.run_path("examples/user_journeys/property_history.py")
    sequence, assemblies = example["walkthrough"](DATA, tmp_path)
    assert sequence["value_changed"] is False and sequence["assertions_changed"]
    assert len(sequence["before"]["value"]) == 251
    assert sequence["before"]["sources"][0]["version"] is None
    assert sequence["after"]["sources"][0]["version"] == "120"
    assert sequence["after"]["sources"][0]["sequence_version"] == 1
    assert assemblies["value_changed"] is None and assemblies["coverage_changed"]
    assert assemblies["before"]["status"] == "not_queried"
    assert assemblies["after"]["status"] == "partial"
    coverage = {
        row["subject"]: row["status"] for row in assemblies["after"]["coverage"]
    }
    assert coverage["pdb:1TCD"] == "known" and coverage["pdb:1CI1"] == "not_queried"
    assert len(assemblies["assertion_changes"]["only_after"]) == 6
    assert all(src["item_indices"] for src in assemblies["after"]["sources"])
    store = sab.KnowledgeStore(tmp_path / "history.sqlite")
    for ref in assemblies["assertion_changes"]["only_after"]:
        assert store.source_assertion(ref)["source"]["name"] == "RCSB PDB"
    report = store.compare_property(sequence["card_id"], "oligomeric_state")
    assert report["value_changed"] is report["coverage_changed"] is False
    assert report["assertions_changed"]
    assert report["before"]["coverage"] != report["after"]["coverage"]


def test_concurrent_new_head_does_not_retarget_the_second_read(store, monkeypatch):
    first = store.save(protein())
    second = store.save(protein("TEST"))
    load = store.load

    def read(ref):
        if ref == first:
            store.save(protein("LATER"))
        return load(ref)

    monkeypatch.setattr(store, "load", read)
    result = store.compare_property(ID, "canonical_sequence")
    assert result["rule"]["inputs"] == [first, second]
    assert result["after"]["value"] == "TEST"
    assert store.load(ID).get(canonical_sequence=True) == "LATER"
