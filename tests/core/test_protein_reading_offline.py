"""Two original protein axes with an optional, caller-declared comparison."""

import socket
from pathlib import Path

import pytest

import sabueso as sab
from examples.user_journeys.tim_comparison import comparison_inputs
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.tools.db import chembl, pdb_ccd, rcsb, unichem

DATA = Path("temp_data")


@pytest.fixture(autouse=True, scope="module")
def offline():
    with pytest.MonkeyPatch.context() as m:
        m.setattr(socket.socket, "connect", lambda *_: pytest.fail("network"))
        yield


@pytest.fixture(scope="module")
def inputs(offline):
    query = sab.KnowledgeQuery(
        "P52270",
        "P60174",
        aspects=["ligand_sites", "bioactivities", "sequence_features"],
        constraints={"bioactivity_sources": ["ChEMBL", "BindingDB"]},
    )
    tc, human = comparison_inputs(DATA)
    ligands = sab.ligand_deck(
        tc,
        ligand_refs=["pdb.ligand:BTS", "chembl:CHEMBL1161789", "bindingdb:50597989"],
        chembl_client=chembl.FixtureChEMBLClient(DATA),
        ccd_client=pdb_ccd.FixtureCCDClient(DATA),
        unichem_client=unichem.FixtureUniChemClient(DATA),
    )
    tile = sab.get_tile(
        "1TCD", rcsb_client=rcsb.FixtureRCSBClient(DATA / "rcsb_structural_context")
    )
    return query, tc, human, ligands, tile


def test_pin_every_role_under_one_name_and_reopen_original_citations(inputs, tmp_path):
    query, tc, human, ligands, tile = inputs
    flags = dict(
        reported_sites=True,
        ligand_profiles=True,
        site_mutations=True,
        enzyme_activity=True,
        oligomeric_state=True,
    )
    reading = query.capture(
        tc, human, ligand_deck=ligands, related_tiles=(tile, tile), **flags
    )
    pair = reading.comparison
    assert pair["position_pairs"] is None
    assert pair["card_diff"]["residue_map"]["basis"] == "not_supplied"
    assert [r["items"] for r in pair["properties"]["reported_sites"].values()] == [
        21,
        14,
    ]
    assert all(
        r["states"] == ["homodimer"]
        for r in pair["properties"]["oligomeric_state"].values()
    )
    assert pair["rule"] == "protein_property_comparison@2"
    assert pair["ligands"]["profiles"] and pair["ligands"]["unresolved"]["subject"]
    anchor = ligands.cards[0].id.removeprefix("sabueso:small_molecule:")
    (form,) = [p for p in pair["ligands"]["profiles"] if p["anchor"] == anchor]
    (ic50,) = [r for r in form["endpoints"] if r["endpoint"] == "IC50"]
    assert len(ic50["subject"]) == 2 and ic50["scope"] == "subject_only"
    assert not ic50["comparator"]
    saved = reading.answers
    for role in ("subject", "comparator"):
        indices = [i for item in pair["ligands"]["profiles"] for i in item[role]]
        indices.extend(pair["ligands"]["unresolved"][role])
        assert sorted(indices) == list(
            range(len(saved[role]["ligand_profiles"]["value"]))
        )
    store = sab.KnowledgeStore(tmp_path / "reading.sqlite")
    pin = reading.save(store, "tim")
    assert reading.save(store, "tim") == pin
    single = sab.KnowledgeQuery("P52270", aspects=["identity"]).capture(
        tc, canonical_sequence=True
    )
    assert single.save(store, "tim") != pin
    assert store.load_reading("tim").comparison is None
    again = sab.KnowledgeStore(tmp_path / "reading.sqlite").load_reading(pin)
    assert again.packet.to_dict() == reading.packet.to_dict()
    assert (
        again.packet.attribution is None
        and again.attribution == reading.packet.attribution
    )
    assert again.acquisitions == reading.acquisitions
    assert again.answers == saved and again.comparison == pair
    assert again.summary() == reading.summary() and repr(again) == repr(reading)
    assert list(again.summary()["roles"]) == ["subject", "comparator"]
    scope = again.summary()
    assert scope["packet_query"] == query.to_dict()
    missing = scope["missing_inputs"]
    assert missing["assays"] == []
    assert missing["at_positions('active')"] == ["canonical_sequence"]
    assert missing["assay_constructs"] == ["canonical_sequence"]
    assert missing["paired_positions"] == ["canonical_sequence", "residue_map"]
    missing["assays"].append("changed")
    assert again.summary()["missing_inputs"]["assays"] == []

    details = again.summary()["properties"]
    assert details["subject"]["ligand_profiles"]["anchored_profiles"] == 1
    assert details["comparator"]["ligand_profiles"]["anchored_profiles"] == 0
    assert "1 of 280 with an exact key" in again._repr_html_()
    assert again.ligand_deck.snapshot_id() == ligands.snapshot_id()
    assert [item.pinned_ref() for item in again.tiles] == [tile.pinned_ref()] * 2
    assert store.load_tile(tile.pinned_ref()).pinned_ref() == tile.pinned_ref()
    assert again.proteins["subject"].pinned_ref() == tc.pinned_ref()
    answer = saved["subject"]["reported_sites"]
    claim = answer["value"][0]["source_assertion_ids"][0]
    assert again.packet.item("subject", claim, store)["id"] == claim
    saved["subject"]["reported_sites"]["value"].clear()
    assert again.answers["subject"]["reported_sites"]["value"]


