"""Source-bound navigation from a structural occurrence to a captured ligand."""

from copy import deepcopy

import pytest

from sabueso.core.card import Card
from sabueso.core.card_context_navigation import _destination, _link_view, _location
from sabueso.core.card_ligand_component_links_v1 import RULE
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.core.relationship_store import make_relationship
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.explorer._deck_session import _DeckSession
from sabueso.explorer._service import _Service
from sabueso.explorer._workspace import save_workspace
from sabueso.explorer._workspace_scope import WorkspaceScope

ANCHOR = "inchikey:AAAAAAAAAAAAAA-BBBBBBBBBB-C"
OTHER = "inchikey:DDDDDDDDDDDDDD-EEEEEEEEEE-F"


def _card(nature, reference):
    return Card(
        meta={"card_id": f"sabueso:{nature}:{reference}", "entity_type": nature}
    )


def _bind(card, predicate, subject, target, source, record, asserted, qualifiers=None):
    assertion = make_source_assertion(
        "relationships." + predicate,
        asserted,
        source,
        record,
        "fixture",
        subject_ref=target if predicate == "has_structure" else subject,
    )
    card.source_assertion_store.add(assertion)
    relationship = make_relationship(
        subject, predicate, target, qualifiers, [assertion["id"]]
    )
    card.relationship_store.add(relationship)
    return assertion["id"]


def _protein():
    protein = _card("protein", "uniprot:P52270")
    subject, structure = "uniprot:P52270", "pdb:1SUX"
    identifier = make_source_assertion(
        "identifiers.uniprot", "P52270", "UniProt", "P52270", "fixture"
    )
    protein.source_assertion_store.add(identifier)
    protein.set("identifiers.uniprot", "P52270", [identifier["id"]])
    declaration = {
        "subject_ref": subject,
        "object_ref": structure,
        "nonpolymer_entities": [{"comp_id": "BTS"}],
        "ligand_contact_inputs": {
            "polymer_entities": [
                {
                    "polymer_entity_instances": [
                        {
                            "rcsb_ligand_neighbors": [
                                {"ligand_comp_id": "BTS", "ligand_asym_id": "J"}
                            ]
                        }
                    ]
                }
            ]
        },
    }
    assertion = _bind(
        protein,
        "has_structure",
        subject,
        structure,
        "RCSB PDB",
        "1SUX",
        declaration,
        {"ligands": [{"comp_id": "BTS", "instances": [{"asym_id": "J"}]}]},
    )
    return protein, assertion


def _ccd(card, anchor=ANCHOR):
    return _bind(
        card,
        "same_as",
        "pdb.ligand:BTS",
        anchor,
        "PDB CCD",
        "BTS",
        {"object_ref": anchor, "chem_comp": {"id": "BTS"}},
    )


def _act(session, name, **options):
    return session.dispatch({"revision": session.revision, "name": name, **options})


def _detail(directory, protein, *cards):
    reading = _DeckSession(Deck([protein, *cards, protein]), directory)
    second = reading.panel()["items"][-1]["ref"]
    _act(reading, "open", item_ref=second)
    instances = _act(reading, "topic", topic="ligand_instances")
    return reading, _act(reading, "open", item_ref=instances["items"][0]["ref"])


