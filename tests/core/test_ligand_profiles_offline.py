"""The exact forms of TcTIM ligands, including missing and relayed observations."""

import socket
from collections import Counter
from copy import deepcopy
from pathlib import Path
from unittest.mock import Mock

import pytest

import sabueso as sab
from sabueso._private.smonitor.warnings import (
    EnrichmentFailedWarning,
    UnanchoredRecordsWarning,
)
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, ConnectorError, StorageError
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import bindingdb, brenda, chembl, pdb_ccd, pdbe_kb, rcsb, unichem

DATA = Path("temp_data")
CCD = "pdb.ligand:BTS"
CHEMBL = "chembl:CHEMBL1161789"
BDB = "bindingdb:50597989"
BRENDA = "brenda.compound:80996"
KEY = "ligand_profiles"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def blocked(*args, **kwargs):
        pytest.fail("Unexpected network acquisition")

    monkeypatch.setattr(socket.socket, "connect", blocked)


class SingleAssay(chembl.FixtureChEMBLClient):
    def bioactivities(self, target, **options):
        result = super().bioactivities(target, **options)
        result["activities"] = [
            a for a in result["activities"] if a["activity_id"] == 24815542
        ]
        result["total_count"] = len(result["activities"])
        return result


def clients(*, full=False):
    return dict(
        chembl_client=(chembl.FixtureChEMBLClient if full else SingleAssay)(DATA),
        bindingdb_client=bindingdb.FixtureBindingDBClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA),
        brenda_client=brenda.FixtureBrendaClient(),
    )


def protein(**options):
    return sab.get_card(
        "P52270",
        resolver=EntityResolver(
            FixtureUniProtClient(DATA),
            rcsb_client=rcsb.FixtureRCSBClient(DATA / "rcsb_affinity"),
        ),
        **options,
    )


@pytest.fixture(scope="module")
def tc():
    return protein(
        chembl={},
        bindingdb={},
        ligand_sites=True,
        structures=["1SUX", "1TCD"],
        **clients(full=True),
    )


@pytest.fixture(scope="module")
def chosen(tc):
    return sab.ligand_deck(
        tc,
        ligand_refs=[CCD, CHEMBL, BDB],
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        ccd_client=pdb_ccd.FixtureCCDClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
    )


def select(rows, ref=CCD):
    (row,) = [r for r in rows if ref in r["records"]]
    return row


def test_one_identified_ligand_keeps_every_uniprot_site_and_label():
    card = sab.get_card("P52789", resolver=EntityResolver(FixtureUniProtClient(DATA)))
    answer = card.proteins.ligand_profiles(output="both")
    assert answer.status == "known"
    atp = select(answer.value, "chebi:30616")
    assert atp["names"] == ["ATP"]
    assert Counter(s["ligand"]["label"] for s in atp["binding_sites"]) == {
        "1": 3,
        "2": 5,
    }
    assert atp["status"]["ligand_measurements"] == "not_queried"
    index = answer.value.index(atp)
    refs = {s.assertion_id for s in answer.sources if index in s.item_indices}
    assert all(set(s["source_assertion_ids"]) <= refs for s in atp["binding_sites"])
    rows = sab.ligand_profile_table(answer, ligand_ref="chebi:30616")
    assert len(rows) == 1 and rows.summary()[0]["site_count"] == 8
    assert rows[0]["profile_index"] == index
    assert rows[0]["site_assertion_ids"]
    assays = sab.ligand_profile_table(
        answer, ligand_ref="chebi:30616", category="assay"
    )
    assert not assays and assays.explain()["reason"] == "not_queried"


@pytest.fixture(scope="module")
def reading(tc, chosen):
    return tc.get(ligand_profiles=True, ligand_deck=chosen, output="both")


def test_direct_report_saves_exact_supporting_card(tmp_path, chosen):
    store = sab.KnowledgeStore(tmp_path / "direct.sqlite")
    (answer,) = sab.get(
        "P52270",
        ligand_site_links=True,
        output="both",
        ligand_deck=chosen,
        store=store,
        uniprot_client=FixtureUniProtClient(DATA),
        **clients(),
    )
    card = store.load(answer.subject_ref)
    assert card.pinned_ref() == answer.subject_ref
    original = card.get(ligand_site_links=True, output="both", ligand_deck=chosen)
    assert original.value == answer.value
    row = sab.ligand_table(answer)[0]
    assertion = store.source_assertion(
        f"{answer.subject_ref}#{row['activity_assertion_id']}"
    )
    assert assertion["asserted_value"]["object_ref"] == row["molecule_ref"]


def test_one_profile_per_exact_form_includes_sites_without_assays(reading, chosen):
    assert (
        reading.status == "partial" and reading.reason == "unresolved_ligand_profiles"
    )
    assert "card.plan_ligand_deck()" in reading.explain()["summary"]
    assert reading.selection_rule == "protein_ligand_profiles@1"
    assert reading.binding["ligand_deck_snapshot"] == chosen.snapshot_id()
    assert reading.binding["gaps"]["unidentified_sites"] == 2
    assert not reading.binding["gaps"]["unverified_sites"]
    assert len(reading.value) == 276
    sources = Counter(
        m["source"] for row in reading.value for m in row["ligand_measurements"]
    )
    assert sources == {"ChEMBL": 493, "BindingDB": 17}
    assert sum(len(r["binding_sites"]) for r in reading.value) == 14
    assert sum(len(r["ligand_effects"]) for r in reading.value) == 9
    assert sum(len(r["binding_affinities"]) for r in reading.value) == 1
    sulfate = select(reading.value, "pdb.ligand:SO4")
    assert sulfate["binding_sites"] and not sulfate["ligand_measurements"]
    assert sulfate["status"]["ligand_measurements"] == "unresolved_identity"
    assert reading.explain()["coverage_by_state"]["not_stated"] == ["pdb:1TCD"]


