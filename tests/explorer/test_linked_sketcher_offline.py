"""The optional preview requires the original assertion and Deck occurrence."""

import hashlib
import json
from dataclasses import replace

from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.explorer._deck_session import _DeckSession
from sabueso.explorer._linked_sketcher import _LinkedSketcher
from sabueso.explorer._session import _Session


def test_link_declines_context_only_card_and_changed_binding(tmp_path):
    assertion = make_source_assertion(
        "relationships.has_structure",
        {"subject_ref": "uniprot:P00648", "object_ref": "pdb:1BRS"},
        "RCSB PDB",
        "1BRS",
        "2026-11-25",
        subject_ref="pdb:1BRS",
    )
    card = Card(
        meta={"card_id": "sabueso:protein:uniprot:P00648", "entity_type": "protein"}
    )
    card.source_assertion_store.add(assertion)
    session = _DeckSession(Deck([card, card]), tmp_path)
    first, repeat = session.panel()["items"]

    def visit(item):
        return session.dispatch(
            {"name": "open", "revision": session.revision, "item_ref": item["ref"]}
        )

    panel = visit(first)
    preview = object.__new__(_LinkedSketcher)
    digest = hashlib.sha256(
        json.dumps(assertion, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    preview.binding = {
        "cardRef": panel["deck_context"]["current_card"]["card_ref"],
        "deckOccurrence": first["ref"],
        "sourceAssertionId": assertion["id"],
        "sourceAssertionSha256": digest,
    }
    assert preview.describe(session, panel)["source_assertion_id"] == assertion["id"]
    preview.binding["sourceAssertionSha256"] = "0" * 64
    assert preview.describe(session, panel) is None
    preview.binding["sourceAssertionSha256"] = digest
    session.card_session = _Session(
        replace(session.card_session.current, _context_only=True), tmp_path
    )
    assert preview.describe(session, {**panel, "mode": "context"}) is None
    assert preview.describe(session, panel) is None
    session.dispatch({"name": "deck", "revision": session.revision})
    assert preview.describe(session, visit(repeat)) is None
