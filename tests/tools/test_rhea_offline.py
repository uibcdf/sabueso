"""Direct Rhea acquisition and separate molecular resolution from stated ChEBI IDs."""

import io
import json
import socket
from email.message import Message
from hashlib import sha256
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.errors import ArgumentError, ConnectorError
from sabueso.mappings import rhea as mapping
from sabueso.tools.db import _http, chebi, rhea

DATA = Path("temp_data/rhea")
RELEASE = "2026_04"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected network request")

    monkeypatch.setattr(socket.socket, "connect", forbidden)


@pytest.mark.parametrize(
    ("identifier", "direction", "roles"),
    [
        ("18585", "undefined", [None, None]),
        ("RHEA:18586", "left-to-right", ["substrate", "product"]),
        ("rhea:18587", "right-to-left", ["product", "substrate"]),
        ("18588", "bidirectional", [None, None]),
    ],
)
def test_quartet_keeps_master_sides_and_uses_only_explicit_roles(
    identifier, direction, roles
):
    client = rhea.FixtureRheaClient(version=RELEASE)
    result = rhea.get_reaction(identifier, client=client)
    number = identifier.split(":")[-1]
    reading = result["reaction"]
    assert reading["direction"] == direction and reading["master_id"] == "RHEA:18585"
    assert reading["rhea_id"] == result["query"]["identifier"] == "RHEA:" + number
    assert reading["rule"] == "rhea_reaction_participants@1"
    assert result["version"] == RELEASE and result["truncated"] is False
    raw = (DATA / (number + ".json")).read_bytes()
    assert result["sha256"] == sha256(raw).hexdigest()
    (fact,) = result["source_assertions"]
    assert fact["asserted_value"] == result["record"] == json.loads(raw)
    assert fact["id"] == reading["source_assertion_ids"][0]
    assert fact["subject_ref"] == "rhea:" + number
    (event,) = result["acquisition_trace"]["records"]
    assert event["source"] == "Rhea" and event["count"] == 2
    assert event["source_version"]["value"] == RELEASE
    assert any(
        item.get("doi") == "10.1093/nar/gkab1016" for item in event["bibliography"]
    )
    parts = reading["participants"]
    assert [p["side"] for p in parts] == ["left", "right"]
    assert [p["stoichiometry"] for p in parts] == [1, 1]
    assert [p["role"] for p in parts] == roles
    assert [p["molecule_ref"] for p in parts] == ["chebi:59776", "chebi:57642"]
    assert [p["name"] for p in parts] == [
        "D-glyceraldehyde 3-phosphate",
        "dihydroxyacetone phosphate",
    ]


def test_coefficients_generic_participants_and_transport_occurrences():
    def participants(identifier):
        return rhea.get_reaction(identifier, client=rhea.FixtureRheaClient())[
            "reaction"
        ]["participants"]

    rows = participants("10136")
    assert len(rows) == 4 and [
        (x["accession"], x["stoichiometry"]) for x in rows if x["stoichiometry"] != 1
    ] == [("CHEBI:36655", 2)]
    generic = [p for p in participants("17989") if p["class"] == "GenericPolypeptide"]
    assert len(generic) == 2 and all(p["molecule_ref"] is None for p in generic)
    transport = [p for p in participants("10192") if p["accession"] == "CHEBI:16189"]
    assert [(p["side"], p["location"]) for p in transport] == [
        ("left", "Out"),
        ("right", "In"),
    ]
    assert transport[0]["participant_id"] != transport[1]["participant_id"]


def write(tmp_path, data):
    dest = tmp_path / "rhea"
    dest.mkdir(exist_ok=True)
    (dest / "18585.json").write_text(json.dumps(data), encoding="utf-8")
    return rhea.FixtureRheaClient(tmp_path)


def native():
    return json.loads((DATA / "18585.json").read_bytes())


