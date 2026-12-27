"""Changes, regulation and scoped activities without new acquisition."""

import json
import socket
from copy import deepcopy
from pathlib import Path

import pytest
import pyunitwizard as puw

import sabueso as sab
from sabueso._private.smonitor.warnings import (
    CuratedDisagreementWarning,
    EnrichmentFailedWarning,
)
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import brenda, uniprot
from tools.sabio_rk_example import entry, write


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def block(*args, **kwargs):
        pytest.fail("The report must only use retained observations.")

    monkeypatch.setattr(socket.socket, "connect", block)


def card(accession="P52270", **options):
    return sab.get_card(
        accession, resolver=EntityResolver(FixtureUniProtClient()), **options
    )


def test_conditional_variant_keeps_all_clauses_at_feature_scope(tmp_path):
    c = card("P60174")
    pin = c.pinned_ref()
    report = c.functional_effects()
    assert report["rule"] == "protein_functional_effects@1"
    assert report["ligand_report_rule"] == "protein_ligand_report@1"
    assert len(report["sequence_changes"]) == 8
    (change,) = [x for x in report["sequence_changes"] if x["positions"] == [105]]
    assert change["kind"] == "natural_variant"
    assert change["annotation"]["substitution"] == {
        "original": "E",
        "alternatives": ["D"],
    }
    assert change["description_parts"][1:3] == [
        "no effect on triose-phosphate isomerase activity",
        "changed protein homodimerization activity",
    ]
    assert "temperature-dependent" in change["description_parts"][3]
    topics = change["description_topics"]
    assert topics["rule"] == "mutation_description_topics@1"
    assert topics["part_indices"] == {
        "activity": [1, 2, 3],
        "oligomerization": [2, 3],
        "stability": [3],
    }
    assert topics["unindexed"] == [0, 4]
    (support,) = change["support"]
    assert support["sequence_version"] == 4
    assert support["eco"][0]["id"] == "18562316"
    fact = c.source_assertion_store.get(support["source_assertion_id"])
    assert fact["asserted_value"]["description"] == change["annotation"]["description"]
    assert report["status"]["activity_regulation"] == "not_stated"
    assert report["by_role"] == {"inhibitor": [], "activator": []}
    assert report["catalytic_activity"][0]["source_assertion_ids"]
    path = str(tmp_path / "protein.json")
    c.to_json(path)
    assert Card.from_json(path, expected_ref=pin).functional_effects() == report
    support["eco"].clear()
    change["annotation"].clear()
    assert c.pinned_ref() == pin


def test_disagreement_stays_visible_with_separate_support():
    c = card("P60174")
    with pytest.warns(CuratedDisagreementWarning):
        c.add_literature_assertion(
            "features_positional.natural_variant",
            {
                "start": 105,
                "substitution": {"original": "E", "alternatives": ["D"]},
                "description": "Synthetic alternative description",
            },
            "pubmed:1",
            "fixture",
            locator="Example table",
        )
    report = c.functional_effects()
    assert report["status"]["sequence_changes"] == "conflicting"
    assert report["conflicts"][0]["type"] == "curated_difference"
    rows = [
        r
        for r in report["sequence_changes"]
        if r["annotation"]["location"]["sequence"]["start"] == 105
    ]
    assert all(r["positions"] is None for r in rows)
    assert len(rows) == 2
    by_source = {r["support"][0]["source"]["name"]: r for r in rows}
    assert by_source["Literature"]["support"][0]["locator"] == "Example table"
    assert by_source["Literature"]["description_parts"] == [
        "Synthetic alternative description"
    ]
    assert len(by_source["UniProt"]["description_parts"]) == 5
    assert by_source["Literature"]["description_topics"]["part_indices"] == {}
    conflicting = [r for r in c.mutation_table() if r["source_start"] == 105]
    assert len(conflicting) == 2
    assert all(
        r["positions"] is None and r["reading_status"] == "conflicting"
        for r in conflicting
    )
    assert {r["source"]: r["source_locators"] for r in conflicting} == {
        "UniProt": "",
        "Literature": "Example table",
    }


def test_topics_keep_null_conditional_and_unrecognized_wording():
    from sabueso.core.functional_effects import _topics

    assert _topics([])["part_indices"] == {}
    result = _topics(
        [
            "no effect on binding",
            "expression depends on conditions",
            "interactivity",
            "reduced affinity and stability",
        ]
    )
    assert result["part_indices"] == {
        "binding": [0, 3],
        "expression": [1],
        "stability": [3],
    }
    assert result["unindexed"] == [2]
    assert "direction" not in result


