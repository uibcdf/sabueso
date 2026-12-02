"""Observe grouped ligand flags using synthetic source records and no acquisition."""

import argparse
import json
import os
import subprocess
import sys
from itertools import product
from pathlib import Path

from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.relationship_store import make_relationship
from sabueso.core.snapshot import canonical_json
from sabueso.core.source_assertion_store import make_source_assertion

PROTEIN = "uniprot:P52270"
STRUCTURE = "pdb:1SUX"
ANCHOR = "inchikey:ABCDEFGHIJKLMN-AAAAAAAAAA-N"
BTS = "pdb.ligand:BTS"
FLAGS = (True, False, None)


def add(card, subject, predicate, target, qualifiers, asserted, source):
    record_ref = subject if predicate == "same_as" else target
    record = record_ref.split(":", 1)[1]
    statement = make_source_assertion(
        f"relationships.{predicate}",
        asserted,
        source,
        record,
        "synthetic audit",
        subject_ref=subject,
    )
    assertion_id = card.source_assertion_store.add(statement)
    relation = make_relationship(subject, predicate, target, qualifiers, [assertion_id])
    card.relationship_store.add(relation)
    return assertion_id


def captures(occurrences):
    protein = Card(
        meta={"card_id": f"sabueso:protein:{PROTEIN}", "entity_type": "protein"}
    )
    molecule = Card(
        meta={
            "card_id": f"sabueso:small_molecule:{ANCHOR}",
            "entity_type": "small_molecule",
        }
    )
    qualifiers = {"ligands": occurrences}
    structure_assertion = add(
        protein, PROTEIN, "has_structure", STRUCTURE, qualifiers, qualifiers, "RCSB PDB"
    )
    for code in dict.fromkeys(occurrence["comp_id"] for occurrence in occurrences):
        ligand = f"pdb.ligand:{code}"
        add(molecule, ligand, "same_as", ANCHOR, {}, {"object_ref": ANCHOR}, "PDB CCD")
        site = {
            "numbering": "uniprot",
            "residues": [{"start": 71, "end": 71, "residue": "ARG"}],
        }
        add(
            protein,
            PROTEIN,
            "has_ligand_site",
            ligand,
            site,
            {"object_ref": ligand, "qualifiers": site},
            "PDBe-KB",
        )
    return protein, molecule, structure_assertion


def observe(card, molecule, structure_assertion, records):
    before = canonical_json(card.to_dict())
    explanation = card.explain_ligand(
        molecule.id, Deck([molecule]), investigation_flag_rule=None
    )["items"][0]
    sites = card.ligand_sites(investigation_flag_rule=None)["items"]
    for item in sites:
        assert item["structure_support"]["relationship_ids"]
    stored = card.source_assertion_store.get(structure_assertion)["asserted_value"]
    assert stored["ligands"] == records
    assert canonical_json(card.to_dict()) == before
    return {
        "card_ref": card.pinned_ref(),
        "crossing_flag": explanation["crossing_inputs"]["structure_flags"][STRUCTURE],
        "crossing_lists_structure_of_interest": STRUCTURE
        in explanation["item"]["structures_of_interest"],
        "site_flags": {
            site["ligand_ref"]: site["subject_of_investigation"][STRUCTURE]
            for site in sites
        },
        "original_assertion_id": structure_assertion,
    }


def occurrence(code, index, flag):
    return {
        "comp_id": code,
        "subject_of_investigation": flag,
        "instances": [{"asym_id": f"L{index}"}],
    }


def alias_case():
    records = [occurrence("BTS", 1, True), occurrence("SO4", 2, False)]
    return observe(*captures(records), records)


def audit():
    runs = []
    for length in (1, 2, 3):
        for flags in product(FLAGS, repeat=length):
            records = [
                occurrence("BTS", index, flag) for index, flag in enumerate(flags)
            ]
            runs.append({"flags": flags, **observe(*captures(records), records)})
    missing = occurrence("BTS", 1, None)
    del missing["subject_of_investigation"]
    absent = observe(*captures([missing]), [missing])

    # The two CCD identities are linked to one synthetic anchor explicitly.
    # Seeds vary Python's set order while the exact Card inputs stay fixed.
    aliases = {}
    for seed in (0, 1, 2, 3, 4, 5):
        result = subprocess.run(
            [sys.executable, "-B", __file__, "--alias-case"],
            check=True,
            stdout=subprocess.PIPE,
            text=True,
            env={**os.environ, "PYTHONHASHSEED": str(seed)},
        )
        aliases[str(seed)] = json.loads(result.stdout)
    return {
        "synthetic": True,
        "ordered_cases": runs,
        "missing_flag": absent,
        "distinct_components_at_one_anchor_by_hash_seed": aliases,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--alias-case", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = alias_case() if args.alias_case else audit()
    text = json.dumps(result, indent=2)
    if args.output is None:
        print(text)
    else:
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(text + "\n")


if __name__ == "__main__":
    main()
