"""Source dependencies and support scoped to the retained declaration (#172)."""

import json
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.errors import ArgumentError
from sabueso.core.source_assertion_store import make_source_assertion

FIELD = "annotations.subunit"
DATA = Path("temp_data")


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Source support may only read the supplied capture.")

    monkeypatch.setattr("socket.socket.connect", forbidden)


def synthetic(accession="LEFT"):
    return Card(
        meta={
            "card_id": "sabueso:protein:uniprot:" + accession,
            "entity_type": "protein",
        }
    )


def statement(
    card,
    eco,
    *,
    source="UniProt",
    record=None,
    value="Homodimer",
    subject=None,
    path=FIELD,
    molecule=None,
):
    native = card.id.split(":", 2)[2]
    a = make_source_assertion(
        path,
        value,
        source,
        record or native.split(":")[1],
        "original time",
        subject_ref=subject or native,
    )
    a["source"]["version"] = "v1"
    a["source_metadata"] = {"eco": eco}
    if molecule:
        a["source_metadata"]["molecule"] = molecule
    return card.source_assertion_store.add(a)


def test_same_automatic_rule_across_two_subjects_survives_reopening(tmp_path):
    reports = []
    for accession in ("LEFT", "RIGHT"):
        c = synthetic(accession)
        entry = {"code": "ECO:0000256", "source": "ARBA", "id": "ARBA00011738"}
        ref = statement(c, [entry])
        c.set(FIELD, ["Homodimer"], [ref])
        pin, original = c.pinned_ref(), c.to_dict()
        read = c.annotation_support(FIELD)
        reports.append(read)
        assert read["rule"]["rule"] == "annotation_support@1"
        assert read["rule"]["inputs"] == [pin]
        assert read["status"] == "known"
        (d,) = read["declarations"]
        assert d["basis"] == "automatic"
        assert d["dependency_keys"] == ["ARBA:ARBA00011738"]
        (row,) = d["source_assertions"]
        assert row["source_assertion_ref"] == f"{pin}#{ref}"
        assert row["version"] == "v1"
        assert row["evidence"][0]["native"] == entry
        assert c.to_dict() == original
        path = tmp_path / (accession + ".json")
        c.to_json(str(path))
        assert (
            Card.from_json(str(path), expected_ref=pin).annotation_support(FIELD)
            == read
        )
        row["source_metadata"]["eco"].clear()
        assert c.pinned_ref() == pin
    assert reports[0]["card_ref"] != reports[1]["card_ref"]


def test_real_mixed_and_single_source_statements_share_a_reference():
    c = sab.create_protein_card_from_file(DATA / "P60174.json", "fixture")
    before = c.explain_oligomer()
    (d,) = c.annotation_support(FIELD)["declarations"]
    assert d["basis"] == "mixed"
    assert d["dependency_keys"] == [
        "PROSITE-ProRule:PRU10127",
        "pubmed:18562316",
        "pubmed:8061610",
    ]
    assert [e["basis"] for e in d["source_assertions"][0]["evidence"]] == [
        "inference",
        "experimental",
        "experimental",
    ]
    first, second = c.annotation_support("annotations.catalytic_activity")[
        "declarations"
    ]
    assert first["basis"] == "experimental" and first["dependency_keys"] == [
        "pubmed:18562316"
    ]
    assert second["basis"] == "inference" and second["dependency_keys"] == [
        "uniprot:P00939"
    ]
    assert c.explain_oligomer() == before


def test_reference_sharing_does_not_supply_a_missing_experiment():
    c = synthetic()
    direct = statement(c, [{"code": "ECO:0000269", "source": "PubMed", "id": "123"}])
    curated = statement(c, [], source="Literature", record="pubmed:123")
    c.set(FIELD, ["Homodimer"], [direct, curated])
    (d,) = c.annotation_support(FIELD)["declarations"]
    assert d["dependency_keys"] == ["pubmed:123"]
    assert d["support_status"] == "partial"
    first, second = d["source_assertions"]
    assert (first["basis"], second["basis"]) == ("experimental", "unknown")
    assert first["dependency_keys"] == second["dependency_keys"]


def test_molecule_restriction_and_unrecognized_text_survive_the_short_value(tmp_path):
    raw = json.loads((DATA / "P52270.json").read_text())
    row = next(x for x in raw["comments"] if x["commentType"] == "SUBUNIT")
    row["molecule"] = "Isoform A"
    raw["comments"].append(
        {
            "commentType": "SUBUNIT",
            "molecule": "Isoform B",
            "texts": [{"value": "Synthetic free text"}],
        }
    )
    path = tmp_path / "input.json"
    path.write_text(json.dumps(raw))
    c = sab.create_protein_card_from_file(path, "fixture")
    a, b = c.annotation_support(FIELD)["declarations"]
    assert a["molecules"] == ["Isoform A"] and b["molecules"] == ["Isoform B"]
    assert b["value"] == "Synthetic free text"
    assert a["source_assertions"][0]["asserted_value"]["comment"] == row
    assert a["basis"] == "unknown" and a["support_status"] == "missing"


