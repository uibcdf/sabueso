"""Canonical placements and deposited contact scope for the two TcTIM copies."""

from collections import Counter
from hashlib import sha256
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
BTS_BINDINGDB = "bindingdb:50597989"
MODEL = ARCHIVE / "coordinates/1sux.bcif.gz"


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
        "reported_sites",
        "ligand_site_links",
        "ligand_effects",
        "reaction_ligand_links",
        "site_mutations",
        "site_effects",
    ):
        description = sab.describe_property(key, card_type="protein")
        assert description["positional"]
        assert "ligand_deck" in description["optional_inputs"]
        assert any("ligand_copies" in s for s in description["requirements"])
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
    sites = bound.proteins.reported_sites(output="both")
    table = sab.site_table(sites, ligand_ref=BTS)
    assert table == bound.proteins.site_table(ligand_ref=BTS)
    assert [r["kind"] for r in table] == ["aggregate", "instance"]
    assert all(r["ligand_deck_snapshot"] == chosen.snapshot_id() for r in table)
    assert all(r["placed_protein_indices"] == "1; 0" for r in table)
    assert all(not r["contact_groups"] and not r["ligand_indices"] for r in table)
    assert table[1]["contact_reasons"] == "different_entry"
    assert table[1]["copy_reasons"] == "different_entry"
    assert table[1]["identity_ref"].startswith("inchikey:")
    assert table[1]["identity_assertion_ids"]
    assert not sab.site_table(sites, ligand_ref=table[1]["identity_ref"])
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
            assert row["ligand_copies"]["matches"] == []
            assert row["ligand_copies"]["reason"] == "no_verified_deposited_copy"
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
                    assert site["ligand_copies"]["reason"] == "different_entry"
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
    (instance,) = bound.proteins.site_table(ligand_ref=BTS)
    assert instance["asym_id"] == "J"
    assert instance["placed_protein_indices"] == "0; 1"
    assert instance["contact_groups"] == "0:69; 0:73; 1:350"
    assert instance["contact_seq_ids"] == "A:71; A:75; B:102"
    assert instance["ligand_indices"] == "9"
    assert instance["copy_status"] == "verified" and instance["copy_assertion_ids"]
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
        copy = site["ligand_copies"]
        assert copy["scope"] == "deposited_instance"
        assert copy["status"] == "verified"
        assert copy["matches"][0]["molecule_index"] == 9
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
            assert linked["ligand_copies"] == copy
        (effect,) = [s for s in answers["site_effects"][i] if s["ligand_ref"] == BTS]
        assert effect["contact_placements"] == contacts
        assert effect["ligand_copies"] == copy
    selection = _bound(card, chosen, "1SUX", "group_index == 69")
    restricted = selection.proteins.site_table(ligand_ref=BTS)
    (single,) = restricted
    assert [
        (p["reference_position"], p["group_index"], p["status"])
        for p in restricted.placements()
    ] == [
        (71, 69, "placed"),
        (75, None, "outside_selection"),
        (102, None, "outside_selection"),
    ]
    assert single["contact_groups"] == "0:69"
    assert not single["placed_protein_indices"]
    assert "outside_selection" in single["contact_placement_status"]
    (selected,) = selection.proteins.binding_sites()
    site = _instance(selected)
    included, excluded, other = site["contact_placements"]
    assert included["group_index"] == 69
    assert excluded["status"] == "outside_selection" and excluded["group_index"] is None
    assert other["reason"] == "different_copy"
    assert site["ligand_copies"]["matches"][0]["label_asym_id"] == "J"