def test_two_assays_and_one_relay_never_imply_affinity_or_causal_site(
    reading, tc, chosen
):
    row = select(reading.value)
    assert set(row["records"]) == {CCD, CHEMBL, BDB}
    assert row["ligand_ref"] == "inchikey:XBNHRNFODJOFRU-UHFFFAOYSA-N"
    assert row["link_scope"] == "ligand_only"
    assert row["status"] == {
        "binding_sites": "reported",
        "ligand_measurements": "reported",
        "binding_affinities": "not_stated",
        "ligand_effects": "reported",
        "deposited_ligand_measurements": "reported",
        "site_effects": "not_curated",
    }
    assert not row["binding_affinities"] and not row["site_effects"]
    aggregate, instance = row["binding_sites"]
    assert [aggregate["source"], instance["source"]] == ["PDBe-KB", "RCSB PDB"]
    assert instance["ligand"]["asym_id"] == "J"
    assert instance["residue_labels"] == ["R71", "F75", "Y102"]
    assert "ligand_measurements" not in instance
    assays = row["ligand_measurements"]
    assert len(assays) == 2
    assert {a["source"] for a in assays} == {"ChEMBL", "BindingDB"}
    assert all(
        a["type"] == "IC50" and a["normalized"].to("uM").magnitude == pytest.approx(33)
        for a in assays
    )
    (relay,) = row["deposited_ligand_measurements"]
    assert relay["provider"] == "BindingDB" and relay["structure_ref"] == "pdb:1SUX"
    assert relay["quantity"].to("uM").magnitude == pytest.approx(33)
    assert relay["measurement_scope"] == "entry_component" and relay["relation"] is None
    (action,) = row["ligand_effects"]
    assert action["role"] == "inhibitor" and action["ligand_ref"] == CHEMBL
    assert action["activity_id"] == 24815542 and "binding_sites" not in action
    index = reading.value.index(row)
    sources = [s for s in reading.sources if index in s.item_indices]
    assert {s.capture_ref for s in sources} == {
        tc.pinned_ref(),
        chosen.cards[0].pinned_ref(),
    }
    assert {s.name for s in sources} == {
        "UniProt",
        "ChEMBL",
        "BindingDB",
        "PDBe-KB",
        "RCSB PDB",
        "UniChem",
        "PDB CCD",
    }
    (citation,) = [s for s in sources if s.locator == ["rcsb_binding_affinity"]]
    assert citation.item_indices == (index,) and citation.revision == [
        1,
        4,
        "2023-08-23",
    ]
    assert citation.assertion_id == relay["source_assertion_ids"][0]


def test_affinity_subset_retains_its_exact_assay_and_no_inferred_role(reading):
    row = select(reading.value, "chembl:CHEMBL567076")
    assert row["names"] == ["METHYLBREVIFOLIN CARBOXYLATE"]
    (kd,) = row["binding_affinities"]
    assert kd["type"] == "Kd" and kd["normalized"].to("uM").magnitude == pytest.approx(
        10.4
    )
    (ic,) = [m for m in row["ligand_measurements"] if m != kd]
    assert ic["type"] == "IC50" and ic["assay"] != kd["assay"]
    assert not row["ligand_effects"] and not row["binding_sites"]
    assert row["status"]["binding_sites"] == "unresolved_identity"


def test_profile_table_keeps_all_observations_and_site_only_ligands(reading):
    rows = sab.ligand_profile_table(reading)
    assert {r["profile_index"] for r in rows} == set(range(len(reading.value)))
    assert len({tuple(r) for r in rows}) == 1
    assert all(r["profile_rule"] == reading.selection_rule for r in rows)
    assert all(r["rule"] == "protein_ligand_profile_table@1" for r in rows)
    assert all(r["kinetics_status"] == "not_queried" for r in rows)
    assays = [r for r in rows if r["category"] == "assay"]
    assert len(assays) == len({r["relationship_id"] for r in assays}) == 510
    (sulfate,) = sab.ligand_profile_table(reading, ligand_ref="pdb.ligand:SO4")
    assert sulfate["category"] == "site_only" and sulfate["site_count"] > 0
    assert sulfate["source_assertion_ids"] == sulfate["site_assertion_ids"]
    assert sulfate["value"] is sulfate["endpoint"] is None
    (kd,) = sab.ligand_profile_table(reading, endpoint="affinity", site="unresolved")
    assert kd["endpoint"] == "Kd" and kd["site_status"] == "unresolved_identity"
    assert not sab.ligand_profile_table(reading, endpoint="Kd", site="not_linked")
    assert kd["value"].to("micromolar").magnitude == pytest.approx(10.4)
    original = reading.value[kd["profile_index"]]["binding_affinities"][0]["normalized"]
    units = original.units
    kd["value"].ito("molar")
    assert original.units == units


def test_single_ligand_selection_flattens_only_the_matching_profile(
    reading, monkeypatch
):
    from sabueso.core import ligand_profile_table as module

    full = sab.ligand_profile_table(reading)
    expected = [r for r in full if r["ligand_ref"] == full[0]["ligand_ref"]]
    calls = []
    original = module._profile

    def count(profile):
        calls.append(profile["ligand_ref"])
        return original(profile)

    monkeypatch.setattr(module, "_profile", count)
    selected = sab.ligand_profile_table(reading, ligand_ref=full[0]["ligand_ref"])
    assert selected == expected
    assert calls == [full[0]["ligand_ref"]]


def test_compact_reading_and_explanation_keep_the_original_scope(tc, chosen, reading):
    pins = tc.pinned_ref(), chosen.snapshot_id()
    rows = sab.ligand_profile_table(reading, ligand_ref=CCD)
    brief = rows.summary()
    assert len(brief) == len(rows) == 3
    assert brief[0]["names"] == rows[0]["names"]
    assert set(brief[0]["site_kinds"].split("; ")) == {"aggregate", "instance"}
    assert "site_count is the number of source observations" in repr(rows)
    assert "overlap before counting experiments" in rows._repr_html_()
    assert "source_assertion_ids" not in brief[0] and rows[0]["source_assertion_ids"]
    assert brief[-1]["category"] == "deposit" and brief[-1]["provider"] == "BindingDB"
    assert "partial" in repr(rows)
    units = rows[0]["value"].units
    brief[0]["value"].ito("molar")
    assert rows[0]["value"].units == units
    why = rows.explain()
    assert why["rule"] == "protein_table_selection@1"
    assert why["matched"] == 3 and why["filters"] == {"ligand_ref": CCD}
    # The deposit relays one value. It never makes a third direct assay.
    assert why["assay_context"]["measurements"] == 2
    assert why["assay_context"]["without_variant_label"] == 2
    (shared,) = why["assay_context"]["shared_values"]
    assert shared["identity"] == "same_anchor" and shared["row_indices"] == [0, 1]
    assert (
        "assay_context"
        not in sab.ligand_profile_table(reading, category="deposit").explain()
    )
    (subject,) = why["inputs"]
    assert subject["status"] == reading.status and subject["reason"] == reading.reason
    assert subject["subject_ref"] == reading.subject_ref
    assert subject["ligand_deck_snapshot"] == chosen.snapshot_id()
    assert subject["gaps"] == reading.binding["gaps"]
    subject["gaps"].clear()
    assert rows.explain()["inputs"][0]["gaps"] == reading.binding["gaps"] != {}
    assert rows == sab.ligand_profile_table(reading, ligand_ref=CCD)
    assert pins == (tc.pinned_ref(), chosen.snapshot_id())