def test_conflicts_and_unselected_assertions_do_not_vote():
    c = synthetic()
    selected = statement(c, [{"code": "ECO:0000305"}])
    other = statement(
        c, [{"code": "ECO:0000269", "source": "PubMed", "id": "123"}], value="Monomer"
    )
    c.set(FIELD, ["Homodimer"], [selected])
    c.quality["conflicts"] = [
        {"field": FIELD, "source_assertion_ids": [[selected], [other]]}
    ]
    c.quality["alternatives"] = [
        {"field": FIELD, "values": [{"source_assertion_ids": ["SA_missing"]}]}
    ]
    r = c.annotation_support(FIELD)
    assert r["status"] == "conflicting"
    assert r["conflicts"] == c.quality["conflicts"]
    assert r["alternatives"] == c.quality["alternatives"]
    assert r["declarations"][0]["basis"] == "inference"
    assert r["declarations"][0]["dependency_keys"] == []
    assert {a["id"] for a in r["other_assertions"]} == {other, "SA_missing"}
    assert r["gaps"] == [{"reason": "missing_source_assertion", "id": "SA_missing"}]


@pytest.mark.parametrize(
    "change",
    [
        {"subject": "uniprot:OTHER"},
        {"path": "annotations.function"},
        {"value": "Monomer"},
    ],
)
def test_a_reference_alone_cannot_promote_an_unrelated_statement(change):
    c = synthetic()
    ref = statement(c, [{"code": "ECO:0000269"}], **change)
    c.set(FIELD, ["Homodimer"], [ref])
    r = c.annotation_support(FIELD)
    assert r["status"] == "unavailable" and r["gaps"]
    assert r["declarations"][0]["source_assertions"] == []
    assert r["other_assertions"][0]["id"] == ref


def test_unqueried_unstated_and_unqualified_are_different():
    c = sab.create_protein_card_from_file(DATA / "P52270.json", "fixture")
    assert c.annotation_support("annotations.essentiality")["status"] == "not_queried"
    assert c.annotation_support(FIELD)["declarations"][0]["support_status"] == "missing"
    assert synthetic().annotation_support(FIELD)["status"] == "unknown_coverage"
    c.sections["annotations"].pop("subunit")
    c.source_assertion_store.store = {
        k: v
        for k, v in c.source_assertion_store.store.items()
        if v["field_path"] != FIELD
    }
    assert c.annotation_support(FIELD)["status"] == "not_stated"


@pytest.mark.parametrize("code", ["ECO:9999999", None, 42, ["ECO:0000269"]])
def test_local_evidence_numbers_and_unsupported_codes_remain_literal(code):
    c = synthetic()
    raw = {"code": code, "source": "Reference", "id": "Ref.1"}
    c.set(FIELD, ["Homodimer"], [statement(c, [raw])])
    (d,) = c.annotation_support(FIELD)["declarations"]
    assert d["basis"] == "unknown" and d["dependency_keys"] == []
    assert d["source_assertions"][0]["evidence"][0]["native"] == raw


@pytest.mark.parametrize(
    "path",
    [None, 1, [], "annotations..subunit", "annotations", "annotations.subunit.value"],
)
@pytest.mark.parametrize("skip", [False, True])
def test_invalid_field_paths(path, skip):
    c = sab.create_protein_card_from_file(DATA / "P52270.json", "fixture")
    with pytest.raises(ArgumentError):
        c.annotation_support(path, skip_digestion=skip)


def test_duplicate_text_does_not_join_two_scoped_assertions_by_order():
    c = synthetic()
    refs = [
        statement(c, [{"code": code}], record=scope, molecule=scope)
        for code, scope in (("ECO:0000256", "A"), ("ECO:0000269", "B"))
    ]
    c.set(FIELD, ["Homodimer", "Homodimer"], refs)
    r = c.annotation_support(FIELD)
    assert all(d["basis"] == "unknown" for d in r["declarations"])
    assert {a["molecule"] for a in r["other_assertions"]} == {"A", "B"}
    assert [
        g["candidate_ids"] for g in r["gaps"] if g["reason"] == "ambiguous_occurrence"
    ] == [refs, refs]
