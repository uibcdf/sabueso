"""Save and independently reopen the explicitly selected ligand flag reading."""

import json
import socket
from importlib import import_module
from pathlib import Path

import pytest
from test_card_ligand_site_comparisons_offline import forbidden
from test_ligand_explanation_offline import ANCHOR, relationship, synthetic
from test_ligand_investigation_offline import (
    FLAG,
    INSTANCE_OPTIONS,
    OPTIONS,
    SCORES,
    STRUCTURE,
    captures,
    declare,
    declare_native,
    native_entity,
)

import sabueso
from sabueso.core.card import Card
from sabueso.core.card_exploration_storage import _prepare_bundle, _seal
from sabueso.core.card_ligand_investigation_reading_v1 import (
    CROSSING_FORMAT,
    CROSSING_VERIFIER,
    FORMAT,
    INSTANCE_FORMAT,
    INSTANCE_VERIFIER,
    TOPIC,
    VERIFIER,
)
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.core.snapshot import canonical_json


def trial(instance_scores=False):
    card, _, _ = captures()
    if instance_scores:
        declare_native(
            card,
            [
                native_entity(
                    "BTS", [{SCORES: [{FLAG: flag} for flag in ("Y", "N", None)]}]
                )
            ],
            [{"comp_id": "BTS", "subject_of_investigation": True}],
        )
    else:
        declare(
            card,
            [
                {"comp_id": "BTS", "subject_of_investigation": flag}
                for flag in (True, False, None)
            ],
        )
    return card


@pytest.mark.parametrize("kind", ["synthetic", "public"])
@pytest.mark.parametrize(
    "instance_scores", [False, True], ids=["entity-rule", "instance-rule"]
)
def test_save_flags_and_reopen_exact_sources_and_back(
    kind, instance_scores, tmp_path, monkeypatch
):
    if kind == "synthetic":
        card = trial(instance_scores)
    else:
        path = Path("temp_data/frozen_cards/schema_0.3.9__P52270.json")
        card = Card.from_dict(json.loads(path.read_text(encoding="utf-8")))
    explorer = card.explore()
    options = INSTANCE_OPTIONS if instance_scores else OPTIONS
    reading = explorer.view(TOPIC, options=options)
    comparison = reading.back()
    selected = comparison.ligand_investigation(**(options if instance_scores else {}))
    assert selected.view_ref == reading.view_ref
    assert selected.back() is comparison
    original = reading.native_payload
    direct = card.ligand_sites(**options)
    for item in direct["items"]:
        assert original["items"][item["relationship_id"]] == {
            "ligand_ref": item["ligand_ref"],
            "investigation_flags": item["investigation_flags"],
        }
    assert (
        original["investigation_flag_aggregation"]
        == direct["investigation_flag_aggregation"]
    )
    assert comparison.native_payload == explorer.view(TOPIC).native_payload
    assert "investigation_flag_aggregation" not in comparison.native_payload

    path = tmp_path / "reading.json.gz"
    receipt = selected.save(path, compression="gzip")
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(Card, "from_dict", forbidden)
    monkeypatch.setattr(
        import_module("sabueso.core.ligand_sites"), "ligand_sites_view", forbidden
    )
    monkeypatch.setattr(
        import_module("sabueso.core.card_ligand_site_access"), "materialize", forbidden
    )
    reopened = sabueso.read_exploration(path, expected_digest=receipt["bundle_digest"])
    assert reopened.validation["storage_format"] == (
        INSTANCE_FORMAT if instance_scores else FORMAT
    )
    assert reopened.validation["ligand_investigation_verifier"] == (
        INSTANCE_VERIFIER if instance_scores else VERIFIER
    )
    assert reopened.validation["independent_expected_digest"]
    assert reopened.view_ref == reading.view_ref
    assert reopened.native_payload == original
    assert reopened.back().view_ref == comparison.view_ref
    assert reopened.explorer.view(TOPIC, options=options).view_ref == reopened.view_ref
    other_rule = OPTIONS if instance_scores else INSTANCE_OPTIONS
    selected = reopened.back().ligand_investigation(
        **(options if instance_scores else {})
    )
    assert selected.view_ref == reopened.view_ref
    assert selected.back().view_ref == comparison.view_ref
    assert (
        reopened.explorer.view(TOPIC, options=other_rule).outcome["status"]
        == "not_saved"
    )
    assert reopened.explorer.view(TOPIC).view_ref == comparison.view_ref

    groups = [
        group
        for item in reopened.native_payload["items"].values()
        for group in item["investigation_flags"].values()
    ]
    assert groups
    if kind == "synthetic":
        (group,) = groups
        assert group["value"] is True and group["conflict"]
        assert group["unknown_count"] == 1
    elif instance_scores:
        assert all(group["value"] is None for group in groups)
    for group in groups:
        for source in group["declarations"]:
            if source["state"] == "declared":
                literal = reopened.explorer.inspect(locator=source["location"])
                if instance_scores:
                    assert literal.native_payload == source["reported_value"]
                else:
                    assert (
                        literal.native_payload["subject_of_investigation"]
                        is source["value"]
                    )
    resave = tmp_path / "resaved.json"
    reopened.save(resave)
    assert sabueso.read_exploration(resave).native_payload == original


