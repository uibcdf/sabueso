"""Original deposited records, exact Card axes and local coordinate verification."""

import json
from collections import Counter
from copy import deepcopy
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.construct_segments import Unsupported, compare
from sabueso.core.errors import ArgumentError, ConnectorError
from sabueso.tools.db import mmdb, rcsb, refseq, uniprot

ROOT = Path("temp_data")
DATA = ROOT / "refseq_context"
PDB = ROOT / "rcsb_structural_context"
BCIF = PDB / "coordinates/1tcd.bcif.gz"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def blocked(*args, **kwargs):
        pytest.fail("Local construct inspection attempted a remote read")

    monkeypatch.setattr("socket.socket.connect", blocked)
    monkeypatch.setattr(rcsb.FixtureRCSBClient, "fetch_coordinate_reference", blocked)


@pytest.fixture(scope="module")
def xp():
    card = sab.get_card(
        "refseq:XP_628120.1", refseq_client=refseq.FixtureRefSeqClient(DATA)
    )
    refs = card.refseq_structure_references(
        mmdb_client=mmdb.FixtureMMDBClient(DATA),
        uniprot_client=uniprot.FixtureUniProtClient(DATA / "uniprot"),
    )
    entry = sab.get_tile("3KRS", rcsb_client=rcsb.FixtureRCSBClient(DATA))
    return card, entry, refs


def _uniprot(code="1TCD", accession="P52270"):
    card = sab.create_protein_card(
        accession, data_dir=ROOT if accession == "P52270" else PDB / "uniprot"
    )
    tile = sab.get_tile(code, rcsb_client=rcsb.FixtureRCSBClient(PDB))
    return card, tile


def _variant(tile, change):
    from sabueso.tools.db._rcsb_entry import EntryResult
    from sabueso.tools.tile import pdb_tile

    graph, header = tile.source_entry().sources
    change(header["record"]["categories"])
    return pdb_tile(EntryResult(graph, header, None, scope="deposited"))


def test_refseq_copy_link_support_and_reopening_without_protein_promotion(xp, tmp_path):
    card, tile, refs = xp
    pins = card.pinned_ref(), tile.pinned_ref()
    report = card.compare_constructs(tile, structure_references=refs)
    assert report["rule"] == "deposited_construct_correspondence@1"
    assert (report["card_ref"], report["entry_ref"]) == pins
    assert report["reference"]["subject_ref"] == "refseq:XP_628120.1"
    assert report["reference"]["sequence_version"] == 1
    assert report["entry_revision"] == [1, 3, "2023-09-06"]
    assert report["link"]["entry"]["mmdb_id"] == "78490"
    assert (
        report["link"]["source_assertions"] == refs["experimental"]["source_assertions"]
    )
    assert report["coordinates"]["status"] == "not_queried"
    assert report["construct_differences"] == tile.construct_differences()
    sources = {
        f["id"]
        for f in report["source_assertions"]
        + report["construct_differences"]["sources"]
    }
    assert [r["label_asym_id"] for r in report["chains"]] == ["A", "B"]
    for chain in report["chains"]:
        assert chain["status"] == "verified"
        assert chain["organism"]["matched_locus"] == "cgd1_3040"
        assert chain["organism"]["taxon_id"] == "353152"
        assert chain["deposited_reference"]["accession"] == "Q5CSE7"
        assert chain["segments"] == [{"construct": [22, 271], "reference": [1, 250]}]
        assert chain["expression_tag_ranges"] == [[1, 21]]
        assert chain["scheme"]["unobserved_reference_ranges"] == [[1, 1]]
        assert chain["deleted_reference_ranges"] == []
        assert chain["coordinates"] == {"status": "not_queried"}
        assert (
            chain["source_assertion_ids"]
            and set(chain["source_assertion_ids"]) <= sources
        )
    (assembly,) = report["assemblies"]
    assert assembly["target_copies"] == {"status": "acquired", "value": 2}
    assert assembly["representation"] == "deposited"
    assert len(assembly["occurrences"]) == 18
    assert [r["chain_index"] for r in assembly["occurrences"][:2]] == [0, 1]
    assert Counter(
        r["member"]["component_id"] for r in assembly["ligands"]["value"]
    ) == {"NA": 2, "UNX": 12}
    assert card.get(uniprot_accession=True) is None
    assert pins == (card.pinned_ref(), tile.pinned_ref())
    store = sab.KnowledgeStore(tmp_path / "captures.sqlite")
    other = store.load(store.save(card))
    other_tile = store.load_tile(store.save_tile(tile))
    assert (
        other.compare_constructs(
            other_tile, structure_references=json.loads(json.dumps(refs))
        )
        == report
    )


