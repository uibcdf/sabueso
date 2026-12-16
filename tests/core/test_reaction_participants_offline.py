"""UniProt-linked Rhea membership. Only explicit acquisition can consult the service."""

import io
import json
import socket
from copy import deepcopy
from email.message import Message
from hashlib import sha256
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, ConnectorError, StorageError
from sabueso.core.migration import rebuild_options
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import _http, rcsb, rhea


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("Unexpected network request")

    monkeypatch.setattr(socket.socket, "connect", deny)


class Client(rhea.FixtureRheaClient):
    def __init__(self):
        super().__init__(version="2026_04")
        self.calls = []

    def reaction(self, identifier):
        self.calls.append(identifier)
        return super().reaction(identifier)


def protein(code="P52270", **options):
    return sab.get_card(
        code, resolver=EntityResolver(FixtureUniProtClient()), **options
    )


def test_tctim_lazy_acquisition_dual_support_and_local_pruning(tmp_path):
    client = Client()
    base = protein(rhea_client=client)
    pin = base.pinned_ref()
    assert base.get(reaction_participants=True, output="both").status == "not_queried"
    assert base.proteins.reaction_participants() is None
    assert base.plan_enrichment(reaction_participants=True)["sources"] == ["Rhea"]
    assert not client.calls
    rich = base.enrich(reaction_participants=True, rhea_client=client)
    assert base.pinned_ref() == pin
    assert client.calls == ["RHEA:18585"]
    assert rich.get(catalytic_activity=True) == base.get(catalytic_activity=True)
    answer = rich.proteins.reaction_participants(output="both")
    assert answer.status == "known"
    assert answer.coverage[0]["release"] == "2026_04"
    assert answer.coverage[0]["count"] == 2
    assert answer.value == rich.get(reaction_participants=True)
    assert [None, answer.value] == Deck([base, rich]).proteins.reaction_participants()
    left, right = answer.value
    assert (left["side"], left["molecule_ref"]) == ("left", "chebi:59776")
    assert (right["side"], right["molecule_ref"]) == ("right", "chebi:57642")
    assert [c.name for c in answer.sources] == ["UniProt", "Rhea"]
    assert answer.sources[1].revision == "2026_04"
    assert all(c.item_indices == (0, 1) for c in answer.sources)
    for row in answer.value:
        assert row["role"] is None and row["direction"] == "undefined"
        assert row["rhea_id"] == row["master_id"] == "RHEA:18585"
        assert row["stoichiometry"] == 1 and row["reference"] == "reaction"
        assert row["rule"] == "uniprot_rhea_participants@1"
        assert row["source_assertion_ids"] == [c.assertion_id for c in answer.sources]
    raw = Path("temp_data/rhea/18585.json").read_bytes()
    fact = rich.source_assertion_store.get(answer.sources[1].assertion_id)
    assert fact["subject_ref"] == "rhea:18585"
    assert fact["asserted_value"] == json.loads(raw)
    assert rich.quality["enrichments"][0]["checksum"] == sha256(raw).hexdigest()
    assert [e["source"] for e in rich.acquisition_trace["records"]] == ["Rhea"]
    assert rich.enrich(reaction_participants=True).pinned_ref() == rich.pinned_ref()
    assert rebuild_options(rich)["rhea"] is True
    path = str(tmp_path / "rich.json")
    rich.to_json(path)
    reopened = Card.from_json(path, expected_ref=rich.pinned_ref())
    assert reopened.get(reaction_participants=True, output="both") == answer
    assert reopened.prune(reaction_participants=True).pinned_ref() == pin
    assert reopened.prune(profile="identity@1").pinned_ref() == pin
    assert client.calls == ["RHEA:18585"]
    view = tmp_path / "coverage.json"
    rich.explore().view("coverage").save(view)
    sab.read_exploration(view)


def test_deposit_preserves_repeated_protein_copies_with_one_reaction_read():
    client = Client()
    indices, rows = sab.get(
        "1TCD",
        selection=[1, 0, 1],
        reaction_participants=True,
        return_indices=True,
        uniprot_client=FixtureUniProtClient(),
        rcsb_client=rcsb.FixtureRCSBClient(Path("temp_data/rcsb_structural_context")),
        rhea_client=client,
    )
    assert indices == [1, 0, 1]
    assert len(rows[0]) == 2 and rows[0] == rows[1] == rows[2]
    assert client.calls == ["RHEA:18585"]


