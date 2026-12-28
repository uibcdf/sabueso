"""Public SIGNOR controls and synthetic changes to native support."""

import io
from collections import Counter
from email.message import Message
from pathlib import Path
from unittest.mock import Mock

import pytest

import sabueso as sab
from sabueso._private.smonitor.warnings import EnrichmentFailedWarning
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, ConnectorError
from sabueso.mappings.signor import COLUMNS, FIELD, NO_RESULTS
from sabueso.resolver import EntityResolver, FixtureRCSBClient, FixtureUniProtClient
from sabueso.tools.card.storage import load_card_sqlite
from sabueso.tools.db import _http, signor

DATA = Path("temp_data/signor")


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("Unexpected network acquisition")

    monkeypatch.setattr("socket.socket.connect", deny)


def protein(accession="P60174", **options):
    folder = DATA / "uniprot" if accession == "P31749" else "temp_data"
    return sab.get_card(
        accession, resolver=EntityResolver(FixtureUniProtClient(folder)), **options
    )


def test_human_tim_quantity_and_outgoing_chemistry_stay_outside_activity(tmp_path):
    client = signor.FixtureSignorClient()
    client.relations = Mock(wraps=client.relations)
    base = protein(signor_client=client)
    pin = base.pinned_ref()
    assert base.proteins.regulatory_relations(output="both").status == "not_queried"
    assert base.plan_enrichment(activity_regulators=True)["sources"] == ["SIGNOR"]
    assert base.describe_property("activity_regulators")["direct_sources"] == [
        "UniProt",
        "SIGNOR",
    ]
    assert (
        base.describe_property("enzyme_activity")["additional_sources"]["SIGNOR"]
        == "signor"
    )
    client.relations.assert_not_called()
    card = base.enrich(regulatory_relations=True, signor_client=client)
    assert base.pinned_ref() == pin
    rows = card.get(regulatory_relations=True)
    assert [r["query_role"] for r in rows] == ["target", "regulator", "regulator"]
    assert rows[0]["regulator"]["id"] == "P12931"
    assert rows[0]["effect"] == "up-regulates quantity by stabilization"
    assert rows[1]["target"]["id"] == "CHEBI:59776"
    assert rows[1]["mechanism"] == "chemical modification"
    empty = card.proteins.activity_regulators(output="both")
    assert empty.status == "not_stated" and empty.value == [] and not empty.sources
    assert not card.enzyme_activity_table(category="activity_regulator")
    assert card.proteins.activity_regulation() == base.proteins.activity_regulation()
    assert card.get(inhibitors=True) == base.get(inhibitors=True)
    assert card.get(activators=True) == base.get(activators=True)
    saved = tmp_path / "hs.json"
    card.to_json(saved)
    reopened = Card.from_json(saved, expected_ref=card.pinned_ref())
    assert Deck([card, reopened]).proteins.regulatory_relations() == [rows, rows]
    assert reopened.prune(regulatory_relations=True).pinned_ref() == pin
    assert reopened.prune(profile="identity@1").pinned_ref() == pin
    coverage = tmp_path / "coverage.json"
    card.explore().view("coverage").save(coverage)
    sab.read_exploration(coverage)
    client.relations.assert_called_once_with("P60174", 9606)
    shared = reopened.enrich(activity_regulators=True, signor_client=client)
    assert (
        shared.prune(regulatory_relations=True).proteins.regulatory_relations() == rows
    )
    assert client.relations.call_count == 1
    fresh = shared.refresh(
        resolver=EntityResolver(FixtureUniProtClient()), signor_client=client
    )
    assert client.relations.call_count == 2
    assert fresh.proteins.regulatory_relations() == rows