def test_synthetic_review_preserves_contacts_and_counts_the_passage_once(chosen):
    card = sab.get_card(
        "P52270",
        resolver=EntityResolver(
            FixtureUniProtClient(DATA), rcsb_client=FixtureRCSBClient(ARCHIVE)
        ),
        structures=["1SUX"],
        chembl={},
        chembl_client=chembl.FixtureChEMBLClient(DATA),
    )
    (assay,) = card.ligand_table(ligand_deck=chosen, site="linked")
    assert assay["molecule_ref"] == BTS_CHEMBL
    card.add_site_effect(
        pdb_id="1SUX",
        ligand_instance=("BTS", "J"),
        effect="conditional",
        text="Synthetic placement control only.",
        publication="pubmed:" + assay["pubmed"],
        curator="Synthetic test",
        locator="Synthetic A",
        measurement_ref=assay["relationship_id"],
        ligand_deck=chosen,
    )
    bound = _bound(card, chosen, "1SUX", [1, 0, 1])
    answers = bound.get(site_effects=True, enzyme_activity=True, output="both")
    for reading, expected in zip(
        answers["site_effects"], ([350], [69, 73], [350]), strict=True
    ):
        (site,) = [r for r in reading.value if r["effects"]]
        assert site["asym_id"] == "J"
        assert [
            p["group_index"]
            for p in site["contact_placements"]
            if p["status"] == "placed"
        ] == expected
        assert site["ligand_copies"]["matches"][0]["molecule_index"] == 9
        assert (
            site["effects"][0]["measurement"]["relationship_id"]
            == assay["relationship_id"]
        )
    (row,) = sab.enzyme_activity_table(
        answers["enzyme_activity"], category="site_effect"
    )
    assert row["protein_indices"] == "1; 0" and row["linked_assay"] == "CHEMBL5138431"
    assert row["linked_value"].to("micromolar").magnitude == pytest.approx(33)


def test_same_entry_name_without_source_revision_cannot_place_contacts(tc, chosen):
    (sites,) = _bound(tc, chosen, "1SUX", [0]).proteins.binding_sites()
    site = _instance(sites)
    assert [p["group_index"] for p in site["placements"]] == [69, 73, 100]
    assert not site["ligand_copies"]["matches"]
    assert site["ligand_copies"]["reason"] == "contact_revision_unavailable"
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
        assert record["ligand_copies"]["reason"] == "protein_fragment"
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
    assert not linked["ligand_copies"]["matches"]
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
    assert "ligand_copies" not in site
    assert first["status"] == "unmapped" and first["group_index"] is None
    assert first["reason"] == reason


@pytest.fixture(scope="module")
def current():
    return sab.get_card(
        "P52270",
        resolver=EntityResolver(
            FixtureUniProtClient(DATA), rcsb_client=FixtureRCSBClient(ARCHIVE)
        ),
        structures=["1SUX"],
        chembl={},
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        bindingdb={},
        bindingdb_client=bindingdb.FixtureBindingDBClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
        ligand_sites=True,
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA),
    )


def _inputs():
    msm = pytest.importorskip("molsysmt")
    return dict(
        molecular_system=msm.convert(str(MODEL), get_missing_bonds=False),
        coordinate_source=MODEL,
        tiles=[sab.get_tile("1SUX", rcsb_client=FixtureRCSBClient(ARCHIVE))],
    )


def _bts_matches(answer, chosen):
    rows = {i: r for i, r in enumerate(answer.value) if r["ligand_copies"]["matches"]}
    assert {r["molecule_ref"] for r in rows.values()} == {BTS_CHEMBL, BTS_BINDINGDB}
    assert len(answer.value) == 272 and len(rows) == 2
    assert sum(len(r["ligand_measurements"]) for r in answer.value) == 510
    for i, row in rows.items():
        found = row["ligand_copies"]
        assert found["scope"] == "chemical_form" and found["status"] == "verified"
        assert found["rule"] == "deposited_ligand_copies@1" and not found["rejected"]
        (copy,) = found["matches"]
        assert copy["rule"] == "deposited_component_correspondence@1"
        assert copy["anchor"] == row["identity"]["anchors"][0]
        assert copy["molecule_index"] == 9 and copy["component_id"] == "BTS"
        assert copy["label_asym_id"] == "J" and copy["auth_seq_id"] == "401"
        assert copy["file_sha256"] == sha256(MODEL.read_bytes()).hexdigest()
        assert copy["tile_ref"] == answer.binding["coordinate"]["tile_ref"]
        assert copy["card_ref"] == chosen.cards[0].pinned_ref()
        cited = {
            (s.capture_ref, s.assertion_id)
            for s in answer.sources
            if i in s.item_indices
        }
        for pin, refs in (
            ("tile_ref", "tile_source_assertion_ids"),
            ("card_ref", "source_assertion_ids"),
        ):
            assert copy[refs] and all((copy[pin], key) in cited for key in copy[refs])
        (assay,) = row["ligand_measurements"]
        assert assay["type"] == "IC50" and row["link_scope"] == "ligand_only"
        assert assay["normalized"].to("micromolar").magnitude == pytest.approx(33)
        assert "ligand_copies" not in assay and "placements" not in assay
        for site in row["binding_sites"]:
            if site["kind"] == "instance":
                assert site["ligand_copies"]["scope"] == "deposited_instance"
                assert site["ligand_copies"]["matches"] == [copy]
            else:
                assert "ligand_copies" not in site
    return list(rows.values())


