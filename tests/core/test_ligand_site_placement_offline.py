"""Canonical placements and deposited contact scope for the two TcTIM copies."""

from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.deck import Deck
from sabueso.resolver import EntityResolver, FixtureRCSBClient, FixtureUniProtClient
from sabueso.tools.db import bindingdb, chembl, pdb_ccd, pdbe_kb, unichem

DATA = Path("temp_data")
ARCHIVE = DATA / "rcsb_structural_context"
BTS = "pdb.ligand:BTS"
BTS_CHEMBL = "chembl:CHEMBL1161789"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def blocked(*args, **kwargs):
        pytest.fail("Unexpected network request during site placement")

    monkeypatch.setattr("socket.socket.connect", blocked)


@pytest.fixture(scope="module")
def tc():
    return sab.get_card(
        "P52270",
        resolver=EntityResolver(
            FixtureUniProtClient(DATA), rcsb_client=FixtureRCSBClient(DATA)
        ),
        chembl={},
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        bindingdb={},
        bindingdb_client=bindingdb.FixtureBindingDBClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
        ligand_sites=True,
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA),
        structures=["1SUX"],
    )


def _instance(sites):
    (site,) = [
        s for s in sites if s["kind"] == "instance" and s["ligand"]["comp_id"] == "BTS"
    ]
    return site


def test_property_catalogue_declares_residue_placement_on_linked_sites():
    for key in (
        "binding_sites",
        "ligand_site_links",
        "ligand_effects",
        "reaction_ligand_links",
        "site_mutations",
        "site_effects",
    ):
        assert sab.describe_property(key, card_type="protein")["positional"]
    assert not sab.describe_property("ligand_measurements", card_type="protein")[
        "positional"
    ]


@pytest.fixture(scope="module")
def chosen(tc):
    return sab.ligand_deck(
        tc,
        ligand_refs=[BTS_CHEMBL, "bindingdb:50597989", BTS],
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        ccd_client=pdb_ccd.FixtureCCDClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
    )


def _bound(card, chosen, entry, selection):
    msm = pytest.importorskip("molsysmt")
    path = ARCHIVE / f"coordinates/{entry.lower()}.bcif.gz"
    model = msm.convert(str(path), get_missing_bonds=False)
    return sab.query(
        cards=[card],
        tiles=[sab.get_tile(entry, rcsb_client=FixtureRCSBClient(ARCHIVE))],
        molecular_system=model,
        coordinate_source=path,
        ligand_deck=chosen,
        selection=selection,
    )


def test_bts_links_follow_each_verified_1tcd_copy_and_keep_1sux_as_source(tc, chosen):
    bound = _bound(tc, chosen, "1TCD", [1, 0, 1])
    copies = bound.proteins.ligand_site_links(output="both")
    assert copies[0] == copies[2]
    expected = {0: [67, 71, 98], 1: [316, 320, 347]}
    for index, answer in zip([1, 0, 1], copies, strict=True):
        assert answer.binding["molecule_index"] == index
        assert answer.binding["coordinate"]["entry"] == "pdb:1TCD"
        assert answer.binding["ligand_deck_snapshot"] == chosen.snapshot_id()
        assert answer.status == "partial" and answer.binding["missing_ligand_refs"]
        linked = [r for r in answer.value if r["binding_sites"]]
        assert {r["molecule_ref"] for r in linked} == {BTS_CHEMBL, "bindingdb:50597989"}
        for row in linked:
            assert row["link_scope"] == "ligand_only"
            assert "placements" not in row
            (measurement,) = row["ligand_measurements"]
            assert "placements" not in measurement
            assert {s["kind"] for s in row["binding_sites"]} == {
                "aggregate",
                "instance",
            }
            for site in row["binding_sites"]:
                assert site["structures"] == ["pdb:1SUX"]
                places = site["placements"]
                assert [p["reference_position"] for p in places] == site["positions"]
                assert all(
                    p["molecule_index"] == p["chain_index"] == index for p in places
                )
                if site["kind"] == "aggregate":
                    assert [p["construct_position"] for p in places] == [69, 73, 100]
                    assert [p["group_index"] for p in places] == expected[index]
                    assert "contact_placements" not in site
                else:
                    assert all(
                        p["reason"] == "different_entry" and p["group_index"] is None
                        for p in site["contact_placements"]
                    )
    copies[0].value.clear()
    assert copies[2].value
    assert bound.proteins.ligand_site_links()[0] == copies[2].value
    assert all(
        "placements" not in s
        for r in tc.proteins.ligand_site_links(ligand_deck=chosen)
        for s in r["binding_sites"]
    )