def test_paired_positions_only_follow_a_declared_map(inputs):
    query, tc, human, ligands, tile = inputs
    # Deliberately arbitrary control. Preserve the correspondence without inferring it.
    pairing = query.capture(
        tc, human, reported_sites=True, residue_map={96: 95}
    ).comparison
    assert not pairing["card_diff"]["residue_map"][
        "scientific_correspondence_validated"
    ]
    (row,) = pairing["position_pairs"]
    assert row["subject"]["position"] == 96 and row["subject"]["observations"]
    assert row["comparator"]["position"] == 95
    with pytest.raises(ArgumentError):
        query.capture(tc, human, residue_map={1: 2, 2: 2})
    with pytest.raises(ArgumentError):
        query.capture(tc, human, residue_map={999: 1})
    with pytest.raises(ValueError):
        query.capture(human, tc)
    with pytest.raises(ValueError):
        query.capture(tc)
    with pytest.raises(ArgumentError):
        query.capture(tc, human, related_tiles=[tc])
    with pytest.raises(ArgumentError):
        query.capture(tc, human, canonical_sequenc=True)


def test_one_form_survives_inside_a_broader_packet(tmp_path, inputs):
    _, tc, _, deck, _ = inputs
    (ligand,) = deck.cards
    question = sab.KnowledgeQuery("P52270", aspects=["bioactivities"])
    capture = question.capture(tc, ligand=ligand, ligand_measurements=True)
    store = sab.KnowledgeStore(tmp_path / "paired.sqlite")
    again = store.load_reading(capture.save(store, "pair"))
    assert again.ligand_ref == ligand.id.removeprefix("sabueso:small_molecule:")
    assert again.ligand_deck.cards[0].pinned_ref() == ligand.pinned_ref()
    assert len(again.answers["subject"]["ligand_measurements"]["value"]) == 2
    assert again.packet.snapshot_id() == sab.compose_packet(question, tc).snapshot_id()
    with pytest.raises(ArgumentError):
        question.capture(tc, ligand=ligand)


def test_plain_deck_is_not_a_reading(tmp_path):
    store = sab.KnowledgeStore(tmp_path / "s.sqlite")
    with pytest.raises(StorageError):
        store.load_reading(store.save_deck(Deck([]), "plain"))


def test_mixed_deck_roles_are_pinned_by_identity_not_order(inputs, tmp_path):
    from sabueso.tools.db import uniprot

    query, tc, human, ligands, tile = inputs
    ligand = ligands.cards[0]
    panel = Deck([ligand, human, tc, tc], meta={"notes": "four original members"})
    reading = query.capture(
        deck=panel, ligand_deck=ligands, canonical_sequence=True, reported_sites=True
    )
    assert reading.role_indices == {"subject": [2, 3], "comparator": [1]}
    assert reading.groups is None
    assert reading.input_deck.snapshot_id() == panel.snapshot_id()
    assert reading.ligand_deck.snapshot_id() == ligands.snapshot_id()
    assert set(reading.list_properties()) == {"canonical_sequence", "reported_sites"}
    values = reading.get(
        role="comparator", canonical_sequence=True, reported_sites=True
    )
    assert values == human.get(canonical_sequence=True, reported_sites=True)
    assert reading.summary()["properties"]["subject"]["reported_sites"]["items"] == 21
    assert (
        "uniprot:P52270" in repr(reading) and "reported_sites" in reading._repr_html_()
    )
    store = sab.KnowledgeStore(tmp_path / "mixed.sqlite")
    again = store.load_reading(reading.save(store, "mixed"))
    assert again.role_indices == reading.role_indices
    assert again.input_deck.snapshot_id() == panel.snapshot_id()
    assert again.get(canonical_sequence=True) == tc.get(canonical_sequence=True)
    assert again.acquisitions == reading.acquisitions
    fresh = sab.get_deck(
        "1TCD",
        rcsb_client=rcsb.FixtureRCSBClient(DATA / "rcsb_structural_context"),
        uniprot_client=uniprot.FixtureUniProtClient(DATA),
    ).cards[0]
    assert fresh.id == tc.id and fresh.pinned_ref() != tc.pinned_ref()
    for invalid in (Deck([human, ligand]), Deck([tc, human, fresh]), tc):
        with pytest.raises(ArgumentError):
            query.capture(deck=invalid)
    with pytest.raises(ArgumentError):
        query.capture(tc, deck=panel)
    for kwargs in [
        dict(role="other", reported_sites=True),
        dict(output="text", reported_sites=True),
        dict(oligomeric_state=True),
        dict(reported_sites=False),
    ]:
        with pytest.raises(ArgumentError):
            again.get(**kwargs)


