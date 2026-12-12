"""PubChem BioAssay: declared copies are pointers, never confirmations (#68).

Fixtures: PubChem assays linked to TcTIM (13, all deposited by ChEMBL) and HsTIM (11:
10 by ChEMBL, one by BindingDB), 2026-09-25, with ChEMBL_37 and BindingDB fixtures.
"""

from collections import Counter

import pytest

import sabueso
from sabueso.core.measurements import measurement_groups
from sabueso.resolver import EntityResolver, FixtureRCSBClient, FixtureUniProtClient
from sabueso.tools.db.bindingdb import FixtureBindingDBClient
from sabueso.tools.db.chembl import FixtureChEMBLClient
from sabueso.tools.db.pubchem_bioassay import FixturePubChemBioAssayClient, get_assays
from sabueso.tools.db.unichem import FixtureUniChemClient


@pytest.fixture(scope="module")
def resolver():
    return EntityResolver(
        FixtureUniProtClient("temp_data"), rcsb_client=FixtureRCSBClient("temp_data")
    )


def _card(resolver, accession, chembl=None, bindingdb=True):
    options = dict(
        chembl=chembl if chembl is not None else {},
        chembl_client=FixtureChEMBLClient("temp_data"),
        pubchem_bioassay=True,
        pubchem_bioassay_client=FixturePubChemBioAssayClient("temp_data"),
    )
    if bindingdb:
        options.update(
            bindingdb={},
            bindingdb_client=FixtureBindingDBClient("temp_data"),
            unichem_client=FixtureUniChemClient("temp_data"),
        )
    card, _ = sabueso.resolve(accession, resolver=resolver, **options)
    return card


def test_three_sources_count_as_measurements_not_records(resolver):
    card = _card(resolver, "P52270")
    view = card.bioactivities(
        target_scope_rule="bioactivity_target_scope@1",
        measurement_rule="measurement_identity@1",
    )
    measurements = sum(i["measurement_count"] for i in view["items"])
    records = sum(i["record_count"] for i in view["items"])
    assert (records, measurements) == (1002, 505)
    identity = measurement_groups(card)
    assert (
        Counter(tuple(g["sources"]) for g in identity["groups"])[
            ("ChEMBL", "PubChem BioAssay")
        ]
        > 400
    )
    # Copies the depositor's compound standardised differently: grouped, and flagged.
    flagged = [r for r in identity["review"] if r.get("note")]
    assert flagged and {r["reason"] for r in flagged} == {"stereo_differs"}
    reasons = Counter(u["reason"] for u in identity["unresolved_copies"])
    assert reasons == {"molecule_not_found_in_assay": 7}


def test_a_copy_never_votes_when_its_original_is_there(resolver):
    card = _card(resolver, "P52270")
    view = card.bioactivities()
    for item in view["items"]:
        by_group = {}
        for m in item["measurements"]:
            by_group.setdefault(m["group"], []).append(m)
        for members in by_group.values():
            originals = [m for m in members if not m["copy"]]
            if originals and len({m["class"] for m in originals}) == 1:
                expected = originals[0]["class"]
                assert item["classes"].get(expected, 0) >= 1


def test_copies_lead_to_what_a_truncated_query_missed(resolver):
    from sabueso._private.smonitor.warnings import EnrichmentTruncatedWarning

    with pytest.warns(EnrichmentTruncatedWarning):  # the target query itself was cut
        card = _card(resolver, "P52270", chembl={"limit": 25}, bindingdb=False)
    chembl = [
        r
        for r in card.relationships("has_bioactivity")
        if not r["qualifiers"].get("source")
    ]
    assert len(chembl) == 493  # 25 from the target query, 468 through the copies
    followed = [r for r in chembl if r["qualifiers"].get("retrieved_via")]
    assert len(followed) == 468
    (pointer,) = [e for e in card.quality["enrichments"] if e.get("data")]
    assert (pointer["status"], pointer["count"], pointer["targets"]) == (
        "added",
        468,
        ["CHEMBL5834"],
    )


def test_a_bindingdb_copy_is_resolved_only_when_bindingdb_is_asked_for(resolver):
    without = measurement_groups(_card(resolver, "P60174", bindingdb=False))
    assert Counter(u["reason"] for u in without["unresolved_copies"]) == {
        "original_not_on_card": 3
    }
    with_bindingdb = measurement_groups(_card(resolver, "P60174"))
    groups = [g for g in with_bindingdb["groups"] if "BindingDB" in g["sources"]]
    assert any(set(g["sources"]) == {"BindingDB", "PubChem BioAssay"} for g in groups)
    assert any(
        set(g["sources"]) == {"BindingDB", "ChEMBL", "PubChem BioAssay"} for g in groups
    )


