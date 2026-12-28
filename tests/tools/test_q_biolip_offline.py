"""Paired Q-BioLiP acquisition and explicit protein attribution on invented rows."""

import io
import socket
from copy import deepcopy
from email.message import Message
from hashlib import sha256
from pathlib import Path

import pytest

import sabueso as sab
from sabueso._private.smonitor.warnings import (
    EnrichmentFailedWarning,
    EnrichmentPartialWarning,
)
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, ConnectorError, NotArchivedError
from sabueso.mappings import q_biolip as mapping
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.card.storage import load_card_json, load_card_sqlite
from sabueso.tools.db import _http, rcsb
from sabueso.tools.db import q_biolip as q
from tools.q_biolip_example import documents, row, write


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def blocked(*args, **kwargs):
        pytest.fail("Unexpected network access")

    monkeypatch.setattr(socket.socket, "connect", blocked)


def protein(client, enabled=True):
    return sab.get_card(
        "P52270",
        resolver=EntityResolver(FixtureUniProtClient()),
        q_biolip=enabled,
        q_biolip_client=client,
    )


def placeholder():
    entry = row(9)
    entry["Complex"] = dict(interaction="-1", relvant="-1", bs=" ", bs_pdb=" ")
    entry["Ligand"].update(ligname="protein", ligdetail="", ligdetail_pdb="")
    return entry


def test_pdb_keeps_assembly_occurrences_original_indices_and_independent_axes(tmp_path):
    client = write(
        tmp_path,
        placeholder(),
        row(),
        row(2, relevant=False, assembly="2"),
        identifier="9ZZZ",
    )
    response = q.get_sites("pdb_id:9zzz", client=client)
    assert response["query"] == {"PDB_ID": "9ZZZ", "relevance": "2"}
    assert len(response["record"]) == 3
    assert response["record"][0]["page"]["Ligand"]["site"] == "BS01"
    assert [s["row_index"] for s in response["sites"]] == [1, 2]
    first, second = response["sites"]
    assert first["relevant"] and not second["relevant"]
    assert [first["assembly_id"], second["assembly_id"]] == ["1", "2"]
    assert first["pubmed_ids"] == ["123", "456"]
    assert first["affinity_sources"] == ["Binding MOAD"]
    assert first["ligand"] == {
        "label": "XYZ",
        "comp_id": "XYZ",
        "kind": "ccd",
        "provider_locator": "9zzz_1_XYZ_F",
        "pdb_locator": "9zzz_1_XYZ_402B_A1",
        "chain": "A1",
        "number": 402,
        "insertion_code": "B",
    }
    assert first["provider_residues"][0]["number"] == 2
    assert first["pdb_residues"] == [
        dict(chain="A", number=-1, amino_acid="S", insertion_code=None),
        dict(chain="A", number=2, amino_acid="G", insertion_code="A"),
        dict(chain="B", number=31, amino_acid="Y", insertion_code=None),
    ]
    assert (
        response["sha256"]["page"]
        == sha256((tmp_path / "9ZZZ.html").read_bytes()).hexdigest()
    )
    with pytest.raises(ConnectorError):
        mapping.map_sites(response)


