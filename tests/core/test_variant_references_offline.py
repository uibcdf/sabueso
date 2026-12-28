"""One public VCV and synthetic checks of the limits on feature correspondence."""

import io
import json
import socket
from email.message import Message
from hashlib import sha256

import pytest

import sabueso as sab
from sabueso._private.smonitor.warnings import EnrichmentFailedWarning
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, ConnectorError
from sabueso.core.migration import rebuild_options
from sabueso.mappings.clinvar_vcv import MAX_BYTES, map_records
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import _http, clinvar, sabio_rk
from tools.sabio_rk_example import entry, page

VCV = "VCV000012470.2"
DIGEST = "94169d3077e4077029f2429d488901392d5d0363221bcd51da7f2d2c6ddf0e7b"
CLIENT = clinvar.FixtureClinVarClient("temp_data")
OPTIONS = dict(clinvar_records=VCV, clinvar_client=CLIENT)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("Unexpected network request")

    monkeypatch.setattr(socket.socket, "connect", deny)


def card(**kwargs):
    return sab.get_card(
        "P60174", resolver=EntityResolver(FixtureUniProtClient()), **kwargs
    )


def test_exact_allele_and_observation_scope():
    response = clinvar.get_variant_record(VCV, client=CLIENT)
    assert response["query"] == {"vcv": VCV}
    assert response["version"] == "2"
    assert sha256(response["record"]["xml"].encode()).hexdigest() == DIGEST
    trace = response["acquisition_trace"]
    assert response["source"] in trace["coverage"]["sources"]
    (request,) = trace["records"]
    assert request["response_identity"]["hash"] == "sha256:" + DIGEST
    assert request["network_attempts"] == 0
    assert request["source_version"]["value"] == VCV
    allele = response["allele"]
    assert allele["xml_sha256"] == DIGEST
    assert allele["allele_id"] == "27509"
    assert allele["aliases"] == ["F240L"]
    assert set(allele["protein_expressions"]) == {
        "NP_000356.1:p.Phe241Leu",
        "NP_001152759.1:p.Phe278Leu",
        "P60174:p.Phe278Leu",
        "NP_001244955.1:p.Phe159Leu",
        "LRG_1126p1:p.Phe241Leu",
    }
    assert [
        (o["observation_index"], o["publications"]) for o in allele["cited_aliases"]
    ] == [
        (0, ["pubmed:11698297", "pubmed:8503454"]),
        (2, ["pubmed:10209987", "pubmed:11698297"]),
    ]
    assert all(o["submission"] == "SCV000033534.4" for o in allele["cited_aliases"])
    with pytest.raises(ConnectorError):
        map_records([response], "P52270")


def test_reference_uses_original_support_and_preserves_conflict(tmp_path):
    base = card(terms="non_commercial")
    pin = base.pinned_ref()
    assert base.proteins.variant_references(output="both").status == "not_queried"
    c = base.enrich(**OPTIONS)
    assert base.pinned_ref() == pin
    assert not c.get("annotations.clinical_variants")
    assert rebuild_options(c)["clinvar_records"] == [VCV]
    answer = c.get(variant_references=True, output="both")
    assert answer.status == "known"
    (row,) = answer.value
    assert row["status"] == "linked"
    assert row["reference"] == "uniprot:P60174"
    assert row["sequence_versions"] == [4]
    assert row["feature_id"] == "VAR_007541"
    assert row["dbsnp"] == ["rs121964847"]
    assert row["positions"] == [241]
    assert row["canonical_change"] == "F241L"
    assert row["expression_conflicts"] == ["P60174:p.Phe278Leu"]
    assert len(answer.sources) == 5
    assert {s.assertion_id for s in answer.sources} == set(row["source_assertion_ids"])
    assert all(
        s.item_indices == (0,) and s.capture_ref == c.pinned_ref()
        for s in answer.sources
    )
    assert Deck([c, c]).proteins.variant_references() == [answer.value] * 2
    store = sab.KnowledgeStore(tmp_path / "knowledge.db")
    again = store.load(store.save(c))
    assert again.proteins.variant_references(output="both") == answer
    assert again.enrich(**OPTIONS).pinned_ref() == c.pinned_ref()
    assert again.prune(clinvar_records=True).pinned_ref() == pin
    assert again.prune(clinvar_records=VCV).pinned_ref() == pin
    with pytest.raises(ArgumentError):
        again.prune(clinvar_records="VCV000012470.1")
    with pytest.raises(ArgumentError):
        again.enrich(clinvar_records="VCV000012470.1", clinvar_client=CLIENT)