def test_profile_empty_selection_reports_the_checked_section_without_guessing(reading):
    def explain(**filters):
        rows = sab.ligand_profile_table(reading, ligand_ref=CCD, **filters)
        assert rows == [] and rows.summary() == []
        why = rows.explain()
        assert why["matched"] == 0 and why["summary"] in repr(rows)
        return why

    typo = explain(endpoint="IC-50")
    assert typo["reason"] == "label_mismatch"
    assert typo["next_steps"] == []
    assert typo["suggestions"] == {"endpoint": "IC50"}
    assert typo["filters"]["endpoint"] == "IC-50"
    assert typo["available"]["endpoint"] == ["IC50"]
    assert (
        len(sab.ligand_profile_table(reading, ligand_ref=CCD, **typo["suggestions"]))
        == 3
    )
    assert explain(endpoint="unknown")["reason"] == "no_match"
    assert explain(category="deposit", endpoint="affinity")["reason"] == "no_match"
    affinity = explain(endpoint="affinity")
    assert affinity["reason"] == "not_stated" and "Kd or Ki" in affinity["summary"]
    assert "site_filter" not in explain(endpoint="affinity", site="linked")
    assert affinity["section_statuses"]["binding_affinities"] == ["not_stated"]
    kinetics = explain(category="kinetics")
    assert kinetics["reason"] == "not_queried" and "SABIO-RK" in kinetics["summary"]
    unknown = sab.ligand_profile_table(reading, ligand_ref="pdb.ligand:ZZZ")
    assert not unknown and unknown.explain()["reason"] == "ligand_not_in_reading"
    assert unknown.explain()["suggestions"] == {}
    assert unknown.explain()["next_steps"] == []


def test_profile_filters_follow_exact_members_and_preserve_measurement_scope(reading):
    ligand = select(reading.value)
    rows = sab.ligand_profile_table(reading, ligand_ref=CCD)
    assert len(rows) == 3
    assert all(r["site_count"] == 2 and r["link_scope"] == "ligand_only" for r in rows)
    assert all(r["site_residues"] == "R71; F75; Y102" for r in rows)
    for ref in (ligand["ligand_ref"], CHEMBL, BDB):
        assert (
            sab.ligand_profile_table(
                reading, ligand_ref=ref, endpoint="IC50", site="linked"
            )
            == rows
        )
    direct = sab.ligand_profile_table(
        reading, ligand_ref=CCD, endpoint="inhibition_assays"
    )
    assert direct == rows[:2] and {r["source"] for r in direct} == {
        "BindingDB",
        "ChEMBL",
    }
    assert {r["molecule_ref"] for r in direct} == {CHEMBL, BDB}
    other = sab.ligand_profile_table(
        reading, ligand_ref=CCD, category="deposit", endpoint="IC50", site="unresolved"
    )
    comparison = other.explain()["site_filter"]
    assert not other and comparison["examples"] == rows[2:]
    assert "Excluded assay" not in repr(other)
    assert comparison["filters_without_site"] == {
        "ligand_ref": CCD,
        "category": "deposit",
        "endpoint": "IC50",
    }
    linked = sab.ligand_profile_table(
        reading, category="assay", endpoint="IC50", site="linked"
    )
    comparison = linked.explain()["site_filter"]
    all_ic50 = sab.ligand_profile_table(reading, **comparison["filters_without_site"])
    assert 0 < len(linked) < len(all_ic50) == comparison["before"]
    assert sum(comparison["excluded_by_status"].values()) == len(all_ic50) - len(linked)
    assert comparison["examples"] == [r for r in all_ic50 if r["site"] != "linked"][:3]
    assert "Excluded assay" not in repr(linked)
    assert all(
        r["pubmed"] == "35189560" and r["identity_assertion_ids"] for r in direct
    )
    assert all(r["site_assertion_ids"] != r["source_assertion_ids"] for r in direct)
    (relay,) = sab.ligand_profile_table(reading, ligand_ref=CCD, category="deposit")
    assert relay == rows[-1] and relay["measurement_scope"] == "entry_component"
    assert relay["source"] == "RCSB PDB" and relay["provider"] == "BindingDB"
    assert relay["molecule_ref"] == CCD and relay["structure_ref"] == "pdb:1SUX"
    assert (
        relay["source_index"]
        == ligand["deposited_ligand_measurements"][0]["source_index"]
    )
    assert relay["role"] is relay["pubmed"] is None
    assert all(r["value"].to("micromolar").magnitude == pytest.approx(33) for r in rows)
    assert not sab.ligand_profile_table(reading, ligand_ref=CCD, construct="Wildtype")


def test_profile_table_routes_and_reading_checks(modulated, chosen):
    options = dict(ligand_ref=CHEMBL, endpoint="IC50", category="assay", site="linked")
    result = modulated.table(KEY, ligand_deck=chosen, **options)
    assert len(result) == 2
    assert result == modulated.proteins.ligand_profile_table(
        ligand_deck=chosen, **options
    )
    assert result == modulated.ligand_profile_table(ligand_deck=chosen, **options)
    deck = Deck([modulated, modulated])
    query = deck.query(ligand_deck=chosen)
    rows = query.proteins.ligand_profile_table(**options)
    assert len(rows) == 2
    assert rows == deck.proteins.ligand_profile_table(ligand_deck=chosen, **options)
    column = query.proteins.ligand_profiles(output="both")
    assert rows == sab.ligand_profile_table(column, **options)
    assert not sab.ligand_profile_table([])
    assert not sab.ligand_profile_table(
        protein().get(ligand_profiles=True, output="both")
    )
    for wrong in (
        None,
        column[0].value,
        query.proteins.ligand_site_links(output="both"),
    ):
        with pytest.raises(ArgumentError, match="ligand_profiles"):
            sab.ligand_profile_table(wrong)
    select(column[0].value)["deposited_ligand_measurements"][0]["relation"] = "changed"
    with pytest.raises(ArgumentError, match="copies disagree"):
        sab.ligand_profile_table(column, **options)


