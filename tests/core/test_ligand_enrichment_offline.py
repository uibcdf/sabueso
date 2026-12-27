"""Incremental chemical acquisition on the public P52270 control."""

from copy import deepcopy
from unittest.mock import Mock

import pytest

import sabueso as sab
from sabueso._private.smonitor.warnings import (
    EnrichmentFailedWarning,
    EnrichmentPartialWarning,
    UnanchoredRecordsWarning,
)
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import bindingdb, chembl, pdb_ccd, pdbe_kb, unichem

BTS = "pdb.ligand:BTS"
TESTED = "chembl:CHEMBL1161789"
MONOMER = "bindingdb:50597989"
KD = "chembl:CHEMBL567076"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def blocked(*args, **kwargs):
        pytest.fail("Unexpected remote ligand acquisition")

    monkeypatch.setattr("socket.socket.connect", blocked)


@pytest.fixture(scope="module")
def protein():
    return sab.get_card(
        "P52270",
        resolver=EntityResolver(FixtureUniProtClient("temp_data")),
        chembl={},
        chembl_client=chembl.FixtureChEMBLClient(),
        bindingdb={},
        bindingdb_client=bindingdb.FixtureBindingDBClient(),
        unichem_client=unichem.FixtureUniChemClient(),
        ligand_sites=True,
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(),
    )


@pytest.fixture(scope="module")
def chosen(protein):
    return sab.ligand_deck(
        protein,
        structure_ligands="all",
        ligand_refs=[BTS],
        ccd_client=pdb_ccd.FixtureCCDClient(),
    )


@pytest.fixture
def clients():
    ch = chembl.FixtureChEMBLClient()
    cc = pdb_ccd.FixtureCCDClient()
    uc = unichem.FixtureUniChemClient()
    ch.molecules = Mock(wraps=ch.molecules)
    cc.components = Mock(wraps=cc.components)
    uc.compound_by_source = Mock(wraps=uc.compound_by_source)
    return dict(chembl_client=ch, ccd_client=cc, unichem_client=uc)


def test_affinity_supplement_and_no_repeat(protein, chosen, clients):
    first = chosen.snapshot_id()
    plan = protein.plan_ligand_deck(ligand_deck=chosen, endpoint="affinity")
    result = sab.enrich_ligand_deck(protein, chosen, plan=plan, **clients)
    assert result.cards[0].pinned_ref() == chosen.cards[0].pinned_ref()
    assert len(result.cards) == len(set(result.ids())) == 7
    assert all(result.basis(c.id)["ligand_of"] == protein.id for c in result.cards)
    step = result.meta["operations"][0]["parameters"]
    assert step["input_deck_snapshot"] == first
    assert step["protein_ref"] == protein.pinned_ref()
    assert step["selection"]["records"] == plan["acquire"]["ligand_refs"]
    assert [c["member_index"] for c in step["changes"]] == list(range(1, 7))
    assert all(c["before"] is None for c in step["changes"])
    assert result.acquisition_trace["deck_snapshot_id"] == result.snapshot_id()
    assert result.acquisition_trace["input_card_refs"] == [protein.pinned_ref()]
    assert result.acquisition_traces == [
        chosen.acquisition_trace,
        result.acquisition_trace,
    ]

    again = protein.enrich_ligand_deck(result, endpoint="affinity", **clients)
    assert again.snapshot_id() == result.snapshot_id()
    assert again.acquisition_trace is None
    assert again.acquisition_traces == result.acquisition_traces
    assert again.cards[0] is not result.cards[0]
    clients["chembl_client"].molecules.assert_called_once_with(["CHEMBL567076"])
    clients["ccd_client"].components.assert_called_once_with(
        ["GOL", "HEX", "PEG", "PGE", "SO4"]
    )
    clients["unichem_client"].compound_by_source.assert_not_called()
    result.cards[0].meta["changed"] = True
    result.meta["selection"]["records"].clear()
    assert chosen.snapshot_id() == first and again.cards[0].meta == chosen.cards[0].meta
    assert again.meta["selection"] == chosen.meta["selection"]


