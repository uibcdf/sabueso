"""Public TcTIM controls for per-form sites, activity and source coverage."""

from collections import Counter
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, SchemaError
from sabueso.resolver import EntityResolver, FixtureRCSBClient, FixtureUniProtClient
from sabueso.tools.db import bindingdb, chembl, interpro, pdb_ccd, pdbe_kb, unichem

DATA = Path("temp_data")
BTS = "pdb.ligand:BTS"
BTS_CHEMBL = "chembl:CHEMBL1161789"
MBC = "chembl:CHEMBL567076"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def blocked(*args, **kwargs):
        pytest.fail("A retained ligand report attempted a remote read")

    monkeypatch.setattr("socket.socket.connect", blocked)


def protein(**kwargs):
    return sab.get_card(
        "P52270",
        resolver=EntityResolver(
            FixtureUniProtClient(DATA), rcsb_client=FixtureRCSBClient(DATA)
        ),
        **kwargs,
    )


@pytest.fixture(scope="module")
def tc():
    return protein(
        chembl={},
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        bindingdb={},
        bindingdb_client=bindingdb.FixtureBindingDBClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
        ligand_sites=True,
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA),
        structures=["1SUX"],
        family_sites=True,
        interpro_client=interpro.FixtureInterProClient(DATA),
    )


@pytest.fixture(scope="module")
def ligands(tc):
    class CheckedChEMBL(chembl.FixtureChEMBLClient):
        def molecules(self, chembl_ids):
            assert len(chembl_ids) == 256
            assert all(code.startswith("CHEMBL") for code in chembl_ids)
            return super().molecules(chembl_ids)

    return sab.ligand_deck(
        tc,
        structure_ligands="all",
        chembl_client=CheckedChEMBL(DATA),
        ccd_client=pdb_ccd.FixtureCCDClient(DATA),
    )


@pytest.fixture(scope="module")
def report(tc, ligands):
    return tc.ligand_report(ligands)


def find(report, record):
    (item,) = [i for i in report["items"] if record in i["records"]]
    return item


def test_one_report_uses_one_pin_and_a_new_read_checks_the_card_again(tc, monkeypatch):
    card = Card.from_dict(tc.to_dict())
    original = card.pinned_ref
    pins = []

    def count():
        pins.append(original())
        return pins[-1]

    monkeypatch.setattr(card, "pinned_ref", count)
    report = card.ligand_report()
    assert pins == [report["card_ref"]]
    card.meta["review_note"] = "changed"
    assert card.ligand_report()["card_ref"] != report["card_ref"]
    assert len(pins) == 2


def test_plan_only_the_affinity_comparison_and_recheck_without_other_assays(tc):
    from unittest.mock import Mock

    cl = chembl.FixtureChEMBLClient(DATA)
    cc = pdb_ccd.FixtureCCDClient(DATA)
    cl.molecules = Mock(wraps=cl.molecules)
    cc.components = Mock(wraps=cc.components)
    pin = tc.pinned_ref()
    answer = tc.proteins.ligand_site_links(output="both")
    all_forms = sab.plan_ligand_deck(answer)
    assert all_forms["tested_record_count"] == 272
    assert all_forms["measurement_count"] == 510
    assert all_forms["records_by_source"] == {
        "ChEMBL": 256,
        "UniChem": 16,
        "PDB CCD": 6,
    }
    assert len(all_forms["acquire"]["ligand_refs"]) == 278
    plan = tc.plan_ligand_deck(endpoint="affinity")
    assert plan == sab.plan_ligand_deck(answer, endpoint="affinity")
    assert plan["rule"] == "ligand_deck_plan@1" and plan["protein_ref"] == pin
    assert plan["status"] == "needs_records"
    assert plan["measurement_count"] == plan["tested_record_count"] == 1
    assert plan["missing_tested_refs"] == [MBC]
    codes = ["BTS", "GOL", "HEX", "PEG", "PGE", "SO4"]
    assert plan["missing_site_refs"] == ["pdb.ligand:" + code for code in codes]
    assert plan["records_by_source"] == {"ChEMBL": 1, "PDB CCD": 6}
    rows = sab.ligand_table(answer, endpoint="affinity", site="linked")
    (step,) = rows.explain()["next_steps"]
    assert step["ligand_deck_snapshot"] is None
    assert step["records"] == {"ChEMBL": [MBC], "PDB CCD": plan["missing_site_refs"]}
    assert tc.plan_ligand_deck(**step["options"])["acquire"] == plan["acquire"]
    assert plan["unidentified_site_count"] == 2
    assert set(plan["site_record_assertions"]) == set(plan["missing_site_refs"])
    assert plan["pending"][MBC]["source_assertion_ids"]
    assert all(
        tc.source_assertion_store.get(key)
        for ids in plan["site_record_assertions"].values()
        for key in ids
    )
    assert plan["acquire"] == {
        "ligand_refs": [MBC, *plan["missing_site_refs"]],
        "structure_ligands": "all",
    }
    small = sab.ligand_deck(tc, **plan["acquire"], chembl_client=cl, ccd_client=cc)
    cl.molecules.assert_called_once_with(["CHEMBL567076"])
    cc.components.assert_called_once_with(codes)
    checked = tc.get(ligand_site_links=True, ligand_deck=small, output="both")
    done = sab.plan_ligand_deck(checked, endpoint="affinity")
    assert done["status"] == "compared" and done["reading_status"] == "partial"
    assert done["site_status_counts"] == {"not_linked": 1}
    assert done["acquire"] is None and not done["pending"]
    (kd,) = sab.ligand_table(checked, endpoint="affinity")
    assert kd["relationship_id"] in plan["pending"][MBC]["relationship_ids"]
    assert kd["normalized"].to("micromolar").magnitude == pytest.approx(10.4)
    assert tc.pinned_ref() == pin


