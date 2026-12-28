"""Activity statements, independent conditions and source-scoped kinetic comparisons."""

from collections import Counter
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest
import pyunitwizard as puw

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError
from sabueso.resolver import EntityResolver, FixtureRCSBClient, FixtureUniProtClient
from sabueso.tools.db import brenda, chembl, pdbe_kb
from tools.sabio_rk_example import entry, write

DATA = Path("temp_data")


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("Unexpected network acquisition")

    monkeypatch.setattr("socket.socket.connect", deny)


def protein(accession="P52270", **options):
    return sab.get_card(
        accession, resolver=EntityResolver(FixtureUniProtClient()), **options
    )


def clients():
    return dict(
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA),
        brenda_client=brenda.FixtureBrendaClient(),
    )


def test_catalogue_and_local_coverage_distinguish_unrequested_and_unstated_sources():
    card = protein()
    info = card.describe_property("enzyme_activity")
    assert info["direct_sources"] == ["UniProt", "PDBe-KB", "ChEMBL", "BRENDA"]
    assert info["additional_sources"]["SABIO-RK"] == "sabio_rk"
    answer = card.get(enzyme_activity=True, output="both")
    assert answer.status == "not_stated" and answer.value == []
    sections = answer.binding["activity_sections"]
    assert sections["mutation_effects"]["status"] == "not_stated"
    assert sections["activity_regulation"]["status"] == "not_stated"
    assert sections["kinetic_participants"]["status"] == "not_queried"
    assert sections["ligand_effects"]["status"] == "not_queried"
    rows = sab.enzyme_activity_table(answer)
    assert not rows and rows.explain()["reason"] == "not_stated"
    kinetics = sab.enzyme_activity_table(answer, category="kinetics")
    assert not kinetics and kinetics.explain()["reason"] == "not_queried"
    assert kinetics.explain()["inputs"][0]["status"] == "not_stated"
    assert kinetics.explain()["section_statuses"] == {
        "kinetic_participants": ["not_queried"]
    }
    assert (
        card.enzyme_activity_table(category="mutation").explain()["reason"]
        == "not_stated"
    )
    assert set(card.plan_enrichment(enzyme_activity=True)["sources"]) == set(
        info["enrichment_sources"]
    )
    rich = card.enrich(enzyme_activity=True, **clients())
    assert len(rich.proteins.enzyme_activity()) == 13
    assert rich.prune(enzyme_activity=True).pinned_ref() == card.pinned_ref()


def test_direct_shared_requests_roles_and_copies_are_not_independent_measurements():
    options = clients()
    calls = []
    for key, method in (
        ("chembl_client", "bioactivities"),
        ("brenda_client", "modulators"),
        ("pdbe_kb_client", "ligand_sites"),
    ):
        client = options[key]
        calls.append(Mock(wraps=getattr(client, method)))
        setattr(client, method, calls[-1])
    unused = Mock()
    indices, columns = sab.get(
        "1TCD",
        selection=[1, 0, 1],
        return_indices=True,
        enzyme_activity=True,
        inhibitors=True,
        output="both",
        rcsb_client=FixtureRCSBClient(DATA / "rcsb_structural_context"),
        uniprot_client=FixtureUniProtClient(),
        sabio_rk_client=unused,
        **options,
    )
    assert indices == [1, 0, 1]
    assert not unused.mock_calls
    for call in calls:
        call.assert_called_once()
    answers = columns["enzyme_activity"]
    assert answers[0] == answers[2]
    assert all(
        a.status == "known" and a.selection_rule == "protein_enzyme_activity@1"
        for a in answers
    )
    table = sab.enzyme_activity_table(answers)
    assert len(table) == len(columns["inhibitors"][0].value) == 13
    assert Counter(r["source"] for r in table) == {"ChEMBL": 9, "BRENDA": 4}
    assert all(r["protein_indices"] == "1; 0" for r in table)
    assert table == sab.enzyme_activity_table(answers, category="inhibitor")
    assert not sab.enzyme_activity_table(answers, category="activator")
    (bts,) = [
        r
        for r in table
        if r["assay"] == "CHEMBL5138431" and r["molecule_ref"] == "chembl:CHEMBL1161789"
    ]
    assert bts["value"].to("micromolar").magnitude == pytest.approx(33)
    assert bts["endpoint"] == "IC50" and bts["effect_scope"] == "assay_action"
    assert bts["pubmed"] == "35189560" and "substrate" in bts["assay_description"]
    (role,) = [r for r in table if r["compound_id"] == "80996"]
    assert role["value"] is None and role["shared_pubmed"] == "15321726"
    assert role["effect_scope"] == "enzyme_role" and not role["pubmed"]
    first = answers[0]
    for i, record in enumerate(first.value):
        assert set(record["source_assertion_ids"]) <= {
            s.assertion_id for s in first.sources if i in s.item_indices
        }
    before = deepcopy(first)
    bts["value"].ito("molar")
    assert first == before


