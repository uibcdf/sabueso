"""Check the public offline molecular-system query example against its sources."""

from pathlib import Path
from shutil import copyfile

import pytest

import sabueso as sab
from examples.user_journeys.molecular_system_query import (
    ligand_query_inputs,
    ligand_readings,
    protein_readings,
)

DATA = Path("temp_data")


@pytest.fixture(autouse=True)
def offline_molecular_system(monkeypatch):
    pytest.importorskip("molsysmt")

    def forbidden(*args, **kwargs):
        pytest.fail("The example attempted network access.")

    monkeypatch.setattr("socket.socket.connect", forbidden)


def test_from_direct_query_to_a_saved_deck(tmp_path):
    from examples.user_journeys.direct_to_deck import walkthrough

    reopened = walkthrough(DATA, tmp_path)
    (protein,) = reopened.proteins.canonical_sequence(output="both")
    assert len(protein.value) == 251
    assert [(s.name, s.record_id) for s in protein.sources] == [("UniProt", "P52270")]
    assert reopened.tile().get(experimental_methods=True) == ["X-RAY DIFFRACTION"]


def test_1tcd_aligns_two_proteins_sites_and_sources_by_native_index():
    (indices, unassigned), (matched_indices, matched) = protein_readings(DATA)
    assert indices == matched_indices == [0, 1]
    assert all(
        answer.status == "unassigned" and answer.value is None and not answer.sources
        for column in unassigned.values()
        for answer in column
    )
    for answer, observed_length in zip(
        unassigned["canonical_sequence"], (248, 249), strict=True
    ):
        assert answer.binding["candidate_reason"] == "sequence_only"
        (hit,) = answer.binding["sequence_candidates"]
        explanation = answer.explain()
        assert "candidates only" in explanation["summary"]
        assert explanation["native"]["sequence_candidates"] == [hit]
        assert explanation["native"]["candidate_reason"] == "sequence_only"
        explanation["native"]["sequence_candidates"].clear()
        assert answer.binding["sequence_candidates"] == [hit]
        assert hit["identifier"] == "uniprot:P52270"
        assert hit["observed_length"] == observed_length
        assert hit["canonical_length"] == 251 and hit["source_assertion_ids"]
    a, b = matched["canonical_sequence"]
    assert a.value == b.value and len(a.value) == 251
    sites = sab.site_table(matched["reported_sites"], site="active")
    assert [p["group_index"] for p in sites.placements()] == [92, 164, 341, 413]
    assert "group_<wbr>index" in sites.placements()._repr_html_()
    assert not sab.site_table(unassigned["reported_sites"]).placements()
    for answer in (a, b):
        assert (
            answer.binding["coordinate"]["rule"]
            == "pdb_captured_coordinate_correspondence@1"
        )
        assert [(s.name, s.record_id) for s in answer.sources] == [
            ("UniProt", "P52270")
        ]
    for answer, groups in zip(
        matched["annotated_binding_sites"], ([8, 10], [257, 259]), strict=True
    ):
        assert [site["positions"] for site in answer.value] == [[12], [14]]
        assert [site["placements"][0]["group_index"] for site in answer.value] == groups
        assert [(s.record_id, s.item_indices) for s in answer.sources] == [
            ("P52270", (0,)),
            ("P52270", (1,)),
        ]


