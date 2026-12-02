"""Prepare public retained-Card inputs for the Sketcher receiving probes."""

import argparse
import json
from copy import deepcopy
from pathlib import Path

from sabueso import save_deck_jsonl
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.source_assertion_store import make_source_assertion
from sabueso.explorer._sketcher_preparation import WORKER_SHA256
from sabueso.explorer._sketcher_source import retained_request
from sabueso.tools.card.small_molecule import single_molecule_card
from sabueso.tools.db.pdb_ccd import FixtureCCDClient


def refused(card, reason):
    try:
        retained_request(card.pinned_ref(), card.to_dict())
    except ValueError as error:
        if reason not in str(error):
            raise
    else:
        raise AssertionError(f"Expected refusal for {reason}")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--visual-deck", action="store_true", help="write a public PGA/SO4 Deck"
    )
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    ccd = FixtureCCDClient(root / "temp_data")
    sulfate = single_molecule_card(ccd=ccd.components(["SO4"]))
    pga = single_molecule_card(ccd=ccd.components(["PGA"]))
    if args.visual_deck:
        save_deck_jsonl(Deck([pga, sulfate, pga, sulfate]), str(args.output))
        return
    revised = Card.from_dict(sulfate.to_dict())
    revised.meta["label"] = "A second capture of the public sulfate Card"
    wrong_identity = Card.from_dict(sulfate.to_dict())
    wrong_identity.meta["card_id"] = pga.id
    missing_support = Card.from_dict({**sulfate.to_dict(), "relationship_store": []})

    link = sulfate.relationships("same_as")[0]
    source = sulfate.source_assertion_store.get(link["source_assertion_ids"][0])
    value = deepcopy(source["asserted_value"])
    del value["descriptors"]["SMILES_stereo"]
    unprepared = make_source_assertion(
        source["field_path"], value, "PDB CCD", "SO4", "synthetic control"
    )
    no_stereo = Card.from_dict(
        {
            **sulfate.to_dict(),
            "source_assertion_store": [unprepared],
            "relationship_store": [
                {**link, "source_assertion_ids": [unprepared["id"]]}
            ],
        }
    )
    ambiguous = Card.from_dict(sulfate.to_dict())
    value["descriptors"]["SMILES_stereo"] = "[O-]S(=O)(=O)O"
    competing = make_source_assertion(
        source["field_path"], value, "PDB CCD", "SO4", "synthetic control"
    )
    ambiguous.source_assertion_store.add(competing)
    ambiguous.relationship_store.add(
        {**link, "source_assertion_ids": [competing["id"]]}
    )
    assert sulfate.pinned_ref() != revised.pinned_ref()
    report = {
        "worker_sha256": WORKER_SHA256,
        "sulfate": retained_request(sulfate.pinned_ref(), sulfate.to_dict()),
        "revised_sulfate": retained_request(revised.pinned_ref(), revised.to_dict()),
        "pga": retained_request(pga.pinned_ref(), pga.to_dict()),
        "source_controls": {
            "unlinked_assertion_refused": refused(missing_support, "one retained"),
            "wrong_card_identity_refused": refused(wrong_identity, "captured Card"),
            "missing_stereo_refused": refused(no_stereo, "lacks SMILES_stereo"),
            "competing_declaration_refused": refused(ambiguous, "one retained"),
        },
    }
    with args.output.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
