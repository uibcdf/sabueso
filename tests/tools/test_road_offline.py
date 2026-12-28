"""ROAD contracts on synthetic tables. The original release stays outside Git."""

import csv
import io
import json
import socket
from copy import deepcopy
from email.message import Message
from hashlib import sha256
from pathlib import Path

import pytest
import pyunitwizard as puw

import sabueso as sab
from sabueso._private.smonitor.warnings import EnrichmentFailedWarning
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import (
    ArgumentError,
    ConnectorError,
    NotArchivedError,
    StorageError,
)
from sabueso.mappings import road as mapping
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.card.storage import load_card_json, load_card_sqlite
from sabueso.tools.db import _http, _release, brenda, rcsb, road


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def block(*args, **kwargs):
        pytest.fail("Unexpected network access")

    monkeypatch.setattr(socket.socket, "connect", block)
    _release.forget("ROAD")
    yield
    _release.forget("ROAD")


def row(chain="A", accession="P52270"):
    result = dict.fromkeys(mapping.COLUMNS, "")
    result.update(
        ID=f"9ZZZ_{chain}402BXYZ",
        ligand_code=f"{chain}.402B:XYZ",
        source_pdb="9ZZZ",
        uniprot_ac=accession,
        binding_site=f"{chain}.5A;Y.-2",
        chains_in_site=f"{chain};Y",
        nearby_ions=f"{chain}.666:ZN",
        functional_site_res=f"{chain}.76;Y.78",
        site_category="orthosteric",
        min_dist="5.0",
        median_dist="7.0",
        avg_dist="8.85",
        pdb_resolution="1.5",
        protein_name_pdb="Synthetic, with comma",
    )
    return result


def table(*rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=mapping.COLUMNS)
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


@pytest.fixture
def release(tmp_path, monkeypatch):
    body = table(row(), row("B", "P52270-2"), row("A-2"))
    path = tmp_path / "road.csv"
    path.write_bytes(body)
    monkeypatch.setattr(mapping, "SHA256", sha256(body).hexdigest())
    monkeypatch.setattr(mapping, "REVISION", "synthetic")
    monkeypatch.setattr(mapping, "N_SITES", 3)
    return road.FixtureROADClient(path)


def protein(**options):
    return sab.get_card(
        "P52270", resolver=EntityResolver(FixtureUniProtClient()), **options
    )


def test_sites_select_the_exact_accession_and_preserve_ordinal_and_author_axes(release):
    envelope = road.get_sites("P52270", client=release)
    assert envelope["row_indices"] == [0, 2]
    assert envelope["record"] == [row(), row("A-2")]
    assert envelope["checksum"] == mapping.SHA256
    assert envelope["acquisition_trace"]["records"][0]["network_attempts"] == 0
    assert road.get_sites("P52270-2", client=release)["row_indices"] == [1]
    assert road.get_sites("P60174", client=release)["record"] == []
    facts = mapping.map_sites(envelope)["source_assertions"]
    assert facts[1]["source_metadata"]["row_index"] == 2
    assert facts[1]["source"]["version"] == "synthetic"
    assert facts[1]["asserted_value"] == row("A-2")
    assert facts[1]["subject_ref"] == "uniprot:P52270"
    site = facts[1]["normalized_value"]
    assert site["ligand"] == {
        "chain": "A-2",
        "number": 402,
        "comp_id": "XYZ",
        "insertion_code": "B",
    }
    assert site["binding_residues"] == [
        {"chain": "A-2", "number": 5, "insertion_code": "A"},
        {"chain": "Y", "number": -2, "insertion_code": None},
    ]
    assert site["functional_residues"][0]["number"] == 76
    assert site["nearby_ions"][0]["comp_id"] == "ZN"
    assert site["minimum_distance"] == {"value": 5.0, "unit": "angstrom"}
    assert site["site_category"] == "orthosteric"
    envelope["record"][1].clear()
    assert road.get_sites("P52270", client=release)["record"][1] == row("A-2")
    with pytest.raises(ConnectorError):
        mapping.map_sites(envelope)