def test_akt1_preserves_each_original_row_and_exact_activity_context(tmp_path):
    card = protein("P31749", signor=True, signor_client=signor.FixtureSignorClient())
    result = card.get(
        regulatory_relations=True, activity_regulators=True, output="both"
    )
    full, subset = result["regulatory_relations"], result["activity_regulators"]
    assert full.status == subset.status == "known"
    assert full.selection_rule == "signor_regulatory_relations@1"
    assert subset.selection_rule == "signor_activity_regulators@1"
    assert Counter(r["query_role"] for r in full.value) == {
        "regulator": 330,
        "target": 124,
        "both": 2,
    }
    raw = (DATA / "relations__P31749__9606.tsv").read_text().splitlines()
    assert len(raw) == len(full.sources) == len(full.value) == 456
    for i, (row, ref) in enumerate(zip(full.value, full.sources)):
        assert row["row_index"] == i
        assert row["source_assertion_ids"] == [ref.assertion_id]
        assert ref.item_indices == (i,) and ref.locator == f"rows[{i}]"
        fact = card.source_assertion_store.get(ref.assertion_id)
        assert fact["field_path"] == FIELD
        native = dict(zip(COLUMNS, raw[i].split("\t")))
        assert fact["asserted_value"] == native
        assert row["regulator"]["complex_id"] == native["MODULATOR_COMPLEX"]
        assert row["target"]["complex_id"] == native["TARGET_COMPLEX"]
        for name, side in (("regulator", "A"), ("target", "B")):
            assert row[name]["modification"] == native["MODIFICATION" + side]
            assert row[name]["modification_sequence"] == native["MOD" + side + "SEQ"]
    incoming = [
        r
        for r in full.value
        if r["target"]["id"] == "P31749"
        and r["effect"] in {"up-regulates activity", "down-regulates activity"}
    ]
    assert Counter(r["taxon_context"] for r in incoming) == {
        "matching_taxon": 45,
        "other_taxon": 14,
        "in_vitro": 8,
        "unspecified": 4,
    }
    assert subset.value == [r for r in incoming if r["taxon_id"] == "9606"]
    assert Counter((r["effect"], r["direct"]) for r in subset.value) == {
        ("up-regulates activity", True): 20,
        ("up-regulates activity", False): 10,
        ("down-regulates activity", True): 11,
        ("down-regulates activity", False): 4,
    }
    for i, row in enumerate(subset.value):
        assert subset.sources[i].item_indices == (i,)
        assert subset.sources[i].assertion_id == row["source_assertion_ids"][0]
    reading = card.proteins.enzyme_activity(output="both")
    assert reading.selection_rule == "protein_enzyme_activity@2"
    table = sab.enzyme_activity_table(reading, category="activity_regulator")
    assert len(table) == 45
    for i, flat in enumerate(table):
        assert flat["rule"] == "protein_enzyme_activity_table@2"
        item = reading.value[flat["activity_index"]]
        assert item["source_property"] == "activity_regulators"
        assert item["source_index"] == i and item["binding_sites"] == []
        assert flat["source"] == "SIGNOR" and flat["effect_scope"] == "protein_activity"
        assert flat["relation_id"] == subset.value[i]["relation_id"]
        assert flat["endpoint"] is None and flat["value"] is None
        assert not flat["positions"] and not flat["molecule_ref"]
        assert flat["source_assertion_ids"] == subset.sources[i].assertion_id
    (src,) = [r for r in table if r["relation_id"] == "SIGNOR-252621"]
    assert src["regulator_id"] == "P12931" and src["reported_residue"] == "Tyr315"
    assert src["mechanism"] == "phosphorylation" and src["pubmed"] == "12600984"
    (mtor,) = [r for r in table if r["relation_id"] == "SIGNOR-217869"]
    assert mtor["regulator_id"] == "P42345" and mtor["regulator_complex"] == "SIGNOR-C2"
    assert sum(bool(r["regulator_complex"]) for r in table) == 3
    assert len([r for r in table if r["regulator_id"] == "CHEBI:16618"]) == 3
    path = tmp_path / "akt.sqlite"
    sab.save_card_sqlite(card, path)
    other = load_card_sqlite(path, expected_ref=card.pinned_ref())
    assert other.proteins.activity_regulators(output="both") == subset
    assert other.proteins.enzyme_activity_table(category="activity_regulator") == table