def test_1sux_contacts_retain_their_original_copy_and_selection(chosen):
    card = sab.get_card(
        "P52270",
        resolver=EntityResolver(
            FixtureUniProtClient(DATA),
            rcsb_client=FixtureRCSBClient(ARCHIVE),
        ),
        structures=["1SUX"],
        chembl={},
        chembl_client=chembl.FixtureChEMBLClient(DATA),
    )
    bound = _bound(card, chosen, "1SUX", [0, 1])
    answers = bound.get(
        binding_sites=True,
        site_effects=True,
        ligand_site_links=True,
        ligand_effects=True,
    )
    for i, groups in enumerate(([69, 73, None], [None, None, 350])):
        site = _instance(answers["binding_sites"][i])
        assert site["ligand"]["asym_id"] == "J"
        contacts = site["contact_placements"]
        assert [c["contact_index"] for c in contacts] == [0, 1, 2]
        assert [c["group_index"] for c in contacts] == groups
        for contact, original in zip(contacts, site["residues"], strict=True):
            assert contact["rule"] == "deposited_ligand_contact_placement@1"
            if original["chain"] == "AB"[i]:
                assert contact["status"] == "placed" and contact["chain_index"] == i
                assert contact["reference_position"] == original["position"]
            else:
                assert contact["reason"] == "different_copy"
        for key in ("ligand_effects", "ligand_site_links"):
            (linked,) = [
                s
                for r in answers[key][i]
                for s in r["binding_sites"]
                if s["kind"] == "instance" and s["ligand"]["comp_id"] == "BTS"
            ]
            assert linked["contact_placements"] == contacts
        (effect,) = [s for s in answers["site_effects"][i] if s["ligand_ref"] == BTS]
        assert effect["contact_placements"] == contacts
    (selected,) = _bound(
        card, chosen, "1SUX", "group_index == 69"
    ).proteins.binding_sites()
    site = _instance(selected)
    included, excluded, other = site["contact_placements"]
    assert included["group_index"] == 69
    assert excluded["status"] == "outside_selection" and excluded["group_index"] is None
    assert other["reason"] == "different_copy"


def test_same_entry_name_without_source_revision_cannot_place_contacts(tc, chosen):
    (sites,) = _bound(tc, chosen, "1SUX", [0]).proteins.binding_sites()
    site = _instance(sites)
    assert [p["group_index"] for p in site["placements"]] == [69, 73, 100]
    assert [p["reason"] for p in site["contact_placements"]] == [
        "contact_revision_unavailable"
    ] * 3


def test_bts_sites_on_a_reopened_deck_and_a_chain_b_fragment(chosen, tmp_path):
    msm = pytest.importorskip("molsysmt")
    source = ARCHIVE / "coordinates/1tcd.bcif.gz"
    model = msm.convert(str(source), get_missing_bonds=False)
    fragment = msm.extract(model, element="group", selection=list(range(316, 321)))
    clients = dict(
        uniprot_client=FixtureUniProtClient(DATA),
        rcsb_client=FixtureRCSBClient(ARCHIVE),
    )
    providers = dict(
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA),
        chembl_client=chembl.FixtureChEMBLClient(DATA),
    )
    deck = sab.get_deck("1TCD", **clients).enrich(
        card_type="protein", chembl={}, ligand_sites=True, **providers
    )
    saved = tmp_path / "sites.jsonl"
    deck.to_jsonl(saved)
    reopened = Deck.from_jsonl(saved)
    options = dict(molecular_system=fragment, ligand_deck=chosen, output="both")
    (answer,) = reopened.proteins.ligand_site_links(coordinate_source=source, **options)
    assert answer.binding["coordinate"]["parent_molecule_index"] == 1
    (direct,) = sab.get(
        ligand_site_links=True,
        coordinate_source=source,
        bindingdb_client=bindingdb.FixtureBindingDBClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
        **options,
        **providers,
        **clients,
    )
    for reading in [answer, direct]:
        (record,) = [r for r in reading.value if r["molecule_ref"] == BTS_CHEMBL]
        (site,) = record["binding_sites"]
        assert [(p["group_index"], p["status"]) for p in site["placements"]] == [
            (0, "placed"),
            (4, "placed"),
            (None, "outside_fragment"),
        ]

    # Naming the protein cannot supply the missing coordinate file.
    (assigned,) = reopened.proteins.ligand_site_links(
        entity_assignments={
            0: {
                "identifier": "uniprot:P52270",
                "source": "Preparation fixture",
                "record": "1TCD",
                "locator": "entity[0]",
            }
        },
        **options,
    )
    (linked,) = [r for r in assigned.value if r["molecule_ref"] == BTS_CHEMBL]
    assert linked["site_status"] == "linked"
    (site,) = linked["binding_sites"]
    assert [p["status"] for p in site["placements"]] == ["unmapped"] * 3


@pytest.mark.parametrize(
    "change, reason",
    [
        ("revision", "entry_revision_mismatch"),
        ("ambiguous_author", "contact_chain_unverified"),
        ("label", "contact_chain_mismatch"),
        ("alignment", "contact_position_mismatch"),
    ],
)
def test_contact_copy_needs_matching_source_axes(change, reason):
    class Changed(FixtureRCSBClient):
        def fetch_structure(self, pdb_id):
            raw, time = super().fetch_structure(pdb_id)
            entity = raw["polymer_entities"][0]
            chains = entity["polymer_entity_instances"]
            field = "rcsb_polymer_entity_instance_container_identifiers"
            if change == "revision":
                raw["rcsb_accession_info"]["minor_revision"] += 1
            elif change == "ambiguous_author":
                chains[1][field]["auth_asym_id"] = "A"
            elif change == "label":
                chains[0][field]["asym_id"] = "Z"
            else:
                for alignment in entity["rcsb_polymer_entity_align"]:
                    if alignment["reference_database_name"] == "UniProt":
                        alignment["aligned_regions"][0]["ref_beg_seq_id"] += 1
            return raw, time

    card = sab.get_card(
        "P52270",
        structures=["1SUX"],
        resolver=EntityResolver(
            FixtureUniProtClient(DATA),
            rcsb_client=Changed(ARCHIVE),
        ),
    )
    (sites,) = _bound(card, None, "1SUX", [0]).proteins.binding_sites()
    site = _instance(sites)
    first = site["contact_placements"][0]
    assert first["status"] == "unmapped" and first["group_index"] is None
    assert first["reason"] == reason