def test_card_report_deck_direct_and_storage_preserve_both_relevance_flags(tmp_path):
    polymer = row(3, label="DNA")
    polymer["Ligand"].update(ligdetail="9zzz_1_DNA_F&G", ligdetail_pdb="9zzz_1_DNA_A&B")
    client = write(
        tmp_path, placeholder(), row(), row(2, assembly="2", relevant=False), polymer
    )
    card = protein(client)
    answer = card.get(q_biolip_sites=True, output="both")
    assert answer.status == "known" and len(answer.value) == 3
    assert [s.item_indices for s in answer.sources] == [(0,), (1,), (2,)]
    assert Deck([card]).proteins.q_biolip_sites() == [answer.value]
    direct = sab.get(
        "uniprot_id:P52270",
        q_biolip_sites=True,
        output="both",
        uniprot_client=FixtureUniProtClient(),
        q_biolip_client=client,
    )[0]
    assert direct.value == answer.value
    ids = [s.assertion_id for s in answer.sources]
    assert [s.assertion_id for s in direct.sources] == ids
    fact = card.source_assertion_store.get(ids[0])
    assert (
        fact["source"]["record_id"] == "BL1"
        and fact["source_metadata"]["row_index"] == 1
    )
    assert fact["asserted_value"]["csv"]["Binding MOAD"] == "ic50=1uM"
    report = card.ligand_report()
    assert report["rule"] == "protein_ligand_report@4"
    sites = [s for s in card.proteins.binding_sites() if s["source"] == "Q-BioLiP"]
    assert len(sites) == 3
    assert [s["assembly_id"] for s in sites] == [v["assembly_id"] for v in answer.value]
    assert all(s["positions"] is None for s in sites)
    assert sites[-1]["ligand_ref"] is None and sites[-1]["ligand"]["comp_id"] is None
    assert sites[0]["residues"] == answer.value[0]["pdb_residues"]
    table = [r for r in card.site_table() if r["source"] == "Q-BioLiP"]
    assert len(table) == 3
    assert all(
        r["support_status"] == "supported" and r["positions"] is None for r in table
    )
    assert [r["assembly_id"] for r in table] == [s["assembly_id"] for s in sites]
    assert table[-1]["ligand_ref"] is None and table[-1]["ligand_label"] == "DNA"
    assert table[-1]["provider_locator"] == "9zzz_1_DNA_F&G"
    assert table[0]["pdb_residues"] == "A:-1; A:2A; B:31"
    assert card.site_table(ligand_ref="pdb.ligand:XYZ") == table[:2]
    assert report["by_action"] == report["by_endpoint"] == {}
    (item,) = report["items"]
    assert item["site_status"] == "reported_unmapped"
    assert item["records"] == ["pdb.ligand:XYZ"]
    assert [s["source_assertion_ids"] for s in item["q_biolip_sites"]] == [
        [ids[0]],
        [ids[1]],
    ]
    (dna,) = report["q_biolip_polymer_sites"]
    assert dna["ligand"]["comp_id"] is None and dna["source_assertion_ids"] == [ids[2]]
    for save, load, ext in [
        (sab.save_card_json, load_card_json, "json"),
        (sab.save_card_sqlite, load_card_sqlite, "sqlite"),
    ]:
        path = tmp_path / ("card." + ext)
        save(card, path)
        assert load(path, expected_ref=card.pinned_ref()).ligand_report() == report


@pytest.mark.parametrize("include_single", [False, True])
def test_ambiguous_assembly_stays_in_the_source_with_partial_card_coverage(
    tmp_path, include_single
):
    rows = [row(4, accession="P60174_P52270")]
    if include_single:
        rows.append(row())
    client = write(tmp_path, *rows)
    data = q.get_sites("P52270", client=client)
    assert data["record"][0]["page"]["Receptor"]["uniprot"] == "P60174..."
    assert data["sites"][0]["accessions"] == ["P60174", "P52270"]
    with pytest.warns(EnrichmentPartialWarning):
        card = protein(client)
    answer = card.get(q_biolip_sites=True, output="both")
    assert answer.status == "partial"
    assert [s["record_id"] for s in answer.value or []] == (
        ["BL1"] if include_single else []
    )
    assert card.quality["enrichments"][-1]["missing"] == ["BL4"]
    assert "truncated_for" not in answer.coverage[0]["basis"]


def test_missing_author_locator_and_residues_are_never_filled_from_provider_axis(
    tmp_path,
):
    entry = row()
    entry["Ligand"]["ligdetail_pdb"] = ""
    entry["Complex"]["bs_pdb"] = " "
    client = write(tmp_path, entry)
    (site,) = protein(client).get(q_biolip_sites=True)
    assert site["ligand"]["provider_locator"] == "9zzz_1_XYZ_F"
    assert all(site["ligand"][k] is None for k in ("pdb_locator", "number", "chain"))
    assert site["provider_residues"] and site["pdb_residues"] == []
    assert site["sequence_mapping"] == "not_projected"


def test_empty_skipped_placeholder_and_failed_are_distinct(tmp_path):
    client = write(tmp_path)
    assert (
        protein(client, False).get(q_biolip_sites=True, output="both").status
        == "not_queried"
    )
    for pair in [(), (placeholder(),)]:
        answer = protein(write(tmp_path, *pair)).get(q_biolip_sites=True, output="both")
        assert answer.status == "not_stated" and answer.value == []
    (tmp_path / "P52270.html").write_bytes(b"Sorry, no valid input")
    with pytest.warns(EnrichmentFailedWarning):
        failed = protein(client)
    assert failed.get(q_biolip_sites=True, output="both").status == "unavailable"
    with pytest.raises(ArgumentError):
        protein(client, "true")