def test_direct_request_shares_acquisition_and_keeps_the_two_scopes():
    client = signor.FixtureSignorClient()
    client.relations = Mock(wraps=client.relations)
    out = sab.get(
        "uniprot_id:P31749",
        regulatory_relations=True,
        activity_regulators=True,
        uniprot_client=FixtureUniProtClient(DATA / "uniprot"),
        signor_client=client,
        output="both",
    )
    client.relations.assert_called_once_with("P31749", 9606)
    full, selected = out["regulatory_relations"][0], out["activity_regulators"][0]
    assert len(full.value) == 456 and len(selected.value) == 45
    assert selected.sources[0].capture_ref == full.sources[0].capture_ref
    assert selected.value[0] == full.value[39]


def test_changed_or_incomplete_capture_keeps_the_gap_visible():
    card = protein(signor=True, signor_client=signor.FixtureSignorClient())
    node = card.sections["annotations"]["regulatory_relations"]
    node["value"].pop()
    node["source_assertion_ids"].pop()
    assert card.proteins.regulatory_relations(output="both").status == "partial"
    assert card.proteins.activity_regulators(output="both").status == "unavailable"
    card.quality["enrichments"][0]["checksum"] = "a" * 64
    assert card.proteins.regulatory_relations(output="both").status == "unavailable"


def test_synthetic_activity_survives_a_combined_direct_lookup_only_on_request():
    from sabueso.mappings.brenda import MODULATOR_FIELDS
    from sabueso.tools.db import chembl, pdbe_kb

    row = (DATA / "relations__P60174__9606.tsv").read_text().splitlines()[0].split("\t")
    row[8] = "up-regulates activity"
    client = Mock()
    client.relations.return_value = {"record": "\t".join(row)}
    empty = Mock()
    empty.modulators.return_value = {
        "record": {
            "head": {"vars": list(MODULATOR_FIELDS)},
            "results": {"bindings": []},
        }
    }
    inputs = dict(
        uniprot_client=FixtureUniProtClient(),
        signor_client=client,
        brenda_client=empty,
        chembl_client=chembl.FixtureChEMBLClient("temp_data"),
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient("temp_data"),
        enzyme_activity=True,
        output="both",
    )
    before = sab.get("uniprot_id:P60174", **inputs)
    assert not sab.enzyme_activity_table(before, category="activity_regulator")
    client.relations.assert_not_called()
    answers = sab.get("uniprot_id:P60174", activity_regulators=True, **inputs)
    client.relations.assert_called_once_with("P60174", 9606)
    (result,) = sab.enzyme_activity_table(
        answers["enzyme_activity"], category="activity_regulator"
    )
    assert result["regulator_id"] == "P12931"
    assert (
        result["source_assertion_ids"]
        == answers["activity_regulators"][0].sources[0].assertion_id
    )


def test_uncovered_organism_empty_response_and_failure_are_distinct():
    unused = Mock()
    card = protein("P52270", signor=True, signor_client=unused)
    assert not unused.mock_calls
    assert card.quality["enrichments"][0]["status"] == "not_applicable"
    answer = card.proteins.activity_regulators(output="both")
    assert answer.status == "not_queried" and answer.value is None
    assert answer.request_gaps[0]["status"] == "not_applicable"
    assert "9606" in answer.request_gaps[0]["detail"]
    broken = Mock()
    broken.relations.side_effect = ConnectorError("Offline control")
    with pytest.warns(EnrichmentFailedWarning, match="SIGNOR"):
        failed = protein(signor=True, signor_client=broken)
    assert failed.proteins.regulatory_relations(output="both").status == "unavailable"
    assert failed.proteins.enzyme_activity(output="both").status == "partial"
    empty = Mock()
    empty.relations.return_value = {"record": NO_RESULTS}
    retried = failed.enrich(signor=True, signor_client=empty)
    answer = retried.proteins.regulatory_relations(output="both")
    assert answer.status == "not_stated" and answer.value == []


def test_tctim_copies_retain_their_order_without_submitting_another_taxon():
    unused = Mock()
    indices, column = sab.get(
        "1TCD",
        selection=[1, 0, 1],
        return_indices=True,
        activity_regulators=True,
        rcsb_client=FixtureRCSBClient(Path("temp_data/rcsb_structural_context")),
        uniprot_client=FixtureUniProtClient(),
        signor_client=unused,
        output="both",
    )
    assert indices == [1, 0, 1] and not unused.mock_calls
    assert len(column) == 3 and column[0] == column[2]
    assert all(answer.status == "not_queried" for answer in column)
    assert all(
        answer.request_gaps[0]["status"] == "not_applicable" for answer in column
    )