@pytest.mark.parametrize(
    ("predicate", "value"),
    [
        ("containsN", "n"),
        ("containsNminus1", "n-1"),
        ("containsNplus1", "n+1"),
        ("contains2n", "2n"),
    ],
)
def test_symbolic_coefficients_stay_symbolic(tmp_path, predicate, value):
    data = native()
    data["results"]["bindings"][0]["coefficient"]["value"] = mapping.RH + predicate
    reading = rhea.get_reaction("18585", client=write(tmp_path, data))["reaction"]
    assert reading["participants"][0]["stoichiometry"] == value


@pytest.mark.parametrize(
    "problem",
    [
        "wrong_id",
        "different_base",
        "chebi",
        "class_type",
        "duplicate",
        "missing_side",
        "extra_role",
        "bad_status",
        "wrong_order",
        "wrong_type",
        "compound",
        "coefficient",
        "column",
        "partial",
        "limit",
        "missing_coefficient",
    ],
)
def test_mixed_or_incomplete_records_raise_instead_of_returning_a_partial_reaction(
    tmp_path, problem
):
    data = native()
    rows = data["results"]["bindings"]
    a, b = rows
    if problem == "wrong_id":
        a["id"]["value"] = "RHEA:18586"
    elif problem == "different_base":
        b["base"]["value"] = mapping.RH + "18586"
    elif problem == "chebi":
        a["chebi"] = b["chebi"]
    elif problem == "class_type":
        b["type"]["value"] = mapping.RH + "DirectionalReaction"
    elif problem == "duplicate":
        rows[1] = a
    elif problem == "missing_side":
        b["order"] = a["order"]
        b["side"] = a["side"]
    elif problem == "extra_role":
        b["role"]["value"] = mapping.RH + "products"
    elif problem == "bad_status":
        b["status"]["value"] = mapping.RH + "Obsolete"
    elif problem == "wrong_order":
        a["order"] = b["order"]
    elif problem == "wrong_type":
        b["accession"]["type"] = "uri"
    elif problem == "compound":
        a["compound"] = b["compound"]
    elif problem == "coefficient":
        b["coefficient"]["value"] = mapping.RH + "contains0"
    elif problem == "column":
        data["head"]["vars"].remove("name")
    elif problem == "partial":
        rows.pop()
    elif problem == "limit":
        rows *= mapping.LIMIT
    else:
        del a["coefficient"]
    with pytest.raises(ConnectorError) as caught:
        rhea.get_reaction("18585", client=write(tmp_path, data))
    assert caught.value.acquisition_trace["records"][0]["outcome"] == "failed"


def test_invalid_identifier_unavailable_fixture_empty_result_and_duplicate_json(
    tmp_path,
):
    client = rhea.FixtureRheaClient(tmp_path)
    for bad in ["RHEA-COMP:18585", "001", "RHEA:0", "18585 }", "CHEBI:59776"]:
        with pytest.raises(ArgumentError):
            rhea.get_reaction(bad, client=client, skip_digestion=True)
    with pytest.raises(ConnectorError) as caught:
        rhea.get_reaction("18585", client=client)
    assert caught.value.acquisition_trace["records"][0]["outcome"] == "unavailable"
    data = native()
    data["results"]["bindings"] = []
    result = rhea.get_reaction("18585", client=write(tmp_path, data))
    assert result["reaction"] is None and result["source_assertions"] == []
    assert result["acquisition_trace"]["records"][0]["outcome"] == "empty"
    (tmp_path / "rhea/18585.json").write_text(
        '{"head":{}, "head":{}}', encoding="utf-8"
    )
    with pytest.raises(ConnectorError):
        rhea.get_reaction("18585", client=client)


def test_injected_client_cannot_change_the_requested_direction():
    class Client:
        def reaction(self, identifier):
            return rhea.FixtureRheaClient().reaction("18587")

    with pytest.raises(ConnectorError):
        rhea.get_reaction("18586", client=Client())