@pytest.mark.parametrize(
    "change",
    ["card", "version", "link", "uid", "assertion", "query", "summary", "wrong_entry"],
)
def test_report_and_both_link_statements_must_bind_to_the_exact_card(xp, change):
    card, tile, refs = xp
    report = deepcopy(refs)
    exp = report["experimental"]
    first, last = exp["source_assertions"]
    if change == "card":
        report["card_ref"] += "X"
    elif change == "version":
        report["accession"] = "XP_628120.2"
    elif change == "link":
        first["asserted_value"]["ids"] = ["XP_628120.2"]
    elif change == "uid":
        exp["entries"][0]["mmdb_id"] = "7"
    elif change == "assertion":
        exp["entries"][0]["source_assertion_ids"].reverse()
    elif change == "query":
        first["source_metadata"]["query"]["accession"] = "XP_628120.2"
    elif change == "summary":
        last["asserted_value"] = "4FF7"
    else:
        tile = _uniprot()[1]
    with pytest.raises(ArgumentError):
        card.compare_constructs(tile, structure_references=report)


@pytest.mark.parametrize(
    "key,value,reason",
    [
        ("pdbx_gene_src_ncbi_taxonomy_id", "1", "taxon_mismatch"),
        ("pdbx_gene_src_gene", "other_cgd1_3040", "locus_mismatch"),
        ("pdbx_gene_src_gene", None, "taxon_or_locus_missing"),
    ],
)
def test_mmdb_and_sequence_alone_are_insufficient(xp, key, value, reason):
    card, tile, refs = xp
    variant = _variant(tile, lambda cat: cat["entity_src_gen"][0].update({key: value}))
    report = card.compare_constructs(variant, structure_references=refs)
    assert all(
        chain["reason"] == reason and "segments" not in chain
        for chain in report["chains"]
    )
    assert report["assemblies"][0]["target_copies"]["status"] == "incomplete"


def test_inventory_and_chain_ambiguity_do_not_create_copies(xp, monkeypatch):
    card, tile, refs = xp

    def unavailable(*args):
        raise ConnectorError("Unavailable header")

    monkeypatch.setattr(rcsb.FixtureRCSBClient, "fetch_entry_header", unavailable)
    partial = sab.get_tile("3KRS", rcsb_client=rcsb.FixtureRCSBClient(DATA))
    answer = card.compare_constructs(partial, structure_references=refs)
    assert answer["inventory_status"] == "partial"
    assert answer["assemblies"][0]["target_copies"]["status"] == "incomplete"
    assert all("segments" not in ch for ch in answer["chains"])
    duplicate = _variant(
        tile,
        lambda cat: cat["struct_ref_seq"].append(
            dict(cat["struct_ref_seq"][0], align_id="3")
        ),
    )
    first, second = card.compare_constructs(duplicate, structure_references=refs)[
        "chains"
    ]
    assert first["status"] == "ambiguous" and second["status"] == "verified"


def test_stale_revision_rejected_even_when_source_ids_are_unchanged(xp):
    card, tile, refs = xp
    bad = _variant(
        tile,
        lambda cat: cat["pdbx_audit_revision_history"][-1].update(minor_revision="4"),
    )
    with pytest.raises(ArgumentError):
        card.compare_constructs(bad, structure_references=refs)


def test_explicit_scopes_and_operator_bound(xp):
    card, tile, refs = xp
    for options in (
        {},
        {"structure_references": {}},
        {"structure_references": "MMDB"},
        {"structure_references": refs, "coordinate_source": BCIF},
        {"structure_references": refs, "operation_budget": 1},
    ):
        with pytest.raises(ArgumentError):
            card.compare_constructs(tile, **options)
    with pytest.raises(ArgumentError):
        card.compare_constructs(None, structure_references=refs, skip_digestion=True)
    with pytest.raises(ArgumentError):
        _uniprot()[0].compare_constructs(tile)