def test_regulation_on_card_deck_and_direct_query():
    c = card("P52789")
    answer = c.get(activity_regulation=True, output="both")
    assert answer.status == "known"
    (item,) = answer.value
    assert item["text"] == c.get("annotations.activity_regulation")["value"][0]
    assert item["molecule"] is None and item["eco"][0]["id"] == "26985301"
    assert answer.sources[0].item_indices == (0,)
    assert Deck([c, card()]).proteins.activity_regulation() == [answer.value, []]
    (direct,) = sab.get(
        "uniprot_id:P52789",
        activity_regulation=True,
        uniprot_client=FixtureUniProtClient(),
        output="both",
    )
    assert direct.value == answer.value
    report = c.functional_effects()
    assert report["activity_regulation"][0]["source_assertion_ids"] == [
        direct.sources[0].assertion_id
    ]
    # Free text about inhibition cannot identify a compound or a reaction.
    assert not report["by_role"]["inhibitor"]


def test_equal_text_separate_isoforms_and_experimental_feature():
    text = "No effect in this assay"
    record = json.loads(Path("temp_data/P52270.json").read_text())
    record["comments"] = [
        {
            "commentType": "ACTIVITY REGULATION",
            "molecule": label,
            "texts": [
                {
                    "value": text,
                    "evidences": [
                        {
                            "evidenceCode": "ECO:0000269",
                            "source": "PubMed",
                            "id": str(i),
                        }
                    ],
                }
            ],
        }
        for i, label in enumerate(("Isoform A", "Isoform B"), 1)
    ]
    record["features"] = [
        {
            "type": "Mutagenesis",
            "description": "Example change in combination with another change",
            "location": {"start": {"value": 1}, "end": {"value": 1}},
            "alternativeSequence": {
                "originalSequence": "M",
                "alternativeSequences": ["A", "G"],
            },
        }
    ]
    c = uniprot.create_protein_card_from_json(record, "synthetic")
    answer = c.get(activity_regulation=True, output="both")
    assert [v["text"] for v in answer.value] == [text, text]
    assert {(v["molecule"], v["eco"][0]["id"]) for v in answer.value} == {
        ("Isoform A", "1"),
        ("Isoform B", "2"),
    }
    assert len(answer.sources) == 2
    for citation in answer.sources:
        (i,) = citation.item_indices
        fact = c.source_assertion_store.get(citation.assertion_id)
        assert (
            fact["asserted_value"]["comment"]["molecule"] == answer.value[i]["molecule"]
        )
    (change,) = c.functional_effects()["sequence_changes"]
    assert change["kind"] == "mutagenesis"
    assert change["annotation"]["substitution"]["alternatives"] == ["A", "G"]
    assert change["description_parts"] == [record["features"][0]["description"]]
    (feature,) = c.mutation_table()
    assert feature["alternatives"] == "A; G"
    assert feature["description"] == change["description_parts"][0]
    assert not feature["effect_topics"]
    c.set(
        "annotations.activity_regulation",
        ["unbacked", text],
        [answer.sources[0].assertion_id],
    )
    partial = c.get(activity_regulation=True, output="both")
    assert partial.status == "partial"
    assert partial.value == [answer.value[0]]
    fact = c.source_assertion_store.get(answer.sources[0].assertion_id)
    fact["source_metadata"]["molecule"] = "Unrelated chain"
    assert c.get(activity_regulation=True, output="both").status == "unavailable"


def experiment(key, role="Inhibitor"):
    row = entry(key)
    row["reaction"]["species"].append(
        {"compound": {"id": 20, "name": "A"}, "role": role, "stoch_value": "1"}
    )
    parameters = row["kineticlaw"]["parameter"]
    parameters[1]["species"]["species_ref_type"] = "Species"
    parameters.append(
        {
            **deepcopy(parameters[1]),
            "name": "constant",
            "role": "Constant",
            "parameter_type": {"name": "Ki"},
            "species": {
                "species_key": "1 | A | Inhibitor",
                "species_ref_type": "Species",
            },
            "start_value": 12,
            "end_value": None,
            "standard_deviation": 2,
        }
    )
    return row


def test_roles_and_parameters_stay_in_experiment_with_full_construct(tmp_path):
    first, second = experiment(1), experiment(2, "Activator")
    second["enzyme_description"].update(
        wildtype="Mutant", mutant_spec="Two changes together"
    )
    c = card(
        sabio_rk=True,
        sabio_rk_client=write(tmp_path, first, second),
        brenda=True,
        brenda_client=brenda.FixtureBrendaClient(),
    )
    report = c.functional_effects()
    roles = report["by_role"]
    assert len(roles["inhibitor"]) == 5
    assert {
        r["compound_id"] for r in roles["inhibitor"] if r["source"] == "BRENDA"
    } == {"107236", "1690", "64951", "80996"}
    (inhibitor,) = [r for r in roles["inhibitor"] if r["source"] == "SABIO-RK"]
    assert inhibitor["entry_id"] == 1 and inhibitor["parameter_indices"] == [2]
    (activator,) = roles["activator"]
    assert activator["entry_id"] == 2 and activator["parameter_indices"] == []
    a, b = report["enzyme_kinetics"]
    assert a["participant_rule"] == "sabio_rk_participant_parameters@1"
    assert inhibitor["source_assertion_ids"] == a["source_assertion_ids"]
    assert [p["participant_index"] for p in a["parameters"]] == [None, 0, 2]
    assert a["parameters"][0]["participant_status"] == "not_stated"
    p = a["parameters"][2]
    assert puw.get_value(p["start"], to_unit="micromolar") == 12
    assert puw.get_value(p["standard_deviation"], to_unit="micromolar") == 2
    assert b["parameters"][2]["participant_status"] == "unmatched"
    assert b["construct"]["description"] == "Two changes together"
    assert report["status"]["sequence_changes"] == "not_stated"
    assert "participant_index" not in c.get(enzyme_kinetics=True)[0]["parameters"][2]
    assert report["items"] == []
    path = str(tmp_path / "experiments.json")
    c.to_json(path)
    assert (
        Card.from_json(path, expected_ref=c.pinned_ref()).functional_effects() == report
    )


