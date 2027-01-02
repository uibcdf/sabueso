"""Check the deposited protein and ligand instances independently of assay scope."""

import socket
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.errors import ArgumentError
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import chembl, pdb_ccd, rcsb, unichem

DATA = Path("temp_data")
CLIENT = rcsb.FixtureRCSBClient(DATA / "rcsb_structural_context")


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(socket.socket, "connect", lambda *_: pytest.fail("network"))


@pytest.fixture(scope="module")
def entries():
    return [sab.get_tile(pdb, rcsb_client=CLIENT) for pdb in ("1TCD", "1SUX")]


@pytest.fixture(scope="module")
def reading(entries):
    card = sab.get_card(
        "P52270",
        resolver=EntityResolver(FixtureUniProtClient(DATA), rcsb_client=CLIENT),
        structures=["1SUX"],
        chembl={},
        chembl_client=chembl.FixtureChEMBLClient(DATA),
    )
    deck = sab.ligand_deck(
        card,
        ligand_refs=["pdb.ligand:BTS", "chembl:CHEMBL1161789"],
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        ccd_client=pdb_ccd.FixtureCCDClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
    )
    return sab.KnowledgeQuery("P52270", aspects=["identity"]).capture(
        card,
        related_tiles=entries,
        ligand_deck=deck,
        ligand_profiles=True,
        canonical_sequence=True,
    )


def test_reopen_one_assay_and_preserve_both_contact_scopes(reading, entries, tmp_path):
    store = sab.KnowledgeStore(tmp_path / "reading.sqlite")
    saved = store.load_reading(reading.save(store, "tc"))
    (row,) = saved.assay_constructs(
        entries[1], ligand_ref="pdb.ligand:BTS", endpoint="IC50"
    )
    assert (
        row["status"] == "unverified_assay"
        and row["variant_status"] != "sequence_match"
    )
    assert row["ligand_instances"] == ("J",)
    assert row["link_scope"] == "ligand_only"
    assert row["deposited_residues"] == ()
    contacts = []
    for chain in row["deposited_chains"]:
        (link,) = chain["deposited_sites"]
        site = row["binding_sites"][link["site_index"]]
        assert site["structures"] == ["pdb:1SUX"]
        contacts.extend(
            (chain["label_asym_id"], site["residues"][i]["position"])
            for i in link["contact_indices"]
        )
    assert contacts == [("A", 71), ("A", 75), ("B", 102)]
    (other,) = saved.assay_constructs(
        entries[0], ligand_ref="pdb.ligand:BTS", endpoint="IC50"
    )
    assert (
        other["ligand_instances"] == ()
        and other["binding_sites"] == row["binding_sites"]
    )
    assert saved.snapshot_id() == reading.snapshot_id()


def test_entry_must_belong_to_the_reading(reading):
    for value in (None, "1SUX", sab.get_tile("6TIM", rcsb_client=CLIENT)):
        with pytest.raises(ArgumentError):
            reading.assay_constructs(value)