def test_plan_supplements_only_outstanding_exact_forms(tc, ligands):
    plan = tc.proteins.plan_ligand_deck(ligand_deck=ligands)
    assert plan["ligand_deck_snapshot"] == ligands.snapshot_id()
    assert plan["records_by_source"] == {"ChEMBL": 1, "UniChem": 16}
    assert not plan["missing_site_refs"]
    assert "chembl:CHEMBL5172018" in plan["missing_tested_refs"]
    one = tc.plan_ligand_deck(ligand_deck=ligands, ligand_refs="bindingdb:50597989")
    assert one["acquire"]["ligand_refs"] == ["bindingdb:50597989"]
    assert one["records_by_source"] == {"UniChem": 1}
    combined = sab.enrich_ligand_deck(
        tc, ligands, plan=one, unichem_client=unichem.FixtureUniChemClient(DATA)
    )
    assert combined.ids() == ligands.ids()
    assert ligands.snapshot_id() == plan["ligand_deck_snapshot"]
    assert combined.meta["operations"][-1]["parameters"]["selection"]["records"] == [
        "bindingdb:50597989"
    ]
    done = tc.plan_ligand_deck(
        ligand_deck=combined, ligand_refs=["bindingdb:50597989", BTS_CHEMBL]
    )
    assert done["site_status_counts"] == {"linked": 2}
    assert done["acquire"] is None
    empty = tc.plan_ligand_deck(endpoint="affinity", ligand_refs=BTS_CHEMBL)
    assert empty["status"] == "no_measurements" and empty["acquire"] is None
    assert not empty["missing_site_refs"] and empty["ligand_refs"] == [BTS_CHEMBL]


def test_select_exact_records_before_acquiring_the_ligand_deck(tc, report):
    calls = []

    class ChEMBL(chembl.FixtureChEMBLClient):
        def molecules(self, identifiers):
            calls.append(list(identifiers))
            return super().molecules(identifiers)

    class CCD(pdb_ccd.FixtureCCDClient):
        def components(self, identifiers):
            calls.append(list(identifiers))
            return super().components(identifiers)

    subset = sab.ligand_deck(
        tc,
        ligand_refs=[BTS, BTS_CHEMBL, BTS],
        chembl_client=ChEMBL(DATA),
        ccd_client=CCD(DATA),
    )
    assert calls == [["CHEMBL1161789"], ["BTS"]]
    assert len(subset.cards) == 1
    assert subset.meta["selection"]["protein_ref"] == tc.pinned_ref()
    assert subset.meta["selection"]["records"] == [BTS, BTS_CHEMBL]
    exact = find(tc.ligand_report(subset), BTS)
    original = find(report, BTS)
    for key in ("sites", "site_status", "measurements", "reported_actions", "records"):
        assert exact[key] == original[key]
    assert {
        link["member_index"]
        for support in exact["identity"]["support"]
        for link in support["deck_links"]
    } == {0}


@pytest.mark.parametrize(
    "bad", [[], "BTS", "pdb.ligand:SO4", "chembl:CHEMBL9999999999", [BTS, None]]
)
def test_unknown_or_excluded_ligands_fail_before_any_read(tc, bad):
    with pytest.raises(ArgumentError):
        sab.ligand_deck(tc, ligand_refs=bad)


def test_select_bindingdb_monomers_once_and_preserve_support(tc, tmp_path):
    class Client(unichem.FixtureUniChemClient):
        def compound_by_source(self, source_id, compound_id):
            calls.append((source_id, compound_id))
            return super().compound_by_source(source_id, compound_id)

        def compound(self, key):
            pytest.fail("Repeated lookup by full key")

    calls = []
    ref = "bindingdb:50597989"
    deck = sab.ligand_deck(
        tc,
        ligand_refs=[ref, BTS, ref],
        unichem=True,
        unichem_client=Client(DATA),
        ccd_client=pdb_ccd.FixtureCCDClient(DATA),
    )
    assert calls == [(31, "50597989")]
    assert deck.meta["selection"] == {
        "rule": "selected_ligand_records@2",
        "records": [ref, BTS],
        "protein_ref": tc.pinned_ref(),
    }
    assert len(deck.cards) == 1
    assert deck.acquisition_trace["deck_snapshot_id"] == deck.snapshot_id()
    path = str(tmp_path / "monomers.jsonl")
    deck.to_jsonl(path)
    reopened = Deck.from_jsonl(path)
    assert reopened.snapshot_id() == deck.snapshot_id()
    entry = find(tc.ligand_report(reopened), ref)
    assert BTS in entry["records"]
    assert any(
        link["record"] == ref
        for s in entry["identity"]["support"]
        for link in s["deck_links"]
    )
    isolated = sab.ligand_deck(tc, ligand_refs=ref, unichem_client=Client(DATA))
    (card,) = isolated.cards
    key = card.get(inchikey=True, output="both")
    assert key.value == "XBNHRNFODJOFRU-UHFFFAOYSA-N"
    assert [s.name for s in key.sources] == ["UniChem"]


