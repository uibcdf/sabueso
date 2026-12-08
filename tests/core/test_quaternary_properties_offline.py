import json
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.errors import ConnectorError, StorageError
from sabueso.core.snapshot import canonical_json, digest
from sabueso.explorer._service import _Service
from sabueso.tools.db import pdbe_kb, pdbe_pisa, rcsb, uniprot

DATA = Path("temp_data")
GRAPH = DATA / "rcsb_structural_context"
KEYS = {"oligomeric_state": True, "biological_assemblies": True, "interfaces": True}


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Attempted a network connection with supplied source fixtures.")

    monkeypatch.setattr("socket.socket.connect", forbidden)


def test_quaternary_properties_on_captured_and_direct_queries():
    pytest.importorskip("molsysmt")
    pdb = rcsb.FixtureRCSBClient(GRAPH)
    up = uniprot.FixtureUniProtClient(DATA)
    requests = []

    class Interfaces(pdbe_kb.FixturePDBeKBClient):
        def interface_residues(self, accession):
            requests.append(accession)
            return super().interface_residues(accession)

    kb = Interfaces(DATA)
    card, _ = sab.resolve_protein_card(
        "P52270",
        structures=["1TCD"],
        interfaces=True,
        resolver=sab.resolver.EntityResolver(up, rcsb_client=pdb),
        pdbe_kb_client=kb,
    )
    captured = card.get(**KEYS, output="both")
    (state,) = captured["oligomeric_state"].value
    assert state == {
        "state": "homodimer",
        "subunit_count": 2,
        "composition": "homomeric",
        "reported_text": "Homodimer",
    }
    assert card.query().proteins.oligomeric_state() == [state]
    from sabueso.core.deck import Deck

    assert Deck([card]).proteins.oligomeric_state() == [[state]]
    (assembly,) = captured["biological_assemblies"].value
    assert (assembly["structure_ref"], assembly["id"], assembly["stoichiometry"]) == (
        "pdb:1TCD",
        "1",
        ["A2"],
    )
    assert [
        (s.name, s.record_id) for s in captured["biological_assemblies"].sources
    ] == [("RCSB PDB", "1TCD")]
    assert "pdb:1TCD" in captured["interfaces"].value[0]["structures"]
    assert requests == ["P52270"]

    requests.clear()
    result = sab.get(
        "pdb_id:1TCD",
        selection=[1, 0, 1, 2],
        **KEYS,
        output="both",
        rcsb_client=pdb,
        uniprot_client=up,
        pdbe_kb_client=kb,
    )
    assert requests == ["P52270"]
    for key, cells in result.items():
        assert [answer.status for answer in cells] == ["known"] * 3 + ["not_applicable"]
        assert cells[0].value == cells[2].value
        assert cells[0].sources == cells[2].sources
    assert [s.assertion_id for s in result["oligomeric_state"][0].sources] == [
        s.assertion_id for s in captured["oligomeric_state"].sources
    ]
    assert result["biological_assemblies"][0].value[0]["stoichiometry"] == ["A2"]
    (interface,) = result["interfaces"][0].value
    assert interface["partner_ref"] == "uniprot:P52270"
    assert interface["structures"] == ["pdb:1TCD"]
    assert all(
        hit["structure"] == "pdb:1TCD"
        for residue in interface["residues"]
        for hit in residue["observed_in"]
    )
    assert requests == ["P52270"]


def test_subunit_states_keep_unrecognized_text_and_unknown_composition():
    entry = json.loads((DATA / "P52270.json").read_bytes())
    values = ["Monomer", "Dimer", "Heterotetramer.", "May form a homodimer in vitro."]
    entry["comments"] = [
        comment for comment in entry["comments"] if comment["commentType"] != "SUBUNIT"
    ] + [{"commentType": "SUBUNIT", "texts": [{"value": text} for text in values]}]
    card = sab.create_protein_card_from_json(entry, "fixture")
    answer = card.get(oligomeric_state=True, output="both")
    by_text = {row["reported_text"]: row for row in answer.value}
    assert answer.status == "partial"
    assert by_text["Monomer"]["subunit_count"] == 1
    assert by_text["Dimer"]["composition"] is None
    assert by_text["Heterotetramer."]["subunit_count"] == 4
    assert by_text["Heterotetramer."]["composition"] == "heteromeric"
    assert by_text[values[-1]]["state"] is None
    assert {source.item_indices for source in answer.sources} == {
        (0,),
        (1,),
        (2,),
        (3,),
    }


