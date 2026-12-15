"""Check the two numbering axes of one PPI3D response without assigning contacts."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import sabueso as sab
from sabueso.core.curation import _THREE_TO_ONE
from sabueso.resolver import EntityResolver, FixtureUniProtClient

DIGESTS = {
    "links.json": "d2a62fa537c4697475d6398e9e8a976ee98b58e116691f2c75be390cbf8b607a",
    "contacts.json": "2775256a495c6044cb5c7c7e70b58744426c521c81abf9c6738ea3608ce621f5",
    "coordinates.pdb": "fc755a38157ed5e751d2db118873288046e6ec652a9aff89b3e2843d2f22bf5c",
}
INTERFACE = "protein_protein-1tcd-1-1tcd_A-1-1tcd_B-1.pdb"


def read(directory, name):
    raw = (directory / name).read_bytes()
    if sha256(raw).hexdigest() != DIGESTS[name]:
        raise ValueError(f"Different PPI3D input {name}")
    return raw


def keys(row, insertion):
    return (
        row["residue_number_in_sequence"],
        row["residue_number_in_structure"],
        row[insertion],
        row["residue_name"],
    )


def qualify(directory):
    links = json.loads(read(directory, "links.json"))
    if not all(
        links[k].endswith("/" + INTERFACE)
        for k in ("coordinates", "interface_residues_and_contacts")
    ):
        raise ValueError("Changed interface identifier")
    native = json.loads(read(directory, "contacts.json"))
    atoms = read(directory, "coordinates.pdb").decode("ascii").splitlines()
    positions = {}
    for atom in atoms:
        if atom.startswith("ATOM  ") and atom[12:16].strip() == "CA":
            locator = (atom[21], int(atom[22:26]), atom[26].strip())
            if locator in positions:
                raise ValueError("Ambiguous coordinate control")
            positions[locator] = _THREE_TO_ONE[atom[17:20]]
    fixtures = Path(__file__).resolve().parents[1] / "temp_data"
    card = sab.get_card(
        "P52270", resolver=EntityResolver(FixtureUniProtClient(fixtures))
    )
    sequence = card.get(canonical_sequence=True)
    output = {
        "interface": INTERFACE,
        "card_ref": card.pinned_ref(),
        "sha256": DIGESTS,
        "status": "numbering_conflict",
        "contacts": len(native["contacts"]),
        "sides": {},
    }
    for side, expected in (("A", 41), ("B", 38)):
        rows = [
            keys(r, "residue_insertion_code_in_structure")
            for r in native["interface_residues"][side]
        ]
        ends = [
            keys(c[side], "insertion_code_in_structure") for c in native["contacts"]
        ]
        reverse = [(b, a, i, n) for a, b, i, n in ends]
        direct = sum(x in rows for x in ends)
        swapped = sum(x in rows for x in reverse)
        if (
            len(rows) != expected
            or len(set(rows)) != expected
            or set(reverse) != set(rows)
            or direct != 0
            or swapped != 140
        ):
            raise ValueError("Reassess correspondence between provider tables")
        # A diagnostic check on two pre-existing axes. Never project a contact.
        for coord, index, icode, letter in rows:
            if (
                positions.get((side, coord, icode)) != letter
                or not 1 <= index <= len(sequence)
                or sequence[index - 1] != letter
            ):
                raise ValueError("Coordinate or sequence control failed")
        output["sides"][side] = {
            "interface_rows": len(rows),
            "direct": direct,
            "reversed": swapped,
        }
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    with patch(
        "socket.socket.connect", side_effect=AssertionError("Unexpected network read")
    ):
        print(
            json.dumps(qualify(parser.parse_args().directory), indent=2, sort_keys=True)
        )