@pytest.mark.parametrize(
    "bad",
    [
        {"category": "inhibitor"},
        {"site": "absent"},
        {"ligand_ref": "BTS"},
        {"ligand_ref": "inchikey:XBNHRNFODJOFRU"},
        {"endpoint": ["IC50"]},
        {"construct": "  "},
        {"composition": "homodimer"},
    ],
)
def test_profile_filter_contracts_before_lookup(modulated, bad, monkeypatch):
    family = modulated.proteins
    monkeypatch.setattr(family, "ligand_profiles", lambda **kw: pytest.fail("queried"))
    with pytest.raises(ArgumentError):
        family.ligand_profile_table(**bad)
    with pytest.raises(ArgumentError):
        modulated.table(KEY, **bad)
    with pytest.raises(ArgumentError):
        sab.ligand_profile_table([], **bad)


def test_profile_filters_do_not_extend_other_views(modulated):
    for kwargs in ({"output": "both"}, {"return_indices": True}):
        with pytest.raises(ArgumentError):
            modulated.proteins.ligand_profile_table(**kwargs)
    with pytest.raises(ArgumentError):
        modulated.table("reported_sites", ligand_ref=CHEMBL)
    with pytest.raises(ArgumentError):
        modulated.table("enzyme_activity", category="assay")
    with pytest.raises(ArgumentError):
        modulated.table("ligand_site_links", endpoint="Km")


@pytest.fixture(scope="module")
def modulated():
    return protein(
        chembl={},
        bindingdb={},
        brenda=True,
        ligand_sites=True,
        structures=["1SUX"],
        **clients(),
    )


def test_without_bridge_equal_values_and_names_do_not_connect_records(
    chosen, modulated
):
    card = modulated
    rows = card.proteins.ligand_profiles()
    for ref in (CCD, CHEMBL, BDB):
        assert select(rows, ref)["records"] == [ref]
    assert not select(rows)["ligand_measurements"]
    assert not select(rows, CHEMBL)["binding_sites"]
    joined = card.proteins.ligand_profiles(ligand_deck=chosen)
    assert len(select(joined)["records"]) == 3
    enzyme = select(joined, "brenda.compound:80996")
    assert enzyme["records"] == ["brenda.compound:80996"]
    assert enzyme["names"][0].casefold() == select(joined)["names"][0].casefold()
    assert not enzyme["binding_sites"] and not enzyme["ligand_measurements"]
    assert (
        enzyme["ligand_effects"][0]["shared_references"][0]["pubmed_id"] == "15321726"
    )


def test_compound_selection_requires_role_before_any_acquisition(modulated, tc):
    client = Mock()
    options = dict(brenda_client=client, ccd_client=client)
    for ref in [
        BRENDA + ".0",
        "brenda:80996",
        "brenda.compound:080996",
        "brenda.compound:127532",
    ]:
        with pytest.raises(ArgumentError):
            sab.ligand_deck(modulated, ligand_refs=[CCD, ref], **options)
    with pytest.raises(ArgumentError):
        sab.ligand_deck(tc, ligand_refs=[CCD, BRENDA], **options)
    damaged = deepcopy(modulated)
    fact = damaged.source_assertion_store.find_by_field(
        "annotations.enzyme_modulators"
    )[-1]
    assert fact["normalized_value"]["compound_id"] == "80996"
    fact["asserted_value"]["bindings"][0]["compound"]["value"] += "0"
    with pytest.raises(ArgumentError):
        sab.ligand_deck(damaged, ligand_refs=[BRENDA, CCD], **options)
    assert not client.mock_calls


def test_brenda_structures_preserve_ambiguity_and_source_scope(modulated, tmp_path):
    client = brenda.FixtureBrendaClient()
    client.compound = Mock(wraps=client.compound)
    others = [f"brenda.compound:{c}" for c in ("107236", "1690", "64951")]
    pin = modulated.pinned_ref()
    with pytest.warns(UnanchoredRecordsWarning):
        deck = sab.ligand_deck(
            modulated, ligand_refs=[BRENDA, *others, BRENDA], brenda_client=client
        )
    assert client.compound.call_count == 4 and modulated.pinned_ref() == pin
    assert deck.meta["selection"] == {
        "protein_ref": pin,
        "rule": "selected_ligand_records@3",
        "records": [BRENDA, *others],
    }
    assert [s["status"] for s in deck.meta["sources"]] == ["added"] + ["unanchored"] * 3
    assert [s["count"] for s in deck.acquisition_trace["records"]] == [1, 2, 18, 2]
    for item, ref in zip(deck.meta["unanchored"], others, strict=True):
        assert item["ref"] == ref and item["reason"] == "multiple_structures"
        assert item["rule"] == "brenda_compound_identity@1"
        assert any("key" not in row for row in item["record"]["results"]["bindings"])
    (molecule,) = deck.cards
    key = molecule.get(inchikey=True, output="both")
    assert key.value == "XBNHRNFODJOFRU-UHFFFAOYSA-N"
    assert [s.name for s in key.sources] == ["BRENDA"]
    path = str(tmp_path / "compounds.jsonl")
    deck.to_jsonl(path)
    reopened = Deck.from_jsonl(path)
    assert reopened.snapshot_id() == deck.snapshot_id()
    rows = modulated.proteins.ligand_profiles(ligand_deck=reopened)
    assert select(rows, BRENDA)["identity"]["status"] == "anchored"
    assert select(rows, BRENDA)["records"] == [BRENDA]
    for ref in others:
        row = select(rows, ref)
        assert row["identity"]["status"] == "source_record"
        assert row["ligand_effects"][0]["role"] == "inhibitor"


