"""Raw admission and original pin replay for Forgejo #131."""

import json
import sqlite3
from contextlib import closing
from copy import deepcopy
from pathlib import Path

import pytest

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.core.knowledge_store import _pack
from sabueso.core.snapshot import canonical_json, snapshot_id
from sabueso.tools.card.storage import load_card_json, load_card_sqlite

FROZEN = Path("temp_data/frozen_cards")
BASE = "sabueso:protein:uniprot:P52270@sha256:"
# Recorded on 1bec6bc1 before the reader change. Synthetic projections only.
CONFLICT_PIN = BASE + "9d0cf0e4e263ae3c4fdb7f50d6a829deb5279ce5bf7bc8ee4bb99870e66db4cb"
GLOSSARY_PIN = BASE + "98d361adf98468e42e962cb01522e12a9002e6c8fbf00afc76aaa219114e05f2"
CONFLICT = "relationships.has_structure.qualifier_conflicts.resolution|angstrom"


def _one():
    original = json.loads((FROZEN / "schema_0.3.9__P52270.json").read_bytes())
    card = Card.from_dict(original)
    card.relationship_store.store = {
        k: r
        for k, r in card.relationship_store.store.items()
        if r["predicate"] == "has_structure" and r["object_ref"] == "pdb:1SUX"
    }
    return card


def _legacy_conflict():
    # The original writer only sealed the selected resolution in this row.
    data = _one().to_dict()
    data["relationship_store"][0]["qualifier_conflicts"] = {
        "resolution": [
            {"value": 1.0, "unit": "angstrom"},
            {"value": 3.0, "unit": "angstrom"},
        ]
    }
    return data


def _legacy_glossary():
    card = _one()
    card.relationships()[0]["qualifiers"]["ligands"] = [
        {"comp_id": 17, "description": "synthetic"}
    ]
    data = card.to_dict()
    data["entities"]["pdb.ligand:17"] = {
        "anchor": None,
        "appears_in": ["has_structure"],
        "entity_type": "small_molecule",
        "identity": None,
        "names": ["synthetic"],
        "records": ["pdb.ligand:17"],
        "stated_types": [],
    }
    return data


def test_legacy_unsealed_alternatives_need_an_independent_original_pin():
    data = _legacy_conflict()
    before = deepcopy(data)
    with pytest.raises(StorageError, match="quantit"):
        Card.from_dict(data)
    card = Card.from_dict(data, expected_ref=CONFLICT_PIN)
    assert card.pinned_ref() == CONFLICT_PIN
    current = card.to_dict()
    assert CONFLICT in current["quantities"]["entries"]
    assert Card.from_dict(current).pinned_ref() == CONFLICT_PIN
    assert data == before
    for raw in [data, current]:
        raw["relationship_store"][0]["qualifier_conflicts"]["resolution"][1][
            "value"
        ] += 1
        with pytest.raises(StorageError):
            Card.from_dict(raw)
        with pytest.raises(StorageError, match="pin"):
            Card.from_dict(raw, expected_ref=CONFLICT_PIN)


def test_pinned_replay_never_ignores_wrong_units_or_corrupted_seals():
    original = _legacy_conflict()
    invalid = deepcopy(original)
    invalid["relationship_store"][0]["qualifier_conflicts"]["resolution"][1]["unit"] = (
        "second"
    )
    with pytest.raises(StorageError, match="unit"):
        Card.from_dict(
            invalid,
            expected_ref=invalid["meta"]["card_id"] + "@" + snapshot_id(invalid),
        )
    # The seal is outside the content hash. Both allowed inventories must verify.
    card = Card.from_dict(original, expected_ref=CONFLICT_PIN)
    wrong = card.to_dict()
    wrong["relationship_store"][0]["qualifier_conflicts"]["resolution"][0]["value"] = 8
    from sabueso.core.quantities import seal

    for bad in (None, seal(wrong), {"entries": {}}, {"entries": {"other": {}}}):
        with pytest.raises(StorageError):
            Card.from_dict(original | {"quantities": bad}, expected_ref=CONFLICT_PIN)


@pytest.mark.parametrize("suffix", ["", "#SA_test", " "])
def test_pin_requires_exact_whole_card(suffix):
    ref = GLOSSARY_PIN + suffix if suffix else GLOSSARY_PIN.partition("@")[0]
    with pytest.raises(ArgumentError):
        Card.from_dict(_legacy_glossary(), expected_ref=ref)


