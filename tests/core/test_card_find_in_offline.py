"""Archived molecule and assembly placement with real MolSysMT extraction."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile

import pytest

import sabueso as sab
from sabueso.core.errors import ArgumentError
from sabueso.resolver import entity_resolver
from sabueso.tools.db import rcsb, uniprot

DATA = Path("temp_data")
ARCHIVE = DATA / "rcsb_structural_context"
ALTERNATIVES = DATA / "rcsb_nonpolymer_instances"


@pytest.fixture
def alternative_assemblies(monkeypatch):
    msm = pytest.importorskip("molsysmt")

    def forbidden(*args, **kwargs):
        pytest.fail("The 2V5B walkthrough attempted network access.")

    monkeypatch.setattr("socket.socket.connect", forbidden)
    client = rcsb.FixtureRCSBClient(ALTERNATIVES)
    deck = sab.get_deck(
        "2V5B", rcsb_client=client, uniprot_client=uniprot.FixtureUniProtClient(DATA)
    )
    model = msm.convert(str(ALTERNATIVES / "coordinates/2v5b.bcif.gz"))
    return deck, model, client


def test_2v5b_distinguishes_alternative_assemblies_on_one_verified_protein(
    alternative_assemblies,
):
    deck, model, client = alternative_assemblies
    card = deck.cards[0]
    options = {"structure_ref": "pdb:2V5B", "rcsb_client": client, "output": "both"}
    assert card.id == "sabueso:protein:uniprot:P52270"
    assert [
        (entity["kind"], entity["instances"][0]["asym_id"])
        for entity in deck.tile().inventory["entities"]
    ] == [("polymer", "A"), ("water", "B")]
    copies = card.find_in(model, **options)
    assert copies.value == [[0]] and copies.status == "found"
    assert (
        copies.binding["coordinate_sha256"]
        == "2f2e7a8accd7075daa15cfda7e2a329f42aec572fcd31e8081031f5546e5848e"
    )
    assert tuple(copies.binding["entry_revision"]) == (1, 5, "2024-10-23")

    def span(entity, reference, length):
        return {
            "entity_beg_seq_id": entity,
            "ref_beg_seq_id": reference,
            "length": length,
        }

    assert copies.binding["accession_coverage"] == {
        "A": {
            "rule": "deposited_accession_coverage@1",
            "scope": "molecule_only",
            "deposited_spans": [span(1, 1, 68), span(77, 84, 168)],
            "rcsb_spans": [span(1, 1, 71), span(73, 80, 172)],
        }
    }
    monomer = card.find_in(model, oligomeric_state="monomer", **options)
    assert (monomer.status, monomer.value) == ("found", [[0]])
    (represented,) = monomer.binding["matches"]
    assert (
        represented["assembly_id"] == "2"
        and represented["declaration"]["pdbx_struct_assembly"]["details"]
        == "author_defined_assembly"
    )
    dimer = card.find_in(model, oligomeric_state="homodimer", **options)
    assert (dimer.status, dimer.value) == ("requires_generation", [])
    alternatives = {row["assembly_id"]: row for row in dimer.binding["assemblies"]}
    assert alternatives["2"]["reason"] == "different_oligomeric_state"
    assert (
        alternatives["1"]["declaration"]["pdbx_struct_assembly"]["method_details"]
        == "PQS"
    )
    assert [
        (m["label_asym_id"], m["operator_ids"], m["molecule_index"], m["status"])
        for m in alternatives["1"]["members"]
    ] == [("A", ["1"], 0, "represented"), ("A", ["2"], None, "requires_generation")]
    assert set(alternatives["1"]["source_assertion_ids"]) <= {
        s.assertion_id for s in dimer.sources
    }


@pytest.mark.parametrize("change", ["shift", "overlap", "shorter", "extra_accession"])
def test_2v5b_requires_consistent_accession_coverage(
    alternative_assemblies, change, monkeypatch
):
    deck, model, client = alternative_assemblies
    fetch = client.fetch_structure

    def changed(accession):
        entry, time = fetch(accession)
        alignments = entry["polymer_entities"][0]["rcsb_polymer_entity_align"]
        first, second = alignments[0]["aligned_regions"]
        if change == "shift":
            second["ref_beg_seq_id"] += 1
        elif change == "overlap":
            first["length"] = 76
        elif change == "shorter":
            second["length"] -= 1
        else:
            alignments.append(
                {**alignments[0], "reference_database_accession": "P04789"}
            )
        return entry, time

    monkeypatch.setattr(client, "fetch_structure", changed)
    answer = deck.cards[0].find_in(
        model,
        structure_ref="pdb:2V5B",
        oligomeric_state="monomer",
        rcsb_client=client,
        output="both",
    )
    assert (answer.status, answer.reason, answer.value) == (
        "unresolved",
        "target_correspondence_unverified",
        [],
    )
    conflicting = sab.get_deck(
        "2V5B", rcsb_client=client, uniprot_client=uniprot.FixtureUniProtClient(DATA)
    )
    rows = conflicting.proteins.site_table(
        molecular_system=model,
        coordinate_source=ALTERNATIVES / "coordinates/2v5b.bcif.gz",
    )
    assert not rows.placements()


def test_2v5b_common_segments_and_fragment_reopen(alternative_assemblies, tmp_path):
    import molsysmt as msm

    deck, model, _ = alternative_assemblies
    source = ALTERNATIVES / "coordinates/2v5b.bcif.gz"
    report = deck.cards[0].compare_constructs(
        deck.tile(), molecular_system=model, coordinate_source=source
    )
    (chain,) = report["chains"]
    assert chain["segment_rule"] == "deposited_common_segments@1"
    assert chain["graph_alignment_status"] == "different_spans"
    assert chain["unmapped_reference_ranges"] == [[69, 83]]
    assert chain["unmapped_construct_ranges"] == [[69, 76]]
    assert chain["coordinates"]["unobserved_reference_ranges"] == [[1, 2], [16, 20]]
    assert all(
        row["reference_position"] is None
        for row in chain["coordinates"]["groups"]
        if 69 <= row["construct_position"] <= 76
    )
    assert {
        fact["field_path"]
        for fact in report["source_assertions"]
        if fact["id"] in chain["source_assertion_ids"]
    } >= {"pdb_entry.struct_ref_seq", "pdb_entry.pdbx_struct_mod_residue"}
    saved = tmp_path / "2v5b.jsonl"
    deck.to_jsonl(saved)
    reopened = type(deck).from_jsonl(saved)
    assert reopened.snapshot_id() == deck.snapshot_id()
    for system, expected in (
        (model, [9, 11, 81, 153]),
        (
            msm.extract(model, element="group", selection=list(range(79, 84))),
            [None, None, 2, None],
        ),
    ):
        options = dict(molecular_system=system, coordinate_source=source)
        points = deck.proteins.site_table(**options).placements()
        assert reopened.proteins.site_table(**options).placements() == points
        assert [row["residue_label"] for row in points] == ["N12", "K14", "H96", "E168"]
        assert [row["group_index"] for row in points] == expected
        assert [row["status"] for row in points] == [
            "placed" if i is not None else "outside_fragment" for i in expected
        ]
        assert all(row["rule"] == chain["segment_rule"] for row in points)
        assert all(
            row["construct_assertion_ids"] and row["card_assertion_ids"]
            for row in points
        )
        groups = [i for i in expected if i is not None]
        assert msm.get(system, element="group", selection=groups, group_name=True) == (
            ["ASN", "LYS", "HIS", "GLU"] if system is model else ["HIS"]
        )
    # The original contains alternate sites at group 84. Exclude any fragment
    # that would require a choice between the retained conformations.
    fragment = msm.extract(model, element="group", selection=list(range(80, 85)))
    rejected = deck.proteins.site_table(
        molecular_system=fragment, coordinate_source=source
    )
    assert not rejected.placements()
    assert rejected.explain()["inputs"][0]["native"]["coordinate_status"] == (
        "unsupported_fragment_alternate_locations"
    )


def test_copy_only_ranges_cannot_place_residues(alternative_assemblies):
    from sabueso.core import molecular_query_native as native

    deck, model, client = alternative_assemblies
    scope = native.NativeScope(model, "all", capture_groups=True)
    bindings, reason = native.captured_coordinate_bindings(
        scope,
        model,
        client.fetch_coordinate_reference("2V5B"),
        (deck.tile(),),
        capture_groups=True,
        include_deposited=True,
    )
    assert reason is None and bindings[0] == {"identifier": None, "label_asym_id": "A"}


def test_one_label_split_between_native_molecules_is_not_a_verified_copy(
    alternative_assemblies, monkeypatch
):
    from sabueso.core import molecular_query_native as native

    deck, model, client = alternative_assemblies
    atom_scope = native._atom_scope

    def split(msm, system):
        atoms = atom_scope(msm, system)
        indices = list(atoms["molecule_index"])
        indices[indices.index(0)] = 1
        return {**atoms, "molecule_index": indices}

    monkeypatch.setattr(native, "_atom_scope", split)
    answer = deck.cards[0].find_in(
        model, structure_ref="pdb:2V5B", rcsb_client=client, output="both"
    )
    assert (answer.status, answer.value) == ("unresolved", [])


@pytest.fixture
def example(monkeypatch):
    msm = pytest.importorskip("molsysmt")

    def forbidden(*args, **kwargs):
        pytest.fail("Card.find_in attempted live access in the archived example.")

    def download(pdb_id, *, output_filename, **options):
        copyfile(ARCHIVE / "coordinates" / f"{pdb_id.lower()}.bcif.gz", output_filename)
        return output_filename

    client = rcsb.FixtureRCSBClient(ARCHIVE)
    monkeypatch.setattr("socket.socket.connect", forbidden)
    monkeypatch.setattr("molsysmt.form.file_bcif_gz.download", download)
    monkeypatch.setattr(rcsb, "OnlineRCSBClient", lambda: client)
    monkeypatch.setattr(
        entity_resolver,
        "OnlineUniProtClient",
        lambda: uniprot.FixtureUniProtClient(DATA),
    )
    return msm, sab.get_card(name="TIM", organism=5693), msm.convert("pdb_id:1TCD")


def test_1sux_deposited_alternates_keep_the_original_molecule_axis(example):
    msm, card, _ = example
    molsys = msm.convert("pdb_id:1SUX")
    locations = msm.get(molsys, element="atom", alternate_location=True)[0]
    assert sorted(len(site["atom_id"]) for site in locations.values()) == [1] + [2] * 13
    assert [
        list(site["location_id"])
        for site in locations.values()
        if len(site["atom_id"]) == 1
    ] == [["B"]]
    options = {"structure_ref": "pdb:1SUX"}
    assert card.find_in(molsys, **options) == [[0], [1]]
    answer = card.find_in(
        molsys, oligomeric_state="homodimer", output="both", **options
    )
    assert (answer.value, answer.status) == ([[0, 1]], "found")
    assert (
        answer.binding["coordinate_rule"]
        == "pdb_captured_alternate_coordinate_correspondence@1"
    )
    (assembly,) = answer.binding["matches"]
    assert assembly["assembly_id"] == "1"
    assert [
        (row["label_asym_id"], row["operator_ids"]) for row in assembly["members"]
    ] == [("A", ["1"]), ("B", ["1"])]
    for group, expected in (([0], ["A"]), ([1], ["B"]), (answer.value[0], ["A", "B"])):
        extracted = msm.extract(molsys, element="molecule", selection=group)
        assert msm.get(extracted, element="chain", chain_id=True) == expected
    assert msm.get(
        molsys, element="group", selection="molecule_index == 9", group_name=True
    ) == ["BTS"]


@pytest.mark.parametrize(
    "change", ["selected", "foreign_id", "duplicate_label", "new_coordinates"]
)
def test_1sux_checks_the_actual_selected_observation(example, change):
    msm, card, _ = example
    molsys = msm.convert("pdb_id:1SUX")
    alt = msm.get(molsys, element="atom", alternate_location=True)[0]
    index, site = next(
        (index, site) for index, site in alt.items() if len(site["atom_id"]) == 2
    )
    chosen = site["atom_id"].index(
        msm.get(molsys, element="atom", selection=[index], atom_id=True)[0]
    )
    other = 1 - chosen
    if change == "selected":
        msm.set(
            molsys,
            element="atom",
            selection=[index],
            atom_id=[site["atom_id"][other]],
            coordinates=site["coordinates"][None, other : other + 1],
        )
    elif change == "foreign_id":
        msm.set(molsys, element="atom", selection=[index], atom_id=["999999"])
    elif change == "duplicate_label":
        labels = molsys.structures.alternate_location[0][index]["location_id"]
        labels[other] = labels[chosen]
    else:
        coordinates = site["coordinates"][
            None, chosen : chosen + 1
        ] + 0.01 * msm.pyunitwizard.unit("angstrom")
        msm.set(molsys, element="atom", selection=[index], coordinates=coordinates)
    result = card.find_in(molsys, structure_ref="pdb:1SUX", output="both")
    if change == "selected":
        assert msm.get(molsys, element="atom", selection=[index], atom_id=True) == [
            site["atom_id"][other]
        ]
        assert result.status == "found" and result.value == [[0], [1]]
        assert card.find_in(
            molsys, structure_ref="pdb:1SUX", oligomeric_state="homodimer"
        ) == [[0, 1]]
    else:
        reasons = {
            "foreign_id": "coordinate_alternate_site_mismatch",
            "duplicate_label": "coordinate_alternate_observation_mismatch",
            "new_coordinates": "coordinate_positions_mismatch",
        }
        assert result.status == "unresolved" and result.value == []
        assert result.coverage[0]["status"] == reasons[change]


@pytest.mark.parametrize("entry, lengths", [("1SUX", [250, 250]), ("1TCD", [248, 249])])
def test_sequence_mode_reads_only_the_loaded_card_and_molsys(
    example, monkeypatch, entry, lengths
):
    msm, card, _ = example
    molsys = msm.convert(str(ARCHIVE / "coordinates" / f"{entry.lower()}.bcif.gz"))
    monkeypatch.setattr(
        rcsb,
        "OnlineRCSBClient",
        lambda: pytest.fail("sequence lookup tried to open RCSB"),
    )
    answer = card.find_in(molsys, match_by="sequence", output="both")
    assert answer.value == [[0], [1]] and answer.status == "compatible"
    sequence = answer.binding["sequence"]
    assert sequence["rule"] == "card_sequence_compatibility@1"
    assert sequence["reference"]["sequence_versions"] == [1]
    for index, (row, length) in enumerate(
        zip(sequence["copies"], lengths, strict=True)
    ):
        assert row["molecule_indices"] == [index]
        assert row["chain_ids"] == ["AB"[index]]
        assert (
            row["matches"],
            row["paired"],
            row["query_length"],
            row["reference_length"],
        ) == (length, length, length, 251)
        assert row["query_coverage"] == 1 and row["reference_coverage"] == length / 251
        assert len(row["placements"]) == length
        assert row["placement_status"] == "unique"
    assert [source.name for source in answer.sources] == ["UniProt"]
    assembly = card.find_in(
        molsys, match_by="sequence", oligomeric_state="homodimer", output="both"
    )
    assert assembly.status == "unresolved" and assembly.value == []
    assert [
        row["molecule_indices"]
        for row in assembly.binding["sequence"]["copies"]
        if row["status"] == "compatible"
    ] == [[0], [1]]


def test_sequence_reports_fragment_variant_and_ambiguous_positions(example):
    from collections import Counter

    msm, card, _ = example
    reference = card.get(canonical_sequence=True)

    def compare(sequence, **options):
        molsys = msm.convert(f"amino_acids_1:{sequence}", to_form="molsysmt.MolSys")
        result = card.find_in(molsys, match_by="sequence", output="both", **options)
        (row,) = result.binding["sequence"]["copies"]
        return result, row

    fragment, row = compare(reference[:20])
    assert fragment.value == [] and fragment.status == "absent"
    assert row["query_identity"] == 1 and row["reference_coverage"] == 20 / 251
    variant = reference[:45] + "A" + reference[46:]
    strict, _ = compare(variant)
    permissive, row = compare(
        variant, sequence_criteria={"min_identity": 0.98, "min_query_coverage": 0.98}
    )
    assert strict.value == [] and permissive.value == [[0]]
    assert row["substitutions"] == 1
    motifs = Counter(
        reference[index : index + 3] for index in range(len(reference) - 2)
    )
    repeat = next(motif for motif, count in motifs.items() if count > 1)
    ambiguous, row = compare(repeat, sequence_criteria={"min_reference_coverage": 0.0})
    assert ambiguous.value == [[0]] and row["placement_status"] == "ambiguous"
    assert row["placements"] == []


def test_auto_keeps_deposited_conflict_separate_from_sequence(example):
    msm, card, _ = example
    molsys = msm.convert("pdb_id:6TIM")
    result = card.find_in(
        molsys,
        match_by="auto",
        structure_ref="pdb:6TIM",
        output="both",
        sequence_criteria={
            "min_identity": 0.5,
            "min_query_coverage": 0.5,
            "min_reference_coverage": 0.5,
        },
    )
    assert (result.status, result.reason, result.value) == (
        "conflicting",
        "deposited_accession_differs",
        [],
    )
    (assignment,) = result.binding["deposited_assignments"]
    assert assignment["identifier"] == "uniprot:P04789"
    assert [copy["molecule_indices"] for copy in assignment["copies"]] == [[0], [1]]
    assert result.binding["sequence"]["status"] == "compatible"
    assert {source.name for source in result.sources} == {"RCSB PDB", "UniProt"}


def test_auto_uses_sequence_on_extraction_and_deposited_evidence_on_assembly(example):
    msm, card, molsys = example
    chain_b = msm.extract(molsys, element="molecule", selection=[1])
    sequence = card.find_in(chain_b, match_by="auto", output="both")
    assert (sequence.value, sequence.status) == ([[0]], "compatible")
    (copy,) = sequence.binding["sequence"]["copies"]
    assert copy["chain_ids"] == ["B"]
    assembly = card.find_in(
        molsys, match_by="auto", oligomeric_state="homodimer", output="both"
    )
    assert (
        assembly.value == [[0, 1]]
        and assembly.binding["matches"][0]["assembly_id"] == "1"
    )


@pytest.fixture
def recorda_calls(tmp_path, monkeypatch):
    recorda = pytest.importorskip("recorda")
    if not hasattr(recorda, "call"):
        pytest.skip("Recorda per-call API required")
    monkeypatch.setenv("RECORDA_JOURNAL_DIR", str(tmp_path / "private"))
    return recorda


@pytest.mark.parametrize("output", ["value", "source", "both"])
def test_find_in_records_deposited_match_without_changing_output(
    example, recorda_calls, output
):
    _, card, system = example
    options = dict(oligomeric_state="homodimer", output=output)
    expected = card.find_in(system, **options)
    native, view = card.find_in(system, return_recorda=True, **options)
    assert native == expected
    operation = view.operations[0]
    assert operation["id"] == view.operation_id
    assert sum(op["name"] == "sabueso.Card.find_in" for op in view.operations) == 1
    result = operation["outputs"]["match"]
    assert operation["name"] == "sabueso.Card.find_in"
    assert result["card_ref"] == card.pinned_ref()
    assert result["status"] == "found" and result["structure_ref"] == "pdb:1TCD"
    assert [attempt["method"] for attempt in result["attempts"]] == ["deposited"]
    (group,) = result["groups"]["items"]
    assert group["molecule_indices"] == {"items": [0, 1], "count": 2}
    assert group["assembly_ref"].startswith(
        "sabueso:tile/pdb_assembly/pdb_assembly:1TCD:1@sha256:"
    )
    (assembly,) = result["assemblies"]["items"]
    assert assembly["assembly_ref"] == group["assembly_ref"]
    assert (
        assembly["status"] == "represented"
        and assembly["source_assertion_ids"]["items"]
    )
    assert result["entry_revision"] and result["coordinate_sha256"]
    assert all(
        source["assertion_id"] and source["capture_ref"]
        for source in result["sources"]["items"]
    )
    assert recorda_calls.inspect(view.journal_path).status == "succeeded"


def test_both_operations_share_the_callers_session_once(
    example, recorda_calls, tmp_path
):
    msm, _, system = example
    chain = msm.extract(system, element="molecule", selection=[1])
    with recorda_calls.session("notebook", path=tmp_path / "shared.jsonl") as session:
        with recorda_calls.call("workflow", return_recorda=True) as workflow:
            card = sab.get_card(name="TIM", organism=5693)
            native, match = card.find_in(chain, match_by="auto", return_recorda=True)
            assert native == [[0]]
        card.find_in(system)
    assert not (tmp_path / "private").exists()
    assert match.session_id == session.id == workflow.record.session_id
    operations = [
        op
        for op in workflow.record.operations
        if op["id"] == workflow.operation_id or op["name"].startswith("sabueso.")
    ]
    assert [op["name"] for op in operations] == [
        "workflow",
        "sabueso.get_card",
        "sabueso.Card.find_in",
    ]
    assert match.operation_id == operations[2]["id"]
    assert match == recorda_calls.inspect_operation(session.path, match.operation_id)
    assert not any(op["name"] == "sabueso.get_card" for op in match.operations)
    assert match.operations[0]["parent_id"] == workflow.operation_id
    assert [
        op["name"]
        for op in session.record.operations
        if op["name"].startswith("sabueso.")
    ] == [
        "sabueso.get_card",
        "sabueso.Card.find_in",
        "sabueso.Card.find_in",
    ]
    result = match.operations[0]["outputs"]["match"]
    assert result["selection_rule"] == "card_sequence_compatibility@1"
    assert [
        (attempt["method"], attempt["status"]) for attempt in result["attempts"]
    ] == [
        ("deposited", "unresolved"),
        ("sequence", "compatible"),
    ]
    assert result["attempts"][1]["sequence_versions"]["items"] == [1]
    assert card.get(canonical_sequence=True) not in match.to_json()
    assert "placements" not in match.to_json()


def test_unresolved_match_succeeds_and_filtered_call_returns_receipt(
    example, recorda_calls, tmp_path
):
    _, card, system = example
    options = dict(match_by="sequence", oligomeric_state="homodimer")
    native, view = card.find_in(system, return_recorda=True, **options)
    result = view.operations[0]["outputs"]["match"]
    assert native == [] and view.status == "succeeded"
    assert result["status"] == "unresolved"
    assert result["reason"] == "assembly_membership_unverified"
    assert result["attempts"][0]["status"] == "compatible"

    filtered = recorda_calls.CapturePolicy(profiles=["other"])
    with recorda_calls.session(
        "filtered", path=tmp_path / "filtered.jsonl", capture_policy=filtered
    ) as session:
        native, excluded = card.find_in(system, return_recorda=True, **options)
    assert native == [] and excluded.status == "excluded_by_policy"
    assert excluded.session_id == session.id and excluded.operation_id is None
    assert excluded.operations == []


def test_find_in_records_the_original_provider_exception(
    example, recorda_calls, tmp_path, monkeypatch
):
    from sabueso.core import card_find_in
    from sabueso.core.errors import ConnectorError

    _, card, system = example
    failure = ConnectorError("Provider execution failed.")

    def fail():
        raise failure

    monkeypatch.setattr(card_find_in.native, "provider", fail)
    with pytest.raises(ConnectorError) as raised:
        card.find_in(system, return_recorda=True)
    assert raised.value is failure
    (path,) = (tmp_path / "private").glob("*.jsonl")
    (operation,) = recorda_calls.inspect(path).operations
    assert operation["status"] == "failed" and operation["outputs"] == {}
    assert any(operation["id"] in note for note in failure.__notes__)


def test_sequence_with_an_alignment_provider_that_cannot_check_uniqueness(
    example, monkeypatch
):
    msm, card, molsys = example
    align = msm.topology.get_sequence_alignment

    def legacy_alignment(molecular_system, reference_molecular_system):
        return align(
            molecular_system, reference_molecular_system=reference_molecular_system
        )

    monkeypatch.setattr(msm.topology, "get_sequence_alignment", legacy_alignment)
    result = card.find_in(molsys, match_by="sequence", output="both")
    assert result.value == [[0], [1]]
    for copy in result.binding["sequence"]["copies"]:
        assert copy["placement_status"] == "uniqueness_unavailable"
        assert copy["placements"] == []


def test_public_card_find_in_and_extract(example):
    msm, card, molsys = example
    pin = card.pinned_ref()
    assert card.find_in(molsys) == [[0], [1]]
    assert card.find_in(molsys, oligomeric_state="homodimer") == [[0, 1]]
    for options, expected_chains in (
        ({}, [["A"], ["B"]]),
        ({"oligomeric_state": "homodimer"}, [["A", "B"]]),
    ):
        groups = card.find_in(molsys, **options)
        for group, chains in zip(groups, expected_chains, strict=True):
            extracted = msm.extract(molsys, element="molecule", selection=group)
            assert msm.get(extracted, n_molecules=True) == len(group)
            assert list(msm.get(extracted, element="chain", chain_id=True)) == chains
    assert card.pinned_ref() == pin


def test_details_cite_copies_and_deposited_membership(example):
    _, card, molsys = example
    detail = card.find_in(molsys, oligomeric_state="HOMODIMER", output="both")
    assert detail.status == "found" and detail.value == [[0, 1]]
    assert detail.binding["entry_revision"] == [1, 4, "2024-05-22"]
    (assembly,) = detail.binding["matches"]
    assert assembly["assembly_id"] == "1"
    assert [
        (row["label_asym_id"], row["operator_ids"], row["molecule_index"])
        for row in assembly["members"]
    ] == [("A", ["1"], 0), ("B", ["1"], 1)]
    assert any(source.locator == ["assemblies", 0] for source in detail.sources)
    assert (
        card.find_in(molsys, oligomeric_state="homodimer", output="source")
        == detail.sources
    )


def test_absence_and_unverified_coordinates_are_distinct(example):
    msm, card, molsys = example
    absent = card.find_in(molsys, oligomeric_state="trimer", output="both")
    assert absent.status == "absent" and absent.value == []
    waters = msm.extract(molsys, element="molecule", selection=[2])
    assert card.find_in(waters, output="both").reason == "no_protein_molecules"
    translated = msm.structure.translate(
        molsys,
        translation=[1, 0, 0] * msm.pyunitwizard.unit("angstrom"),
        in_place=False,
    )
    unknown = card.find_in(translated, output="both")
    assert unknown.status == "unresolved" and unknown.value == []
    assert {
        row["structure_ref"]
        for row in unknown.binding["references"]
        if row["status"] == "coordinate_positions_mismatch"
    } == {"pdb:1TCD"}


class DeclaredAssembly(rcsb.FixtureRCSBClient):
    def __init__(self, rewrite):
        super().__init__(ARCHIVE)
        self.rewrite = rewrite

    def fetch_structure(self, accession):
        entry, time = super().fetch_structure(accession)
        self.rewrite(entry["assemblies"])
        return entry, time


@pytest.mark.parametrize("match_by", ["deposited", "auto"])
def test_required_symmetry_copy_never_becomes_a_deposited_index(example, match_by):
    _, card, molsys = example

    def rewrite(rows):
        assembly = rows[0]
        first = assembly["pdbx_struct_assembly_gen"][0]
        first["asym_id_list"] = ["A"]
        assembly["pdbx_struct_assembly_gen"].append(
            {**first, "ordinal": 2, "oper_expression": "2"}
        )
        assembly["pdbx_struct_oper_list"].append(
            {
                "id": "2",
                "type": "crystal symmetry operation",
                "symmetry_operation": "x+1,y,z",
            }
        )

    result = card.find_in(
        molsys,
        oligomeric_state="homodimer",
        output="both",
        match_by=match_by,
        structure_ref="pdb:1TCD",
        rcsb_client=DeclaredAssembly(rewrite),
    )
    assert result.status == "requires_generation" and result.value == []
    (declaration,) = result.binding["assemblies"]
    direct, generated = declaration["members"]
    assert direct["molecule_index"] == 0
    assert generated["label_asym_id"] == "A"
    assert generated["operator_ids"] == ["2"] and generated["molecule_index"] is None
    assert any(source.locator == ["assemblies", 0] for source in result.sources)


@pytest.mark.parametrize("defect", ["duplicate_id", "conflicting_composition"])
def test_competing_assembly_declarations_are_reported(example, defect):
    _, card, molsys = example

    def rewrite(rows):
        if defect == "duplicate_id":
            rows.append(deepcopy(rows[0]))
        else:
            rows[0]["rcsb_struct_symmetry"][0]["oligomeric_state"] = "Hetero 2-mer"

    result = card.find_in(
        molsys,
        oligomeric_state="homodimer",
        output="both",
        structure_ref="pdb:1TCD",
        rcsb_client=DeclaredAssembly(rewrite),
    )
    assert result.status == "conflicting" and result.value == []


@pytest.mark.parametrize(
    "options", [{"oligomeric_state": "dimeric??"}, {"output": "raw"}, {"limit": False}]
)
def test_unsupported_options_raise_even_when_digestion_is_skipped(example, options):
    _, card, molsys = example
    for skip in (False, True):
        with pytest.raises(ArgumentError):
            card.find_in(molsys, skip_digestion=skip, **options)
