"""Compare the legacy ligand flags with the entity rule on public inputs offline."""

import argparse
import json
import socket
from collections import Counter
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from sabueso import resolve_molecule_card, resolve_protein_card
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.ligand_investigation import RULE, declarations_by_component
from sabueso.core.snapshot import canonical_json
from sabueso.mappings.rcsb_structures import map_structure_entities
from sabueso.resolver import EntityResolver, FixtureRCSBClient, FixtureUniProtClient
from sabueso.tools.db.chembl import FixtureChEMBLClient
from sabueso.tools.db.pdb_ccd import FixtureCCDClient
from sabueso.tools.db.pdbe_kb import FixturePDBeKBClient

FIXTURES = Path(__file__).resolve().parents[1] / "temp_data"
PROTEINS = {
    "O75716": ("2BUJ",),
    "P00648": ("1BRS",),
    "P52270": ("1SUX", "1TCD", "2OMA", "2V5B", "3Q37", "4HHP"),
    "P60174": ("1HTI", "1KLG", "1WYI", "2VOM", "4UNK"),
    "Q9Y2T5": ("6LI0",),
}
CONTACTS = {"P52270", "P60174"}
COMPONENTS = ("BTS", "PGA", "SO4")
FLAG = "subject_of_investigation"
OPT_IN = {"investigation_flag_rule": RULE}


def _blocked(*args, **kwargs):
    raise AssertionError("The public ligand audit attempted network access.")


def _flag_values(flags, structure):
    return (
        {"value": flags[structure], "present": True}
        if structure in flags
        else {"present": False}
    )


def compare_flags(before, after, declarations):
    changes = {}
    for structure in sorted(before.keys() | after.keys()):
        old, new = _flag_values(before, structure), _flag_values(after, structure)
        if canonical_json(old) != canonical_json(new):
            changes[structure] = {
                "default": old,
                "opt_in": new,
                "opt_in_declarations": declarations.get(structure),
            }
    return {"compared": len(before.keys() | after.keys()), "changes": changes}


def _sites(card):
    legacy = {
        row["relationship_id"]: row
        for row in card.ligand_sites(investigation_flag_rule=None)["items"]
    }
    opted = {
        row["relationship_id"]: row for row in card.ligand_sites(**OPT_IN)["items"]
    }
    # The flag interpretation has no authority to change site membership.
    assert legacy.keys() == opted.keys()
    return [
        {
            "site_relationship_id": ref,
            "component_ref": new["ligand_ref"],
            **compare_flags(legacy[ref][FLAG], new[FLAG], new["investigation_flags"]),
        }
        for ref, new in sorted(opted.items())
    ]


def _crossings(card, deck):
    comparisons = []
    for molecule in deck.cards:
        legacy = card.explain_ligand(molecule.id, deck, investigation_flag_rule=None)[
            "items"
        ]
        opted = card.explain_ligand(molecule.id, deck, **OPT_IN)["items"]
        # Each public CCD Card occurs once in this Deck.
        assert len(legacy) <= 1 and len(opted) <= 1
        before = legacy[0] if legacy else None
        after = opted[0] if opted else None
        comparisons.append(
            {
                "molecule_card_ref": molecule.pinned_ref(),
                "default_member": before is not None,
                "opt_in_member": after is not None,
                **compare_flags(
                    before["crossing_inputs"]["structure_flags"] if before else {},
                    after["crossing_inputs"]["structure_flags"] if after else {},
                    after["item"]["investigation_flags"] if after else {},
                ),
                "default_structures_of_interest": (
                    before["item"]["structures_of_interest"] if before else []
                ),
                "opt_in_structures_of_interest": (
                    after["item"]["structures_of_interest"] if after else []
                ),
            }
        )
    return comparisons


def _card_record(card, deck, label, inputs):
    before = canonical_json(card.to_dict())
    sites = _sites(card)
    crossings = _crossings(card, deck)
    states = Counter()
    per_component = declarations_by_component(card)
    if per_component:
        access = card.access()
        for structures in per_component.values():
            for declarations in structures.values():
                for declaration in declarations:
                    row, full = access._resolve(declaration["location"])
                    assert (
                        f"pdb.ligand:{row['comp_id']}" == declaration["component_ref"]
                    )
                    assert canonical_json(row.get(FLAG)) == canonical_json(
                        declaration["value"]
                    )
                    if declaration["source_assertion_id"] is not None:
                        assert full["segments"][0]["value"] == "source_assertion_store"
                        assert (
                            full["segments"][1]["value"]
                            == declaration["source_assertion_id"]
                        )
                    states[declaration["state"]] += 1
    assert canonical_json(card.to_dict()) == before
    return {
        "input": label,
        "input_files": inputs,
        "card_ref": card.pinned_ref(),
        "declaration_states": states,
        "site_comparisons": sites,
        "crossing_comparisons": crossings,
    }


def _raw_rcsb(path):
    payload = json.loads(path.read_bytes())
    by_component = {}
    for entity in payload.get("nonpolymer_entities") or ():
        component = entity["rcsb_nonpolymer_entity_container_identifiers"][
            "nonpolymer_comp_id"
        ]
        scores = by_component.setdefault(component, Counter())
        for instance in entity.get("nonpolymer_entity_instances") or ():
            for score in (
                instance.get("rcsb_nonpolymer_instance_validation_score") or ()
            ):
                scores[score.get("is_subject_of_investigation") or "unstated"] += 1
    return {
        "file": path.relative_to(FIXTURES).as_posix(),
        "structure": payload["rcsb_id"],
        "native_scores_by_component": by_component,
        "components_with_positive_and_negative_scores": sorted(
            component
            for component, scores in by_component.items()
            if scores["Y"] and scores["N"]
        ),
    }