def test_identical_unichem_compound_from_distinct_dated_lookups(tc, tmp_path):
    codes = ["50332792", "50332793"]
    refs = ["bindingdb:" + code for code in codes]

    class Shared(unichem.FixtureUniChemClient):
        changed = False

        def compound_by_source(self, source_id, compound_id):
            assert source_id == 31 and compound_id in codes
            result = super().compound_by_source(source_id, codes[0])
            compound = result["compound"]
            compound["sources"] = [
                {"id": 31, "shortName": "bindingdb", "compoundId": code}
                for code in codes
            ]
            if self.changed and compound_id == codes[1]:
                compound["inchi"] = "different retained record"
            return dict(result, retrieved_at="read-" + compound_id)

    client = Shared(DATA)
    deck = sab.ligand_deck(tc, ligand_refs=refs, unichem_client=client)
    (source,) = deck.meta["sources"]
    assert source["requested"] == source["found"] == 2
    (shared,) = source["shared_compounds"]
    assert shared["lookups"] == [
        {"record": "bindingdb:" + code, "retrieved_at": "read-" + code}
        for code in codes
    ]
    (card,) = deck.cards
    assert {r["subject_ref"] for r in card.relationships("same_as")} == set(refs)
    (fact,) = card.source_assertion_store.find_by_field("relationships.same_as")
    assert fact["retrieved_at"] == shared["lookups"][0]["retrieved_at"]
    assert fact["asserted_value"]["sources"] == shared["compound"]["sources"]
    store = sab.KnowledgeStore(tmp_path / "ligands.sqlite")
    reopened = store.load_deck(store.save_deck(deck, "shared"))
    assert reopened.snapshot_id() == deck.snapshot_id()
    assert reopened.meta["sources"] == [source]
    client.changed = True
    with pytest.raises(SchemaError, match="different compound records"):
        sab.ligand_deck(tc, ligand_refs=refs, unichem_client=client)


@pytest.mark.parametrize(
    "bad",
    ["bindingdb:0", "bindingdb:050597989", "bindingdb:1234567890", "bindingdb:BTS"],
)
def test_invalid_or_absent_monomers_fail_before_acquisition(tc, bad):
    with pytest.raises(ArgumentError):
        sab.ligand_deck(tc, ligand_refs=["bindingdb:50597989", bad])


def test_failed_and_unsupported_monomers_remain_distinct(tc):
    from sabueso.core.errors import ConnectorError, RecordNotFoundError

    class Client(unichem.FixtureUniChemClient):
        def compound_by_source(self, source_id, compound_id):
            if compound_id == "50332792":
                raise ConnectorError("synthetic outage")
            if compound_id == "50332793":
                raise RecordNotFoundError("synthetic empty response")
            if compound_id == "50332794":
                return super().compound_by_source(source_id, "50597989")
            response = super().compound_by_source(source_id, compound_id)
            if compound_id == "50332795":
                response["returned_compound_count"] = 2
            if compound_id == "50332796":
                response["compound"]["standardInchiKey"] = None
            return response

    ids = ["bindingdb:" + str(n) for n in range(50332792, 50332797)]
    deck = sab.ligand_deck(
        tc, ligand_refs=ids + ["bindingdb:50597989"], unichem_client=Client(DATA)
    )
    assert len(deck.cards) == 1
    (source,) = deck.meta["sources"]
    assert source["status"] == "partial" and source["found"] == 1
    assert source["not_found"] == [ids[1]]
    assert [e["record"] for e in source["errors"]] == [ids[0]]
    assert {u["ref"]: u["reason"] for u in deck.meta["unanchored"]} == {
        ids[2]: "unconfirmed_monomer",
        ids[3]: "ambiguous_unichem_result",
        ids[4]: "no_standard_inchikey",
    }
    # The protein glossary must apply the same checks as a selected Deck.
    captured = protein(
        bindingdb={},
        bindingdb_client=bindingdb.FixtureBindingDBClient(DATA),
        unichem_client=Client(DATA),
    )
    record = next(
        r for r in captured.quality["enrichments"] if r["source"] == "BindingDB"
    )
    assert record["unichem_errors"] == [ids[0]]
    assert record["unanchored"] == ids[1:]
    assert record["anchored"] == 11
    measurements = captured.proteins.ligand_measurements()
    assert len(measurements) == 17
    # Two other valid UniChem responses also list 50332793 and 50332795.
    # Inspect each monomer's own lookup, independently of those aliases.
    for ref in ids:
        assert any(m["molecule_ref"] == ref for m in measurements)
        assert all(
            r["qualifiers"]["molecule_ref"] is None
            for r in captured.relationships("has_bioactivity", object_ref=ref)
        )
    for ref in (ids[0], ids[2], ids[4]):
        assert all(ref not in i["records"] for i in captured.entity_identities.values())