def test_canonical_feature_alone_never_places_a_native_group():
    msm = pytest.importorskip("molsysmt")
    c = card(**OPTIONS)
    model = msm.convert("amino_acids_1:" + c.get(canonical_sequence=True))
    proteins = Deck([c]).proteins
    (unassigned,) = proteins.variant_references(molecular_system=model, output="both")
    assert unassigned.status == "unassigned"
    assignment = {
        "identifier": "uniprot:P60174",
        "source": "Synthetic fixture",
        "record": "synthetic-native",
        "locator": "entity[0]",
    }
    (answer,) = proteins.variant_references(
        molecular_system=model, entity_assignments={0: assignment}, output="both"
    )
    assert answer.status == "known"
    (variant,) = answer.value
    assert variant["positions"] == [241]
    (placement,) = variant["placements"]
    assert placement["reference_position"] == 241
    assert placement["status"] == "unmapped"
    assert placement["group_index"] is None


def test_failed_selection_keeps_scope_and_never_exposes_a_partial_allele_list():
    requested = [VCV, "VCV000012471.1"]
    with pytest.warns(EnrichmentFailedWarning):
        c = card(clinvar_records=requested, clinvar_client=CLIENT)
    assert rebuild_options(c)["clinvar_records"] == requested
    answer = c.get(variant_references=True, output="both")
    assert answer.status == "unavailable"
    assert answer.value is None
    assert not c.source_assertion_store.find_by_field("annotations.variant_references")
    refreshed = c.refresh(resolver=EntityResolver(FixtureUniProtClient()), **OPTIONS)
    assert (
        refreshed.proteins.variant_references()
        == card(**OPTIONS).proteins.variant_references()
    )
    repeated = refreshed.refresh(
        resolver=EntityResolver(FixtureUniProtClient()), clinvar_client=CLIENT
    )
    assert (
        repeated.proteins.variant_references()
        == refreshed.proteins.variant_references()
    )


def test_archive_preserves_exact_xml_and_requested_version(tmp_path, monkeypatch):
    calls = []

    def wire(request, **kwargs):
        calls.append(request.full_url)
        response = io.BytesIO(CLIENT.variant_record(VCV)[0])
        response.status = 200
        response.headers = Message()
        return response

    monkeypatch.setattr(_http, "_urlopen", wire)
    archive = sab.RetrievalArchive(tmp_path / "vcv.sqlite")
    base = card()
    with archive.recording():
        live = base.enrich(clinvar_records=VCV)
    with archive.replaying():
        replay = base.enrich(clinvar_records=VCV)
    assert calls == [f"{clinvar.EUTILS}/efetch.fcgi?db=clinvar&rettype=vcv&id={VCV}"]
    assert live.proteins.variant_references() == replay.proteins.variant_references()
    assert replay.proteins.variant_references()[0]["xml_sha256"] == DIGEST
    assert replay.acquisition_trace["records"][0]["network_attempts"] == 0
    assert (
        replay.quality["retrievals"]["records"] == live.quality["retrievals"]["records"]
    )