def test_exact_1tcd_calls_match_without_extra_getter_acquisitions(
    monkeypatch, tmp_path
):
    import molsysmt as msm

    from sabueso.resolver import entity_resolver
    from sabueso.tools.db import _http, rcsb, uniprot

    archive = DATA / "rcsb_structural_context"
    fixture = rcsb.FixtureRCSBClient(archive)
    original = archive / "coordinates/1tcd.bcif.gz"
    downloads = []

    def local_download(pdb_id, *, output_filename, **options):
        downloads.append(pdb_id.upper())
        copyfile(original, output_filename)
        return output_filename

    monkeypatch.setattr("molsysmt.form.file_bcif_gz.download", local_download)
    monkeypatch.setattr(
        rcsb.OnlineRCSBClient,
        "fetch_structure",
        lambda self, accession: fixture.fetch_structure(accession),
    )
    monkeypatch.setattr(
        rcsb.OnlineRCSBClient,
        "fetch_entry_header",
        lambda self, accession: fixture.fetch_entry_header(accession),
    )
    monkeypatch.setattr(
        entity_resolver,
        "OnlineUniProtClient",
        lambda: uniprot.FixtureUniProtClient(DATA),
    )

    def serve(request, **options):
        assert request.full_url == "https://models.rcsb.org/1tcd.bcif.gz"
        downloads.append("Sabueso")
        return _http.Answer(original.read_bytes(), 200, {}, "")

    monkeypatch.setattr(_http, "_urlopen", serve)
    molsys = msm.convert("pdb_id:1TCD")
    capture = sab.RetrievalArchive(tmp_path / "capture.sqlite")
    with capture.recording():
        deck = sab.get_deck("pdb_id:1TCD")
    with capture.replaying():
        assert rcsb.OnlineRCSBClient().fetch_model("1TCD") == original.read_bytes()
        replay = sab.get_deck("pdb_id:1TCD")
    assert (
        replay._coordinate_reference
        == deck._coordinate_reference
        == original.read_bytes()
    )
    assert replay.proteins.annotated_binding_sites(
        molecular_system=molsys
    ) == deck.proteins.annotated_binding_sites(molecular_system=molsys)
    sequence = deck.proteins.canonical_sequence()[0]
    assert len(sequence) == 251
    assert deck.get(canonical_sequence=True) == [sequence, None]
    full = deck.get(molecular_system=molsys, canonical_sequence=True)
    assert full == [sequence, sequence] + [None] * 165
    assert deck.proteins.canonical_sequence(molecular_system=molsys) == [sequence] * 2
    assert downloads == ["1TCD", "Sabueso"]

    saved = str(tmp_path / "deck.jsonl")
    deck.to_jsonl(saved)
    reopened = type(deck).from_jsonl(saved)
    assert reopened.snapshot_id() == deck.snapshot_id()
    assert reopened.proteins.canonical_sequence(molecular_system=molsys) == [None, None]
    changed = msm.structure.translate(
        molsys,
        translation=[1.0, 0.0, 0.0] * msm.pyunitwizard.unit("angstrom"),
        in_place=False,
    )
    replies = deck.proteins.canonical_sequence(molecular_system=changed, output="both")
    for reply in replies:
        assert (
            reply.status == "unassigned" and reply.value is None and not reply.sources
        )
        assert reply.binding["coordinate_status"] == "coordinate_positions_mismatch"
        assert (
            reply.explain()["native"]["coordinate_status"]
            == "coordinate_positions_mismatch"
        )
        assert "differ from the original model" in reply.explain()["summary"]
        assert reply.binding["sequence_candidates"][0]["identifier"] == "uniprot:P52270"
    deck._coordinate_reference = b"incomplete archive response"
    replies = deck.proteins.canonical_sequence(molecular_system=molsys, output="both")
    assert all(
        reply.status == "unassigned"
        and reply.binding["coordinate_status"] == "coordinate_reference_unreadable"
        and reply.binding["sequence_candidates"][0]["identifier"] == "uniprot:P52270"
        for reply in replies
    )
    assert downloads == ["1TCD", "Sabueso"]


def test_1sux_projects_bts_properties_from_the_explicit_assignment():
    import pyunitwizard as puw

    (indices, unassigned), (matched_indices, matched) = ligand_readings(DATA)
    assert indices == matched_indices == [9]
    assert unassigned["molecular_formula"][0].status == "unassigned"
    assert matched["molecular_formula"][0].value == "C10H11NO3S3"
    assert matched["inchikey"][0].value == "XBNHRNFODJOFRU-UHFFFAOYSA-N"
    (mass,) = matched["molecular_weight"]
    assert puw.get_value(mass.value, to_unit="dalton") == pytest.approx(289.394)
    assert mass.sources[0].locator == ["chem_comp", "formula_weight"]
    for (answer,) in matched.values():
        assert answer.binding["assignment"]["identifier"] == "pdb.ligand:BTS"
        assert [(s.name, s.record_id) for s in answer.sources] == [("PDB CCD", "BTS")]