def test_native_records_preserve_assays_and_independent_contact_scope(
    current, chosen, tmp_path
):
    path = tmp_path / "chosen.jsonl"
    chosen.to_jsonl(path)
    query = sab.query(
        cards=[current],
        selection=[1, 0, 1],
        ligand_deck=Deck.from_jsonl(path),
        **_inputs(),
    )
    answers = query.get(ligand_site_links=True, ligand_effects=True, output="both")
    first, second, again = answers["ligand_site_links"]
    assert first == again
    rows = _bts_matches(first, chosen)
    assert _bts_matches(second, chosen)[0]["ligand_copies"] == rows[0]["ligand_copies"]
    (action,) = [
        r for r in answers["ligand_effects"][0].value if r["ligand_copies"]["matches"]
    ]
    assert action["role"] == "inhibitor" and action["measurements"][0]["type"] == "IC50"
    assert action["ligand_copies"] == rows[0]["ligand_copies"]
    activity = query.proteins.enzyme_activity(output="both")
    (declaration,) = [
        r for r in activity[0].value if (r.get("ligand_copies") or {}).get("matches")
    ]
    assert declaration["ligand_copies"] == action["ligand_copies"]
    assert declaration["binding_sites"] == action["binding_sites"]
    table = query.proteins.enzyme_activity_table(category="inhibitor")
    assert table == sab.enzyme_activity_table(activity, category="inhibitor")
    assert all(r["ligand_deck_snapshot"] == chosen.snapshot_id() for r in table)
    assert {r["protein_indices"] for r in table} == {"1; 0"}
    assert query.proteins.ligand_site_links(output="source")[0] == first.sources
    rows[0]["ligand_copies"]["matches"].clear()
    assert rows[1]["ligand_copies"]["matches"]
    assert _bts_matches(again, chosen)
    assert all(
        "ligand_copies" not in r
        for r in current.proteins.ligand_site_links(ligand_deck=chosen)
    )