def test_verified_structure_joins_bts_but_does_not_transfer_assays(modulated, tmp_path):
    refs = [CCD, CHEMBL, BDB, BRENDA]
    deck = sab.ligand_deck(
        modulated,
        ligand_refs=refs,
        brenda_client=brenda.FixtureBrendaClient(),
        ccd_client=pdb_ccd.FixtureCCDClient(DATA),
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
    )
    (member,) = deck.cards
    pin = member.pinned_ref()
    assert {s.name for s in member.get(inchikey=True, output="both").sources} == {
        "ChEMBL",
        "PDB CCD",
        "BRENDA",
    }

    def reading(card, deck):
        return card.get(
            ligand_deck=deck,
            ligand_profiles=True,
            ligand_effects=True,
            ligand_site_links=True,
            output="both",
        )

    answers = reading(modulated, deck)
    answer = answers[KEY]
    row = select(answer.value)
    assert set(row["records"]) == set(refs)
    assert row["identity"]["status"] == "anchored"
    assert len(row["ligand_measurements"]) == len(row["binding_sites"]) == 2
    assert len(row["deposited_ligand_measurements"]) == 1
    assert not row["binding_affinities"] and not row["site_effects"]
    roles = {e["source"]: e for e in row["ligand_effects"]}
    assert set(roles) == {"BRENDA", "ChEMBL"}
    assert roles["ChEMBL"]["document"]["pubmed"] == "35189560"
    assert roles["BRENDA"]["shared_references"][0]["pubmed_id"] == "15321726"
    assert roles["BRENDA"]["measurements"] == []
    assert roles["BRENDA"]["ligand_ref"] == BRENDA
    table = sab.ligand_profile_table(answer, ligand_ref=BRENDA)
    assert Counter(r["category"] for r in table) == {
        "assay": 2,
        "deposit": 1,
        "role": 1,
    }
    (declaration,) = [r for r in table if r["category"] == "role"]
    assert declaration["shared_pubmed"] == "15321726" and declaration["pubmed"] is None
    assert declaration["role"] == "inhibitor" and declaration["molecule_ref"] == BRENDA
    assert declaration["endpoint"] is declaration["value"] is None
    assert declaration["role_assertion_id"] == roles["BRENDA"]["role_assertion_id"]
    (action,) = [r for r in table if r["molecule_ref"] == CHEMBL]
    assert action["role"] == "inhibitor" and action["effect_scope"] == "assay_action"
    effects = answers["ligand_effects"]
    assert effects.selection_rule == "protein_ligand_effects@2"
    (enzyme,) = [r for r in effects.value if r.get("compound_id") == "80996"]
    assert enzyme["site_status"] == "linked" and enzyme["site_scope"] == "ligand_only"
    assert {s["source"] for s in enzyme["binding_sites"]} == {"RCSB PDB", "PDBe-KB"}
    assert all("ligand_measurements" not in s for s in enzyme["binding_sites"])
    assert enzyme["measurement_status"] == "not_supplied" and not enzyme["measurements"]
    assert enzyme["ligand_ref"] == row["ligand_ref"]
    for result, item in [(answer, row), (effects, enzyme)]:
        index = result.value.index(item)
        assert {
            s.capture_ref
            for s in result.sources
            if s.name == "BRENDA" and index in s.item_indices
        } == {pin, modulated.pinned_ref()}
    linked = [
        r for r in answers["ligand_site_links"].value if r["site_status"] == "linked"
    ]
    assert {r["molecule_ref"] for r in linked} == {CHEMBL, BDB}
    store = sab.KnowledgeStore(tmp_path / "profiles.sqlite")
    again = store.load_deck(store.save_deck(deck, "selected"))
    assert reading(store.load(store.save(modulated)), again) == answers


def test_supplement_only_the_missing_role_identity(modulated, tmp_path):
    original = sab.ligand_deck(
        modulated,
        ligand_refs=[CCD, CHEMBL, BDB],
        ccd_client=pdb_ccd.FixtureCCDClient(DATA),
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
    )
    client = brenda.FixtureBrendaClient()
    client.compound = Mock(wraps=client.compound)
    pin = original.snapshot_id()
    for filters in [
        dict(ligand_refs=[BRENDA, CHEMBL]),
        dict(ligand_refs=[BRENDA, "brenda.compound:1"]),
        dict(ligand_refs=BRENDA, endpoint="IC50"),
    ]:
        with pytest.raises(ArgumentError):
            modulated.enrich_ligand_deck(original, brenda_client=client, **filters)
    client.compound.assert_not_called()
    joined = modulated.enrich_ligand_deck(
        original, ligand_refs=BRENDA, brenda_client=client
    )
    assert joined.ids() == original.ids() and original.snapshot_id() == pin
    step = joined.meta["operations"][-1]["parameters"]
    assert step["input_deck_snapshot"] == pin
    assert (
        step["selection"]["records"] == [BRENDA]
        and step["changes"][0]["member_index"] == 0
    )
    store = sab.KnowledgeStore(tmp_path / "supplements.sqlite")
    reopened = store.load_deck(store.save_deck(joined, "linked"))
    repeat = sab.enrich_ligand_deck(
        modulated, reopened, ligand_refs=BRENDA, brenda_client=client
    )
    assert repeat.snapshot_id() == joined.snapshot_id()
    client.compound.assert_called_once_with("80996")
    assert (
        len(select(modulated.proteins.ligand_profiles(ligand_deck=original))["records"])
        == 3
    )
    assert set(
        select(modulated.proteins.ligand_profiles(ligand_deck=repeat))["records"]
    ) == {BRENDA, BDB, CCD, CHEMBL}