def test_ccd_assignment_requires_source_support_and_keeps_distinct_pins_ambiguous():
    from sabueso.core.relationship_store import RelationshipStore, make_relationship

    deck, scope, assignments = ligand_query_inputs(DATA)
    (entity_index,) = assignments
    opts = dict(entity_assignments=assignments, output="both", inchikey=True, **scope)
    (ccd,) = deck.get(**opts)
    (card,) = [card for card in deck.cards if card.pinned_ref() == ccd.subject_ref]
    (support,) = ccd.binding["assignment_source_assertion_ids"]
    statement = card.source_assertion_store.get(support)
    assert statement["subject_ref"] == "pdb.ligand:BTS"
    assert statement["field_path"] == "relationships.same_as"

    anchor = f"inchikey:{ccd.value}"
    assignments_by_key = {
        entity_index: {**assignments[entity_index], "identifier": anchor}
    }
    (by_key,) = deck.get(**{**opts, "entity_assignments": assignments_by_key})
    assert by_key.subject_ref == ccd.subject_ref and by_key.sources == ccd.sources

    second = type(card).from_dict(card.to_dict())
    second.quality["independent_capture"] = True
    (ambiguous,) = sab.query(
        cards=[card, second], **scope, entity_assignments=assignments
    ).get(inchikey=True, output="both")
    assert ambiguous.status == "ambiguous" and ambiguous.value is None
    assert ambiguous.binding["candidate_refs"] == (
        card.pinned_ref(),
        second.pinned_ref(),
    )

    # A relationship citing the former Card's property assertion supplies no identity.
    unsupported = type(card).from_dict(card.to_dict())
    unsupported.relationship_store = RelationshipStore(
        [
            make_relationship(
                "pdb.ligand:BTS",
                "same_as",
                anchor,
                source_assertion_ids=[ccd.sources[0].assertion_id],
            )
        ]
    )
    (refused,) = sab.query(
        cards=[unsupported], **scope, entity_assignments=assignments
    ).get(inchikey=True, output="both")
    assert refused.status == "no_eligible_card" and refused.value is None


def test_optional_coordinate_reference_obeys_replay_offline_and_size_limits(
    tmp_path, monkeypatch
):
    import molsysmt as msm

    from sabueso import mirrors
    from sabueso.tools.db import _http, rcsb, uniprot

    def blocked(*args, **kwargs):
        pytest.fail("Optional coordinate lookup attempted a download.")

    monkeypatch.setattr(_http, "_urlopen", blocked)
    monkeypatch.setattr(msm.form.file_bcif_gz, "download", blocked)

    class References(rcsb.FixtureRCSBClient):
        def fetch_coordinate_reference(self, pdb_id):
            return rcsb.OnlineRCSBClient().fetch_coordinate_reference(pdb_id)

    directory = DATA / "rcsb_structural_context"
    system = msm.convert(
        str(directory / "coordinates/1tcd.bcif.gz"), get_missing_bonds=False
    )
    options = dict(
        rcsb_client=References(directory),
        uniprot_client=uniprot.FixtureUniProtClient(DATA),
    )
    archive = sab.RetrievalArchive(tmp_path / "models.sqlite")
    with archive.replaying():
        missing = sab.get_deck("1TCD", **options)
    with mirrors.using(tmp_path, mode="offline"):
        offline = sab.get_deck("1TCD", **options)
    oversized = b"x" * (rcsb.COORDINATE_REFERENCE_BYTES + 1)
    archive.record(
        "GET",
        "https://models.rcsb.org/1tcd.bcif.gz",
        None,
        200,
        {},
        oversized,
        source="RCSB PDB",
    )
    with archive.replaying():
        limited = sab.get_deck("1TCD", **options)
        assert rcsb.OnlineRCSBClient().fetch_model("1TCD") == oversized
    for deck, reason in [
        (missing, "coordinate_reference_not_archived"),
        (offline, "coordinate_reference_offline"),
        (limited, "coordinate_reference_too_large"),
    ]:
        assert deck._coordinate_reference is None
        file = tmp_path / f"{reason}.jsonl"
        deck.to_jsonl(file)
        reopened = type(deck).from_jsonl(file)
        assert reopened.snapshot_id() == deck.snapshot_id()
        assert reopened._coordinate_reference_status is None
        a, b = deck.proteins.canonical_sequence(molecular_system=system, output="both")
        assert all(
            row.status == "unassigned" and row.binding["coordinate_status"] == reason
            for row in (a, b)
        )
    explicit = missing.proteins.canonical_sequence(
        molecular_system=system,
        coordinate_source=directory / "coordinates/1tcd.bcif.gz",
    )
    assert all(len(seq) == 251 for seq in explicit)
