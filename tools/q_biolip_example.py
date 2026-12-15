"""Invented paired search rows for schema coverage and offline tests."""

import csv
import io
import json

from sabueso.mappings.q_biolip import COLUMNS


def row(index=1, *, accession="P52270", relevant=True, label="XYZ", assembly="1"):
    key = "9zzz_" + assembly
    locator = key + "_" + label + "_"
    return {
        "Receptor": {
            "QBioLiP": "QBL" + str(index),
            "PDB_id": "9zzz",
            "assembly": key,
            "resolution": "2.0",
            "stoichiometry": "Dimer",
            "uniprot": accession,
            "pubmed": "123;456",
            "assemblydetail": "Test assembly",
        },
        "Ligand": {
            "ligname": label,
            "site": "BS01",
            "ligdetail": locator + "F",
            "ligdetail_pdb": locator + "402B_A1",
        },
        "Complex": {
            "interaction": "1",
            "relvant": "1" if relevant else "0",
            "bs": "Z:S2 G3 X:Y15 ",
            "bs_pdb": "A:S-1 G2A B:Y31 ",
        },
        "Affinity": {"BindingMOAD": "ic50=1uM", "pdbbind": "N/A", "bindingdb": "N/A"},
    }


def documents(*rows):
    page = []
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(COLUMNS)
    for record in rows:
        r, ligand, c, a = (
            record[key] for key in ("Receptor", "Ligand", "Complex", "Affinity")
        )
        name = r["uniprot"]
        if "_" in name:
            name = name.split("_")[0] + "..."
        page.append({**record, "Receptor": {**r, "uniprot": name}})
        writer.writerow(
            [
                r["QBioLiP"][1:],
                r["PDB_id"],
                r["assembly"],
                r["stoichiometry"],
                r["resolution"],
                r["uniprot"],
                r["assemblydetail"],
                ligand["ligname"],
                ligand["site"],
                ligand["ligdetail"],
                r["pubmed"],
                "yes" if c["interaction"] == "1" else "no",
                "yes" if c["relvant"] == "1" else "no",
                c["bs"],
                c["bs_pdb"],
                a["BindingMOAD"],
                " ",
                " ",
            ]
        )
    html = (
        f"<strong>{len(page)}</strong> records returned with your search. "
        "<a href=/Q-BioLiP/tmp/Q-BioLiP_123.csv>Click here to download CSV file</a>"
        f"<script>var data1={json.dumps(page)};</script>"
    )
    return html.encode(), stream.getvalue().encode()


def write(directory, *rows, identifier="P52270"):
    from sabueso.tools.db.q_biolip import FixtureQBioLiPClient

    html, table = documents(*rows)
    (directory / (identifier + ".html")).write_bytes(html)
    (directory / (identifier + ".csv")).write_bytes(table)
    return FixtureQBioLiPClient(directory)