def test_damaged_and_conflicting_anchors_never_transfer_a_site(modulated):
    deck = sab.ligand_deck(
        modulated,
        ligand_refs=[BRENDA, CCD],
        brenda_client=brenda.FixtureBrendaClient(),
        ccd_client=pdb_ccd.FixtureCCDClient(DATA),
    )
    (molecule,) = deck.cards
    damaged = deepcopy(deck)
    member = damaged.cards[0]
    (identity,) = [
        r for r in member.relationships("same_as") if r["subject_ref"] == BRENDA
    ]
    original = member.source_assertion_store.get(identity["source_assertion_ids"][0])
    original["asserted_value"]["record"]["results"]["bindings"][0]["key"]["value"] += (
        "X"
    )
    answers = modulated.get(
        ligand_profiles=True, ligand_effects=True, ligand_deck=damaged
    )
    assert select(answers[KEY], BRENDA)["records"] == [BRENDA]
    assert select(answers[KEY])["records"] == [CCD]
    assert not next(
        r for r in answers["ligand_effects"] if r.get("compound_id") == "80996"
    )["binding_sites"]
    with pytest.raises(StorageError):
        member.enrich(unichem=True, unichem_client=Mock())

    class Different(brenda.FixtureBrendaClient):
        def compound(self, compound_id):
            result = super().compound(compound_id)
            other = super().compound("107236")["record"]["results"]["bindings"][0]
            actual = result["record"]["results"]["bindings"][0]
            actual.update({k: v for k, v in other.items() if k != "compound"})
            return result

    alternative = sab.ligand_deck(
        modulated, ligand_refs=BRENDA, brenda_client=Different()
    )
    conflict = Deck([molecule, alternative.cards[0]])
    reading = sab.KnowledgeQuery("P52270", aspects=["identity"]).capture(
        modulated, ligand_profiles=True, ligand_deck=conflict
    )
    plan = reading.plan_ligand_deck(
        ligand_scope="enzyme", ligand_refs=BRENDA, retry=True
    )
    assert plan["counts"] == {"conflicting": 1} and plan["acquire"] is None
    assert len(plan["records"][BRENDA]["roles"]["subject"]["anchors"]) == 2
    restricted = modulated.get(
        ligand=molecule, ligand_deck=conflict, ligand_profiles=True, output="both"
    )
    assert restricted.status in {"partial", "conflicting"}
    selected = restricted.binding["ligand_selection"]
    assert selected["conflicting_indices"]
    assert len(selected["identity_support"][BRENDA]) == 2
    assert all(BRENDA not in row["records"] for row in restricted.value)
    answers = modulated.get(
        ligand_profiles=True, ligand_effects=True, ligand_deck=conflict, output="both"
    )
    assert answers[KEY].binding["conflicting_refs"] == [BRENDA]
    (unresolved,) = sab.ligand_profile_table(
        answers[KEY], ligand_ref=BRENDA, site="unresolved"
    )
    assert unresolved["identity_status"] == "conflicting"
    assert unresolved["site_status"] == "conflicting_identity"
    assert not sab.ligand_profile_table(
        answers[KEY], ligand_ref=unresolved["anchors"].split("; ")[0], category="role"
    )
    assert not select(answers[KEY].value, BRENDA)["binding_sites"]
    role = next(
        r for r in answers["ligand_effects"].value if r.get("compound_id") == "80996"
    )
    assert role["site_status"] == "conflicting_identity" and not role["binding_sites"]


def test_failed_lookup_and_empty_reply_are_distinct_and_retain_role(modulated):
    class Client(brenda.FixtureBrendaClient):
        def compound(self, compound_id):
            if compound_id == "1690":
                raise ConnectorError("synthetic outage")
            result = super().compound(compound_id)
            result["record"]["results"]["bindings"] = []
            return result

    with pytest.warns(EnrichmentFailedWarning):
        deck = sab.ligand_deck(
            modulated,
            ligand_refs=[BRENDA, "brenda.compound:1690"],
            brenda_client=Client(),
        )
    assert not deck.cards and not deck.meta["unanchored"]
    assert [r["status"] for r in deck.meta["sources"]] == ["not_found", "error"]
    rows = modulated.proteins.ligand_profiles(ligand_deck=deck)
    assert select(rows, BRENDA)["ligand_effects"][0]["role"] == "inhibitor"
    assert select(rows, "brenda.compound:1690")["records"] == ["brenda.compound:1690"]


def test_enrichment_is_explicit_reversible_and_local_in_saved_queries(chosen, tmp_path):
    card = protein()
    bare = card.get(ligand_profiles=True, output="both")
    assert not bare.value and bare.binding["gaps"]["unidentified_sites"] == 2
    assert bare.reason == "binding_annotations_without_ligand_identity"
    info = card.describe_property(KEY)
    assert (
        info["direct"]
        and info["positional"]
        and "ligand_deck" in info["optional_inputs"]
    )
    assert info["enrichment"] == {KEY: True}
    assert card.plan_enrichment(ligand_profiles=True)["acquire"] == {
        "chembl": {},
        "bindingdb": {},
        "ligand_sites": True,
        "brenda": True,
    }
    rich = card.enrich(ligand_profiles=True, **clients())
    assert rich.prune(ligand_profiles=True).pinned_ref() == card.pinned_ref()
    query = Deck([rich, rich]).query(ligand_deck=chosen)
    first, second = query.proteins.ligand_profiles(output="both")
    assert (
        select(first.value)["status"]["deposited_ligand_measurements"] == "not_queried"
    )
    select(first.value)["binding_sites"].clear()
    assert select(second.value)["binding_sites"]
    assert query.get(ligand_profiles=True)[0] == second.value
    store = sab.KnowledgeStore(tmp_path / "profiles.sqlite")
    restored = store.load(store.save(rich))
    assert restored.proteins.ligand_profiles(ligand_deck=chosen) == second.value
    assert (
        restored.get(ligand_profiles=True, ligand_deck=chosen, output="source")
        == second.sources
    )


def test_failure_and_unverified_assay_cannot_create_negative_finding(chosen):
    class Broken(pdbe_kb.FixturePDBeKBClient):
        def ligand_sites(self, *args, **kwargs):
            raise ConnectorError("Test outage")

    card = protein(
        chembl={},
        bindingdb={},
        ligand_sites=True,
        **{**clients(), "pdbe_kb_client": Broken(DATA)},
    )
    answer = card.proteins.ligand_profiles(output="both", ligand_deck=chosen)
    assert answer.status == "partial"
    assert select(answer.value, CHEMBL)["status"]["binding_sites"] == "unavailable"
    rows = sab.ligand_profile_table(answer, ligand_ref=CHEMBL, site="linked")
    assert not rows and rows.explain()["reason"] == "unavailable"
    assert rows.explain()["inputs"][0]["status"] == "partial"
    changed = deepcopy(card)
    fact = next(
        f
        for f in changed.source_assertion_store.to_list()
        if f["source"]["name"] == "ChEMBL"
        and f["field_path"] == "relationships.has_bioactivity"
    )
    fact["asserted_value"]["changed"] = True
    rejected = changed.get(ligand_profiles=True, output="both", ligand_deck=chosen)
    assert (
        rejected.status == "partial"
        and rejected.reason == "unverified_ligand_observations"
    )
    assert len(rejected.binding["gaps"]["unverified_relationship_ids"]) == 1
    assert all(s.assertion_id != fact["id"] for s in rejected.sources)
    assert all(CHEMBL not in r["records"] for r in rejected.value)
    assert not any(r["ligand_effects"] for r in rejected.value)