def test_deposited_and_generated_occurrences_share_a_chain_without_copying_coordinates():
    card, tile = _uniprot("3QST", "A2FT29")
    report = card.compare_constructs(tile)
    (assembly,) = report["assemblies"]
    assert assembly["representation"] == "requires_generation"
    assert [
        (row["chain_index"], row["operator_ids"])
        for row in assembly["occurrences"]
        if row["chain_index"] is not None
    ] == [(0, ["1"]), (0, ["2"])]
    assert report["chains"][0]["coordinates"]["status"] == "not_queried"


def test_declarations_are_not_filled_by_sequence_similarity():
    card, tile = _uniprot("1MSS", "P04789")
    report = card.compare_constructs(tile)
    assert report["construct_differences"] == tile.construct_differences()
    assert all(
        row["canonical_position"] is None
        for row in report["construct_differences"]["items"]
    )
    for row in report["chains"]:
        assert row["reason"] == "unexplained_length_difference"
        assert "segments" not in row


@pytest.mark.parametrize(
    "problem", ["version", "letters", "repeated", "foreign", "partial_scheme"]
)
def test_disagreement_prevents_unsupported_projection(problem):
    card, tile = _uniprot()

    def change(cat):
        ref = cat["struct_ref"][0]
        if problem == "version":
            ref["pdbx_db_sequence_version"] = "999"
        elif problem == "letters":
            ref["pdbx_seq_one_letter_code"] = "X" + ref["pdbx_seq_one_letter_code"][1:]
        elif problem == "repeated":
            cat["struct_ref"].append(dict(ref, id="2"))
        elif problem == "foreign":
            ref["pdbx_db_accession"] = "P69905"
        else:
            cat["pdbx_poly_seq_scheme"].pop(0)

    first, second = card.compare_constructs(_variant(tile, change))["chains"]
    if problem == "partial_scheme":
        assert first["status"] == second["status"] == "verified"
        assert first["scheme"]["status"] == "unresolved"
        assert second["scheme"]["status"] == "acquired"
    else:
        assert (
            first["status"]
            == second["status"]
            == ("ambiguous" if problem == "repeated" else "conflicting")
        )
        assert "segments" not in first and "segments" not in second


def _span(ident, q1, q2, r1, r2):
    return {
        "align_id": ident,
        "seq_align_beg": str(q1),
        "seq_align_end": str(q2),
        "db_align_beg": str(r1),
        "db_align_end": str(r2),
    }


def test_explicit_deletion_insertion_tag_and_substitution_on_distinct_axes():
    span = _span("1", 2, 6, 1, 5)
    events = [
        {"align_id": "1", "details": "expression tag", "seq_num": "1", "mon_id": "MET"},
        {
            "align_id": "1",
            "details": "deletion",
            "pdbx_seq_db_seq_num": "2",
            "db_mon_id": "CYS",
        },
        {"align_id": "1", "details": "insertion", "seq_num": "4", "mon_id": "SER"},
        {
            "align_id": "1",
            "details": "conflict",
            "seq_num": "5",
            "mon_id": "GLY",
            "pdbx_seq_db_seq_num": "4",
            "db_mon_id": "GLU",
        },
    ]
    result, positions = compare("MADSGF", "ACDEF", [span], events)
    assert positions == {2: 1, 3: 3, 5: 4, 6: 5}
    assert result["segments"] == [
        {"construct": [2, 2], "reference": [1, 1]},
        {"construct": [3, 3], "reference": [3, 3]},
        {"construct": [5, 6], "reference": [4, 5]},
    ]
    assert result["deleted_reference_ranges"] == [[2, 2]]
    assert result["inserted_construct_ranges"] == [[1, 1], [4, 4]]
    assert result["expression_tag_ranges"] == [[1, 1]]
    assert result["substitutions"] == [
        {
            "construct_position": 5,
            "reference_position": 4,
            "construct_residue": "G",
            "reference_residue": "E",
        }
    ]
    from sabueso.core.molecular_query_native import place

    item = {"positions": [2, 3, 4], "reference": "uniprot:example"}
    coord = {
        "identifier": item["reference"],
        "groups": {4: (9, 0)},
        "rule": "test@1",
        "construct": {
            **result,
            "rule": "deposited_construct_correspondence@1",
            "unobserved_reference_ranges": [[3, 3]],
        },
    }
    place(item, {"coordinate": coord}, 0, None)
    deleted, missing, placed = item["placements"]
    assert deleted["reason"] == "deleted_from_construct"
    assert "construct_position" not in deleted and deleted["group_index"] is None
    assert (
        missing["reason"] == "unobserved_in_copy" and missing["construct_position"] == 3
    )
    assert placed["construct_position"] == 5 and placed["group_index"] == 9
    for bad in (
        events[:-1],
        events + [events[1]],
        events[:1] + events[2:],
        events[:1] + [dict(events[1], db_mon_id="ALA")] + events[2:],
    ):
        with pytest.raises(Unsupported):
            compare("MADSGF", "ACDEF", [span], bad)