@pytest.mark.parametrize(
    "case,expected",
    [
        ("duplicate", "ambiguous"),
        ("literal", "unmatched"),
        ("type", "unsupported_reference"),
        ("missing_type", "unsupported_reference"),
        ("stoichiometry", "unmatched"),
    ],
)
def test_no_assignment_by_name_or_endpoint(tmp_path, case, expected):
    row = experiment(1)
    participants = row["reaction"]["species"]
    species = row["kineticlaw"]["parameter"][2]["species"]
    if case == "duplicate":
        participants.append({**participants[2], "compound": {"name": "A", "id": 21}})
    elif case == "literal":
        species["species_key"] = "1 | a | Inhibitor"
    elif case == "type":
        species["species_ref_type"] = "Other"
    elif case == "missing_type":
        del species["species_ref_type"]
    else:
        participants[2]["stoch_value"] = "2"
    report = card(
        sabio_rk=True, sabio_rk_client=write(tmp_path, row)
    ).functional_effects()
    p = report["enzyme_kinetics"][0]["parameters"][2]
    assert p["participant_status"] == expected and p["participant_index"] is None
    assert all(r["parameter_indices"] == [] for r in report["by_role"]["inhibitor"])


def test_missing_or_unverifiable_support_is_not_a_negative_result(tmp_path):
    assert card().functional_effects()["status"]["enzyme_kinetics"] == "not_queried"
    client = write(tmp_path)
    assert (
        card(sabio_rk=True, sabio_rk_client=client).functional_effects()["status"][
            "enzyme_kinetics"
        ]
        == "not_stated"
    )
    (tmp_path / "P52270.json").write_text("invalid")
    with pytest.warns(EnrichmentFailedWarning):
        failed = card(sabio_rk=True, sabio_rk_client=client)
    assert failed.functional_effects()["status"]["enzyme_kinetics"] == "unavailable"
    c = card(
        sabio_rk=True,
        sabio_rk_client=write(tmp_path, experiment(1)),
        brenda=True,
        brenda_client=brenda.FixtureBrendaClient(),
    )
    for field in ("enzyme_kinetics", "enzyme_modulators"):
        for key in c.get("annotations." + field)["source_assertion_ids"]:
            c.source_assertion_store.get(key)["subject_ref"] = "uniprot:P60174"
    report = c.functional_effects()
    assert report["by_role"]["inhibitor"] == []
    assert (
        report["enzyme_kinetics"][0]["parameters"][2]["participant_status"]
        == "unsupported_record"
    )
    assert report["enzyme_modulators"][0]["record_status"] == "unsupported_record"
    assert report["status"]["enzyme_kinetics"] == "unavailable"
    assert report["status"]["enzyme_modulators"] == "unavailable"


def test_opposing_roles_and_missing_ligand_names_survive():
    from sabueso.core.aggregator import build_card_from_mapping
    from sabueso.core.merge import merge_mapping_results
    from sabueso.mappings.brenda import map_modulators
    from sabueso.mappings.uniprot import map_protein

    protein = map_protein({"primaryAccession": "Q9P2T1"}, "synthetic identifier only")
    mapping = map_modulators(
        brenda.get_modulators("Q9P2T1", client=brenda.FixtureBrendaClient())
    )
    c = build_card_from_mapping(
        merge_mapping_results([protein, mapping]),
        meta={"entity_type": "protein"},
        card_id="sabueso:protein:uniprot:Q9P2T1",
    )
    report = c.functional_effects()
    ids = set()
    for role in ("inhibitor", "activator"):
        (item,) = [r for r in report["by_role"][role] if r["compound_id"] == "174770"]
        assert item["source"] == "BRENDA" and item["name"] is None
        ids.update(item["source_assertion_ids"])
    assert len(ids) == 2 and not report["items"]


def test_report_accepts_only_protein_and_optional_ligand_deck():
    with pytest.raises(ArgumentError):
        Card(meta={"entity_type": "small_molecule"}).functional_effects()
    with pytest.raises(ArgumentError):
        card().functional_effects("bad")