def test_knowledge_state_and_source_access(resolver):
    card = _card(resolver, "P60174", bindingdb=False)
    (row,) = [
        r
        for r in card.knowledge_state()["rows"]
        if r["area"] == "relationships.has_bioactivity"
        and r["source"] == "PubChem BioAssay"
    ]
    assert row["state"] == "known"
    record = get_assays("P60174", client=FixturePubChemBioAssayClient("temp_data"))
    assert (record["source"], record["kind"]) == ("PubChem BioAssay", "assays")
    assert Counter(s["SourceName"] for s in record["record"]["summaries"]) == {
        "ChEMBL": 10,
        "BindingDB": 1,
    }


@pytest.mark.parametrize("accession", ["P52270", "P60174"])
def test_default_copy_policy_retains_public_depositor_links_and_original_records(
    resolver, accession
):
    card = _card(resolver, accession)
    before = card.to_dict()
    original = card.bioactivities(measurement_rule="measurement_identity@1")
    current = card.bioactivities()
    assert current == card.bioactivities(measurement_rule="measurement_identity@2")
    identity = current["measurement_identity"]
    assert identity["groups"] and all(
        group["basis"] == ["provenance"] for group in identity["groups"]
    )
    assert any(
        set(group["sources"]) == {"ChEMBL", "PubChem BioAssay"}
        for group in identity["groups"]
    )
    assert identity["counting"]["independence_status"] == "not_established"
    assert {i["molecule_ref"]: i["class"] for i in current["items"]} == {
        i["molecule_ref"]: i["class"] for i in original["items"]
    }
    # A copy family may occur under several molecule references.
    counts = []
    for view in (original, current):
        groups = {m["group"] for i in view["items"] for m in i["measurements"]}
        counts.append((len(groups), sum(i["measurement_count"] for i in view["items"])))
    assert (
        counts
        == {
            "P52270": [(494, 498), (510, 514)],
            "P60174": [(44, 44), (51, 51)],
        }[accession]
    )
    originals = {
        m["relationship_id"]: m
        for item in original["items"]
        for m in item["measurements"]
    }
    records = {
        m["relationship_id"]: m
        for item in current["items"]
        for m in item["measurements"]
    }
    assert set(records) == set(originals)
    for rid, measurement in records.items():
        assert {key: value for key, value in measurement.items() if key != "group"} == {
            key: value for key, value in originals[rid].items() if key != "group"
        }
    by_id = {r["id"]: r for r in card.relationships("has_bioactivity")}
    for diagnostic in identity["copy_diagnostics"]:
        copied, source = [by_id[r]["qualifiers"] for r in diagnostic["records"]]
        assert copied["copy_of"]["source"] == source.get("source", "ChEMBL")
        if diagnostic["selector"]["basis"].startswith("named_assay"):
            assert copied["copy_of"]["assay"] == source["assay"]["id"]
    assert card.bioactivities() == current and card.to_dict() == before


@pytest.mark.parametrize("accession", ["P52270", "P60174"])
def test_copy_target_scope_requires_resolved_original_direct_assignment(
    resolver, accession
):
    card = _card(resolver, accession)
    before = card.to_dict()
    old = card.bioactivities(target_scope_rule="bioactivity_target_scope@1")
    current = card.bioactivities()
    assert current == card.bioactivities(target_scope_rule="bioactivity_target_scope@2")
    assert current["measurement_identity"]["rule"]["rule"] == "measurement_identity@2"
    ids = {m["activity_id"] for item in current["items"] for m in item["measurements"]}
    reasons = Counter(e["target_scope"]["reason"] for e in current["excluded"])
    if accession == "P52270":
        assert reasons == {"original_not_resolved": 7}
        assert sum(item["record_count"] for item in current["items"]) == 995
    if accession == "P60174":
        assert reasons == {
            "mapped_assignment_not_direct": 8,
            "copy_and_original_assignments_differ": 8,
            "original_not_resolved": 3,
        }
        assert sum(item["record_count"] for item in current["items"]) == 77
        assert "pubchem:214625:242581948" not in ids
        assert "pubchem:292822:103762083" not in ids
        old_ids = {
            m["activity_id"] for item in old["items"] for m in item["measurements"]
        }
        assert {"pubchem:214625:242581948", "pubchem:292822:103762083"} <= old_ids
    for item in current["items"]:
        for measurement in item["measurements"]:
            scope = measurement["target_scope"]
            assert scope["direct_supported"]
            if measurement["copy"]:
                assert len(scope["originals"]) == 1
                assert scope["originals"][0]["mapped_assignment"] == "D"
                assert scope["originals"][0]["subject_ref"] == "uniprot:" + accession
    wider = card.bioactivities(include_indirect=True)
    assert not wider["excluded"]
    assert wider["target_selection"] == current["target_selection"]
    assert sum(i["record_count"] for i in wider["items"]) == len(
        card.relationships("has_bioactivity")
    )
    assert card.to_dict() == before
    assert card.bioactivities(target_scope_rule="bioactivity_target_scope@1") == old