def test_move_typed_reading_and_recover_all_citations_without_a_getter(
    inputs, tmp_path, monkeypatch
):
    from dataclasses import replace

    import pyunitwizard as puw

    from sabueso.core.card import Card
    from sabueso.core.molecular_properties import PropertyAnswer, SourceCitation

    _, tc, _, ligands, tile = inputs
    ligand = ligands.cards[0]
    query = sab.KnowledgeQuery("P52270", aspects=["bioactivities"])
    direct = tc.get(ligand=ligand, ligand_profiles=True, output="both")
    reading = query.capture(
        tc, ligand=ligand, ligand_profiles=True, related_tiles=[tile]
    )
    path = tmp_path / "portable.jsonl"
    digest = reading.to_jsonl(path)
    assert digest == reading.snapshot_id()
    with pytest.raises(StorageError):
        reading.to_jsonl(path)
    store = sab.KnowledgeStore(tmp_path / "elsewhere.sqlite")
    pin = store.import_reading(path, "elsewhere", expected_digest=digest)
    assert pin == "sabueso:deck:elsewhere@" + digest
    again = store.load_reading(pin)
    assert (
        again.attribution == reading.attribution
        and again.acquisitions == reading.acquisitions
    )
    report = again.terms("internal_research")
    assert report["packet"]["packet_snapshot_id"] == reading.packet.snapshot_id()
    assert set(report["cards"]["sources"]) >= {"UniProt", "ChEMBL"}
    assert "redistribution_of_the_complete_file" in report["unassessed"]
    assert tile.pinned_ref() in {c["card_id"] for c in report["statements"]["cards"]}
    with pytest.raises(ArgumentError):
        again.terms("always")
    pins = {tc.pinned_ref(), ligand.pinned_ref()}
    monkeypatch.setattr(Card, "get", lambda *_a, **_k: pytest.fail("reran the getter"))
    result = again.get(ligand_profiles=True, output="both")
    assert isinstance(result, PropertyAnswer)
    assert result == direct
    assert sab.ligand_profile_table(result) == sab.ligand_profile_table(direct)
    measures = result.value[0]["ligand_measurements"]
    assert len(measures) == 2 and all(
        puw.is_quantity(r["normalized"]) for r in measures
    )
    assert {r["source"] for r in measures} == {"BindingDB", "ChEMBL"}
    citations = again.get(ligand_profiles=True, output="source")
    assert {s.capture_ref for s in citations} == pins
    for cite in citations:
        assert isinstance(cite, SourceCitation) and isinstance(cite.item_indices, tuple)
        statement = again.source_assertion(cite)
        assert (
            statement["id"] == cite.assertion_id
            and statement["source"]["record_id"] == cite.record_id
        )
    statement.clear()
    assert again.source_assertion(cite)
    with pytest.raises(StorageError):
        again.source_assertion(replace(cite, record_id="unrelated"))
    with pytest.raises(ArgumentError):
        again.source_assertion(cite.assertion_id)
    with pytest.raises(ArgumentError):
        again.get(role="comparator", ligand_profiles=True)
    result.value.clear()
    assert again.get(ligand_profiles=True) == direct.value