def test_tctim_links_the_exact_tested_form_before_reporting_sites(tc, ligands):
    answer = tc.get(ligand_site_links=True, output="both", ligand_deck=ligands)
    missing = answer.binding["missing_ligand_refs"]
    assert answer.status == "partial" and answer.reason == "missing_ligand_identities"
    assert len(missing) == 17 and "chembl:CHEMBL5172018" in missing
    assert sum(ref.startswith("bindingdb:") for ref in missing) == 16
    assert answer.binding["unidentified_site_count"] == 2
    assert "missing_ligand_refs" in answer.explain()["summary"]
    monomer = "bindingdb:50597989"
    partial = next(r for r in answer.value if r["molecule_ref"] == monomer)
    assert (
        not partial["binding_sites"] and partial["site_status"] == "unresolved_identity"
    )
    reviewed = sab.plan_ligand_deck(answer)
    partial = sab.enrich_ligand_deck(
        tc,
        ligands,
        plan=reviewed,
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
    )
    step = partial.meta["operations"][-1]["parameters"]
    assert len(step["changes"]) == 15
    assert step["sources"][0]["status"] == "not_found"
    assert step["sources"][1]["found"] == 16
    remaining = tc.plan_ligand_deck(ligand_deck=partial)
    assert remaining["acquire"]["ligand_refs"] == ["chembl:CHEMBL5172018"]
    complete = tc.enrich_ligand_deck(
        partial, plan=remaining, chembl_client=chembl.FixtureChEMBLClient(DATA / "rhea")
    )
    assert len(complete.cards) == len(set(complete.ids())) == 262
    result = tc.proteins.ligand_site_links(ligand_deck=complete, output="both")
    assert result.status == "known" and result.binding["missing_ligand_refs"] == []
    assert len(result.value) == 272
    assert sum(len(r["ligand_measurements"]) for r in result.value) == 510
    assert Counter(r["site_status"] for r in result.value) == {
        "linked": 2,
        "not_linked": 270,
    }
    linked = {r["molecule_ref"]: r for r in result.value if r["binding_sites"]}
    assert set(linked) == {monomer, BTS_CHEMBL}
    for row in linked.values():
        assert row["link_scope"] == "ligand_only"
        assert {s["ligand_ref"] for s in row["binding_sites"]} == {BTS}
        assert {s["source"] for s in row["binding_sites"]} == {"PDBe-KB", "RCSB PDB"}
        assert any(s["positions"] == [71, 75, 102] for s in row["binding_sites"])
        (measurement,) = row["ligand_measurements"]
        assert measurement["molecule_ref"] == row["molecule_ref"]
        assert measurement["type"] == "IC50"
        assert measurement["normalized"].to("micromolar").magnitude == pytest.approx(33)
        assert str(measurement["document_record"]["pubmed"]) == "35189560"


def test_explicit_identity_links_assay_to_observed_site_on_two_chains(
    tc, ligands, report
):
    assert report["rule"] == "protein_ligand_report@1"
    assert report["card_ref"] == tc.pinned_ref()
    assert report["ligand_deck_snapshot"] == ligands.snapshot_id()
    assert [s["missing"] for s in report["identity_sources"]] == [[], []]
    assert [s["requested"] for s in report["identity_sources"]] == [256, 6]
    assert len(report["items"]) == 262
    assert Counter(i["site_status"] for i in report["items"]) == {
        "reported": 6,
        "not_linked": 256,
    }
    item = find(report, BTS)
    assert item["records"] == ["bindingdb:50597989", BTS_CHEMBL, BTS]
    assert item["reported_actions"] == ["INHIBITOR"]
    assert item["ligand_ref"] in report["by_action"]["INHIBITOR"]
    assert item["identity"]["status"] == "anchored"
    assert {
        link["record"]
        for entry in item["identity"]["support"]
        for link in entry["deck_links"]
    } == {BTS, BTS_CHEMBL}
    (site,) = item["sites"]
    assert site["positions"] == [71, 75, 102]
    assert site["source_assertion_ids"]
    assert site["structures"] == ["pdb:1SUX"]
    assert site["instances"][0]["chains"] == ["A", "B"]
    assert {m["source"] for m in item["measurements"]} == {"ChEMBL", "BindingDB"}
    (record,) = [m for m in item["measurements"] if m["reported_action"]]
    assert record["document_record"]["pubmed"] == "35189560"
    assert record["assay"] == "CHEMBL5138431"
    assert (
        record["reported_action"]["source_assertion_id"]
        in record["source_assertion_ids"]
    )
    assert record["endpoint_kind"] == "half_maximal_inhibition"
    assert record["normalized"].to("micromolar").magnitude == pytest.approx(33)
    assert len(report["by_action"]["INHIBITOR"]) == 9
    assert len(report["by_endpoint"]["IC50"]) == 21
    assert "Ki" not in report["by_endpoint"]