def test_measurement_table_keeps_source_records_once_across_copies(current, chosen):
    query = _bound(current, chosen, "1SUX", [1, 0, 1])
    reading = query.proteins.ligand_site_links(output="both")
    rows = sab.ligand_table(reading)
    (plan,) = query.proteins.plan_ligand_deck(endpoint="affinity")
    assert plan["protein_indices"] == [1, 0] and plan["measurement_count"] == 1
    assert plan["records_by_source"] == {"ChEMBL": 1, "PDB CCD": 5}
    assert BTS not in plan["acquire"]["ligand_refs"]
    assert plan["file_sha256"] == sha256(MODEL.read_bytes()).hexdigest()
    assert [plan] == sab.plan_ligand_deck(reading, endpoint="affinity")
    focus = sab.ligand_table(reading, endpoint="affinity", site="linked")
    excluded = focus.explain()["site_filter"]
    assert excluded["before"] == 1 and excluded["same_capture"]
    assert excluded["examples"][0]["protein_indices"] == "1; 0"
    missing = sab.ligand_table(reading, presence="unverified", site="linked")
    comparison = missing.explain()["site_filter"]
    assert not missing and comparison["before"] == 508
    assert comparison["filters_without_site"] == {"presence": "unverified"}
    unverified = sab.ligand_table(reading, **comparison["filters_without_site"])
    assert len(unverified) == 508 and comparison["examples"] == unverified[:3]
    assert "site_filter" not in unverified.explain()
    (step,) = focus.explain()["next_steps"]
    assert step["input_indices"] == [0, 1, 2]
    assert step["ligand_deck_snapshot"] == chosen.snapshot_id()
    assert [plan["acquire"]] == [
        p["acquire"] for p in sab.plan_ligand_deck(reading, **step["options"])
    ]
    assert len(rows) == len({r["relationship_id"] for r in rows}) == 510
    assert len({r["molecule_ref"] for r in rows}) == 272
    assert Counter(r["type"] for r in rows) == {"Kd": 1, "IC50": 38, "Inhibition": 471}
    assert all(r["rule"] == "ligand_measurement_table@1" for r in rows)
    assert len(sab.ligand_table(reading, endpoint="inhibition_assays")) == 509
    assert len(sab.ligand_table(reading, endpoint="Inhibition")) == 471
    assert (
        len(sab.ligand_table(reading, site="unresolved", presence="unverified")) == 508
    )
    assert not sab.ligand_table(reading, site="not_linked")
    undetermined = [r for r in rows if r["result_status"] == "not_determined"]
    assert len(undetermined) == 185
    assert all(
        r["type"] == "Inhibition" and r["normalized"] is None for r in undetermined
    )
    assert Counter(r["type"] for r in rows if r["relation"] == ">") == {
        "IC50": 1,
        "Inhibition": 1,
    }
    selected = query.proteins.ligand_table(
        endpoint="IC50", site="linked", presence="contact"
    )
    assert selected == sab.ligand_table(reading, presence="verified")
    assert len(selected) == 2
    assert "site_filter" not in selected.explain()
    assert {r["source"]: r["reported_action"] for r in selected} == {
        "ChEMBL": "INHIBITOR",
        "BindingDB": None,
    }
    cited = {s.assertion_id for s in reading[0].sources}
    for row in selected:
        assert row["target_ref"] == "uniprot:P52270"
        assert row["protein_ref"] == current.pinned_ref()
        assert row["ligand_deck_snapshot"] == chosen.snapshot_id()
        assert row["protein_indices"] == "1; 0"
        assert row["ligand_indices"] == "9" and row["ligand_labels"] == "J"
        assert row["contact_pairs"] == "1:9; 0:9"
        assert row["site_ligand_refs"] == BTS and row["link_scope"] == "ligand_only"
        assert row["site_positions"] == "71; 75; 102"
        assert row["site_structures"] == row["entry"] == "pdb:1SUX"
        assert row["site_kinds"] == "aggregate; instance"
        assert row["file_sha256"] == sha256(MODEL.read_bytes()).hexdigest()
        assert row["pubmed"] == "35189560"
        assert row["normalized"].to("micromolar").magnitude == pytest.approx(33)
        for name in ("source", "identity", "site", "reference", "copy"):
            assert set(row[name + "_assertion_ids"].split("; ")) <= cited


@pytest.mark.parametrize("direct", [True, False])
def test_direct_get_locates_the_tested_form_without_acquiring_contact_instances(
    chosen, direct
):
    options = dict(molecular_system="1SUX") if direct else _inputs()
    options.pop("tiles", None)
    (answer,) = sab.get(
        **options,
        selection=[1],
        ligand_site_links=True,
        ligand_deck=chosen,
        output="both",
        rcsb_client=FixtureRCSBClient(ARCHIVE),
        uniprot_client=FixtureUniProtClient(DATA),
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        bindingdb_client=bindingdb.FixtureBindingDBClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA),
    )
    assert answer.binding["molecule_index"] == 1
    table = sab.ligand_table(answer, presence="verified", site="linked")
    assert len(table) == 2 and all(r["protein_indices"] == "1" for r in table)
    assert not sab.ligand_table(answer, presence="contact")
    for row in _bts_matches(answer, chosen):
        assert [s["kind"] for s in row["binding_sites"]] == ["aggregate"]


def test_native_assay_without_any_site_can_still_identify_the_form(chosen):
    card = sab.get_card(
        "P52270",
        resolver=EntityResolver(FixtureUniProtClient(DATA)),
        chembl={},
        chembl_client=chembl.FixtureChEMBLClient(DATA),
    )
    query = _bound(card, chosen, "1SUX", [0])
    (rows,) = query.proteins.ligand_site_links()
    (bts,) = [r for r in rows if r["ligand_copies"]["matches"]]
    assert bts["molecule_ref"] == BTS_CHEMBL
    assert not bts["binding_sites"] and bts["link_scope"] is None
    assert bts["site_status"] == "not_queried"
    (row,) = query.proteins.ligand_table(presence="verified", site="unresolved")
    assert row["site_status"] == "not_queried" and row["site_positions"] is None
    assert row["ligand_indices"] == "9" and not row["contact_pairs"]