@pytest.mark.parametrize(
    "status,media", [(200, "text/html"), (206, "application/json")]
)
def test_wrong_content_or_partial_http_response_is_a_failed_read(
    monkeypatch, status, media
):
    def serve(request, timeout):
        reply = io.BytesIO((DATA / "18585.json").read_bytes())
        reply.status = status
        reply.headers = Message()
        reply.headers["Content-Type"] = media
        return reply

    monkeypatch.setattr(_http, "_urlopen", serve)
    with pytest.raises(ConnectorError) as caught:
        rhea.get_reaction("18585")
    assert caught.value.acquisition_trace["records"][0]["outcome"] == "failed"


def test_tctim_explicit_lookup_then_separate_cards_with_archive_replay(
    tmp_path, monkeypatch
):
    calls = []

    def serve(request, timeout):
        url = urlparse(request.full_url)
        headers = Message()
        if url.hostname == "sparql.rhea-db.org":
            assert parse_qs(url.query)["query"] == [mapping.query_for("18585")]
            headers["Content-Type"] = "application/sparql-results+json"
            headers["X-Release"] = RELEASE
            name = "18585"
        else:
            assert request.full_url == chebi.COMPOUNDS
            (ref,) = json.loads(request.data)["chebi_ids"]
            name = "chebi-" + ref.split(":")[1]
            headers["Content-Type"] = "application/json"
        calls.append(name)
        reply = io.BytesIO((DATA / (name + ".json")).read_bytes())
        reply.status = 200
        reply.headers = headers
        return reply

    monkeypatch.setattr(_http, "_urlopen", serve)
    monkeypatch.setattr(_http, "_wait", lambda *args: None)
    protein = sab.create_protein_card_from_file("temp_data/P52270.json", "fixture")
    before = protein.pinned_ref()
    (reaction,) = protein.get(catalytic_activity=True)
    assert not calls
    archive = sab.RetrievalArchive(tmp_path / "control.sqlite")
    with archive.recording():
        result = rhea.get_reaction(reaction["rhea_id"])
        assert calls == ["18585"]
        parts = result["reaction"]["participants"]
        # The order of UniProt cross-references does not place compounds on sides.
        assert [
            r["id"] for r in reaction["cross_references"] if r["database"] == "ChEBI"
        ] == [p["accession"] for p in reversed(parts)]
        cards = [sab.get_card(p["molecule_ref"], unichem=False) for p in parts]
    assert calls == ["18585", "chebi-59776", "chebi-57642"]
    assert protein.pinned_ref() == before
    assert [c.get(chebi_id=True) for c in cards] == ["CHEBI:59776", "CHEBI:57642"]
    for card in cards:
        key = card.get(inchikey=True, output="both")
        assert key.status == "known" and key.value == card.id.split(":")[-1]
        (source,) = key.sources
        assert source.name == "ChEBI" and source.record_id == card.get(chebi_id=True)
    assert [c.id.split(":")[-1] for c in cards] == [
        "LXJXRIRHZLFYRP-VKHMYHEASA-L",
        "GNGACRATGGDKBX-UHFFFAOYSA-L",
    ]
    monkeypatch.setattr(
        _http, "_urlopen", lambda *a, **k: pytest.fail("Replay escaped")
    )
    with archive.replaying():
        again = rhea.get_reaction("18585")
        for key in ("version", "record", "source_assertions", "reaction", "sha256"):
            assert again[key] == result[key]
        assert again["acquisition_trace"]["records"][0]["access"] == "replay"
        for part, card in zip(parts, cards, strict=True):
            path = str(tmp_path / (part["accession"] + ".json"))
            card.to_json(path)
            original = Card.from_json(path, expected_ref=card.pinned_ref())
            rebuilt = sab.get_card(part["molecule_ref"], unichem=False)
            assert sab.get_card(part["accession"], unichem=False).id == original.id
            (event,) = rebuilt.acquisition_trace["records"]
            assert event["source"] == "ChEBI" and event["access"] == "replay"
            a, b = original.to_dict(), rebuilt.to_dict()
            assert a["quality"]["retrievals"].pop("mode") == "record"
            assert b["quality"]["retrievals"].pop("mode") == "replay"
            assert a == b
