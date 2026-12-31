"""Load the public Python review inputs from this directory."""

import json
from hashlib import sha256
from pathlib import Path

import molsysmt as msm

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.deck import Deck


def load_inputs(folder):
    manifest = json.loads((folder / "manifest.json").read_text())
    for name, expected in manifest["sha256"].items():
        if sha256((folder / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Input changed: {name}")
    pins = manifest["pins"]
    tc = Card.from_json(str(folder / "tc.json"), expected_ref=pins["tc.json"])
    human = Card.from_json(str(folder / "human.json"), expected_ref=pins["human.json"])
    ligands = Deck.from_jsonl(str(folder / "ligands.jsonl"))
    deposit = Deck.from_jsonl(str(folder / "deposit.jsonl"))
    for name, deck in (("ligands.jsonl", ligands), ("deposit.jsonl", deposit)):
        if deck.snapshot_id() != pins[name]:
            raise ValueError(f"Deck changed: {name}")
    model = folder / "1tcd.bcif.gz"
    molsys = msm.convert(str(model))
    return tc, human, ligands, deposit, model, molsys


if __name__ == "__main__":
    tc, human, ligands, deposit, model, molsys = load_inputs(
        Path(__file__).resolve().parent
    )
    print(
        f"Sabueso {sab.__version__}. Inputs ready. Open tasks.md and use the Python prompt."
    )