@pytest.mark.parametrize(
    "instance_scores", [False, True], ids=["entity-rule", "instance-rule"]
)
@pytest.mark.parametrize(
    ("change", "error"),
    [
        ("value", "investigation declarations differs"),
        ("location", "investigation declarations differs"),
        ("back", "lost its original comparison trail"),
        ("back_detail", "lost its original comparison trail"),
        ("envelope", "require their original saved envelope"),
    ],
)
def test_refuse_resealed_change(change, error, instance_scores, tmp_path):
    explorer = trial(instance_scores).explore()
    options = INSTANCE_OPTIONS if instance_scores else OPTIONS
    reading = explorer.view(TOPIC, options=options)
    if change in ("value", "location"):
        payload = reading.native_payload
        (item,) = payload["items"].values()
        group = item["investigation_flags"][STRUCTURE]
        if change == "value":
            group["value"] = False
        else:
            index_segment = -2 if instance_scores else -1
            group["declarations"][0]["location"]["segments"][index_segment]["value"] = 1
        reading = explorer._metadata(payload, reading.title, reading.back())
    elif change == "back":
        reading = explorer._metadata(
            reading.native_payload, reading.title, explorer.view("sources")
        )
    elif change == "back_detail":
        reading = explorer._metadata(
            reading.native_payload, reading.title, reading.back().items()[0].open()
        )
    bundle = _prepare_bundle(reading)
    if change == "envelope" and instance_scores:
        bundle = _seal({**bundle, "format": FORMAT, "verifier": VERIFIER})
    elif change == "envelope":
        bundle = bundle["payload"]
    path = tmp_path / "resealed.json"
    path.write_text(canonical_json(bundle), encoding="utf-8")
    with pytest.raises(StorageError, match=error):
        sabueso.read_exploration(path, expected_digest=bundle["bundle_digest"])


def test_default_file_exposes_only_the_original_site_route(tmp_path):
    explorer = trial().explore()
    comparison = explorer.view(TOPIC)
    path = tmp_path / "legacy.json"
    comparison.save(path)
    assert (
        json.loads(path.read_text(encoding="utf-8"))["format"]
        == "sabueso.card_exploration@3"
    )
    saved = sabueso.read_exploration(path)
    assert saved.ligand_investigation().outcome["status"] == "not_saved"
    assert saved.explorer.view(TOPIC, options=OPTIONS).outcome["status"] == "not_saved"
    assert (
        saved.explorer.view(TOPIC, options=INSTANCE_OPTIONS).outcome["status"]
        == "not_saved"
    )
    assert saved.explorer.view(TOPIC).native_payload == comparison.native_payload
    with pytest.raises(ArgumentError, match="investigation_flag_rule"):
        explorer.view(TOPIC, options={"investigation_flag_rule": "unsupported@1"})


def _crossing(protein, molecule, *others):
    explorer = molecule.explore(related_cards=[protein, *others])
    panel = explorer.answer("measured_targets")
    links = panel.items()[0].related()
    (crossing,) = (
        item.open()
        for item in links.items()
        if item._entry.value["role"] == "native_ligand_crossing"
    )
    return crossing


def _crossing_inputs(instance_scores=False):
    protein, molecule, _ = synthetic()
    (original,) = protein.relationships("has_structure")
    del protein.relationship_store.store[original["id"]]
    for ref in original["source_assertion_ids"]:
        del protein.source_assertion_store.store[ref]
    projected = [
        {"comp_id": code, "subject_of_investigation": value}
        for code, value in (("BTS", False), ("SO4", True), ("ATP", True))
    ]
    if instance_scores:
        declare_native(
            protein,
            [
                native_entity("BTS", [{SCORES: [{FLAG: "N"}]}]),
                native_entity(
                    "SO4", [{SCORES: [{FLAG: flag} for flag in ("Y", "N", None)]}]
                ),
                native_entity("ATP", [{SCORES: [{FLAG: "Y"}]}]),
            ],
            projected,
        )
    else:
        projected.insert(2, {"comp_id": "SO4", "subject_of_investigation": None})
        declare(protein, projected)
    alternate = Card.from_dict(molecule.to_dict())
    relationship(
        molecule,
        "same_as",
        ANCHOR,
        {},
        "PDB CCD",
        subject="pdb.ligand:SO4",
        record="SO4",
    )
    return protein, molecule, alternate