def test_direct_profiles_reuse_the_entry_without_widening_other_columns(chosen):
    pytest.importorskip("molsysmt")

    class Captured(rcsb.FixtureRCSBClient):
        def fetch_structure(self, pdb_id):
            return rcsb.FixtureRCSBClient(DATA / "rcsb_affinity").fetch_structure(
                pdb_id
            )

    client = Captured(DATA / "rcsb_structural_context")
    client.fetch_structure = Mock(wraps=client.fetch_structure)
    options = clients()
    cl = options["chembl_client"]
    cl.bioactivities = Mock(wraps=cl.bioactivities)
    result = sab.get(
        "1SUX",
        selection=[1, 0, 1, 9],
        ligand_profiles=True,
        ligand_site_links=True,
        deposited_ligand_measurements=True,
        ligand_deck=chosen,
        output="both",
        uniprot_client=FixtureUniProtClient(DATA),
        rcsb_client=client,
        **options,
    )
    assert client.fetch_structure.call_count == cl.bioactivities.call_count == 1
    first, second, third, other = result[KEY]
    assert first == third and other.status == "not_applicable"
    table = sab.ligand_profile_table(result[KEY], ligand_ref=CCD)
    assert len(table) == 3 and all(r["protein_indices"] == "1; 0" for r in table)
    inputs = table.explain()["inputs"]
    assert [i["status"] for i in inputs] == [a.status for a in result[KEY]]
    assert [i["molecule_index"] for i in inputs[:3]] == [1, 0, 1]
    assert client.fetch_structure.call_count == cl.bioactivities.call_count == 1
    assert all(r["protein_ref"] == first.subject_ref for r in table)
    for answer, expected in ((first, [350]), (second, [69, 73])):
        row = select(answer.value)
        # The profile cites the protein's has_structure assertion. The
        # independent entry column cites the same input on the PDB Tile.
        (relay,) = row["deposited_ligand_measurements"]
        entry = result["deposited_ligand_measurements"][0]
        (original,) = entry.value
        assert relay == dict(
            original, source_assertion_ids=relay["source_assertion_ids"]
        )
        (receipt,) = [
            s for s in answer.sources if s.locator == ["rcsb_binding_affinity"]
        ]
        assert receipt.assertion_id == relay["source_assertion_ids"][0]
        assert receipt.capture_ref == answer.subject_ref
        assert receipt.revision == entry.sources[0].revision
        assert entry.sources[0].capture_ref.startswith("sabueso:tile/pdb_entry/")
        assert entry.sources[0].assertion_id == original["source_assertion_ids"][0]
        instance = next(s for s in row["binding_sites"] if s["kind"] == "instance")
        assert [
            p["group_index"]
            for p in instance["contact_placements"]
            if p["status"] == "placed"
        ] == expected
        assert instance["ligand_copies"]["matches"][0]["molecule_index"] == 9
    assert all(
        s["kind"] != "instance"
        for r in result["ligand_site_links"][0].value
        for s in r["binding_sites"]
    )
    select(first.value)["binding_sites"].clear()
    assert select(third.value)["binding_sites"]


def test_entry_without_assays_and_a_reviewed_statement_are_independent():
    card = protein(structures=["1SUX"])
    row = select(card.proteins.ligand_profiles())
    assert row["deposited_ligand_measurements"] and not row["ligand_measurements"]
    assert not row["binding_affinities"] and not row["ligand_effects"]
    assert row["status"]["binding_affinities"] == "not_queried"
    assert row["status"]["site_effects"] == "not_curated"
    key = card.add_site_effect(
        pdb_id="1SUX",
        ligand_instance=("BTS", "J"),
        effect="no_effect",
        text="Synthetic test passage only.",
        curator="Test",
        publication="pubmed:15321726",
        locator="Synthetic paragraph A",
    )["source_assertion_id"]
    answer = card.proteins.ligand_profiles(output="both")
    row = select(answer.value)
    assert row["status"]["site_effects"] == "curated"
    (site,) = row["site_effects"]
    assert site["asym_id"] == "J"
    assert site["effects"][0]["effect"] == "no_effect"
    assert not row["ligand_effects"] and not row["ligand_measurements"]
    (citation,) = [c for c in answer.sources if c.assertion_id == key]
    assert citation.locator == "Synthetic paragraph A"
    assert citation.item_indices == (answer.value.index(row),)
    assert not select(answer.value, "pdb.ligand:SO4")["site_effects"]
    (relay,) = sab.ligand_profile_table(answer, ligand_ref=CCD)
    assert relay["site_effect_status"] == "curated"
    assert relay["site_effect_assertion_ids"] == key
    assert key not in relay["source_assertion_ids"]


def test_accession_uses_no_deposit_and_separate_roles(chosen):
    (answer,) = sab.get(
        "P52270",
        ligand_profiles=True,
        ligand_deck=chosen,
        output="both",
        uniprot_client=FixtureUniProtClient(DATA),
        **clients(),
    )
    row = select(answer.value)
    assert row["status"]["deposited_ligand_measurements"] == "not_queried"
    assert row["status"]["site_effects"] == "not_queried"
    assert [r["kind"] for r in row["binding_sites"]] == ["aggregate"]
    assert row["ligand_effects"][0]["role"] == "inhibitor"
    assert (
        select(answer.value, "brenda.compound:80996")["ligand_effects"][0]["source"]
        == "BRENDA"
    )


def test_direct_read_reuses_selected_compound_without_reacquisition():
    client = brenda.FixtureBrendaClient()
    client.compound = Mock(wraps=client.compound)
    card = protein(brenda=True, structures=["1SUX"], brenda_client=client)
    # The protein flag and the default ligand Deck do not request structures from BRENDA.
    ccd = pdb_ccd.FixtureCCDClient(DATA)
    sab.ligand_deck(card, ccd_client=ccd, brenda_client=client)
    client.compound.assert_not_called()
    chosen = sab.ligand_deck(
        card, ligand_refs=[CCD, BRENDA], ccd_client=ccd, brenda_client=client
    )
    options = clients()
    options["brenda_client"] = client
    result = sab.get(
        "P52270",
        ligand_profiles=True,
        ligand_effects=True,
        ligand_deck=chosen,
        output="both",
        uniprot_client=FixtureUniProtClient(DATA),
        **options,
    )
    client.compound.assert_called_once_with("80996")
    row = select(result[KEY][0].value)
    assert set(row["records"]) == {CCD, BRENDA}
    assert not row["ligand_measurements"]
    assert [r["source"] for r in row["ligand_effects"]] == ["BRENDA"]
    effects = result["ligand_effects"][0]
    (role,) = [r for r in effects.value if r.get("compound_id") == "80996"]
    assert role["site_scope"] == "ligand_only"
    assert [s["kind"] for s in role["binding_sites"]] == ["aggregate"]