def test_card_deck_direct_report_and_both_storage_routes(release, tmp_path):
    card = protein(
        road=True,
        road_client=release,
        brenda=True,
        brenda_client=brenda.FixtureBrendaClient(),
    )
    answer = card.get(road_sites=True, output="both")
    assert answer.status == "known"
    assert [s.item_indices for s in answer.sources] == [(0,), (1,)]
    for site in answer.value:
        assert (
            site["assembly_id"] is None and site["sequence_mapping"] == "not_projected"
        )
        assert (
            puw.get_value(site["definition"]["allosteric_above"], to_unit="angstrom")
            == 5.0
        )
        assert (
            puw.get_value(
                site["definition"]["ligand_contact_cutoff"], to_unit="angstrom"
            )
            == 4.5
        )
        assert all(puw.is_quantity(site[k]) for k in mapping.LENGTHS)
        assert puw.get_value(
            site["minimum_distance"], to_unit="nanometer"
        ) == pytest.approx(0.5)
    assert Deck([card]).proteins.road_sites() == [answer.value]
    direct = sab.get(
        "uniprot_id:P52270",
        road_sites=True,
        output="both",
        uniprot_client=FixtureUniProtClient(),
        road_client=release,
    )[0]
    assert direct.value == answer.value
    assert [s.assertion_id for s in direct.sources] == [
        s.assertion_id for s in answer.sources
    ]
    report = card.ligand_report()
    assert report["rule"] == "protein_ligand_report@3"
    sites = [s for s in card.proteins.binding_sites() if s["source"] == "ROAD"]
    assert len(sites) == 2
    assert (
        sites[0]["positions"] is None and sites[0]["overlap_status"] == "not_computed"
    )
    assert sites[0]["residues"] == answer.value[0]["binding_residues"]
    assert sites[1]["ligand"]["chain"] == "A-2"
    rows = card.site_table(ligand_ref="pdb.ligand:XYZ")
    assert [r["ligand_chain"] for r in rows] == ["A", "A-2"]
    assert rows[0]["pdb_residues"] == "A:5A; Y:-2"
    assert all(r["ligand_number"] == 402 and r["insertion_code"] == "B" for r in rows)
    assert all(r["positions"] is None and r["residue_labels"] is None for r in rows)
    assert not card.site_table(ligand_ref="pdb.ligand:XYZ", position=5)
    assert len(report["enzyme_modulators"]) == 4
    assert report["by_endpoint"] == report["by_action"] == {}
    (item,) = report["items"]
    assert item["records"] == ["pdb.ligand:XYZ"]
    assert item["site_status"] == "reported_unmapped"
    assert item["measurements"] == item["sites"] == []
    assert [v["source_assertion_ids"] for v in item["road_sites"]] == [
        [s.assertion_id] for s in answer.sources
    ]
    answer.value[0]["binding_residues"].clear()
    assert card.get(road_sites=True)[0]["binding_residues"]
    for save, load, ext in [
        (sab.save_card_json, load_card_json, "json"),
        (sab.save_card_sqlite, load_card_sqlite, "sqlite"),
    ]:
        path = tmp_path / ("card." + ext)
        save(card, path)
        assert load(path, expected_ref=card.pinned_ref()).ligand_report() == report
    changed = json.loads(json.dumps(card.to_dict()))
    changed["sections"]["annotations"]["road_sites"]["value"][0]["minimum_distance"][
        "value"
    ] = 999
    with pytest.raises(StorageError):
        Card.from_dict(changed)


def test_repeated_protein_instances_share_one_accession_lookup(release, monkeypatch):
    pytest.importorskip("molsysmt")
    calls = []
    fetch = release.fetch_release

    def counted():
        calls.append(1)
        return fetch()

    monkeypatch.setattr(release, "fetch_release", counted)
    indices, sites = sab.get(
        "1TCD",
        selection=[1, 0, 1],
        return_indices=True,
        road_sites=True,
        rcsb_client=rcsb.FixtureRCSBClient(Path("temp_data/rcsb_structural_context")),
        uniprot_client=FixtureUniProtClient(),
        road_client=release,
    )
    assert calls == [1] and indices == [1, 0, 1]
    assert sites == [sites[0]] * 3 and len(sites[0]) == 2
    assert sites[0][0]["pdb_id"] == "9ZZZ"