def test_repeated_ions_only_match_the_contacting_instance_on_this_chain(
    current, chosen
):
    sulfate = sab.get_card(
        "pdb.ligand:SO4",
        unichem=False,
        ccd_client=pdb_ccd.FixtureCCDClient(
            DATA / "rcsb_ligand_limits", definitions=["SO4"]
        ),
    )
    query = sab.query(
        cards=[current],
        selection=[0, 1, 2],
        **_inputs(),
        ligand_deck=Deck([sulfate, *chosen.cards]),
    )
    a, b = query.proteins.binding_sites()
    for sites, expected in [(a, [2, 3, 4, 5, 6]), (b, [7, 8])]:
        sulfates = [
            s
            for s in sites
            if s["kind"] == "instance" and s["ligand"]["comp_id"] == "SO4"
        ]
        assert len(sulfates) == 7
        for s in sulfates:
            label = s["ligand"]["asym_id"]
            index = "ABCDEFGHI".index(label)
            comparison = s["ligand_copies"]
            if index in expected:
                (match,) = comparison["matches"]
                assert (
                    match["molecule_index"] == index and match["label_asym_id"] == label
                )
                assert match["rule"] == "deposited_component_charged_definition@1"
            else:
                assert (
                    not comparison["matches"]
                    and comparison["reason"] == "different_copy"
                )
    # A ligand Deck is independent of the query's own Cards and selection.
    assert query.get(inchikey=True) == [None, None, None]


@pytest.mark.parametrize(
    "change,reason",
    [
        ("assignment", "conflicting_assignments"),
        ("charge", "deposited_component_chemistry_mismatch"),
        ("ambiguous", "ambiguous_ligand_card"),
        ("glossary", "conflicting_identity"),
        ("stale", "deposited_component_structure_unverified"),
    ],
)
def test_rejection_never_erases_the_assay_or_the_source_contacts(
    current, chosen, change, reason
):
    from sabueso.core.card import Card

    options = _inputs()
    if change == "assignment":
        options["entity_assignments"] = {
            2: dict(
                identifier="pdb.ligand:PGA",
                source="control",
                record="input",
                locator="2",
            )
        }
    elif change == "charge":
        msm = pytest.importorskip("molsysmt")
        model = options["molecular_system"]
        (atoms,) = msm.get(model, element="molecule", selection=[9], atom_index=True)
        msm.set(model, element="atom", selection=atoms[:1], formal_charge=[1])
    elif change == "ambiguous":
        second = Card.from_dict(chosen.cards[0].to_dict())
        second.quality["another_revision"] = True
        chosen = Deck([*chosen.cards, second])
    elif change == "stale":
        edited = Card.from_dict(chosen.cards[0].to_dict())
        (link,) = [
            r for r in edited.relationships("same_as") if r["subject_ref"] == BTS
        ]
        fact = next(
            s
            for key in link["source_assertion_ids"]
            if (s := edited.source_assertion_store.get(key))["source"]["name"]
            == "PDB CCD"
        )
        fact["asserted_value"]["chem_comp"]["name"] = "edited"
        chosen = Deck([edited])
    else:
        current = Card.from_dict(current.to_dict())
        current.register_identity(
            "inchikey:PEDCQBHIVMGVHV-UHFFFAOYSA-N",
            [BTS],
            "small_molecule",
            {"by": "synthetic negative control"},
        )
    query = sab.query(cards=[current], selection=[0], ligand_deck=chosen, **options)
    answers = query.get(ligand_site_links=True, binding_sites=True)
    site = _instance(answers["binding_sites"][0])
    assert [c["group_index"] for c in site["contact_placements"]] == [69, 73, None]
    assert site["ligand_copies"]["reason"] == reason
    for row in answers["ligand_site_links"][0]:
        if row["molecule_ref"] not in {BTS_CHEMBL, BTS_BINDINGDB}:
            continue
        assert row["ligand_measurements"][0]["type"] == "IC50"
        result = row["ligand_copies"]
        assert result["status"] == "unverified" and not result["matches"]
        assert result["reason"] == reason


def test_missing_optional_chemistry_preserves_the_protein_reading(
    current, chosen, monkeypatch
):
    from sabueso.core.errors import LibraryNotFoundError

    def missing(*args):
        raise LibraryNotFoundError(library="rdkit")

    monkeypatch.setattr("sabueso.core.deposited_compounds._depiction", missing)
    (sites,) = _bound(current, chosen, "1SUX", [0]).proteins.binding_sites()
    site = _instance(sites)
    assert site["ligand_copies"]["status"] == "unavailable"
    assert site["ligand_copies"]["reason"] == "ligand_chemistry_unavailable"
    assert site["contact_placements"][0]["group_index"] == 69