@pytest.mark.parametrize(
    "accession,cases",
    [
        ("P52270", [("pubchem:168270788", "pubchem:1882558:482049346", None, None)]),
        (
            "P60174",
            [
                ("chembl:CHEMBL3142429", "pubchem:214625:242581948", 906612, "="),
                ("pubchem:129627013", "pubchem:1803397:341104385", None, None),
                ("pubchem:137241593", "pubchem:1803397:341104384", None, None),
                ("pubchem:73187903", "pubchem:1803397:341104383", None, None),
                ("chembl:CHEMBL1161997", "pubchem:292822:103762083", 1958603, ">"),
            ],
        ),
    ],
)
def test_reviewed_copies_keep_original_support_and_uncertainty(
    resolver, accession, cases
):
    card = _card(resolver, accession)
    pin = card.pinned_ref()
    excluded = {e["activity_id"]: e for e in card.bioactivities()["excluded"]}
    for molecule, copy_id, original_id, relation in cases:
        row = excluded[copy_id]
        assert row["summary_molecule_ref"] == molecule
        decision = row["target_scope"]
        assert decision["mapped_assignment"] == "D"
        assert not decision["direct_supported"] and decision["interpretation"]
        why = card.explain_bioactivity(molecule)
        assert why["card_ref"] == pin
        assert why["status"] == "outside_scope" and why["item"] is None
        assert all(r["source_assertions"] for r in why["records"])
        records = {
            r["relationship"]["qualifiers"]["activity_id"]: r["relationship"]
            for r in why["records"]
        }
        assert records[copy_id]["qualifiers"]["measurement"].get("relation") is None
        _check_wider_summary(card, molecule, records, copy_id, original_id)
        if original_id is None:
            assert decision["reason"] == "original_not_resolved"
            assert not decision["originals"] and set(records) == {copy_id}
        else:
            assert decision["reason"] == "copy_and_original_assignments_differ"
            (original,) = decision["originals"]
            assert original["mapped_assignment"] == "H"
            assert original["relationship_id"] == records[original_id]["id"]
            assert (
                records[original_id]["qualifiers"]["measurement"]["relation"]
                == relation
            )
    assert card.pinned_ref() == pin


def _check_wider_summary(card, molecule, records, copy_id, original_id):
    previous = card.explain_bioactivity(
        molecule, include_indirect=True, measurement_rule="measurement_identity@1"
    )
    current = card.explain_bioactivity(molecule, include_indirect=True)
    assert current["measurement_identity"]["rule"]["rule"] == "measurement_identity@2"
    assert previous["records"] == current["records"]
    assert {r["relationship"]["id"] for r in current["records"]} == {
        r["id"] for r in records.values()
    }
    assert all(r["source_assertions"] for r in current["records"])
    (group,) = current["groups"]
    (old_group,) = previous["groups"]
    copy = next(
        m for m in current["item"]["measurements"] if m["activity_id"] == copy_id
    )
    assert copy["copy"] and copy["relation"] is None
    assert copy["class"] == ("inactive" if original_id == 1958603 else "weak")
    assert records[copy_id]["id"] not in group["voters"]
    if original_id is None:
        assert old_group["voters"] == [records[copy_id]["id"]]
        assert previous["item"]["class"] == "weak"
        assert group["basis"] == "copies_without_original_vote"
        assert group["voters"] == [] and group["voter_classes"] == []
        assert current["item"]["class"] == group["class"] == "inconclusive"
    else:
        assert group["basis"] == "non_copy_records"
        assert old_group["voters"] == group["voters"] == [records[original_id]["id"]]
        expected = {906612: "weak", 1958603: "inactive"}[original_id]
        assert previous["item"]["class"] == current["item"]["class"] == expected
        assert group["class"] == expected