def test_one_anchor_two_supplements_and_reopening(protein, chosen, clients, tmp_path):
    first = protein.enrich_ligand_deck(chosen, ligand_refs=TESTED, **clients)
    result = protein.enrich_ligand_deck(
        first, ligand_refs=[MONOMER, MONOMER], **clients
    )
    assert len(result.cards) == len(first.cards) == 6
    assert result.ids() == first.ids()
    clients["unichem_client"].compound_by_source.assert_called_once_with(31, "50597989")
    steps = result.explain(result.cards[0].id)["operations"]
    assert len(steps) == 2 and steps[0] == first.meta["operations"][0]
    second = steps[1]["parameters"]
    assert second["selection"]["records"] == [MONOMER]
    assert second["input_deck_snapshot"] == first.snapshot_id()
    (change,) = second["changes"]
    assert change["before"] == first.cards[0].pinned_ref()
    assert change["after"] == result.cards[0].pinned_ref()
    assert change["member_index"] == 0
    assert len({change[k] for k in ("before", "after", "acquired")}) == 3
    member = result.cards[0]
    assert member.quality["conflicts"] == first.cards[0].quality["conflicts"]
    assert {s.name for s in member.get(inchikey=True, output="both").sources} == {
        "ChEMBL",
        "PDB CCD",
        "UniChem",
    }
    for old in first.cards[0].source_assertion_store.to_list():
        assert member.source_assertion_store.get(old["id"]) == old
    sources = [s["source"] for s in protein.ligand_report(result)["identity_sources"]]
    assert sources == ["PDB CCD", "ChEMBL", "PDB CCD", "UniChem"]
    traces = result.acquisition_traces
    assert [t["deck_snapshot_id"] for t in traces] == [
        d.snapshot_id() for d in (chosen, first, result)
    ]
    assert [r["source"] for r in traces[-1]["records"]] == ["UniChem"]
    traces[0]["records"].clear()
    assert result.acquisition_traces[0] == chosen.acquisition_trace
    assert "acquisition_trace" not in str(result.meta)

    result.to_jsonl(tmp_path / "ligands.jsonl")
    result.to_sqlite(tmp_path / "ligands.db")
    store = sab.KnowledgeStore(tmp_path / "knowledge.db")
    pin = store.save_deck(result, "ligands")
    for reopened in (
        Deck.from_jsonl(tmp_path / "ligands.jsonl"),
        Deck.from_sqlite(tmp_path / "ligands.db"),
        store.load_deck(pin),
    ):
        assert reopened.snapshot_id() == result.snapshot_id()
        assert reopened.acquisition_traces == []
        rows = protein.ligand_report(reopened)["items"]
        assert any({TESTED, BTS, MONOMER} <= set(r["records"]) for r in rows)
        checked = protein.plan_ligand_deck(
            ligand_deck=reopened, ligand_refs=[TESTED, MONOMER]
        )
        assert checked["site_status_counts"] == {"linked": 2}
        assert checked["acquire"] is None


def test_keep_failed_intake_and_retry_only_the_gap(protein, chosen, clients, tmp_path):
    clients["chembl_client"].failing.add("CHEMBL567076")
    with pytest.warns(EnrichmentFailedWarning):
        partial = protein.enrich_ligand_deck(chosen, endpoint="Kd", **clients)
    assert len(partial.cards) == 6
    step = partial.meta["operations"][-1]["parameters"]
    assert [s["status"] for s in step["sources"]] == ["error", "added"]
    partial.to_jsonl(tmp_path / "partial.jsonl")
    reopened = Deck.from_jsonl(tmp_path / "partial.jsonl")
    clients["chembl_client"].failing.clear()
    result = protein.enrich_ligand_deck(reopened, endpoint="Kd", **clients)
    assert len(result.acquisition_traces) == 1
    assert len(result.meta["operations"]) == 2
    assert result.meta["operations"][0]["parameters"] == step
    assert result.meta["operations"][1]["parameters"]["selection"]["records"] == [KD]
    assert clients["ccd_client"].components.call_count == 1
    assert clients["chembl_client"].molecules.call_count == 2
    assert protein.plan_ligand_deck(ligand_deck=result, endpoint="Kd")[
        "site_status_counts"
    ] == {"not_linked": 1}


def test_unanchored_is_not_a_negative_site_comparison(protein, chosen, clients):
    record = clients["chembl_client"].molecules(["CHEMBL567076"])
    record["molecules"]["CHEMBL567076"]["molecule_structures"] = {}
    clients["chembl_client"].molecules.return_value = record
    with pytest.warns(UnanchoredRecordsWarning):
        result = protein.enrich_ligand_deck(chosen, endpoint="Kd", **clients)
    step = result.meta["operations"][-1]["parameters"]
    assert step["unanchored"] == [{"ref": KD, "reason": "no_standard_inchikey"}]
    assert protein.plan_ligand_deck(ligand_deck=result, endpoint="Kd")[
        "missing_tested_refs"
    ] == [KD]