@pytest.mark.parametrize(
    "identifier", ["P52270-2", "1TCD/", "pdb:P52270", "P52270&relevance=0", ":1TCD"]
)
def test_rejects_nonliteral_input_before_acquisition(identifier):
    with pytest.raises(ConnectorError):
        q.get_sites(identifier, skip_digestion=True)


@pytest.mark.parametrize(
    "suffix,old,new",
    [
        ("html", b"/Q-BioLiP/tmp/", b"https://elsewhere.invalid/Q-BioLiP/tmp/"),
        ("html", b"1</strong>", b"0</strong>"),
        ("html", b"var data1=", b"var data1=[];var data1="),
        ("html", b'"site":', b'"site": "BS01", "site":'),
        ("html", b"9zzz_1_XYZ_402", b"9zzz_2_XYZ_402"),
        ("html", b"];</script>", b"].map(f);</script>"),
        ("csv", b"BindingDB", b"BindingX"),
        ("csv", b"BL1,", b"BL2,"),
        ("csv", b"P52270", b"P60174"),
        ("csv", b"G2A", b"G3A"),
        ("csv", b"yes,yes", b"yes,no"),
        ("csv", b"1uM", b"2uM"),
        ("csv", b"BL1,", b"BL1,,"),
    ],
)
def test_refuses_stale_exports_or_corrupt_responses(tmp_path, suffix, old, new):
    client = write(tmp_path, row())
    path = tmp_path / ("P52270." + suffix)
    data = path.read_bytes()
    assert old in data
    path.write_bytes(data.replace(old, new))
    with pytest.raises(ConnectorError):
        q.get_sites("P52270", client=client)


def test_late_invalid_row_and_mutated_mapping_are_rejected(tmp_path):
    for last in (row(), row(2, accession="P60174")):
        with pytest.raises(ConnectorError):
            q.get_sites("P52270", client=write(tmp_path, row(), last))
    original = q.get_sites("P52270", client=write(tmp_path, row()))
    for field in ("sites", "record", "sha256"):
        changed = deepcopy(original)
        changed[field].clear()
        with pytest.raises(ConnectorError):
            mapping.map_sites(changed)


def test_repeated_molecules_share_one_query(tmp_path, monkeypatch):
    pytest.importorskip("molsysmt")
    client = write(tmp_path, row())
    calls = []
    fetch = client.fetch

    def counted(identifier, path=None):
        calls.append((identifier, path))
        return fetch(identifier, path=path)

    monkeypatch.setattr(client, "fetch", counted)
    indices, sites = sab.get(
        "1TCD",
        selection=[1, 0, 1],
        return_indices=True,
        q_biolip_sites=True,
        rcsb_client=rcsb.FixtureRCSBClient(Path("temp_data/rcsb_structural_context")),
        uniprot_client=FixtureUniProtClient(),
        q_biolip_client=client,
    )
    assert calls == [("P52270", None), ("P52270", "/Q-BioLiP/tmp/Q-BioLiP_123.csv")]
    assert indices == [1, 0, 1]
    assert sites == [sites[0]] * 3 and sites[0][0]["pdb_id"] == "9ZZZ"


def test_two_http_requests_and_disconnected_replay(tmp_path, monkeypatch):
    bodies = iter(documents(row()))
    calls = []

    def wire(request, **kwargs):
        calls.append((request.full_url, request.data))
        result = io.BytesIO(next(bodies))
        result.status = 200
        result.headers = Message()
        return result

    monkeypatch.setattr(_http, "_urlopen", wire)
    archive = sab.RetrievalArchive(tmp_path / "q.sqlite")
    with archive.recording():
        data = q.get_sites("P52270")
    with archive.replaying():
        replay = q.get_sites("uniprot:P52270")
        with pytest.raises(NotArchivedError):
            q.get_sites("P60174")
    assert mapping.map_sites(data) == mapping.map_sites(replay)
    assert [r["network_attempts"] for r in replay["acquisition_trace"]["records"]] == [
        0,
        0,
    ]
    assert calls == [
        (q.URL, b"Uniprot_ID=P52270&relevance=2"),
        (q.HOST + "/Q-BioLiP/tmp/Q-BioLiP_123.csv", None),
    ]