@pytest.mark.parametrize(
    "reply",
    [
        {"record": ""},
        {
            "record": NO_RESULTS,
            "query": {"accession": "P60174", "requested_organism": 10090},
        },
    ],
)
def test_invalid_empty_response_does_not_support_absence(reply):
    client = Mock()
    client.relations.return_value = reply
    with pytest.warns(EnrichmentFailedWarning, match="SIGNOR"):
        answer = protein(
            signor=True, signor_client=client
        ).proteins.activity_regulators(output="both")
    assert answer.value is None and answer.status == "unavailable"


def test_synthetic_duplicate_self_relations_literal_support_and_unknown_directness():
    row = (DATA / "relations__P60174__9606.tsv").read_text().splitlines()[0].split("\t")
    row[:4] = row[4:8]
    row[8], row[21], row[22] = "down-regulates activity", "Other", ""
    more = [row, row, [*row[:8], "down-regulates", *row[9:]]]
    client = Mock()
    client.relations.return_value = {"record": "\n".join("\t".join(r) for r in more)}
    card = protein(signor=True, signor_client=client)
    all_rows = card.proteins.regulatory_relations()
    assert len(all_rows) == 3
    assert all(r["query_role"] == "both" for r in all_rows)
    table = card.enzyme_activity_table(category="activity_regulator")
    assert len(table) == 2
    assert all(r["direct"] is None and not r["pubmed"] for r in table)
    assert all(r["publication_pointer"] == "Other" for r in table)
    assert table[0]["source_assertion_ids"] != table[1]["source_assertion_ids"]


@pytest.mark.parametrize(
    "change", ["row", "native", "subject", "response", "locator", "normalized"]
)
def test_a_changed_projection_or_support_cannot_promote_quantity_to_activity(change):
    card = protein(signor=True, signor_client=signor.FixtureSignorClient())
    node = card.sections["annotations"]["regulatory_relations"]
    fact = card.source_assertion_store.get(node["source_assertion_ids"][0])
    if change == "row":
        node["value"][0]["effect"] = "up-regulates activity"
    elif change == "native":
        fact["asserted_value"]["EFFECT"] = "up-regulates activity"
    elif change == "subject":
        fact["subject_ref"] = "uniprot:P31749"
    elif change == "response":
        fact["source_metadata"]["response_hash"] = "sha256:" + "a" * 64
    elif change == "locator":
        fact["source_metadata"]["record_path"] = "rows[1]"
    else:
        fact["normalized_value"]["direct"] = 1
    reported = card.get(regulatory_relations=True, output="both")
    assert reported.status == "partial" and len(reported.value) == 2
    assert card.proteins.activity_regulators(output="both").status == "unavailable"
    assert not card.enzyme_activity_table(category="activity_regulator")


def test_replay_retains_exact_source_rows_and_avoids_linked_requests(
    monkeypatch, tmp_path
):
    class Answer(io.BytesIO):
        status = 200
        headers = Message()
        headers["Content-Type"] = "text/tab-separated-values"

    wire = Mock(
        return_value=Answer((DATA / "relations__P60174__9606.tsv").read_bytes())
    )
    monkeypatch.setattr(_http, "_urlopen", wire)
    archive = sab.RetrievalArchive(tmp_path / "requests.db")
    base = protein()
    with archive.recording():
        first = base.enrich(signor=True)
    wire.side_effect = AssertionError("Unexpected replay request")
    with archive.replaying():
        other = base.enrich(signor=True)
    assert wire.call_count == 1
    assert (
        first.proteins.regulatory_relations() == other.proteins.regulatory_relations()
    )
    assert other.acquisition_trace["records"][0]["network_attempts"] == 0
    assert (
        first.quality["retrievals"]["records"] == other.quality["retrievals"]["records"]
    )


def test_public_options_are_validated_before_acquisition():
    with pytest.raises(ArgumentError):
        protein(signor="yes")
    with pytest.raises(ArgumentError):
        protein().enrich(signor=True, signor_client="SIGNOR")