def test_functional_roles_reference_the_stated_assay_only(tc, ligands):
    report = tc.functional_effects(ligands)
    roles = report["by_role"]["inhibitor"]
    assert {r["ligand_ref"] for r in roles} == set(report["by_action"]["INHIBITOR"])
    assert all(r["source"] == "ChEMBL" and r["molecule_ref"] != MBC for r in roles)
    (role,) = [r for r in roles if r["molecule_ref"] == BTS_CHEMBL]
    assert role["assay"] == "CHEMBL5138431"
    item = find(report, BTS)
    (measurement,) = [
        m
        for m in item["measurements"]
        if m["relationship_id"] == role["relationship_id"]
    ]
    assert role["source_assertion_ids"] == [
        measurement["reported_action"]["source_assertion_id"]
    ]
    assert item["sites"][0]["positions"] == [71, 75, 102]
    assert report["status"]["sequence_changes"] == "not_stated"
    assert report["status"]["enzyme_modulators"] == "not_queried"


def test_captured_effect_properties_share_one_reading_and_pin_the_deck(
    tc, ligands, report, monkeypatch
):
    from unittest.mock import Mock

    from sabueso.core import effect_properties

    reader = Mock(wraps=effect_properties.ligand_report)
    monkeypatch.setattr(effect_properties, "ligand_report", reader)
    copies = Deck([tc, tc]).query(ligand_deck=ligands)
    first, second = copies.proteins.reported_ligands(output="both")
    assert first.value == second.value == report["items"]
    bts_index = next(i for i, item in enumerate(first.value) if BTS in item["records"])
    support = [s for s in first.sources if bts_index in s.item_indices]
    assert any(s.capture_ref == tc.pinned_ref() for s in support)
    assert any(s.capture_ref != tc.pinned_ref() for s in support)
    first.value[bts_index]["sites"].clear()
    assert second.value[bts_index]["sites"]
    effects = copies.proteins.functional_effects()[0]
    assert effects["ligand_deck_snapshot"] == report["ligand_deck_snapshot"]
    assert effects["items"] == report["items"]
    roles = copies.proteins.inhibitors(output="both")[0]
    assert effects["by_role"]["inhibitor"] == roles.value
    index = next(
        i for i, row in enumerate(roles.value) if row["molecule_ref"] == BTS_CHEMBL
    )
    citations = [s for s in roles.sources if index in s.item_indices]
    assert [s.assertion_id for s in citations if s.capture_ref == tc.pinned_ref()] == (
        roles.value[index]["source_assertion_ids"]
    )
    assert {s.capture_ref for s in citations if s.capture_ref != tc.pinned_ref()} == {
        s.capture_ref for s in support if s.capture_ref != tc.pinned_ref()
    }
    assert all(s.item_indices.count(index) == 1 for s in citations)
    assert copies.proteins.binding_affinities()[0][0]["type"] == "Kd"
    assert reader.call_count == 1


def test_affinity_activity_and_unreported_action_are_distinct(report):
    item = find(report, MBC)
    assert item["site_status"] == "not_linked"
    assert item["reported_actions"] == []
    assert report["by_endpoint"]["Kd"] == [item["ligand_ref"]]
    kd = next(m for m in item["measurements"] if m["type"] == "Kd")
    ic50 = next(m for m in item["measurements"] if m["type"] == "IC50")
    assert kd["endpoint_kind"] == "dissociation_constant"
    assert kd["normalized"].to("micromolar").magnitude == pytest.approx(10.4)
    assert (
        kd["document_record"]["pubmed"]
        == ic50["document_record"]["pubmed"]
        == "19733070"
    )
    assert ic50["normalized"].to("micromolar").magnitude == pytest.approx(6.5)
    assert kd["assay"] != ic50["assay"]
    rows = [m for i in report["items"] for m in i["measurements"]]
    assert len(rows) == len({m["relationship_id"] for m in rows}) == 510
    assert Counter(m["result_status"] for m in rows) == {
        "quantified": 325,
        "not_determined": 185,
    }
    assert any(m["relation"] == ">" and m["type"] == "IC50" for m in rows)
    assert all(m["reported_action"] is None for m in rows if m["type"] == "Inhibition")
    assert all(m["source_assertion_ids"] for m in rows)


def test_retains_annotations_and_does_not_turn_a_generic_substrate_into_a_molecule(
    report,
):
    sites = report["annotated_sites"]
    assert [s["positions"] for s in sites if s["kind"] == "binding_site"] == [
        [12],
        [14],
    ]
    assert [s["positions"] for s in sites if s["kind"] == "active_site"] == [
        [96],
        [168],
    ]
    assert next(s for s in sites if s["description"] == "catalytic triad")[
        "positions"
    ] == [14, 96, 168]
    assert all(s["source_assertion_id"] for s in sites)
    assert all(i["annotations"] == [] for i in report["items"])
    assert all(
        not find(report, "pdb.ligand:" + code)["measurements"]
        for code in ("SO4", "PGE", "GOL", "HEX", "PEG")
    )
    assert report["canonical_reference"]["sequence_versions"] == [1]
    assert any(
        row["source"] == "PubChem BioAssay" and row["state"] == "not_queried"
        for row in report["coverage"]
    )