def test_full_pisa_report_is_linked_and_reopens_on_the_exact_assembly(tmp_path):
    import pyunitwizard as puw

    client = pdbe_pisa.FixturePDBePISAClient()
    entry = sab.get_tile("1TCD", rcsb_client=rcsb.FixtureRCSBClient(GRAPH))
    original = entry.assembly("1")
    assert original.get(interfaces=True, output="both").status == "not_queried"
    tile = entry.assembly("1", pisa=True, pisa_client=client)
    summary = tile.get(pisa_summary=True, output="both")
    assert (summary.value["pisa_version"], summary.value["interface_count"]) == (
        "2.0",
        1,
    )
    assert summary.sources[0].name == "PDBePISA"
    report = tile.get(interfaces=True, output="both")
    (interface,) = report.value
    assert interface["chains"] == ["A", "B"]
    assert puw.get_value(
        interface["interface_area"], to_unit="angstrom ** 2"
    ) == pytest.approx(1482.22)
    assert interface["contact_counts"]["hydrogen_bonds"] == 19
    assert interface["contact_counts"]["salt_bridges"] == 4
    assert len(interface["reported"]["hydrogen_bonds"]["bond_distances"]) == 19
    first = interface["contacts"]["hydrogen_bonds"][0]
    assert puw.get_value(first["distance"], to_unit="angstrom") == pytest.approx(
        interface["reported"]["hydrogen_bonds"]["bond_distances"][0]
    )
    assert {atom["author_chain_id"] for atom in first["atoms"]} == {"A", "B"}
    (source,) = report.sources
    assert (source.name, source.record_id, source.item_indices) == (
        "PDBePISA",
        "1TCD:1:1",
        (0,),
    )
    assert tile.get(assembly_details=True) == original.get(assembly_details=True)
    assert tile.pinned_ref() != original.pinned_ref()

    store = sab.KnowledgeStore(tmp_path / "report.sqlite")
    assert store.save_tile(tile) == tile.pinned_ref()
    reopened = sab.get_tile(tile.pinned_ref(), store=store)
    assert reopened.get(interfaces=True, output="both") == report
    assert (
        store.source_assertion(source.capture_ref + "#" + source.assertion_id)[
            "asserted_value"
        ]
        == interface["reported"]
    )
    path = tmp_path / "entry.sabueso"
    entry.save_reading(path, [tile])
    service = _Service(tmp_path)
    root = service.load_reading(path.read_bytes())
    opened = service.action(
        {
            "name": "open",
            "revision": root["revision"],
            "item_ref": root["items"][0]["ref"],
        }
    )
    assert opened["result_ref"] == tile.pinned_ref()

    forged = tile.to_dict()
    forged.pop("pin")
    forged["fields"]["pisa_interfaces"]["value"][0]["interface_area"] = 1
    forged["pin"] = tile.id + "@" + digest(canonical_json(forged))
    with pytest.raises(StorageError, match="PISA fields"):
        type(tile).from_dict(forged)


def test_invalid_pisa_payloads_are_refused_before_projection():
    class BadContacts(pdbe_pisa.FixturePDBePISAClient):
        def interface(self, pdb_id, assembly_id, interface_id):
            payload, retrieved = super().interface(pdb_id, assembly_id, interface_id)
            payload["hydrogen_bonds"]["bond_distances"].pop()
            return payload, retrieved

    with pytest.raises(ConnectorError, match="unaligned hydrogen_bonds"):
        pdbe_pisa.get_interface("1TCD", "1", 1, client=BadContacts())


def test_original_pisa_responses_replay_through_the_online_client(tmp_path):
    from sabueso import mirrors
    from sabueso.core.errors import NotArchivedError

    archive = sab.RetrievalArchive(tmp_path / "pisa.sqlite")
    entry = sab.get_tile("1TCD", rcsb_client=rcsb.FixtureRCSBClient(GRAPH))
    for endpoint, fixture in (
        ("assembly/1tcd/1", "assembly__1TCD__1.json"),
        ("interface/1tcd/1/1", "interface__1TCD__1__1.json"),
    ):
        archive.record(
            "GET",
            f"{pdbe_pisa.URL}/{endpoint}",
            None,
            200,
            {"Content-Type": "application/json"},
            (DATA / "pdbe_pisa" / fixture).read_bytes(),
            source="PDBePISA",
        )
    with archive.replaying(), mirrors.using(tmp_path, mode="offline"):
        assert (
            entry.assembly("1", pisa=True).get(pisa_summary=True)["interface_count"]
            == 1
        )
        with pytest.raises(NotArchivedError):
            pdbe_pisa.get_interface("1TCD", "1", 2)
