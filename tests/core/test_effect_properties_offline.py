"""One protein property contract across supplied, bound and direct readings."""

import socket
from pathlib import Path
from unittest.mock import Mock

import pytest

import sabueso as sab
from sabueso._private.smonitor.warnings import EnrichmentFailedWarning
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, ConnectorError
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import bindingdb, brenda, chembl, pdbe_kb, rcsb, unichem
from tools.sabio_rk_example import entry, write

DATA = Path("temp_data")
ARCHIVE = DATA / "rcsb_structural_context"
FLAGS = dict.fromkeys(
    (
        "ligand_effects",
        "inhibitors",
        "activators",
        "binding_sites",
        "reported_sites",
        "reported_ligands",
        "binding_affinities",
        "ligand_measurements",
        "mutation_effects",
        "site_mutations",
        "site_effects",
        "interface_mutations",
        "kinetic_participants",
        "catalytic_activity",
        "enzyme_activity",
        "functional_effects",
    ),
    True,
)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def block(*args, **kwargs):
        pytest.fail("Unexpected network acquisition")

    monkeypatch.setattr(socket.socket, "connect", block)


def protein(accession, **options):
    return sab.get_card(
        accession, resolver=EntityResolver(FixtureUniProtClient()), **options
    )


def test_shortcuts_reuse_properties_and_keep_card_deck_shapes():
    c = protein("P60174")
    deck = Deck([c, c])
    expected = c.get(**FLAGS)
    assert c.proteins.list_properties() == c.list_properties()
    assert expected["functional_effects"] == c.functional_effects()
    assert (
        expected["mutation_effects"]
        == expected["functional_effects"]["sequence_changes"]
    )
    assert expected["kinetic_participants"] is None
    assert expected["inhibitors"] is None
    for parent, count in ((c, 1), (c.query(), 1), (deck, 2), (deck.query(), 2)):
        for name, value in expected.items():
            actual = getattr(parent.proteins, name)()
            assert actual == (value if count == 1 else [value, value])
    bad = Card(meta={"entity_type": "small_molecule"})
    with pytest.raises(ArgumentError):
        bad.proteins.inhibitors()


def test_mutations_are_local_and_citations_keep_feature_scope(monkeypatch):
    from sabueso.core import effect_properties

    monkeypatch.setattr(
        effect_properties,
        "ligand_report",
        Mock(side_effect=AssertionError("assay access")),
    )
    c = protein("P60174")
    answer = c.proteins.mutation_effects(output="both")
    (direct,) = sab.get(
        "P60174",
        mutation_effects=True,
        output="both",
        uniprot_client=FixtureUniProtClient(),
    )
    assert direct.value == answer.value
    assert answer.status == "known"
    assert c.get(mutation_effects=True, output="source") == answer.sources
    for index, item in enumerate(answer.value):
        assert item["source_assertion_ids"] == [
            s.assertion_id for s in answer.sources if index in s.item_indices
        ]
    (changed,) = [m for m in answer.value if m["positions"] == [105]]
    assert "temperature-dependent" in changed["annotation"]["description"]
    changed["description_parts"].clear()
    assert c.proteins.mutation_effects() == direct.value