def _projection_control():
    """Inject an explicit negative alongside a real positive in a disposable copy."""
    path = "rcsb/1SUX.json"
    native = json.loads((FIXTURES / path).read_bytes())
    changed = deepcopy(native)
    (row,) = (
        entity
        for entity in changed["nonpolymer_entities"]
        if entity["rcsb_nonpolymer_entity_container_identifiers"]["nonpolymer_comp_id"]
        == "BTS"
    )
    score_key = "rcsb_nonpolymer_instance_validation_score"
    flag_key = "is_subject_of_investigation"
    instances = row["nonpolymer_entity_instances"]
    added = {flag_key: "N", "is_subject_of_investigation_provenance": None}
    instances.append({score_key: [added]})
    flags = [score[flag_key] for instance in instances for score in instance[score_key]]
    assert set(flags) == {"Y", "N"}
    before = map_structure_entities(native, "fixture", subjects=["P52270"])
    after = map_structure_entities(changed, "fixture", subjects=["P52270"])
    (mapped,) = (
        entity
        for assertion in after["source_assertions"]
        for entity in assertion["asserted_value"]["nonpolymer_entities"]
        if entity["comp_id"] == "BTS"
    )
    return {
        "synthetic": True,
        "copied_fixture": path,
        "component": "BTS",
        "added_score": added,
        "native_flags": flags,
        "mapped_flag": mapped[FLAG],
        "complete_mapping_unchanged": canonical_json(before) == canonical_json(after),
    }


def _audit():
    files = set()
    molecules = []
    for component in COMPONENTS:
        molecule, resolution = resolve_molecule_card(
            f"pdb.ligand:{component}",
            ccd_client=FixtureCCDClient(FIXTURES),
            chembl_client=FixtureChEMBLClient(FIXTURES),
            unichem=False,
        )
        assert resolution.status == "resolved" and molecule is not None
        files.add(f"pdb_ccd/{component}.json")
        molecules.append(molecule)
    deck = Deck(molecules)
    assert len(set(deck.ids())) == len(molecules)
    before = [canonical_json(molecule.to_dict()) for molecule in molecules]
    frozen = []
    for path in sorted((FIXTURES / "frozen_cards").glob("*.json")):
        name = path.relative_to(FIXTURES).as_posix()
        files.add(name)
        card = Card.from_dict(json.loads(path.read_bytes()))
        frozen.append(_card_record(card, deck, name, [name]))
    rebuilt = []
    for accession, entries in PROTEINS.items():
        inputs = [f"{accession}.json", *(f"rcsb/{entry}.json" for entry in entries)]
        if accession in CONTACTS:
            inputs.append(f"pdbe_kb/ligand_sites__{accession}.json")
        files.update(inputs)
        card, resolution = resolve_protein_card(
            f"uniprot:{accession}",
            structures=entries,
            ligand_sites=accession in CONTACTS,
            resolver=EntityResolver(
                FixtureUniProtClient(FIXTURES), rcsb_client=FixtureRCSBClient(FIXTURES)
            ),
            pdbe_kb_client=FixturePDBeKBClient(FIXTURES),
        )
        assert resolution.status == "resolved" and card is not None
        rcsb_entries = {
            assertion["source"]["record_id"]
            for assertion in card.source_assertion_store.to_list()
            if assertion["field_path"] == "relationships.has_structure"
            and assertion["source"]["name"] == "RCSB PDB"
        }
        assert rcsb_entries == set(entries)
        rebuilt.append(_card_record(card, deck, accession, inputs))
    assert before == [canonical_json(molecule.to_dict()) for molecule in molecules]
    raw = [
        _raw_rcsb(path)
        for path in sorted(
            [*(FIXTURES / "rcsb").glob("*.json"), *FIXTURES.glob("rcsb_*/rcsb/*.json")]
        )
    ]
    files.update(record["file"] for record in raw)
    return {
        "rule": RULE,
        "synthetic_projection_control": _projection_control(),
        "molecule_deck": [
            {"component": component, "card_ref": molecule.pinned_ref()}
            for component, molecule in zip(COMPONENTS, molecules, strict=True)
        ],
        "frozen_cards": frozen,
        "rebuilt_cards": rebuilt,
        "raw_rcsb_entries": raw,
        "input_sha256": {
            name: sha256((FIXTURES / name).read_bytes()).hexdigest()
            for name in sorted(files)
        },
    }


def audit():
    with ExitStack() as patches:
        for owner, name in (
            (socket, "create_connection"),
            (socket, "getaddrinfo"),
            (socket.socket, "connect"),
            (socket.socket, "connect_ex"),
        ):
            patches.enter_context(patch.object(owner, name, _blocked))
        return _audit()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = json.dumps(audit(), indent=2, sort_keys=True)
    if args.output is None:
        print(report)
    else:
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(report + "\n")


if __name__ == "__main__":
    main()