def test_import_refuses_changed_answers_and_member_order_before_writes(
    inputs, tmp_path
):
    import json

    query, tc, human, _, _ = inputs
    path = tmp_path / "reading.jsonl"
    digest = query.capture(tc, human, canonical_sequence=True).to_jsonl(path)
    lines = path.read_text().splitlines()
    store = sab.KnowledgeStore(tmp_path / "receiver.sqlite")
    header = json.loads(lines[0])
    next(iter(header.values()))["meta"]["answers"]["subject"]["canonical_sequence"][
        "value"
    ] = "changed"
    for payload in ([json.dumps(header), *lines[1:]], [lines[0], lines[2], lines[1]]):
        path.write_text("\n".join(payload) + "\n")
        with pytest.raises(StorageError):
            store.import_reading(path, "pair", expected_digest=digest)
    with pytest.raises(StorageError):
        store.import_reading(path, "pair", expected_digest=None)
    assert not store.deck_history("pair")
    assert not store.history(tc.id)


def test_legacy_json_is_readable_without_inventing_types(inputs, tmp_path):
    from sabueso.core.protein_reading import LEGACY

    _, tc, _, _, _ = inputs
    reading = sab.KnowledgeQuery("P52270", aspects=["identity"]).capture(
        tc, canonical_sequence=True
    )
    deck = reading._deck
    deck.meta["kind"] = LEGACY
    for k in ("answer_types", "input_deck", "group_types", "groups"):
        del deck.meta[k]
    store = sab.KnowledgeStore(tmp_path / "legacy.sqlite")
    saved = store.load_reading(store.save_deck(deck, "legacy"))
    assert saved.summary()["missing_inputs"]["at_positions"] == ["typed capture"]

    assert not saved.summary()["typed"]
    assert saved.answers["subject"]["canonical_sequence"]["value"] == tc.get(
        canonical_sequence=True
    )
    with pytest.raises(StorageError, match="legacy"):
        saved.get(canonical_sequence=True)
    with pytest.raises(StorageError, match="legacy"):
        saved.plan_ligand_deck()


def test_typed_restore_preserves_source_shapes_and_alternatives():
    import pyunitwizard as puw

    from sabueso.core.molecular_properties import Alternative, PropertyAnswer
    from sabueso.core.reading_values import encode, restore

    raw = {"value": 1, "unit": "nM"}
    original = PropertyAnswer(
        value={2: (raw, puw.quantity(1, "nM"))}, alternatives=[Alternative(raw, [])]
    )
    data, shape = encode(original)
    result = restore(data, shape)
    assert result == original
    assert result.value[2][0] == raw and puw.is_quantity(result.value[2][1])
    assert isinstance(result.alternatives[0], Alternative)
    with pytest.raises(StorageError):
        encode({"2": "a", 2: "b"})
    with pytest.raises(StorageError):
        restore({}, ["other", {}])


def test_compare_only_exact_form_and_endpoint_keep_all_assays_separate():
    from sabueso.core.protein_reading import _assay_pairs

    def profile(*endpoints):
        return {
            "ligand_measurements": [
                {"type": endpoint, "relation": relation}
                for endpoint, relation in endpoints
            ]
        }

    answers = {
        role: {"ligand_profiles": {"value": [first, second]}}
        for role, first, second in [
            (
                "subject",
                profile(("IC50", "<"), ("IC50", "="), ("Ki", "=")),
                profile((None, ">")),
            ),
            (
                "comparator",
                profile(("IC50", ">"), ("Kd", "="), (None, "=")),
                profile(("Ki", "=")),
            ),
        ]
    }
    result = _assay_pairs(answers, {"subject": [0, 1], "comparator": [0]})
    assert {r["endpoint"]: r["scope"] for r in result["endpoints"]} == {
        "IC50": "both",
        "Ki": "subject_only",
        "Kd": "comparator_only",
    }
    ic50 = result["endpoints"][0]
    assert [r["measurement_index"] for r in ic50["subject"]] == [0, 1]
    assert len(ic50["comparator"]) == 1
    assert result["unknown_endpoint"]["subject"] == [
        {"profile_index": 1, "measurement_index": 0}
    ]
    assert result["unknown_endpoint"]["comparator"] == [
        {"profile_index": 0, "measurement_index": 2}
    ]


def test_export_refuses_a_destination_created_during_write(
    tmp_path, monkeypatch, inputs
):
    from sabueso.tools.deck import storage

    _, tc, _, _, _ = inputs
    saved = sab.KnowledgeQuery("P52270", aspects=["identity"]).capture(tc)
    out = tmp_path / "reading.jsonl"
    link = storage.os.link

    def concurrent(staged, destination):
        destination.write_text("other reading")
        link(staged, destination)

    monkeypatch.setattr(storage.os, "link", concurrent)
    with pytest.raises(StorageError, match="new destination"):
        saved.to_jsonl(out)
    assert out.read_text() == "other reading"
    assert list(tmp_path.iterdir()) == [out]