def test_coverage_uses_the_whole_historical_catalogue():
    from sabueso.core.card_exploration_coverage_v2 import expected_state

    c = card()
    current = c.knowledge_state()
    assert current["rows"] == expected_state(c, current)["rows"]
    before_signor = {
        **current,
        "rows": [r for r in current["rows"] if r["source"] != "SIGNOR"],
    }
    assert len(before_signor["rows"]) == len(current["rows"]) - 1
    assert expected_state(c, before_signor)["rows"] == before_signor["rows"]
    before_rhea = {
        **current,
        "rows": [r for r in before_signor["rows"] if r["source"] != "Rhea"],
    }
    assert len(before_rhea["rows"]) == len(current["rows"]) - 2
    assert expected_state(c, before_rhea)["rows"] == before_rhea["rows"]
    early = {
        **current,
        "rows": [r for r in before_rhea["rows"] if r["source"] != "ClinVar VCV"],
    }
    assert len(early["rows"]) == len(current["rows"]) - 3
    assert expected_state(c, early)["rows"] == early["rows"]
    with_vcv = card(**OPTIONS)
    assert expected_state(with_vcv, early)["rows"] == [
        r
        for r in with_vcv.knowledge_state()["rows"]
        if r["source"] not in {"Rhea", "SIGNOR"}
    ]


def test_gene_and_allele_requests_do_not_replace_each_other():
    base = card(clinvar={}, clinvar_client=CLIENT)
    assert base.proteins.variant_references() is None
    c = card(clinvar={}, **OPTIONS)
    assert c.get("annotations.clinical_variants") == base.get(
        "annotations.clinical_variants"
    )
    assert c.proteins.variant_references()[0]["vcv"] == VCV
    assert c.prune(clinvar_records=True).pinned_ref() == base.pinned_ref()


@pytest.mark.parametrize(
    "bad",
    [
        True,
        "VCV000012470",
        "../" + VCV,
        [],
        [VCV, VCV],
        [VCV, "VCV000012470.1"],
        [f"VCV{i:09}.1" for i in range(1, 22)],
    ],
)
def test_require_explicit_unique_versioned_records(bad):
    with pytest.raises(ArgumentError):
        card(clinvar_records=bad, clinvar_client=CLIENT)
    with pytest.raises(ArgumentError):
        clinvar.get_variant_record(bad, client=CLIENT)


class Altered:
    def __init__(self, change):
        self.change = change

    def variant_record(self, vcv):
        xml, stamp = CLIENT.variant_record(VCV)
        return self.change(xml), stamp


@pytest.mark.parametrize(
    "change",
    [
        lambda raw: raw.replace(b"VCV000012470", b"VCV000012471"),
        lambda raw: raw.replace(b"Homo sapiens", b"other"),
        lambda raw: raw.replace(b'VariationID="12470"', b'VariationID="12471"', 1),
        lambda raw: raw.replace(b"<SimpleAllele ", b"<SimpleAllele/><SimpleAllele "),
        lambda raw: raw.replace(
            b"<ClinVarResult-Set", b"<!DOCTYPE x><ClinVarResult-Set", 1
        ),
        lambda raw: raw[:-60],
        lambda raw: b"\xff",
        lambda raw: b" " * (MAX_BYTES + 1),
    ],
)
def test_invalid_original_unavailable(change):
    with pytest.raises(ConnectorError):
        clinvar.get_variant_record(VCV, client=Altered(change))


@pytest.mark.parametrize(
    "before,after,reason",
    [
        (b"121964847", b"121964848", "variant_identifiers_disagree"),
        (b"VAR_007541", b"VAR_999999", "feature_missing_or_ambiguous"),
        (b"p.Phe241Leu", b"p.Phe240Leu", "substitution_or_reference_disagrees"),
        (b"p.Phe241Leu", b"p.Phe241Xxx", "substitution_or_reference_disagrees"),
    ],
)
def test_disagreement_never_places_a_residue(before, after, reason):
    c = card(
        clinvar_records=VCV,
        clinvar_client=Altered(lambda raw: raw.replace(before, after)),
    )
    answer = c.get(variant_references=True, output="both")
    assert answer.status == "partial"
    (row,) = answer.value
    assert row["reason"] == reason
    assert row["positions"] is None
    assert len(answer.sources) == 1