@pytest.mark.parametrize(
    "instance_scores", [False, True], ids=["entity-rule", "instance-rule"]
)
def test_crossing_flags_reopen_with_exact_occurrences_and_foreign_source(
    instance_scores, tmp_path, monkeypatch
):
    protein, molecule, alternate = _crossing_inputs(instance_scores)
    crossing = _crossing(protein, molecule, alternate, molecule)
    options = INSTANCE_OPTIONS if instance_scores else OPTIONS
    reading = crossing.ligand_investigation(**(options if instance_scores else {}))
    original = reading.native_payload
    assert reading.back() is crossing
    assert (
        reading.native_payload
        == crossing.ligand_investigation(**options, skip_digestion=True).native_payload
    )
    direct = protein.explain_ligand(
        molecule.id, Deck([molecule, alternate, molecule]), **options
    )
    assert (
        original["investigation_flag_aggregation"]
        == direct["investigation_flag_aggregation"]
    )
    for row, exact in zip(original["items"], direct["items"], strict=True):
        assert row["deck_index"] == exact["crossing_inputs"]["deck_index"]
        assert row["molecule_card_ref"] == exact["molecule_card_ref"]
        assert row["investigation_flags"] == exact["item"]["investigation_flags"]
        assert row["structures_of_interest"] == exact["item"]["structures_of_interest"]
    first, middle, repeat = original["items"]
    assert [item["deck_index"] for item in (first, middle, repeat)] == [0, 1, 2]
    assert (
        first["molecule_card_ref"]
        == repeat["molecule_card_ref"]
        != middle["molecule_card_ref"]
    )
    assert first["ccd_records"] == ["pdb.ligand:BTS", "pdb.ligand:SO4"]
    assert middle["ccd_records"] == ["pdb.ligand:BTS"]
    group = repeat["investigation_flags"][STRUCTURE]
    assert group["value"] is True and group["conflict"] and group["unknown_count"] == 1
    assert middle["investigation_flags"][STRUCTURE]["value"] is False
    assert middle["structures_of_interest"] == []

    legacy = crossing.native_payload
    path = tmp_path / "crossing.json.gz"
    receipt = reading.save(path, compression="gzip")
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(Card, "from_dict", forbidden)
    monkeypatch.setattr(
        import_module("sabueso.core.ligand_explanation"), "explain_ligand", forbidden
    )
    access_module = import_module("sabueso.core.card_molecule_activity_access")
    monkeypatch.setattr(
        access_module.MoleculeActivityResult, "native_crossing", forbidden
    )
    reopened = sabueso.read_exploration(path, expected_digest=receipt["bundle_digest"])
    assert reopened.validation["storage_format"] == (
        INSTANCE_FORMAT if instance_scores else CROSSING_FORMAT
    )
    assert reopened.validation["ligand_investigation_verifier"] == (
        INSTANCE_VERIFIER if instance_scores else CROSSING_VERIFIER
    )
    assert reopened.validation["independent_expected_digest"]
    assert reopened.view_ref == reading.view_ref
    assert reopened.native_payload == original
    assert reopened.back().view_ref == crossing.view_ref
    assert reopened.back().native_payload == legacy
    assert reopened.back().back().view_ref == crossing.back().view_ref
    replay = reopened.back().ligand_investigation(
        **(options if instance_scores else {})
    )
    assert replay.view_ref == reopened.view_ref
    assert replay.native_payload == reopened.native_payload
    assert replay.back() is reopened.back()
    other_rule = OPTIONS if instance_scores else INSTANCE_OPTIONS
    assert (
        reopened.back().ligand_investigation(**other_rule).outcome["status"]
        == "not_saved"
    )
    for source in group["declarations"]:
        page = reopened.explorer.access.read(source["location"]).page()
        if instance_scores:
            (item,) = page["items"]
            assert item["value"] == source["reported_value"]
        else:
            row = {item["key"]: item["value"] for item in page["items"]}
            assert row["subject_of_investigation"] is source["value"]
            assert f"pdb.ligand:{row['comp_id']}" == source["component_ref"]

    resaved = tmp_path / "resaved.json.gz"
    reopened.save(resaved, compression="gzip")
    assert sabueso.read_exploration(resaved).native_payload == original