def test_mixed_historical_inventory_still_checks_the_sealed_alternatives():
    from sabueso.core.quantities import seal

    data = _legacy_conflict()
    # A second row already had the application contract. Its alternatives
    # share the column name with the unsealed legacy row.
    covered = deepcopy(data["relationship_store"][0])
    covered.update(id="REL_other", object_ref="pdb:TEST", derivation_applications=[])
    data["relationship_store"].append(covered)
    old_scope = deepcopy(data)
    del old_scope["relationship_store"][0]["qualifier_conflicts"]
    data["quantities"] = seal(old_scope)
    pin = data["meta"]["card_id"] + "@" + snapshot_id(data)
    with pytest.raises(StorageError, match="expected_ref"):
        Card.from_dict(data)
    assert Card.from_dict(data, expected_ref=pin).pinned_ref() == pin
    old_scope["relationship_store"][1]["qualifier_conflicts"]["resolution"][0][
        "value"
    ] = 8
    data["quantities"] = seal(old_scope)
    with pytest.raises(StorageError, match="quantit"):
        Card.from_dict(data, expected_ref=pin)


def test_historical_glossary_is_literal_only_and_new_states_use_typed_inputs():
    data = _legacy_glossary()
    with pytest.raises(StorageError, match="glossary"):
        Card.from_dict(data)
    card = Card.from_dict(data, expected_ref=GLOSSARY_PIN)
    assert card.to_dict() == data and card.pinned_ref() == GLOSSARY_PIN
    assert card.entity("pdb.ligand:17") is None
    assert card.relationships()[0]["qualifiers"]["ligands"][0]["comp_id"] == 17
    assert card.access().context["card_ref"] == GLOSSARY_PIN
    assert card.query().get(canonical_sequence=True) == card.get(
        canonical_sequence=True
    )
    card.quality["example"] = "new state"
    assert "pdb.ligand:17" not in card.to_dict()["entities"]
    assert card.pinned_ref() != GLOSSARY_PIN
    assert Card.from_dict(card.to_dict()).entities() == card.entities()
    card.quality.pop("example")
    assert card.pinned_ref() == GLOSSARY_PIN
    card.register_identity(
        "inchikey:OTHER", ["pubchem:1"], "small_molecule", {"method": "test"}
    )
    assert (
        "inchikey:OTHER" in card.to_dict()["entities"]
        and card.pinned_ref() != GLOSSARY_PIN
    )


def test_even_a_matching_pin_does_not_admit_an_arbitrary_glossary():
    data = _legacy_glossary()
    data["entities"]["pdb.ligand:17"]["names"] = ["other"]
    with pytest.raises(StorageError, match="glossary"):
        Card.from_dict(
            data, expected_ref=data["meta"]["card_id"] + "@" + snapshot_id(data)
        )


@pytest.mark.parametrize("value", [17, True, {}, [], ["BTS"], None, "", "  "])
def test_nested_nontext_context_never_creates_aliases_or_names(value):
    card = _one()
    card.entity_identities.clear()  # isolate these rows from the frozen registered records
    rel = card.relationships()[0]
    rel["qualifiers"] = {
        "ligands": [
            {"comp_id": value},
            {"comp_id": "BTS", "description": value},
            value,
        ],
        "other_entities": [
            {"uniprot": [value, "P60174"], "description": value},
            {"uniprot": "P60174"},
            {"polymer_entity": value},
            value,
        ],
    }
    from sabueso.core.relationship_store import make_relationship

    for predicate, obj, q in [
        (
            "has_ligand_site",
            "pdb.ligand:BTS",
            {"chembl_id": value, "drugbank_id": value, "ligand_name": value},
        ),
        (
            "has_bioactivity",
            "chembl:ONE",
            {"molecule_ref": value, "molecule_name": value, "parent_molecule": value},
        ),
        ("engages", "chembl:ONE", {"molecule_ref": value}),
        (
            "has_interface_with",
            "pdbe_kb.partner:A",
            {"partner_type": value, "partner_name": value},
        ),
    ]:
        card.relationship_store.add(
            make_relationship(
                rel["subject_ref"],
                predicate,
                obj,
                qualifiers=q,
                source_assertion_ids=["SA_test"],
            )
        )
    stored = card.to_dict()
    assert set(stored["entities"]) == {
        "uniprot:P52270",
        "uniprot:P60174",
        "pdb.ligand:BTS",
        "chembl:ONE",
        "pdbe_kb.partner:A",
    }
    assert stored["entities"]["pdb.ligand:BTS"]["names"] == []
    assert Card.from_dict(stored).to_dict() == stored