def test_unselected_assertions_do_not_trigger_reads():
    base = protein()
    base.sections["annotations"].pop("catalytic_activity")
    client = Client()
    rich = base.enrich(reaction_participants=True, rhea_client=client)
    assert rich.proteins.reaction_participants(output="both").status == "not_queried"
    assert not client.calls


def test_one_shot_refresh_and_direct_lookup_agree():
    client = Client()
    rich = protein(rhea=True, rhea_client=client)
    rows = rich.get(reaction_participants=True)
    assert rich.prune(rhea=True).pinned_ref() == protein().pinned_ref()
    refreshed = rich.refresh(
        resolver=EntityResolver(FixtureUniProtClient()), rhea_client=client
    )
    assert refreshed.proteins.reaction_participants() == rows
    answers = sab.get(
        "P52270",
        uniprot_client=FixtureUniProtClient(),
        rhea_client=client,
        reaction_participants=True,
        catalytic_activity=True,
    )
    assert answers["reaction_participants"] == [rows]
    assert answers["catalytic_activity"] == [rich.get(catalytic_activity=True)]
    assert client.calls == ["RHEA:18585"] * 3
    with pytest.raises(ArgumentError):
        rich.enrich(rhea="yes")
    with pytest.raises(ArgumentError):
        rich.enrich(reaction_participants=True, rhea_client="Rhea")


def test_partial_capture_retries_only_missing_reaction_and_retains_directions():
    class Partial(Client):
        def reaction(self, identifier):
            if identifier == "RHEA:17937":
                self.calls.append(identifier)
                if self.calls.count(identifier) == 1:
                    raise ConnectorError("Synthetic interruption")
                return empty()
            return super().reaction(identifier)

    client = Partial()
    base = protein("P60174")
    rich = base.enrich(reaction_participants=True, rhea_client=client)
    assert client.calls == ["RHEA:18585", "RHEA:18586", "RHEA:18587", "RHEA:17937"]
    answer = rich.proteins.reaction_participants(output="both")
    assert answer.status == "partial"
    assert answer.coverage[0]["basis"]["unavailable_for"] == ["RHEA:17937"]
    first, _, forward, product, reverse, substrate = answer.value
    assert first["role"] is None
    assert [p["role"] for p in (forward, product, reverse, substrate)] == [
        "substrate",
        "product",
        "product",
        "substrate",
    ]
    assert forward["reference"] == "physiological_reaction"
    assert forward["direction"] == "left-to-right"
    assert reverse["direction"] == "right-to-left"
    assert forward["eco"][0]["id"] == "18562316" and "id" not in reverse["eco"][0]
    assert [s.item_indices for s in answer.sources] == [
        tuple(range(6)),
        (0, 1),
        (2, 3),
        (4, 5),
    ]
    again = rich.enrich(reaction_participants=True, rhea_client=client)
    assert client.calls[4:] == ["RHEA:17937"]
    after = again.proteins.reaction_participants(output="both")
    assert after.status == "known" and after.value == answer.value
    assert after.coverage[0]["basis"]["not_found"] == 1
    assert not again.plan_enrichment(rhea=True)["acquire"]
    assert again.prune(reaction_participants=True).pinned_ref() == base.pinned_ref()


def empty():
    data = json.loads(Path("temp_data/rhea/18585.json").read_bytes())
    data["results"]["bindings"] = []
    return dict(
        record=data,
        sha256=sha256(json.dumps(data).encode()).hexdigest(),
        retrieved_at="fixture",
        version="synthetic",
    )


def test_failed_read_and_empty_response_are_distinct():
    class Empty:
        def reaction(self, identifier):
            return empty()

    class Failed:
        def reaction(self, identifier):
            raise ConnectorError("Synthetic failure")

    missing = protein(rhea=True, rhea_client=Empty()).proteins.reaction_participants(
        output="both"
    )
    failed = protein(rhea=True, rhea_client=Failed()).proteins.reaction_participants(
        output="both"
    )
    assert missing.status == "not_stated" and missing.value == []
    assert failed.status == "unavailable" and failed.value is None