def test_optional_kinetics_is_explicit_and_separate_from_assay_constants(tmp_path):
    row = entry()
    row["reaction"]["species"][0]["role"] = "Inhibitor"
    parameter = row["kineticlaw"]["parameter"][1]
    parameter.update(
        role="Constant",
        parameter_type={"name": "Ki"},
        species={"species_ref_type": "Species", "species_key": "1 | A | Inhibitor"},
    )
    client = write(tmp_path, row)
    c = protein("P52270", sabio_rk=True, sabio_rk_client=client)
    experiments = c.proteins.kinetic_participants(output="both")
    assert experiments.value == c.functional_effects()["enzyme_kinetics"]
    assert experiments.sources[0].item_indices == (0,)
    assert experiments.value[0]["parameters"][1]["participant_index"] == 0
    assert c.proteins.binding_affinities(output="both").status == "not_queried"
    assert c.proteins.inhibitors()[0]["source"] == "SABIO-RK"
    (direct,) = sab.get(
        "P52270",
        kinetic_participants=True,
        uniprot_client=FixtureUniProtClient(),
        sabio_rk_client=client,
    )
    assert direct == experiments.value
    lookup = sab.get(
        "P52270",
        inhibitors=True,
        kinetic_participants=True,
        enzyme_kinetics=True,
        uniprot_client=FixtureUniProtClient(),
        sabio_rk_client=client,
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        brenda_client=brenda.FixtureBrendaClient(),
    )
    assert lookup["kinetic_participants"] == [direct]
    assert [
        r for r in lookup["inhibitors"][0] if r["source"] == "SABIO-RK"
    ] == c.proteins.inhibitors()
    assert "participant_index" not in lookup["enzyme_kinetics"][0][0]["parameters"][1]


def test_direct_roles_once_per_accession_without_other_sources():
    chem = chembl.FixtureChEMBLClient(DATA)
    enzyme = brenda.FixtureBrendaClient()
    uni = FixtureUniProtClient()
    chem.bioactivities = Mock(wraps=chem.bioactivities)
    enzyme.modulators = Mock(wraps=enzyme.modulators)
    uni.fetch_entry = Mock(wraps=uni.fetch_entry)
    indices, answers = sab.get(
        "1TCD",
        selection=[1, 0, 1],
        inhibitors=True,
        activators=True,
        enzyme_modulators=True,
        return_indices=True,
        output="both",
        uniprot_client=uni,
        chembl_client=chem,
        brenda_client=enzyme,
        rcsb_client=rcsb.FixtureRCSBClient(ARCHIVE),
    )
    assert indices == [1, 0, 1]
    enzyme.modulators.assert_called_once_with("P52270")
    chem.bioactivities.assert_called_once()
    uni.fetch_entry.assert_called_once_with("P52270")
    first, second, third = answers["inhibitors"]
    assert first.value == second.value == third.value
    assert len(first.value) == 13 and len(answers["enzyme_modulators"][0].value) == 4
    assert {r["source"] for r in first.value} == {"ChEMBL", "BRENDA"}
    assert any(
        row["source"] == "SABIO-RK" and row["state"] == "not_queried"
        for row in first.coverage
    )
    assert answers["activators"][0].status == "not_stated"
    for index, role in enumerate(first.value):
        assert [
            s.assertion_id for s in first.sources if index in s.item_indices
        ] == role["source_assertion_ids"]
    first.value.clear()
    assert second.value


def test_missing_archive_request_cannot_turn_a_partial_reading_into_known():
    c = protein("P52270", brenda=True, brenda_client=brenda.FixtureBrendaClient())
    assert c.proteins.inhibitors(output="both").status == "known"
    c.quality["enrichments"].append(
        {"source": "ChEMBL", "status": "not_queried", "reason": "not_archived"}
    )
    answer = c.proteins.inhibitors(output="both")
    assert answer.status == "partial" and len(answer.value) == 4
    report = answer.explain()
    assert report["request_gaps"][0]["reason"] == "not_archived"
    assert report["unchecked_in_enrichment"] == ["ChEMBL"]
    assert report["unchecked_outside_enrichment"] == ["SABIO-RK"]
    assert c.proteins.activators(output="both").status == "partial"