@pytest.mark.parametrize(
    "make,pin", [(_legacy_conflict, CONFLICT_PIN), (_legacy_glossary, GLOSSARY_PIN)]
)
def test_exchange_and_migration_never_certify_an_unverified_input(tmp_path, make, pin):
    raw = make()
    path = tmp_path / "card.json"
    path.write_text(json.dumps(raw))
    db = tmp_path / "card.sqlite"
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute(
            "CREATE TABLE cards(id INTEGER PRIMARY KEY, card_id TEXT, card_json TEXT)"
        )
        conn.execute(
            "INSERT INTO cards VALUES (1,?,?)",
            (raw["meta"]["card_id"], json.dumps(raw)),
        )
    for load, source in (
        (Card.from_json, path),
        (load_card_json, path),
        (Card.from_sqlite, db),
        (load_card_sqlite, db),
    ):
        with pytest.raises(StorageError):
            load(source)
        assert load(source, expected_ref=pin).pinned_ref() == pin
    with pytest.raises(StorageError):
        sab.migrate_card(raw)
    store = sab.KnowledgeStore(tmp_path / "history.db")
    migrated = sab.migrate_card(raw, expected_ref=pin, store=store)
    assert store.load(pin).pinned_ref() == pin
    assert migrated.quality["migration"][-1]["original_snapshot"] == pin.split("@")[1]
    assert migrated.quality["migration"][-1]["steps"][-1]["converted"] == [
        "relationship_conflict_columns@2"
        if pin == CONFLICT_PIN
        else "entity_glossary@2"
    ]
    assert migrated.pinned_ref() != pin
    assert "pdb.ligand:17" not in migrated.to_dict()["entities"]
    assert Card.from_dict(migrated.to_dict()).pinned_ref() == migrated.pinned_ref()
    assert raw == make()


@pytest.mark.parametrize(
    "make,pin", [(_legacy_conflict, CONFLICT_PIN), (_legacy_glossary, GLOSSARY_PIN)]
)
def test_saved_literal_reading_keeps_the_original_capture(
    tmp_path, monkeypatch, make, pin
):
    from sabueso.core import card_capture
    from sabueso.core.quantities import verify

    original = make()
    card = Card.from_dict(original, expected_ref=pin)
    # Simulate only the original writer, before the live writer covered all
    # conflict columns. Restore the current checks before saving or reading.
    with monkeypatch.context() as writer:
        writer.setattr(card, "to_dict", lambda: deepcopy(original))
        writer.setattr(
            card_capture,
            "verify",
            lambda data, sealed: verify(data, sealed, pinned_original=True),
        )
        view = card.explore().inspect()
    path = tmp_path / "original.json"
    receipt = view.save(path)
    saved = sab.read_exploration(path, expected_digest=receipt["bundle_digest"])
    assert saved.context["card_ref"] == pin
    assert saved.native_payload == original


def test_migration_cannot_reseal_a_changed_selected_quantity():
    raw = _one().to_dict()
    raw["relationship_store"][0]["qualifiers"]["resolution"]["value"] += 1
    with pytest.raises(StorageError, match="quantit"):
        sab.migrate_card(raw)


def test_original_store_reopens_legacy_seal_but_not_an_edited_alternative(tmp_path):
    store = sab.KnowledgeStore(tmp_path / "history.db")
    raw = _legacy_conflict()
    pin = store.save(Card.from_dict(raw, expected_ref=CONFLICT_PIN))
    with store._session() as conn:
        conn.execute(
            "UPDATE snapshots SET quantities=?",
            (_pack(canonical_json(raw["quantities"])),),
        )
    assert store.load(pin).pinned_ref() == CONFLICT_PIN
    row = raw["relationship_store"][0]
    row["qualifier_conflicts"]["resolution"][1]["value"] = 4
    with store._session() as conn:
        conn.execute("UPDATE rel_rows SET body=?", (_pack(canonical_json(row)),))
    with pytest.raises(StorageError, match="content"):
        store.load(pin)


@pytest.mark.parametrize(
    "path", sorted(FROZEN.glob("schema_*.json")), ids=lambda p: p.name
)
def test_original_frozen_forms_and_pins(path):
    data = json.loads(path.read_bytes())
    pin = data["meta"]["card_id"] + "@" + snapshot_id(data)
    card = Card.from_dict(data, expected_ref=pin)
    assert card.to_dict() == data
    assert card.pinned_ref() == pin
    assert card.entities()