def test_disjoint_repeated_letters_do_not_bridge_unreported_reference_positions():
    spans = [_span("2", 3, 4, 5, 6), _span("1", 1, 2, 1, 2)]
    result, positions = compare("ACAC", "ACACAC", spans, [])
    assert positions == {1: 1, 2: 2, 3: 5, 4: 6}
    assert result["deleted_reference_ranges"] == []
    assert result["unmapped_reference_ranges"] == [[3, 4]]
    with pytest.raises(Unsupported, match="overlapping"):
        compare("ACAC", "ACACAC", spans + [spans[0]], [])


def test_real_native_group_mapping_and_wrong_coordinates_leave_declarations_intact():
    msm = pytest.importorskip("molsysmt")
    card, tile = _uniprot()
    system = msm.convert(str(BCIF), get_missing_bonds=False)
    options = dict(molecular_system=system, coordinate_source=BCIF)
    report = card.compare_constructs(tile, **options)
    assert report["coordinates"]["status"] == "verified"
    assert report["reference"]["subject_ref"] == "uniprot:P52270"
    first, second = report["chains"]
    assert first["segments"] == [{"construct": [1, 249], "reference": [3, 251]}]
    assert first["unmapped_reference_ranges"] == [[1, 2]]
    assert first["deleted_reference_ranges"] == []
    assert first["coordinates"]["unobserved_reference_ranges"] == [[3, 3]]
    assert first["coordinates"]["groups"][0]["reference_position"] == 4
    assert second["coordinates"]["groups"][0]["reference_position"] == 3
    assert len(first["coordinates"]["groups"]) == 248
    assert len(second["coordinates"]["groups"]) == 249

    def change_header(categories):
        categories["struct_ref_seq"][0]["db_align_beg"] = "4"

    changed_tile = _variant(tile, change_header)
    query = sab.query(cards=[card], tiles=[changed_tile], **options)
    first_answer = query.proteins.annotated_binding_sites(output="both")[0]
    placement = first_answer.value[0]["placements"][0]
    assert placement["status"] == "unmapped"
    assert placement["reason"] == "coordinate_declaration_mismatch"
    assert placement["group_index"] is None
    xyz = msm.get(system, element="atom", selection=[0], coordinates=True)
    msm.set(
        system,
        element="atom",
        selection=[0],
        coordinates=xyz + 0.01 * msm.pyunitwizard.unit("angstrom"),
    )
    changed = card.compare_constructs(tile, **options)
    stale = sab.query(cards=[card], tiles=[tile], **options)
    first_answer = stale.proteins.annotated_binding_sites(output="both")[0]
    assert first_answer.binding["coordinate_status"] == "coordinate_positions_mismatch"
    assert first_answer.value is None
    assert changed["coordinates"]["status"] == "conflicting"
    assert changed["coordinates"]["reason"] == "coordinate_positions_mismatch"
    assert all("groups" not in row["coordinates"] for row in changed["chains"])
    assert changed["chains"][0]["segments"] == first["segments"]


