"""Offline 1SUX qualification using the shared ROAD, PDBe and Q-BioLiP originals."""

import argparse
import csv
import io
import json
import re
import socket
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import pyunitwizard as puw

import sabueso as sab
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import road

FILES = {
    "pdbe.json": "9a93da201770abca6de230264165ac316ea36c28d1206687d87c11fd2b2ca4d1",
    "qbio.csv": "548aff35f08d704258a78601f355a473d07775b4035a203b796d2b869e19ae88",
    "qbio_pdb.html": "af77c341a4ae56bb77c3d3bce9ba818282269d0bfc9c940c95d3f507bb404bb4",
}


def original(directory, name):
    data = (directory / name).read_bytes()
    if sha256(data).hexdigest() != FILES[name]:
        raise ValueError(f"Changed 1SUX input {name}. Review this capture separately.")
    return data.decode("utf-8")


def pdbe(directory, ligand):
    """Only the bound instance in the checked PDBe response, excluding waters."""

    def key(row):
        return (
            row["chem_comp_id"],
            row["chain_id"],
            row["author_residue_number"],
            row["author_insertion_code"].strip() or None,
        )

    (entry,) = json.loads(original(directory, "pdbe.json"))["1sux"]
    (instance,) = entry["composition"]["ligands"]
    if entry["bm_id"] != "bm8" or key(instance) != ligand:
        raise ValueError("Wrong PDBe bound molecule.")
    residues, waters = set(), set()
    for contact in entry["interactions"]:
        if key(contact["begin"]) != ligand:
            raise ValueError("Unexpected PDBe contact origin.")
        code, chain, number, insertion = key(contact["end"])
        (waters if code == "HOH" else residues).add((chain, number, insertion))
    return sorted(residues), sorted(waters)


def qbiolip(directory, ligand):
    """The HTML result supplies the PDB locator omitted from the CSV."""
    rows = list(csv.DictReader(io.StringIO(original(directory, "qbio.csv"))))
    html = original(directory, "qbio_pdb.html")
    native, _ = json.JSONDecoder().raw_decode(html.split("var data1=", 1)[1])
    comp, chain, number, insertion = ligand
    locator = f"1sux_1_{comp}_{number}{insertion or ''}_{chain}"
    (hit,) = [r for r in native if r["Ligand"]["ligdetail_pdb"] == locator]
    (row,) = [r for r in rows if r["Ligand Filename"] == hit["Ligand"]["ligdetail"]]
    if (
        row["Assembly ID"] != "1sux_1"
        or row["PDB ID"] != "1sux"
        or row["Uniprot ID"] != "P52270"
        or row["Ligand ID"] != comp
        or row["Site"] != hit["Ligand"]["site"]
        or row["Relevant"] != "yes"
        or row["Q-BioLiP ID"] != "BL554375"
        or hit["Receptor"]["QBioLiP"] != "Q" + row["Q-BioLiP ID"]
        or row["Binding Site PDB"].split() != hit["Complex"]["bs_pdb"].split()
    ):
        raise ValueError("Unexpected Q-BioLiP instance or residue axis.")
    sites = []
    for label in row["Binding Site PDB"].split():
        match = re.fullmatch(r"(\w+):[A-Z](-?\d+)([A-Z]?)", label)
        if not match:
            raise ValueError("Unsupported residue in this control.")
        sites.append((match[1], int(match[2]), match[3] or None))
    other = [
        r["Ligand Filename"]
        for r in rows
        if r["Ligand ID"] == "SO4" and r["Relevant"] == "no"
    ]
    return sorted(sites), other


def compare(directory):
    with patch.object(
        socket.socket,
        "connect",
        side_effect=AssertionError("Unexpected network access"),
    ):
        with sab.RetrievalArchive(directory / "road.sqlite").replaying():
            card = sab.get_card(
                "P52270", road=True, resolver=EntityResolver(FixtureUniProtClient())
            )
            binding = card.get(road_sites=True, output="both")
            (site,) = binding.value
            (fact,) = binding.sources
            replay = road.get_sites("P52270")
            if (
                binding.status != "known"
                or site["site_id"] != "1SUX_B401BTS"
                or replay["acquisition_trace"]["records"][0]["network_attempts"]
            ):
                raise ValueError("Unexpected ROAD replay.")
    ligand = tuple(
        site["ligand"][k] for k in ("comp_id", "chain", "number", "insertion_code")
    )
    residues = sorted(
        (r["chain"], r["number"], r["insertion_code"]) for r in site["binding_residues"]
    )
    contacts, waters = pdbe(directory, ligand)
    other, sulfates = qbiolip(directory, ligand)
    if (
        residues != contacts
        or len(contacts) != 3
        or len(waters) != 2
        or set(contacts) - set(other) != {("A", 75, None)}
        or len(other) != 2
        or len(sulfates) != 7
        or site["site_category"] != "allosteric"
        or puw.get_value(site["minimum_distance"], to_unit="angstrom") != 6.62
    ):
        raise ValueError("The three provider definitions need review.")
    return {
        "comparison": "1sux_bts_pdb_labels@1",
        "scope": "PDB entry, CCD, chain, author number and insertion code. Assembly equivalence unverified.",
        "ligand": ligand,
        "road": {
            "id": site["site_id"],
            "assertion": fact.assertion_id,
            "binding": residues,
            "functional": site["functional_residues"],
            "category": site["site_category"],
            "minimum_distance": card.get("annotations.road_sites")["value"][0][
                "minimum_distance"
            ],
            "table_sha256": replay["checksum"],
        },
        "pdbe": {"id": "bm8", "contacts": contacts, "water": waters},
        "q_biolip": {
            "id": "BL554375",
            "assembly": "1sux_1",
            "site": "BS06",
            "binding": other,
            "sulfates_marked_irrelevant": sulfates,
        },
        "input_sha256": FILES,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(compare(parser.parse_args().directory), indent=2, sort_keys=True))