def test_uniprot_ligand_identifier_keeps_both_labels_and_each_original_annotation():
    hk = sab.create_protein_card("P52789", data_dir=DATA)
    report = hk.ligand_report()
    atp = find(report, "chebi:30616")
    assert atp["names"] == ["ATP"]
    assert atp["site_status"] == "reported"
    assert {a["ligand"]["label"] for a in atp["annotations"]} == {"1", "2"}
    assert atp["measurements"] == [] and atp["sites"] == []


def test_unmatched_sources_and_different_tested_forms_stay_visible(tc, report):
    plain = tc.ligand_report()
    assert plain["ligand_deck_snapshot"] is None
    assert find(plain, BTS)["measurements"] == []
    assert find(plain, BTS_CHEMBL)["site_status"] == "not_linked"
    tested = find(report, "chembl:CHEMBL5172018")
    parent = find(report, "bindingdb:50597994")
    assert tested["measurements"][0]["parent_ref"] == "chembl:CHEMBL5221269"
    assert parent["ligand_ref"] != tested["ligand_ref"]
    assert parent["reported_actions"] == []
    assert tested["reported_actions"] == ["INHIBITOR"]


def test_absent_site_lookup_is_different_from_a_failed_request_and_from_entry_contacts():
    base = dict(chembl={}, chembl_client=chembl.FixtureChEMBLClient(DATA))
    plain = protein(**base).ligand_report()
    assert find(plain, MBC)["site_status"] == "not_queried"
    structure = protein(structures=["1SUX"]).ligand_report()
    bts = find(structure, BTS)
    assert bts["sites"] == [] and bts["site_status"] == "reported"
    assert bts["structures"][0]["instances"][0]["positions"] == [71, 75, 102]
    from sabueso._private.smonitor.warnings import EnrichmentFailedWarning

    with pytest.warns(EnrichmentFailedWarning):
        failed = protein(
            **base,
            ligand_sites=True,
            pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA, failing={"P52270"}),
        )
    assert find(failed.ligand_report(), MBC)["site_status"] == "unavailable"


def test_reopening_and_mutating_a_result_do_not_change_the_card(
    tc, ligands, report, tmp_path
):
    original = tc.pinned_ref()
    card_path, deck_path = tmp_path / "protein.json", tmp_path / "molecules.jsonl"
    tc.to_json(str(card_path))
    ligands.to_jsonl(str(deck_path))
    restored = Card.from_json(str(card_path)).ligand_report(
        Deck.from_jsonl(str(deck_path))
    )
    assert restored == report
    item = find(restored, BTS)
    item["measurements"][0]["assay_record"].clear()
    item["sites"][0]["positions"].clear()
    assert tc.pinned_ref() == original
    assert tc.ligand_report(ligands) == report


def test_missing_support_never_creates_a_site_link_or_an_action(tc, ligands):
    molecule = next(
        m for m in ligands.cards if m.id.endswith("XBNHRNFODJOFRU-UHFFFAOYSA-N")
    )
    altered = Card.from_dict(molecule.to_dict())
    (link,) = [r for r in altered.relationships("same_as") if r["subject_ref"] == BTS]
    altered.source_assertion_store.get(link["source_assertion_ids"][0])[
        "asserted_value"
    ]["object_ref"] = "other"
    protein_copy = Card.from_dict(tc.to_dict())
    row = next(
        r
        for r in protein_copy.relationships("has_bioactivity")
        if r["object_ref"] == BTS_CHEMBL
    )
    protein_copy.source_assertion_store.get(row["source_assertion_ids"][0])[
        "asserted_value"
    ]["activity"]["action_type"]["action_type"] = "OTHER"
    changed = protein_copy.ligand_report(Deck([altered]))
    assert not find(changed, BTS)["measurements"]
    assert not find(changed, BTS_CHEMBL)["reported_actions"]


def test_rejects_wrong_types_even_when_digestion_is_skipped(tc, ligands):
    for skip in (True, False):
        for obj in ("all", Deck([tc])):
            with pytest.raises(ArgumentError):
                tc.ligand_report(obj, skip_digestion=skip)
    with pytest.raises(ArgumentError):
        ligands.cards[0].ligand_report()


def test_competing_identifiers_never_transfer_a_site(tc, ligands):
    changed = Card.from_dict(tc.to_dict())
    changed.register_identity(
        "inchikey:PEDCQBHIVMGVHV-UHFFFAOYSA-N",
        [BTS],
        "small_molecule",
        {"by": "synthetic negative control"},
    )
    report = changed.ligand_report(ligands)
    assert find(report, BTS)["identity"]["status"] == "conflicting"
    assert not find(report, BTS)["measurements"]
    assert not find(report, BTS_CHEMBL)["sites"]
    for key in ("ligand_site_links", "ligand_profiles"):
        answer = changed.get(**{key: True}, ligand_deck=ligands, output="both")
        assert answer.status == "conflicting" and answer.explain()["next_steps"] == []