def test_distinct_entity_with_same_sequence_is_not_a_target_copy():
    from sabueso.tools.db._rcsb_entry import EntryResult
    from sabueso.tools.tile import pdb_tile

    card, tile = _uniprot()
    graph, header = tile.source_entry().sources
    record = graph["record"]
    other = deepcopy(record["polymer_entities"][0])
    other["rcsb_id"] = "1TCD_3"
    other["rcsb_polymer_entity_container_identifiers"].update(
        entity_id="3", auth_asym_ids=["Z"], uniprot_ids=["P69905"]
    )
    other["rcsb_polymer_entity_align"][0]["reference_database_accession"] = "P69905"
    other["polymer_entity_instances"] = []
    record["polymer_entities"].append(other)
    record["assemblies"][0]["pdbx_struct_assembly_gen"][0]["asym_id_list"].append("Z")
    cat = header["record"]["categories"]
    cat["entity"].append(dict(cat["entity"][0], id="3"))
    cat["struct_asym"].append({"id": "Z", "entity_id": "3"})
    cat["entity_poly"].append(
        dict(cat["entity_poly"][0], entity_id="3", pdbx_strand_id="Z")
    )
    cat["pdbx_poly_seq_scheme"].append(
        dict(
            cat["pdbx_poly_seq_scheme"][0],
            entity_id="3",
            asym_id="Z",
            pdb_strand_id="Z",
        )
    )
    cat["struct_ref"].append(
        dict(cat["struct_ref"][0], id="2", entity_id="3", pdbx_db_accession="P69905")
    )
    mixed = pdb_tile(EntryResult(graph, header, None, scope="deposited"))
    report = card.compare_constructs(mixed)
    assert report["chains"][-1]["status"] == "not_target"
    assert report["assemblies"][0]["target_copies"] == {
        "status": "acquired",
        "value": 2,
    }
    assert report["assemblies"][0]["occurrences"][-1]["chain_index"] == 2


def test_reference_context_cannot_be_rebound_to_another_capture(xp):
    _, tile, _ = xp
    card = sab.get_card(
        "XP_628120.1",
        pdb_entry=tile,
        refseq_client=refseq.FixtureRefSeqClient(DATA),
        uniprot_client=uniprot.FixtureUniProtClient(DATA / "uniprot"),
    )
    refs = card.refseq_structure_references(
        mmdb_client=mmdb.FixtureMMDBClient(DATA),
        uniprot_client=uniprot.FixtureUniProtClient(DATA / "uniprot"),
    )
    assert (
        card.compare_constructs(tile, structure_references=refs)["status"] == "verified"
    )
    later = sab.get_tile(
        "3KRS", rcsb_client=rcsb.FixtureRCSBClient(DATA, retrieved_at="2026-12-14")
    )
    assert tile.revision == later.revision and tile.pinned_ref() != later.pinned_ref()
    with pytest.raises(ArgumentError):
        card.compare_constructs(later, structure_references=refs)


def test_partial_reference_requires_a_declared_axis_per_copy():
    card, tile = _uniprot("1MO0", "Q10657")
    report = card.compare_constructs(tile)
    assert report["reference"]["length"] == 247
    assert report["reference"]["sequence_version"] == 2
    assert report["status"] == "verified"
    assert [c["label_asym_id"] for c in report["chains"]] == ["A", "B"]
    claims = {
        a["id"]: a
        for a in report["source_assertions"]
        + report["construct_differences"]["sources"]
    }
    for chain in report["chains"]:
        assert chain["reference_interval"] == {
            "rule": "deposited_reference_interval@1",
            "scope": "partial",
            "start": 2,
            "end": 247,
            "length": 246,
            "sha256": "18a1799f002f2f1fad34261786b293fb3a0363fd051793e9a5ac60e73f5290a0",
        }
        assert chain["basis"] == "uniprot_accession_and_reference_interval"
        assert chain["segments"] == [{"construct": [22, 267], "reference": [2, 247]}]
        assert chain["graph_alignment_status"] == "same_spans"
        assert chain["expression_tag_ranges"] == [[1, 21]]
        assert chain["terminal_insertion_ranges"] == [[268, 275]]
        assert chain["inserted_construct_ranges"] == [[1, 21], [268, 275]]
        assert chain["unmapped_reference_ranges"] == [[1, 1]]
        assert chain["deleted_reference_ranges"] == []
        assert chain["coordinates"] == {"status": "not_queried"}
        assert {"pdb_entry.struct_ref", "pdb_entry.struct_ref_seq"} <= {
            claims[key]["field_path"] for key in chain["source_assertion_ids"]
        }
    assert report["construct_differences"] == tile.construct_differences()