def test_ligand_card_roundtrip_retains_both_sources_and_deck_occurrence(
    tmp_path, monkeypatch
):
    protein, pdb = _protein()
    ligand = _card("small_molecule", ANCHOR)
    ccd = _ccd(ligand)
    distractor = _card("small_molecule", OTHER)
    reading, detail = _detail(tmp_path, protein, ligand, distractor)
    assert detail["ligand_card"] == {"state": "available"}
    assert detail["deck_context"]["entry_position"] == 3
    chosen = _act(reading, "ligand_card")
    instance = reading.card_session.history[-1][0]
    link = reading.card_session.current._origin.native_payload
    assert link["rule"] == RULE
    _, source = instance.explorer.access._resolve(
        instance._selection._target["location"]
    )
    assert link["source_location"] == source
    entry = link["links"][0]
    assert entry["support"][0]["location"]["segments"][-1]["value"] == pdb
    assert entry["paths"][0]["source_assertions"][0]["segments"][-1]["value"] == ccd
    assert chosen["deck_context"]["current_card"]["card_ref"] == ligand.pinned_ref()
    assert chosen["deck_context"]["member_ref"] == detail["deck_context"]["member_ref"]

    path = tmp_path / "ligand.json.gz"
    save_workspace(_Service(tmp_path, reading), path)
    raw = path.read_bytes()
    service = _Service(tmp_path)
    service.scope_cache = WorkspaceScope(tmp_path)
    assert service.load_reading(raw)["view_ref"] == chosen["view_ref"]
    saved = service.session
    restored = _act(saved, "back")
    assert restored["ligand_card"] == {"state": "available"}
    assert restored["view_ref"] == detail["view_ref"]
    assert _act(saved, "ligand_card")["view_ref"] == chosen["view_ref"]
    assert service.load_reading(raw)["view_ref"] == chosen["view_ref"]
    scoped = service.session
    assert scoped.original == raw
    with monkeypatch.context() as patch:
        patch.setattr(
            scoped,
            "_complete",
            lambda: pytest.fail("Prepared route reopened the original"),
        )
        assert _act(scoped, "back")["view_ref"] == detail["view_ref"]
        assert _act(scoped, "ligand_card")["view_ref"] == chosen["view_ref"]
    assert scoped._complete().panel()["view_ref"] == chosen["view_ref"]
    assert _act(reading, "back")["view_ref"] == detail["view_ref"]
    assert path.read_bytes() == raw


@pytest.mark.parametrize(
    ("case", "state"),
    [
        ("wrong-instance", "structure_support_unavailable"),
        ("same-label", "component_support_unavailable"),
        ("no-destination", "context_not_supplied"),
        ("two-captures", "ambiguous"),
        ("two-anchors", "ambiguous"),
    ],
)
def test_unresolved_ligand_card_never_selects_a_capture(tmp_path, case, state):
    protein, _ = _protein()
    ligand = _card("small_molecule", ANCHOR)
    distractor = _card("small_molecule", OTHER)
    distractor.unknown_stored["display_name"] = "BTS"
    if case == "wrong-instance":
        relationship = next(iter(protein.relationship_store.store.values()))
        relationship["qualifiers"]["ligands"][0]["instances"][0]["asym_id"] = "X"
    if case == "no-destination":
        _ccd(distractor)
        cards = [distractor]
    elif case == "two-captures":
        _ccd(ligand)
        revision = _card("small_molecule", ANCHOR)
        revision.unknown_stored["revision_marker"] = 2
        cards = [ligand, revision]
    else:
        if case != "same-label":
            _ccd(ligand)
        if case == "two-anchors":
            _ccd(distractor, OTHER)
        cards = [ligand, distractor]
    reading, detail = _detail(tmp_path, protein, *cards)
    assert detail["ligand_card"] == {"state": state}
    with pytest.raises(ArgumentError, match="no unique retained ligand Card"):
        _act(reading, "ligand_card")
    assert reading.panel()["view_ref"] == detail["view_ref"]


def test_writer_refuses_a_different_capture_under_the_same_component_link(tmp_path):
    protein, _ = _protein()
    ligand = _card("small_molecule", ANCHOR)
    _ccd(ligand)
    distractor = _card("small_molecule", OTHER)
    reading, _ = _detail(tmp_path, protein, ligand, distractor)
    _act(reading, "ligand_card")
    destination = reading.card_session.current
    origin = destination._origin
    candidates = deepcopy(origin.native_payload["links"])
    alternate = distractor.pinned_ref()
    wrong_capture = origin.explorer.access._captures[alternate]
    candidates[0]["candidates"][0].update(
        capture=alternate, location=_location(wrong_capture)
    )
    forged = _link_view(
        origin.explorer,
        candidates,
        origin._origin,
        origin.title,
        source_location=origin.native_payload["source_location"],
        rule=RULE,
    )
    substituted = _destination(origin.explorer, candidates[0]["candidates"][0], forged)
    path = tmp_path / "substitute.json"
    with pytest.raises(
        StorageError, match="Original ligand component source or destination"
    ):
        substituted.save(path)
    assert not path.exists()