def test_regulation_and_mutation_mentions_keep_their_original_feature_and_references(
    tmp_path,
):
    human, hexokinase = protein("P60174"), protein("P52789")
    original = human.proteins.mutation_effects(output="both")
    reading = human.proteins.enzyme_activity(output="both")
    (record,) = reading.value
    assert record["effect_scope"] == "activity_mention" and record["positions"] == [105]
    assert record["source_index"] != 0
    assert record["annotation"] == original.value[record["source_index"]]["annotation"]
    assert all(s.item_indices == (0,) for s in reading.sources)
    assert {s.assertion_id for s in reading.sources} == set(
        record["source_assertion_ids"]
    )
    assert human.get(enzyme_activity=True, output="source") == reading.sources
    assert reading.binding["activity_sections"]["mutation_effects"]["input_count"] == 8
    (row,) = human.enzyme_activity_table(category="mutation")
    assert (
        "no effect" in row["description"]
        and "temperature-dependent" in row["description"]
    )
    assert row["positions"] == "105" and "18562316" in row["pubmed"]
    assert row["role"] is None and row["value"] is None
    deck = Deck([human, hexokinase, human])
    rows = deck.proteins.enzyme_activity_table()
    assert Counter(r["category"] for r in rows) == {"regulation": 1, "mutation": 4}
    assert rows[0]["member_indices"] == "0; 2"
    assert len({tuple(row) for row in rows}) == 1
    (regulation,) = hexokinase.table("enzyme_activity", category="regulation")
    assert (
        regulation["description"]
        == hexokinase.proteins.activity_regulation()[0]["text"]
    )
    assert regulation["source_assertion_ids"] and not regulation["role"]
    assert rows == sab.enzyme_activity_table(
        deck.get(enzyme_activity=True, output="both")
    )
    store = sab.KnowledgeStore(tmp_path / "store.db")
    assert (
        store.load(store.save(human)).proteins.enzyme_activity(output="both") == reading
    )


def test_explicit_kinetics_keeps_values_and_variables_on_separate_constructs(tmp_path):
    reference, mutant = entry(), entry(2)
    mutant["enzyme_description"].update(
        wildtype="Mutant", mutant_spec="Synthetic combination"
    )
    mutant["kineticlaw"]["parameter"][0]["unit"]["name"] = "unknown"
    mutant["kineticlaw"]["parameter"][0].update(
        parameter_type={"name": "Km"},
        species={"species_ref_type": "Species", "species_key": "1 | A | Substrate"},
    )
    client = write(tmp_path, reference, mutant)
    client.fetch_page = Mock(wraps=client.fetch_page)
    result = sab.get(
        "P52270",
        enzyme_activity=True,
        kinetic_participants=True,
        output="both",
        uniprot_client=FixtureUniProtClient(),
        sabio_rk_client=client,
        **clients(),
    )
    client.fetch_page.assert_called_once()
    (reading,) = result["enzyme_activity"]
    assert (
        reading.binding["activity_sections"]["catalytic_comparisons"]["reason"]
        == "no_explicit_pair"
    )
    assert not sab.enzyme_activity_table(reading, category="comparison")
    ref, variant = sab.enzyme_activity_table(reading, category="kinetics")
    assert ref["endpoint"] == "kcat" and ref["value"].to("1/second").magnitude == 2
    assert ref["standard_deviation"].magnitude == 6
    assert ref["temperature"].to("kelvin").magnitude == pytest.approx(278.15)
    assert ref["ph_end"].magnitude == 8 and ref["buffer"] == "Example buffer"
    assert ref["substrates"] == "A" and ref["pubmed"] == "123"
    assert variant["construct_description"] == "Synthetic combination"
    assert (
        variant["participant_index"] == 0 and variant["participant_status"] == "linked"
    )
    assert variant["species_key"] == "1 | A | Substrate" and variant["role"] is None
    assert variant["result_status"] == "unit_unresolved"
    assert variant["reported_unit"] == "unknown" and variant["value"] is None
    for table_row in (ref, variant):
        original = reading.value[table_row["activity_index"]]
        assert original["parameters"][1]["role"] == "Variable"
        assert original["parameters"][1]["start"].magnitude == 0
        assert (
            original["parameters"]
            == result["kinetic_participants"][0].value[original["source_index"]][
                "parameters"
            ]
        )
        assert all(
            v is None or isinstance(v, (str, int, float, bool)) or puw.is_quantity(v)
            for v in table_row.values()
        )


def test_filters_require_an_exact_category_and_consistent_detailed_answers(monkeypatch):
    card = protein("P60174")
    family = card.proteins
    answer = family.enzyme_activity(output="both")
    monkeypatch.setattr(family, "enzyme_activity", lambda **kw: pytest.fail("queried"))
    for option in (
        {"category": "inhibition"},
        {"category": True},
        {"category": ["mutation"]},
        {"output": "both"},
        {"return_indices": True},
    ):
        with pytest.raises(ArgumentError):
            family.enzyme_activity_table(**option)
    with pytest.raises(ArgumentError):
        card.table("enzyme_activity", category="active")
    for invalid in (
        answer.value,
        None,
        replace(answer, selection_rule="old"),
        replace(answer, subject_ref=None),
        card.get(mutation_effects=True, output="both"),
    ):
        with pytest.raises(ArgumentError, match="enzyme_activity"):
            sab.enzyme_activity_table(invalid)
    edited = deepcopy(answer)
    edited.value[0]["annotation"]["description"] = "Changed"
    with pytest.raises(ArgumentError, match="copies disagree"):
        sab.enzyme_activity_table([answer, edited])
    assert sab.enzyme_activity_table([]) == []
    assert (
        Card.from_dict(card.to_dict()).get(enzyme_activity=True, output="both")
        == answer
    )