@pytest.mark.parametrize(
    "key,value,status,reason",
    [
        ("pdbx_align_begin", None, "unresolved", "unsupported_reference_start"),
        ("pdbx_align_begin", "3", "conflicting", "reference_interval_out_of_bounds"),
        ("pdbx_align_begin", "1", "conflicting", "reference_interval_disagrees"),
        ("pdbx_db_sequence_version", "1", "conflicting", "reference_version_mismatch"),
        ("pdbx_seq_one_letter_code", "A", "conflicting", "reference_sequence_mismatch"),
        (
            "pdbx_seq_one_letter_code",
            "X",
            "unresolved",
            "unsupported_reference_letters",
        ),
    ],
)
def test_partial_reference_does_not_search_for_offsets(key, value, status, reason):
    card, tile = _uniprot("1MO0", "Q10657")

    def change(cat):
        ref = cat["struct_ref"][0]
        if key == "pdbx_seq_one_letter_code":
            ref[key] = value + "".join(ref[key].split())[1:]
        elif value is None:
            del ref[key]
        else:
            ref[key] = value

    for chain in card.compare_constructs(_variant(tile, change))["chains"]:
        assert (chain["status"], chain["reason"]) == (status, reason)
        assert "segments" not in chain


def test_partial_reference_boundary_cannot_be_borrowed_from_the_other_copy():
    card, tile = _uniprot("1MO0", "Q10657")

    def change(cat):
        cat["struct_ref_seq"][0]["db_align_end"] = "246"

    report = card.compare_constructs(_variant(tile, change))
    first, second = report["chains"]
    assert report["status"] == "partial"
    assert first["reason"] == "reference_interval_disagrees"
    assert "segments" not in first
    assert second["status"] == "verified"


@pytest.mark.parametrize(
    "regions,reason",
    [
        ([], "missing_partial_graph_alignment"),
        (
            [dict(entity_beg_seq_id=21, ref_beg_seq_id=2, length=246)],
            "partial_graph_alignment_disagrees",
        ),
    ],
)
def test_partial_reference_needs_independent_span_support(regions, reason):
    from sabueso.tools.db._rcsb_entry import EntryResult
    from sabueso.tools.tile import pdb_tile

    card, tile = _uniprot("1MO0", "Q10657")
    graph, header = tile.source_entry().sources
    entity = graph["record"]["polymer_entities"][0]
    entity["rcsb_polymer_entity_align"][0]["aligned_regions"] = regions
    changed = pdb_tile(EntryResult(graph, header, None, scope="deposited"))
    for chain in card.compare_constructs(changed)["chains"]:
        assert chain["reason"] == reason
        assert "segments" not in chain


def test_terminal_insertions_never_bridge_unreported_gaps():
    spans = [_span("1", 1, 2, 1, 2), _span("2", 4, 5, 3, 4)]
    event = {"align_id": "1", "details": "insertion", "seq_num": "3", "mon_id": "MET"}
    with pytest.raises(Unsupported, match="difference_outside_span"):
        compare("ACMAC", "ACAC", spans, [event])