def test_full_comparison_keeps_the_dissociation_measurement_without_a_link(current):
    base = sab.ligand_deck(
        current,
        structure_ligands="all",
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        ccd_client=pdb_ccd.FixtureCCDClient(DATA),
    )
    initial = current.proteins.ligand_site_links(ligand_deck=base, output="both")
    full = sab.enrich_ligand_deck(
        current,
        base,
        plan=sab.plan_ligand_deck(initial),
        chembl_client=chembl.FixtureChEMBLClient(DATA / "rhea"),
        unichem_client=unichem.FixtureUniChemClient(DATA),
    )
    assert len(full.cards) == len(set(full.ids())) == 262
    (answer,) = _bound(current, full, "1SUX", [0]).proteins.ligand_site_links(
        output="both"
    )
    assert answer.status == "known" and answer.binding["missing_ligand_refs"] == []
    assert Counter(r["site_status"] for r in answer.value) == {
        "linked": 2,
        "not_linked": 270,
    }
    assert {
        r["molecule_ref"] for r in answer.value if r["ligand_copies"]["matches"]
    } == {BTS_CHEMBL, BTS_BINDINGDB}
    measurements = [(r, m) for r in answer.value for m in r["ligand_measurements"]]
    assert Counter(m["type"] for _, m in measurements) == {
        "Kd": 1,
        "IC50": 38,
        "Inhibition": 471,
    }
    ((form, kd),) = [(r, m) for r, m in measurements if m["type"] == "Kd"]
    assert form["site_status"] == "not_linked" and not form["binding_sites"]
    assert not form["ligand_copies"]["matches"]
    assert form["molecule_ref"] == "chembl:CHEMBL567076"
    assert kd["relation"] == "=" and kd["source_assertion_ids"]
    assert kd["normalized"].to("micromolar").magnitude == pytest.approx(10.4)
    assert not sab.ligand_table(answer, site="unresolved")
    assert len(sab.ligand_table(answer, site="not_linked")) == 508
    (row,) = sab.ligand_table(answer, endpoint="affinity", site="not_linked")
    assert row["type"] == "Kd" and row["normalized"] == kd["normalized"]
    assert row["presence"] == "unverified" and row["site_positions"] is None
    profiles = current.proteins.ligand_profiles(ligand_deck=full, output="both")
    (profile,) = sab.ligand_profile_table(
        profiles, endpoint="affinity", site="not_linked"
    )
    assert profile["site_status"] == "not_linked" and profile["site_count"] == 0
    assert profile["molecule_ref"] == row["molecule_ref"]
    assert profile["value"] == row["normalized"]
    assert not sab.ligand_profile_table(profiles, category="assay", site="unresolved")
    assert {
        r["type"]
        for r in sab.ligand_table(answer)
        if r["molecule_ref"] == row["molecule_ref"]
    } == {"IC50", "Kd"}


def test_standalone_site_effects_recheck_the_saved_deck_against_the_file(
    chosen, tmp_path
):
    deck = sab.get_deck(
        "1SUX",
        uniprot_client=FixtureUniProtClient(DATA),
        rcsb_client=FixtureRCSBClient(ARCHIVE),
        ccd_client=pdb_ccd.FixtureCCDClient(DATA),
    )
    file = tmp_path / "1sux.jsonl"
    deck.to_jsonl(file)
    saved = Deck.from_jsonl(file)
    msm = pytest.importorskip("molsysmt")
    options = dict(
        selection=[1],
        molecular_system=msm.convert(str(MODEL), get_missing_bonds=False),
        ligand_deck=chosen,
    )
    assert saved.proteins.site_effects(**options) == [None]
    (original,) = deck.proteins.site_effects(**options)
    (reopened,) = saved.proteins.site_effects(coordinate_source=MODEL, **options)
    assert original == reopened
    (bts,) = [r for r in reopened if r["ligand_ref"] == BTS]
    assert bts["ligand_copies"]["matches"][0]["molecule_index"] == 9
    assert bts["effect_status"] == "not_curated"