@pytest.mark.parametrize(
    "instance_scores", [False, True], ids=["entity-rule", "instance-rule"]
)
@pytest.mark.parametrize(
    ("change", "error"),
    [
        ("occurrence", "investigation declarations differs"),
        ("source", "investigation declarations differs"),
        ("rule", "investigation declarations differs"),
        ("crossing", "lacks its verified original crossing"),
        ("back", "lost its original crossing trail"),
        ("envelope", "require their original saved envelope"),
    ],
)
def test_refuse_resealed_crossing_change(change, error, instance_scores, tmp_path):
    protein, molecule, alternate = _crossing_inputs(instance_scores)
    crossing = _crossing(protein, molecule, alternate)
    options = INSTANCE_OPTIONS if instance_scores else OPTIONS
    reading = crossing.ligand_investigation(**options)
    payload = reading.native_payload
    origin = crossing
    if change == "occurrence":
        payload["items"][1]["molecule_card_ref"] = payload["items"][0][
            "molecule_card_ref"
        ]
    elif change == "source":
        declarations = payload["items"][0]["investigation_flags"][STRUCTURE][
            "declarations"
        ]
        declarations[0]["location"] = declarations[1]["location"]
    elif change == "rule":
        other_rule = OPTIONS if instance_scores else INSTANCE_OPTIONS
        payload["investigation_flag_aggregation"]["rule"] = other_rule[
            "investigation_flag_rule"
        ]
    elif change == "crossing":
        payload["crossing_ref"] = "MX_" + "0" * 64
    elif change == "back":
        origin = crossing.back()
    bad = reading.explorer._metadata(payload, reading.title, origin)
    bundle = _prepare_bundle(bad)
    if change == "envelope" and instance_scores:
        bundle = _seal(
            {**bundle, "format": CROSSING_FORMAT, "verifier": CROSSING_VERIFIER}
        )
    elif change == "envelope":
        bundle = _seal({**bundle, "format": FORMAT, "verifier": VERIFIER})
    path = tmp_path / "resealed-crossing.json"
    path.write_text(canonical_json(bundle), encoding="utf-8")
    with pytest.raises(StorageError, match=error):
        sabueso.read_exploration(path, expected_digest=bundle["bundle_digest"])


def test_legacy_crossing_keeps_its_original_selection_and_scope(tmp_path):
    protein, molecule, _ = _crossing_inputs()
    crossing = _crossing(protein, molecule)
    path = tmp_path / "legacy-crossing.json.gz"
    crossing.save(path, compression="gzip")
    saved = sabueso.read_exploration(path)
    assert saved.native_payload == crossing.native_payload
    assert saved.ligand_investigation().outcome["status"] == "not_saved"
    assert (
        saved.ligand_investigation(**INSTANCE_OPTIONS).outcome["status"] == "not_saved"
    )
    with pytest.raises(ArgumentError, match="original molecule"):
        saved.back().ligand_investigation(**OPTIONS)


@pytest.mark.parametrize(
    "options",
    [None, OPTIONS, INSTANCE_OPTIONS],
    ids=["default", "entity-rule", "instance-rule"],
)
def test_save_crossing_and_site_after_focal_switch(options, tmp_path):
    def target_card(links):
        (target,) = (
            item.open()
            for item in links.items()
            if item.cells["role"].value == "target_card"
        )
        return target

    instance_scores = options == INSTANCE_OPTIONS
    protein, molecule, _ = _crossing_inputs(instance_scores)
    crossing = _crossing(protein, molecule)
    root = crossing.ligand_investigation(**options) if options else crossing
    target = target_card(crossing.back())
    site = target.explorer.view(TOPIC, options=options)
    if instance_scores:
        old_crossing = crossing.ligand_investigation(**OPTIONS)
        old_site = target.explorer.view(TOPIC, options=OPTIONS)
    path = tmp_path / "both-readings.json.gz"
    root.save(path, compression="gzip")

    saved = sabueso.read_exploration(path)
    assert saved.native_payload == root.native_payload
    crossing = saved.back() if options else saved
    target = target_card(crossing.back())
    retained = target.explorer.view(TOPIC, options=options)
    assert retained.native_payload == site.native_payload
    assert retained.view_ref == site.view_ref
    if instance_scores:
        assert saved.validation["storage_format"] == INSTANCE_FORMAT
        assert (
            crossing.ligand_investigation(**OPTIONS).native_payload
            == old_crossing.native_payload
        )
        assert (
            target.explorer.view(TOPIC, options=OPTIONS).native_payload
            == old_site.native_payload
        )