def test_real_partial_reference_projects_binding_and_active_sites_by_native_copy():
    msm = pytest.importorskip("molsysmt")
    path = PDB / "coordinates/1mo0.bcif.gz"
    system = msm.convert(str(path), get_missing_bonds=False)
    options = dict(molecular_system=system, coordinate_source=path)

    class CapturedEntry(rcsb.FixtureRCSBClient):
        def fetch_coordinate_reference(self, pdb_id):
            assert pdb_id.upper() == "1MO0"
            return path.read_bytes()

    deck = sab.get_deck(
        "pdb_id:1MO0",
        rcsb_client=CapturedEntry(PDB),
        uniprot_client=uniprot.FixtureUniProtClient(PDB / "uniprot"),
    )
    card = next(c for c in deck.cards if c.id == "sabueso:protein:uniprot:Q10657")
    report = card.compare_constructs(deck.tile(), **options)
    assert report["coordinates"]["status"] == "verified"
    first, second = [c["coordinates"] for c in report["chains"]]
    for start, row in [(2, first), (3, second)]:
        assert row["status"] == "verified"
        assert [
            g["reference_position"]
            for g in row["groups"]
            if g["reference_position"] is not None
        ] == list(range(start, 248))
    assert first["unobserved_reference_ranges"] == []
    assert second["unobserved_reference_ranges"] == [[2, 2]]
    assert [
        g["group_index"] for g in first["groups"] if g["reference_position"] is None
    ] == [*range(9), 255, 256]
    query = deck.query(selection='molecule_type == "protein"', **options)
    readings = query.get(
        annotated_binding_sites=True, annotated_active_sites=True, output="both"
    )
    for field, positions, groups in [
        ("annotated_binding_sites", [10, 12], [[17, 19], [264, 266]]),
        ("annotated_active_sites", [94, 164], [[101, 171], [348, 418]]),
    ]:
        for index, (answer, expected) in enumerate(
            zip(readings[field], groups, strict=True)
        ):
            proof = answer.binding["coordinate"]["construct"]
            assert (
                proof["reference_interval"]
                == report["chains"][index]["reference_interval"]
            )
            assert proof["expression_tag_ranges"] == [[1, 21]]
            assert proof["terminal_insertion_ranges"] == [[268, 275]]
            rows = [s["placements"][0] for s in answer.value]
            assert all(
                r["status"] == "placed" and r["chain_index"] == index for r in rows
            )
            assert [r["group_index"] for r in rows] == expected
            assert [r["reference_position"] for r in rows] == positions
            assert [r["construct_position"] for r in rows] == [
                p + 20 for p in positions
            ]

    # Synthetic annotations exercise both kinds of missing placement on
    # the original coordinate axes without changing the deposited sequence.
    record = json.loads((PDB / "uniprot/Q10657.json").read_text())
    for position in (1, 2):
        point = {"value": position, "modifier": "EXACT"}
        record["features"].append(
            {
                "type": "Active site",
                "description": "Synthetic boundary probe",
                "location": {"start": point, "end": point},
            }
        )
    probe = sab.create_protein_card_from_json(record, retrieved_at="2026-12-15")
    native = sab.query(cards=[probe], tiles=[deck.tile()], **options)
    left, right = [
        {site["positions"][0]: site["placements"][0] for site in sites}
        for sites in native.proteins.annotated_active_sites()
    ]
    for copy in (left, right):
        assert copy[1]["reason"] == "outside_declared_mapping"
        assert copy[1]["group_index"] is None and "construct_position" not in copy[1]
        assert copy[2]["construct_position"] == 22
    assert left[2]["group_index"] == 9
    assert right[2]["group_index"] is None
    assert right[2]["reason"] == "unobserved_in_copy"

    def change(cat):
        cat["struct_ref_seq"][0]["db_align_end"] = "246"

    mismatch = card.compare_constructs(_variant(deck.tile(), change), **options)
    assert mismatch["coordinates"]["reason"] == "coordinate_declaration_mismatch"
    assert all("groups" not in c["coordinates"] for c in mismatch["chains"])


def test_full_reference_with_tags_and_unobserved_residues_on_5zfx():
    msm = pytest.importorskip("molsysmt")
    path = PDB / "coordinates/5zfx.bcif.gz"
    card, tile = _uniprot("5ZFX", "A0A074Z863")
    report = card.compare_constructs(
        tile,
        molecular_system=msm.convert(str(path), get_missing_bonds=False),
        coordinate_source=path,
    )
    assert report["status"] == report["coordinates"]["status"] == "verified"
    assert [c["label_asym_id"] for c in report["chains"]] == list("ABCD")
    for chain, count in zip(report["chains"], [244, 248, 243, 243], strict=True):
        assert chain["reference_interval"]["scope"] == "full"
        assert chain["basis"] == "uniprot_accession_and_full_reference"
        assert chain["segments"] == [{"construct": [21, 272], "reference": [1, 252]}]
        assert chain["expression_tag_ranges"] == [[1, 20]]
        assert chain["coordinates"]["status"] == "verified"
        assert len(chain["coordinates"]["groups"]) == count