def test_reject_stale_or_changed_requests_before_access(protein, chosen, clients):
    plan = protein.plan_ligand_deck(ligand_deck=chosen, endpoint="Kd")
    altered = deepcopy(plan)
    altered["acquire"]["ligand_refs"].append(TESTED)
    stale = Deck(chosen.cards, meta=deepcopy(chosen.meta))
    stale.meta["notes"].append("different snapshot")
    other = protein._detached_copy()
    other.meta["changed"] = True
    duplicate = Deck([*chosen.cards, *chosen.cards], meta=deepcopy(chosen.meta))
    for skip in (False, True):
        for card, deck, options in (
            (protein, chosen, {}),
            (protein, chosen, dict(plan=[plan])),
            (protein, chosen, dict(plan=altered)),
            (protein, chosen, dict(plan=plan, endpoint="Kd")),
            (protein, stale, dict(plan=plan)),
            (other, chosen, dict(endpoint="Kd")),
            (protein, duplicate, dict(endpoint="Kd")),
            (protein, Deck(chosen.cards), dict(endpoint="Kd")),
            (protein, None, dict(endpoint="Kd")),
        ):
            with pytest.raises(ArgumentError):
                sab.enrich_ligand_deck(
                    card, deck, **options, **clients, skip_digestion=skip
                )
    clients["chembl_client"].molecules.assert_not_called()
    clients["ccd_client"].components.assert_not_called()
    clients["unichem_client"].compound_by_source.assert_not_called()


def test_wrong_anchor_support_cannot_be_repaired_by_a_new_source(
    protein, chosen, clients
):
    damaged = Deck([chosen.cards[0]._detached_copy()], meta=deepcopy(chosen.meta))
    link = damaged.cards[0].relationships("same_as")[0]
    fact = damaged.cards[0].source_assertion_store.get(link["source_assertion_ids"][0])
    fact["asserted_value"]["object_ref"] = "inchikey:invalid"
    before = damaged.snapshot_id()
    with pytest.raises(sab.StorageError):
        protein.enrich_ligand_deck(damaged, ligand_refs=TESTED, **clients)
    assert damaged.snapshot_id() == before
    clients["chembl_client"].molecules.assert_not_called()
    clients["ccd_client"].components.assert_not_called()


def test_no_matching_measurement_means_no_supplement(protein, chosen, clients):
    result = protein.enrich_ligand_deck(
        chosen, endpoint="Kd", ligand_refs=TESTED, **clients
    )
    assert result.snapshot_id() == chosen.snapshot_id()
    assert result.acquisition_trace is None
    clients["chembl_client"].molecules.assert_not_called()
    clients["ccd_client"].components.assert_not_called()


def test_incomplete_ccd_batch_retains_exact_gap(protein, chosen, clients):
    ccd = clients["ccd_client"]
    records = ccd.components(["GOL", "HEX", "PEG", "PGE", "SO4"])
    del records["components"]["GOL"]
    del records["missing"]
    ccd.components.return_value = records
    with pytest.warns(EnrichmentPartialWarning):
        result = protein.enrich_ligand_deck(chosen, endpoint="Kd", **clients)
    step = result.meta["operations"][-1]["parameters"]
    assert step["sources"][-1]["missing"] == ["GOL"]
    assert step["sources"][-1]["status"] == "partial"
    plan = protein.plan_ligand_deck(ligand_deck=result, endpoint="Kd")
    assert plan["acquire"]["ligand_refs"] == ["pdb.ligand:GOL"]


@pytest.mark.parametrize("invalid", ["chembl", "ccd", "missing"])
def test_substituted_record_or_inconsistent_gap_rejected(
    protein, chosen, clients, invalid
):
    original = chosen.snapshot_id()
    if invalid == "ccd":
        cc = clients["ccd_client"]
        response = cc.components(["GOL", "HEX", "PEG", "PGE", "SO4"])
        response["components"]["HEX"] = response["components"]["GOL"]
        cc.components.return_value = response
    else:
        ch = clients["chembl_client"]
        response = ch.molecules(["CHEMBL567076"])
        if invalid == "missing":
            response["missing"] = ["CHEMBL567076"]
        else:
            response["molecules"]["CHEMBL567076"] = ch.molecules(["CHEMBL1161789"])[
                "molecules"
            ]["CHEMBL1161789"]
        ch.molecules.return_value = response
    with pytest.raises(sab.SchemaError) as exc:
        protein.enrich_ligand_deck(chosen, endpoint="Kd", **clients)
    assert exc.value.acquisition_trace["result_status"] == "failed"
    assert chosen.snapshot_id() == original