def test_direct_roles_preserve_success_after_source_failure():
    class Broken:
        def modulators(self, accession):
            raise ConnectorError("Example failed source")

    with pytest.warns(EnrichmentFailedWarning):
        (answer,) = sab.get(
            "P52270",
            inhibitors=True,
            output="both",
            uniprot_client=FixtureUniProtClient(),
            chembl_client=chembl.FixtureChEMBLClient(DATA),
            brenda_client=Broken(),
        )
    assert answer.status == "partial" and len(answer.value) == 9
    report = answer.explain()
    assert report["cited_sources"] == ["ChEMBL"]
    assert report["coverage_by_state"]["unavailable"] == ["BRENDA"]
    assert report["request_gaps"][0]["detail"] == "Example failed source"
    assert report["separate_options"] == {"SABIO-RK": "sabio_rk"}
    assert all(r["source"] == "ChEMBL" for r in answer.value)
    assert any(
        r["source"] == "BRENDA" and r["state"] == "unavailable" for r in answer.coverage
    )


def test_full_direct_query_keeps_assay_kinds_and_docs_distinct():
    direct = sab.get(
        "P52270",
        functional_effects=True,
        reported_ligands=True,
        ligand_measurements=True,
        binding_affinities=True,
        activators=True,
        inhibitors=True,
        uniprot_client=FixtureUniProtClient(),
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        bindingdb_client=bindingdb.FixtureBindingDBClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(DATA),
        brenda_client=brenda.FixtureBrendaClient(),
    )
    (report,) = direct["functional_effects"]
    assert report["items"] == direct["reported_ligands"][0]
    assert report["by_role"]["inhibitor"] == direct["inhibitors"][0]
    assert report["by_role"]["activator"] == direct["activators"][0]
    (affinity,) = direct["binding_affinities"][0]
    assert affinity["type"] == "Kd"
    assert affinity["molecule_ref"] == "chembl:CHEMBL567076"
    assert affinity["normalized"].to("micromolar").magnitude == pytest.approx(10.4)
    measurements = [
        m
        for m in direct["ligand_measurements"][0]
        if m["molecule_ref"] == affinity["molecule_ref"]
    ]
    assert any(
        m["type"] == "IC50" and m["assay"] != affinity["assay"] for m in measurements
    )


def test_ligand_deck_contract_and_empty_selection():
    c = protein("P52270")
    with pytest.raises(ArgumentError):
        c.get(ligand_deck=Deck([c]), inhibitors=True, skip_digestion=True)
    with pytest.raises(ArgumentError):
        sab.get(
            "P52270", ligand_deck=Deck([c]), reported_ligands=True, skip_digestion=True
        )
    with pytest.raises(ArgumentError):
        c.get(ligand_deck=Deck([]), mutation_effects=True)
    with pytest.raises(ArgumentError):
        c.query().proteins.inhibitors(ligand_deck=Deck([]))
    assert sab.get("P52270", selection=[], inhibitors=True) == []
    assert c.get(inhibitors=True, output="both").status == "not_queried"


def test_sites_acquire_only_pdbe_and_uniprot_and_preserve_copy_projection():
    pdbe = pdbe_kb.FixturePDBeKBClient(DATA)
    options = dict(uniprot_client=FixtureUniProtClient(), pdbe_kb_client=pdbe)
    (single,) = sab.get("P52270", binding_sites=True, **options)
    assert len(single) == 8
    assert {s["source"] for s in single} == {"UniProt", "PDBe-KB"}
    assert not any(s["ligand_measurements"] for s in single)
    indices, copies = sab.get(
        "1TCD",
        selection=[1, 0, 1],
        binding_sites=True,
        return_indices=True,
        rcsb_client=rcsb.FixtureRCSBClient(ARCHIVE),
        **options,
    )
    assert indices == [1, 0, 1]
    for copy, index in zip(copies, indices):
        (bts,) = [s for s in copy if s["ligand_ref"] == "pdb.ligand:BTS"]
        assert bts["positions"] == [71, 75, 102]
        assert all(
            p["molecule_index"] == index and p["status"] == "placed"
            for p in bts["placements"]
        )
        assert "pdb:1TCD" not in bts["structures"]
    assert copies[0] == copies[2] and copies[0] != copies[1]