def synthetic_comparison(tmp_path, label, pmid):
    records = [entry(i, "P60174") for i in (1, 2)]
    records[1]["enzyme_description"].update(wildtype="Mutant", mutant_spec=label)
    for e in records:
        e["publication"]["pubmed_id"] = pmid
    (tmp_path / "P60174.json").write_text(json.dumps(page(records)))
    c = card(sabio_rk=True, sabio_rk_client=sabio_rk.FixtureSabioRKClient(tmp_path))
    c.add_catalytic_comparison(
        reference_parameter=(1, 0),
        variant_parameter=(2, 0),
        text="Synthetic comparison.",
        publication="pubmed:" + pmid,
        curator="test",
        locator="Synthetic table, row 2",
    )
    return c


@pytest.mark.parametrize(
    "label,pmid,reason",
    [
        ("F240L", "11698297", None),
        ("F241L", "11698297", "alias_missing_or_ambiguous"),
        ("F240L", "8244340", "alias_and_publication_not_co_reported"),
        ("F240L and another change", "11698297", "not_a_single_substitution"),
    ],
)
def test_whole_label_and_paper_in_same_observation(tmp_path, label, pmid, reason):
    base = synthetic_comparison(tmp_path, label, pmid)
    assert (
        base.proteins.catalytic_comparisons()[0]["variant_correspondence"]["reason"]
        == "not_queried"
    )
    c = base.enrich(**OPTIONS)
    answer = Card.from_dict(c.to_dict()).get(catalytic_comparisons=True, output="both")
    (row,) = answer.value
    assert row["status"] == "curated"
    link = row["variant_correspondence"]
    if reason:
        assert link["reason"] == reason
        assert "positions" not in link
    else:
        assert link["status"] == "linked"
        assert len(answer.sources) == 8
        assert link["positions"] == [241]
        assert link["citation_scope"] == "observation"
        assert len(link["observations"]) == 2


def test_ambiguous_alias_on_two_distinct_records_is_never_selected(tmp_path):
    second = "VCV000012471.1"

    class SyntheticClient:
        def variant_record(self, vcv):
            raw, stamp = CLIENT.variant_record(VCV)
            if vcv == second:
                raw = (
                    raw.replace(b"VCV000012470", b"VCV000012471")
                    .replace(b'VariationID="12470"', b'VariationID="12471"')
                    .replace(b'AlleleID="27509"', b'AlleleID="27510"')
                    .replace(b'Version="2"', b'Version="1"')
                )
            return raw, stamp

    base = synthetic_comparison(tmp_path, "F240L", "11698297")
    c = base.enrich(clinvar_records=[VCV, second], clinvar_client=SyntheticClient())
    assert [r["vcv"] for r in c.proteins.variant_references()] == [VCV, second]
    assert (
        c.proteins.catalytic_comparisons()[0]["variant_correspondence"]["reason"]
        == "alias_missing_or_ambiguous"
    )
    with pytest.raises(ArgumentError):
        c.prune(clinvar_records=VCV)


@pytest.mark.parametrize(
    "corrupt", ["xml", "version", "feature", "sequence", "different_revision"]
)
def test_revalidate_support_when_reading_without_losing_comparison(tmp_path, corrupt):
    c = synthetic_comparison(tmp_path, "F240L", "11698297").enrich(**OPTIONS)
    row = c.proteins.variant_references()[0]
    allele, feature = [
        c.source_assertion_store.get(i) for i in row["source_assertion_ids"][:2]
    ]
    if corrupt == "xml":
        allele["asserted_value"]["xml"] += " "
    elif corrupt == "version":
        allele["source"]["version"] = "3"
    elif corrupt == "feature":
        feature["asserted_value"]["featureId"] = "VAR_000000"
    elif corrupt == "different_revision":
        feature["source_metadata"]["sequence_version"] = 5
    else:
        key = c.get("sequence.primary")["source_assertion_ids"][0]
        c.source_assertion_store.get(key)["source_metadata"]["sequence_version"] = -1
    (comparison,) = c.proteins.catalytic_comparisons()
    assert comparison["status"] == "curated"
    assert comparison["variant_correspondence"]["status"] == "unresolved"
    assert "positions" not in comparison["variant_correspondence"]