def altered(change):
    data = json.loads(Path("temp_data/P60174.json").read_bytes())
    first = next(
        c for c in data["comments"] if c["commentType"] == "CATALYTIC ACTIVITY"
    )
    data["comments"] = change(first)
    return sab.create_protein_card_from_json(data, "fixture")


def test_one_read_per_id_preserves_distinct_molecule_contexts():
    base = altered(lambda item: [dict(item, molecule=name) for name in ("A", "B")])
    client = Client()
    rich = base.enrich(rhea=True, rhea_client=client)
    assert client.calls == ["RHEA:18585", "RHEA:18586", "RHEA:18587"]
    answer = rich.proteins.reaction_participants(output="both")
    assert len(answer.value) == 12
    assert [r["molecule"] for r in answer.value[:4]] == ["A", "A", "B", "B"]
    assert (
        answer.value[0]["source_assertion_ids"][0]
        != answer.value[2]["source_assertion_ids"][0]
    )
    assert len(answer.sources) == 5


@pytest.mark.parametrize("ids", [[], ["RHEA-COMP:123"], ["RHEA:18585", "RHEA:17989"]])
def test_no_unique_parent_means_no_requests_even_for_a_named_direction(ids):
    def change(item):
        item["reaction"]["reactionCrossReferences"] = [
            {"database": "Rhea", "id": i} for i in ids
        ]
        return [item]

    client = Client()
    rich = altered(change).enrich(rhea=True, rhea_client=client)
    assert not client.calls
    assert rich.proteins.reaction_participants(output="both").status == "not_queried"


@pytest.mark.parametrize("wrong", ["direction", "parent"])
def test_mismatched_physiological_context_does_not_assign_roles(wrong):
    def change(item):
        item["physiologicalReactions"] = item["physiologicalReactions"][:1]
        if wrong == "direction":
            item["physiologicalReactions"][0]["directionType"] = "right-to-left"
        else:
            item["reaction"]["reactionCrossReferences"] = [
                {"database": "Rhea", "id": "RHEA:10192"}
            ]
        return [item]

    answer = (
        altered(change)
        .enrich(rhea=True, rhea_client=Client())
        .proteins.reaction_participants(output="both")
    )
    assert answer.status == "partial"
    assert all(row["role"] is None for row in answer.value)
    assert answer.coverage[0]["basis"]["unavailable_for"] == ["RHEA:18586"]


def test_cannot_substitute_a_foreign_or_changed_reaction():
    rich = protein(rhea=True, rhea_client=Client())
    for path in ("subject_ref", "asserted_value"):
        changed = deepcopy(rich)
        (fact,) = changed.source_assertion_store.find_by_field("reaction")
        fact[path] = "rhea:18586" if path == "subject_ref" else {}
        with pytest.raises(StorageError):
            changed.get(reaction_participants=True)


def test_recording_and_offline_replay_preserve_exact_participant_support(
    tmp_path, monkeypatch
):
    def serve(request, timeout):
        assert request.full_url.startswith(rhea.URL)
        reply = io.BytesIO(Path("temp_data/rhea/18585.json").read_bytes())
        reply.status = 200
        reply.headers = Message()
        reply.headers["Content-Type"] = "application/sparql-results+json"
        reply.headers["X-Release"] = "2026_04"
        return reply

    base = protein()
    archive = sab.RetrievalArchive(tmp_path / "archive.sqlite")
    monkeypatch.setattr(_http, "_urlopen", serve)
    monkeypatch.setattr(_http, "_wait", lambda *a: None)
    with archive.recording():
        rich = base.enrich(reaction_participants=True)
    monkeypatch.setattr(
        _http, "_urlopen", lambda *a, **k: pytest.fail("Replay escaped")
    )
    with archive.replaying():
        again = base.enrich(reaction_participants=True)
    assert (
        again.proteins.reaction_participants() == rich.proteins.reaction_participants()
    )
    assert again.quality["enrichments"] == rich.quality["enrichments"]
    assert len(again.quality["retrievals"]["records"]) == 1