def test_not_requested_no_match_and_changed_release(release):
    assert (
        protein(road_client=release).get(road_sites=True, output="both").status
        == "not_queried"
    )
    card = sab.get_card(
        "P60174",
        resolver=EntityResolver(FixtureUniProtClient()),
        road=True,
        road_client=release,
    )
    answer = card.get(road_sites=True, output="both")
    assert (answer.status, answer.value) == ("not_stated", [])
    release.path.write_bytes(release.path.read_bytes() + b"\n")
    with pytest.raises(ConnectorError):
        road.get_sites("P52270", client=release)
    with pytest.warns(EnrichmentFailedWarning):
        card = protein(road=True, road_client=release)
    assert card.get(road_sites=True, output="both").status == "unavailable"
    assert card.get(canonical_sequence=True)
    answer = sab.get(
        "uniprot_id:P52270",
        road_sites=True,
        output="both",
        uniprot_client=FixtureUniProtClient(),
        road_client=release,
    )[0]
    assert answer.status == "unavailable"


def test_missing_functional_set_and_distances_stay_unknown():
    native = row()
    native.update(
        functional_site_res="", min_dist="", median_dist="", avg_dist="", nearby_ions=""
    )
    site = mapping.site_value(native, "P52270")
    assert site["functional_residues"] == site["nearby_ions"] == []
    assert site["minimum_distance"] is None and site["site_category"] == "orthosteric"


@pytest.mark.parametrize("bad", ["P52270-0", "1SUX", "P52270;P60174", None])
def test_invalid_request_cannot_fetch_even_without_digestion(bad):
    class Never:
        def fetch_release(self):
            pytest.fail("unvalidated request")

    for skip in (True, False):
        with pytest.raises((ArgumentError, ConnectorError)):
            road.get_sites(bad, client=Never(), skip_digestion=skip)


@pytest.mark.parametrize(
    "key,value",
    [
        ("uniprot_ac", "P52270-2"),
        ("ID", "9ZZZ_B402BXYZ"),
        ("min_dist", "nan"),
        ("avg_dist", "-3"),
        ("binding_site", "A.51-52"),
        ("chains_in_site", "A"),
        ("site_category", "inhibitor"),
        ("functional_site_res", "?"),
    ],
)
def test_malformed_selected_row_fails_even_with_recomputed_selection(
    release, key, value
):
    result = road.get_sites("P52270", client=release)
    result["record"][-1][key] = value
    result["selection_hash"] = mapping.selection_hash(
        result["record"], result["row_indices"]
    )
    with pytest.raises(ConnectorError):
        mapping.map_sites(result)


def test_archive_replays_exact_table_and_rejects_wrong_file_after_warm_cache(
    release, monkeypatch, tmp_path
):
    calls = []
    body = release.path.read_bytes()

    def wire(request, **kwargs):
        calls.append(request.full_url)
        response = io.BytesIO(body)
        response.status = 200
        response.headers = Message()
        return response

    monkeypatch.setattr(_http, "_urlopen", wire)
    road.get_sites("P52270")
    road.get_sites("P60174")
    assert calls == [road.URL]
    archive = sab.RetrievalArchive(tmp_path / "sites.sqlite")
    with archive.replaying(), pytest.raises(NotArchivedError):
        road.get_sites("P52270")
    with archive.recording():
        online = road.get_sites("P52270")
    with archive.replaying():
        replay = road.get_sites("P52270")
    assert mapping.map_sites(online) == mapping.map_sites(replay)
    assert replay["acquisition_trace"]["records"][0]["network_attempts"] == 0
    assert calls == [road.URL, road.URL]
    assert "P52270" not in road.URL
    for key, value in (
        ("row_indices", [1, 0]),
        ("checksum", "a" * 64),
        ("version", "latest"),
        ("truncated", True),
    ):
        changed = deepcopy(online)
        changed[key] = value
        with pytest.raises(ConnectorError):
            mapping.map_sites(changed)
    body += b"changed"
    with archive.recording(), pytest.raises(ConnectorError):
        road.get_sites("P52270")
