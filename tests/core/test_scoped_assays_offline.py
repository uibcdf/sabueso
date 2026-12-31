"""Select original records before expanding context or applying the limit."""

import socket
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.errors import ArgumentError, ConnectorError
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import chembl
from sabueso.tools.db import pubchem_bioassay as pubchem

DATA = Path("temp_data")
BTS = dict(ligand_ref="chembl:CHEMBL1161789", endpoint="IC50", limit=1)
CID = dict(ligand_ref="pubchem:637760", limit=2)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(
        socket.socket, "connect", lambda *_: pytest.fail("network access")
    )


def test_fixtures_limit_the_selection_only_and_preserve_pointers(monkeypatch):
    cc = chembl.FixtureChEMBLClient(DATA)
    pc = pubchem.FixturePubChemBioAssayClient(DATA)
    for operation in [chembl.get_target_assay_records, chembl.get_bioactivities]:
        response = operation("CHEMBL5834", client=cc, **BTS)
        (row,) = response["record"]["activities"]
        assert row["activity_id"] == 24815542
        assert response["record"]["matched_count"] == 1
        assert response["record"]["total_count"] == 493
        assert (
            response["record"]["truncated"]
            and not response["record"]["selection_truncated"]
        )
        if "assays" in response["record"]:
            assert list(response["record"]["assays"]) == [row["assay_chembl_id"]]
            assert list(response["record"]["documents"]) == [row["document_chembl_id"]]
    result = pubchem.get_assays("P52270", client=pc, **{**CID, "limit": 1})["record"]
    assert result["matched_count"] == 2 and result["selection_truncated"]
    assert result["rows"] == 1 and result["total_rows"] == 493
    assert list(result["inchikeys"]) == ["637760"]
    monkeypatch.setattr(
        cc, "assay_activities", lambda *_: pytest.fail("unscoped expansion")
    )
    card = sab.get_card(
        "P52270",
        resolver=EntityResolver(FixtureUniProtClient(DATA)),
        chembl=BTS,
        chembl_client=cc,
        pubchem_bioassay=CID,
        pubchem_bioassay_client=pc,
    )
    assert {r["object_ref"] for r in card.relationships("has_bioactivity")} == {
        BTS["ligand_ref"],
        CID["ligand_ref"],
    }
    receipts = {r["source"]: r for r in card.quality["enrichments"]}
    assert receipts["PubChem BioAssay"]["deferred_copy_assays"]
    for source, opts in [("ChEMBL", BTS), ("PubChem BioAssay", CID)]:
        rec = receipts[source]
        assert rec["request_options"] == opts
        assert rec["matched_count"] == opts["limit"] and rec["total_count"] == 493
        assert rec["truncated"] and not rec["selection_truncated"]
        assert any(
            r.get("matched_count") == opts["limit"]
            for r in card.acquisition_trace["records"]
            if r["source"] == source
        )


def test_precise_selectors_validate_pages_before_context(monkeypatch):
    client = chembl.OnlineChEMBLClient()
    calls = []
    row = dict(
        target_chembl_id="CHEMBL5834",
        molecule_chembl_id="CHEMBL1161789",
        standard_type="IC50",
        activity_id=1,
    )

    def fetch(path, params, timeout):
        if path != "activity.json":
            return {}
        calls.append(params)
        if "standard_type" not in params:
            return {"page_meta": {"total_count": 493}}
        return {"page_meta": {"total_count": 1}, "activities": [row]}

    monkeypatch.setattr(chembl, "_chembl_get", fetch)
    monkeypatch.setattr(client, "_context", lambda records: ({}, {}))
    record = chembl.get_bioactivities("CHEMBL5834", client=client, **BTS)["record"]
    assert calls[0]["limit"] == 1 and "molecule_chembl_id" not in calls[0]
    assert calls[1]["molecule_chembl_id"] == "CHEMBL1161789"
    assert calls[1]["standard_type"] == "IC50"
    assert record["total_count"] == 493 and record["matched_count"] == 1
    monkeypatch.setattr(client, "_context", lambda *_: pytest.fail("mismatched form"))
    row["molecule_chembl_id"] = "CHEMBL1"
    with pytest.raises(ConnectorError):
        chembl.get_bioactivities("CHEMBL5834", client=client, **BTS)
    with pytest.raises(ArgumentError):
        chembl.get_bioactivities("CHEMBL5834", client=client, **CID)
    with pytest.raises(ArgumentError):
        pubchem.get_assays("P52270", ligand_ref=BTS["ligand_ref"])


def test_pubchem_fetches_only_retained_summaries_and_compounds(monkeypatch):
    client = pubchem.OnlinePubChemBioAssayClient()
    paths = []

    def fetch(path, *args):
        paths.append(path)
        if path.endswith("/CSV"):
            return "AID,SID,CID,Target Accession\n1,1,1,P52270\n2,2,2,P52270\n3,3,2,P60174\n"
        if path == "assay/aid/2/summary/JSON":
            return {"AssaySummaries": {"AssaySummary": []}}
        assert path == "compound/cid/2/property/InChIKey/JSON"
        return {"PropertyTable": {"Properties": []}}

    monkeypatch.setattr(client, "_get", fetch)
    r = pubchem.get_assays("P52270", limit=1, ligand_ref="pubchem:2", client=client)[
        "record"
    ]
    assert r["matched_count"] == 1 and r["total_rows"] == 2 and len(paths) == 3
    empty = pubchem.get_assays("P52270", ligand_ref="pubchem:7", client=client)[
        "record"
    ]
    assert empty["matched_count"] == 0 and empty["total_rows"] == 2 and len(paths) == 4


def test_whole_target_and_selection_have_distinct_coverage(tmp_path):
    from sabueso._private.smonitor.warnings import EnrichmentTruncatedWarning
    from sabueso.core.property_explanation import _selection_details

    with pytest.warns(EnrichmentTruncatedWarning):
        card = sab.get_card(
            "P52270",
            resolver=EntityResolver(FixtureUniProtClient(DATA)),
            chembl=BTS,
            chembl_client=chembl.FixtureChEMBLClient(DATA),
            pubchem_bioassay={**CID, "limit": 1},
            pubchem_bioassay_client=pubchem.FixturePubChemBioAssayClient(DATA),
        )
    reading = sab.KnowledgeQuery("P52270", aspects=["identity"]).capture(
        card, ligand_measurements=True
    )
    store = sab.KnowledgeStore(tmp_path / "scope.sqlite")
    answer = store.load_reading(reading.save(store, "scope")).get(
        ligand_measurements=True, output="both"
    )
    assert answer.status == "partial"
    scoped = {r["source"]: r["selection"] for r in answer.request_gaps}
    assert scoped["ChEMBL"]["state"] == "complete"
    assert scoped["ChEMBL"]["request_options"] == BTS
    assert scoped["PubChem BioAssay"]["state"] == "incomplete"
    assert scoped["PubChem BioAssay"]["deferred_copy_assays"]
    summary = answer.explain()["summary"]
    assert "ChEMBL selection is complete" in summary
    assert "Retained 1 of 2 matches among 493 target records" in summary
    assert "had gaps for PubChem BioAssay" in summary
    assert _selection_details({"matched_count": 1})["selection"]["state"] == "unknown"