def test_offline_example_exports_both_numeric_and_missing_records(
    tc, ligands, report, tmp_path
):
    import csv
    import runpy

    example = runpy.run_path("examples/user_journeys/tctim_ligands.py")
    reading = tc.proteins.ligand_site_links(ligand_deck=ligands, output="both")
    example["export"](report, reading, tmp_path)
    with (tmp_path / "tctim.tsv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    assert len(rows) == 515
    assert sum(r["result"] == "not_determined" for r in rows) == 185
    assert {r["endpoint"] for r in rows if r["tested_form"] == MBC} == {"IC50", "Kd"}
    assert all(r["activity_assertions"] for r in rows if r["provider"])
    page = (tmp_path / "tctim.html").read_text(encoding="utf-8")
    assert page.count("<tr data-tags=") == 277
    assert "1 linked · 17 unresolved" in page
    pending = [r for r in rows if r["site_status"] == "unresolved_identity"]
    assert len(pending) == 18 and len({r["tested_form"] for r in pending}) == 17
    assert all(not r["contacts"] and not r["site_assertions"] for r in pending)
    (bdb,) = [r for r in pending if r["tested_form"] == "bindingdb:50597989"]
    assert bdb["records"] == bdb["ligand"] == bdb["tested_form"]
    assert not bdb["action"] and not bdb["names"] and not bdb["identity_assertions"]
    assert [r["tested_form"] for r in rows if r["site_status"] == "linked"] == [
        BTS_CHEMBL
    ]
    with pytest.raises(ValueError, match="same Card and Deck"):
        list(example["entries"]({**report, "ligand_deck_snapshot": None}, reading))
    assert "CHEMBL5138431" in page and "19733070" in page
    assert "protein_ligand_report@1" in page and "BRENDA enzyme modulators" not in page


def test_example_keeps_brenda_roles_separate_from_assay_and_site_indices(
    report, tmp_path
):
    import csv
    import runpy
    from copy import deepcopy

    example = runpy.run_path("examples/user_journeys/tctim_ligands.py")
    enriched, reading = example["read"](DATA, complete=False)
    # A new Card must pin site declarations to its own snapshot.
    assert enriched["card_ref"] != report["card_ref"]
    expected = deepcopy(report["items"])
    for item in expected:
        for site in item["sites"]:
            for flags in site.get("investigation_flags", {}).values():
                for declaration in flags["declarations"]:
                    location = declaration["location"]
                    assert location["card_ref"] == report["card_ref"]
                    location["card_ref"] = enriched["card_ref"]
                    location["snapshot_id"] = enriched["card_ref"].rsplit("@", 1)[1]
    assert enriched["items"] == expected
    for key in ("by_action", "by_endpoint"):
        assert enriched[key] == report[key]
    example["export"](enriched, reading, tmp_path)
    with (tmp_path / "tctim_modulators.tsv").open(
        encoding="utf-8", newline=""
    ) as stream:
        roles = list(csv.DictReader(stream, delimiter="\t"))
    assert len(roles) == 4
    assert all(r["source_assertion_ids"] for r in roles)
    assert roles[-1]["role_id"] == "inhibitor/80996"
    assert roles[-1]["shared_pmid"] == "15321726"
    page = (tmp_path / "tctim.html").read_text(encoding="utf-8")
    assert "protein_ligand_report@2" in page and "BRENDA enzyme modulators (4)" in page
    assert "https://pubmed.ncbi.nlm.nih.gov/15321726/" in page


def test_example_completes_exact_records_and_separates_actions(tmp_path):
    import csv
    import runpy

    example = runpy.run_path("examples/user_journeys/tctim_ligands.py")
    card, deck, reading = example["capture"](DATA)
    report = card.ligand_report(deck)
    counts = example["coverage"](report, reading, deck)
    assert counts["tested_forms"] == counts["anchored_forms"] == 272
    assert counts["tested_identities"] == 257
    assert counts["with_site"] == 1 and counts["site_only"] == 5
    assert counts["results"] == {"quantified": 325, "not_determined": 185}
    assert counts["endpoints"]["Kd"] == {
        "rows": 1,
        "exact_identities": 1,
        "exact_with_site": 0,
        "relations": {"=": 1},
    }
    assert counts["endpoints"]["Ki"]["rows"] == 0
    assert counts["endpoints"]["IC50"]["exact_identities"] == 20
    assert counts["endpoints"]["IC50"]["relations"] == {"=": 37, ">": 1}
    assert counts["logp_methods"] == {"ALogP": 257}
    assert counts["descriptor_status"]["pubchem_cid"] == {"unknown_coverage": 257}
    assert counts["descriptor_status"]["molecular_weight"]["known"] == 256
    assert counts["descriptor_status"]["molecular_weight"]["conflicting"] == 1
    example["export"](report, reading, tmp_path)
    with (tmp_path / "tctim.tsv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    assert len(rows) == 515
    assays = [r for r in rows if r["tested_form"]]
    assert len({r["relationship"] for r in assays}) == 510
    assert Counter(r["site_status"] for r in assays) == {"linked": 2, "not_linked": 508}
    assert sum(r["result"] == "not_determined" for r in assays) == 185
    assert all(r["identity_assertions"] for r in assays)
    linked = [r for r in assays if r["site_status"] == "linked"]
    assert {r["tested_form"]: r["action"] for r in linked} == {
        "bindingdb:50597989": "",
        BTS_CHEMBL: "INHIBITOR",
    }
    assert all(BTS in r["contacts"] and "71, 75, 102" in r["contacts"] for r in linked)
    assert all(r["site_assertions"] and r["activity_assertions"] for r in linked)
    assert all(not r["contacts"] for r in assays if r["site_status"] == "not_linked")
    page = (tmp_path / "tctim.html").read_text(encoding="utf-8")
    assert (
        "272 tested forms · 510 measurements · 2 linked · 0 unresolved · 5 site only"
        in page
    )
    assert "protein_ligand_site_links@1" in page
    assert page.count("<tr data-tags=") == 277


def test_binding_sites_keep_instance_contacts_and_assay_support_separate(tc, ligands):
    answer = tc.proteins.binding_sites(ligand_deck=ligands, output="both")
    assert answer.selection_rule == "protein_binding_sites@1"
    assert Counter(s["source"] for s in answer.value) == {
        "UniProt": 2,
        "PDBe-KB": 6,
        "RCSB PDB": 8,
    }
    annotated = [s for s in answer.value if s["kind"] == "annotation"]
    assert [s["positions"] for s in annotated] == [[12], [14]]
    assert all(
        s["ligand_ref"] is None and not s["ligand_measurements"] for s in annotated
    )
    rows = [(i, s) for i, s in enumerate(answer.value) if BTS in s["ligand_records"]]
    (_, aggregate), (index, instance) = rows
    assert aggregate["kind"] == "aggregate" and aggregate["chains"] is None
    assert instance["kind"] == "instance" and instance["ligand"]["asym_id"] == "J"
    assert instance["structures"] == ["pdb:1SUX"]
    assert instance["positions"] == aggregate["positions"] == [71, 75, 102]
    assert instance["sequence_versions"] == [1]
    assert instance["overlap_status"] == "computed" and not instance["overlaps"]
    (sulfate,) = [
        s
        for s in answer.value
        if s["kind"] == "aggregate" and "pdb.ligand:SO4" in s["ligand_records"]
    ]
    assert sulfate["ligand"]["record"] == "pdb.ligand:SO4"
    assert sulfate["ligand_ref"].startswith("inchikey:")
    assert any(
        o["kind"] == "family_site"
        and o["description"] == "catalytic triad"
        and o["matched"] == [14]
        for o in sulfate["overlaps"]
    )
    assert [(c["chain"], c["position"]) for c in instance["residues"]] == [
        ("A", 71),
        ("A", 75),
        ("B", 102),
    ]
    assert instance["residues"][0]["min_distance"].to(
        "angstrom"
    ).magnitude == pytest.approx(3.351)
    assert instance["measurement_scope"] == "ligand_only"
    assert any(m["assay"] == "CHEMBL5138431" for m in instance["ligand_measurements"])
    support = [s for s in answer.sources if index in s.item_indices]
    assert {
        s.name for s in support if s.assertion_id in instance["source_assertion_ids"]
    } == {"RCSB PDB"}
    assert len(instance["reference_assertion_ids"]) == 3
    assert set(instance["reference_assertion_ids"]) <= {
        s.assertion_id for s in support if s.name == "UniProt"
    }
    assert {"ChEMBL", "BindingDB"} <= {s.name for s in support}
    assert any(s.capture_ref != tc.pinned_ref() for s in support)
    assert all(MBC not in s["ligand_records"] for s in answer.value)
    assert (
        len(
            {
                s["ligand"]["asym_id"]
                for s in answer.value
                if s["kind"] == "instance" and s["ligand"]["comp_id"] == "SO4"
            }
        )
        == 7
    )


def test_changed_instance_does_not_reuse_original_contact_support(tc):
    altered = tc._detached_copy()
    rel = next(
        r
        for r in altered.relationships("has_structure")
        if r["object_ref"] == "pdb:1SUX"
    )
    stored = altered.relationship_store.get(rel["id"])
    ligand = next(
        item for item in stored["qualifiers"]["ligands"] if item["comp_id"] == "BTS"
    )
    ligand["instances"][0]["contacts"][0]["position"] = 96
    answer = altered.get(binding_sites=True, output="both")
    assert answer.status == "partial"
    (record,) = [
        s
        for s in answer.value
        if s["kind"] == "instance" and s["ligand"]["comp_id"] == "BTS"
    ]
    assert record["contact_status"] == "unverified"
    assert record["positions"] is None and record["source_assertion_ids"] == []
    assert record["overlap_status"] == "not_computed"
    assert record["overlaps"] == []