def test_direct_profiles_read_kinetics_only_on_request(tmp_path):
    from tools.sabio_rk_example import entry, write

    client = write(tmp_path, entry())
    client.fetch_page = Mock(wraps=client.fetch_page)
    client.fetch_compound = Mock(side_effect=AssertionError("No chemical lookup"))
    options = dict(
        ligand_profiles=True,
        output="both",
        uniprot_client=FixtureUniProtClient(DATA),
        sabio_rk_client=client,
        **clients(),
    )
    (initial,) = sab.get("P52270", **options)
    assert initial.selection_rule == "protein_ligand_profiles@1"
    assert all("kinetic_participants" not in row for row in initial.value)
    client.fetch_page.assert_not_called()
    result = sab.get("P52270", kinetic_participants=True, **options)
    (expanded,) = result[KEY]
    assert expanded.selection_rule == "protein_ligand_profiles@2"
    (entry_reading,) = result["kinetic_participants"][0].value
    for number, role in ((10, "Substrate"), (11, "Product")):
        profile = select(expanded.value, f"sabio_rk.compound:{number}")
        (participant,) = profile["kinetic_participants"]
        assert participant["role"] == role
        assert (
            participant["source_assertion_ids"] == entry_reading["source_assertion_ids"]
        )
        assert not participant["measurements"] and not profile["ligand_effects"]
    client.fetch_page.assert_called_once_with("P52270", 1)
    client.fetch_compound.assert_not_called()


def test_exact_pair_reuses_a_verified_member_across_properties(tc, chosen, tmp_path):
    ligand = chosen.cards[0]
    options = dict(ligand=ligand, output="both")
    answers = tc.get(
        **options,
        ligand_measurements=True,
        binding_affinities=True,
        binding_sites=True,
        enzyme_activity=True,
        ligand_profiles=True,
    )
    measurements = answers["ligand_measurements"]
    assert {m["molecule_ref"] for m in measurements.value} == {BDB, CHEMBL}
    assert {m["type"] for m in measurements.value} == {"IC50"}
    assert len(answers["binding_sites"].value) == 2
    assert answers["enzyme_activity"].value[0]["role"] == "inhibitor"
    assert answers["binding_affinities"].value == []
    assert answers["binding_affinities"].reason == "no_matching_ligand_in_capture"
    assert all(set(s.item_indices) <= {0, 1} for s in measurements.sources)
    assert len(answers["ligand_profiles"].value) == 1
    assert len(tc.proteins.ligand_profile_table(ligand=ligand)) == 3
    assert len(tc.ligand_profile_table(ligand=ligand)) == 3
    assert len(tc.ligand_table(ligand=ligand)) == 2
    assert len(tc.site_table(ligand=ligand)) == 2
    assert tc.enzyme_activity_table(ligand=ligand)[0]["role"] == "inhibitor"
    support = measurements.binding["ligand_selection"]["identity_support"]
    assert set(support) >= {CHEMBL, BDB, CCD}
    for record in support.values():
        for claim in record[0]["source_assertion_ids"]:
            assert ligand.source_assertion_store.get(claim)
    assert "ligand" in tc.describe_property("binding_affinities")["optional_inputs"]
    assert tc.query(ligand=ligand).proteins.ligand_measurements() == measurements.value
    assert len(tc.get(ligand=CHEMBL, ligand_measurements=True)) == 1
    assert len(tc.get(ligand=CHEMBL, ligand_deck=chosen, ligand_measurements=True)) == 2
    assert len(tc.get(binding_affinities=True)) == 1
    store = sab.KnowledgeStore(tmp_path / "pair.sqlite")
    (direct,) = sab.get(
        "P52270",
        **options,
        ligand_measurements=True,
        store=store,
        uniprot_client=FixtureUniProtClient(DATA),
        **clients(),
    )
    assert len(direct.value) == 2
    assert (
        store.load(direct.subject_ref).get(ligand=ligand, ligand_measurements=True)
        == direct.value
    )


def test_target_deck_has_its_own_scope_and_keeps_empty_members(tc, chosen):
    ligand = chosen.cards[0]
    empty = protein()
    deck = Deck([empty, tc])
    info = ligand.describe_property("tested_targets")
    assert info["client"] is None and "target_deck" in info["optional_inputs"]
    assert ligand.get(tested_targets=True, output="both").status == "not_queried"
    answer = ligand.small_molecules.tested_targets(target_deck=deck, output="both")
    assert answer.binding["target_deck_snapshot"] == deck.snapshot_id()
    assert len(answer.coverage) == 2
    assert answer.status == "partial"
    (target,) = answer.value
    assert target["member_index"] == 1 and target["target_ref"] == tc.pinned_ref()
    assert {m["molecule_ref"] for m in target["measurements"]} == {BDB, CHEMBL}
    assert {s.capture_ref for s in answer.sources} >= {
        tc.pinned_ref(),
        ligand.pinned_ref(),
    }
    assert ligand.get(tested_targets=True, target_deck=deck) == answer.value
    with pytest.raises(ArgumentError):
        ligand.get(tested_targets=True, target_deck=chosen)
    for invalid in (True, tc, "BTS", "chembl:"):
        with pytest.raises(ArgumentError):
            tc.get(ligand=invalid, binding_sites=True)
    with pytest.raises(ArgumentError):
        tc.get(ligand=ligand, canonical_sequence=True)


def test_reverse_lookup_retains_positions_in_a_mixed_target_deck(tc, chosen):
    ligand = chosen.cards[0]
    empty = protein()
    deck = Deck([ligand, tc, tc, empty])
    answer = ligand.get(tested_targets=True, target_deck=deck, output="both")
    assert answer.selection_rule == "tested_targets@2"
    assert answer.binding["target_scope"] == {
        "protein_members": 3,
        "distinct_protein_pins": 2,
        "excluded_members": [
            {
                "member_index": 0,
                "card_type": "small_molecule",
                "ref": ligand.pinned_ref(),
            }
        ],
    }
    assert [r["member_index"] for r in answer.value] == [1, 2]
    assert [r["member_index"] for r in answer.coverage] == [1, 2, 3]
    assert {s.item_indices for s in answer.sources} == {(0,), (1,)}
    assert "3 protein members" in answer.explain()["summary"]
    answer.value[0]["measurements"].clear()
    assert answer.value[1]["measurements"]
