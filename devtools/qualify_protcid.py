"""Evaluate the public TIM chain-cluster download locally (Sabueso #10)."""

import argparse
import csv
import gzip
import json
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import Path

SHA256 = "6854d7caa31cee8e819f9c842997c79b84ead4623832d1abe6b064a975b6853c"
GROUP = "105522"
FLAGS = ("InASU", "InPDB", "InPisa")


def read_table(path):
    """Retain native values and physical line numbers on both axes."""
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != SHA256:
        raise ValueError("Different ProtCID capture")
    with gzip.GzipFile(fileobj=BytesIO(raw)) as stream:
        data = stream.read(200_000)
    if len(data) == 200_000:
        raise ValueError("Unexpected expanded size")
    summaries = {}
    details = defaultdict(list)
    reader = csv.DictReader(StringIO(data.decode("utf-8")), delimiter="\t")
    for row in reader:
        missing = {key for key, value in row.items() if value is None}
        # Summary rows end at MediumSurfaceArea. Name and Species are
        # present only on the observation rows in this download.
        summary_row = row["SuperGroupSeqID"] == GROUP and not row["PdbID"]
        if None in row or (
            missing and (not summary_row or missing != {"Name", "Species"})
        ):
            raise ValueError(f"Incomplete columns at line {reader.line_num}")
        cluster = row["ClusterID"]
        if not cluster.isdecimal():
            raise ValueError("Missing cluster identifier")
        if summary_row:
            if cluster in summaries:
                raise ValueError("Duplicate cluster summary")
            summaries[cluster] = row
        elif (
            row["SuperGroupSeqID"] == "(TIM)"
            and row["GroupSeqID"] in {"(TIM)", "(TIM);(TIM)"}
            and all(row[k] for k in ("PdbID", "InterfaceID", "CfGroupID"))
            and all(row[k] in {"0", "1"} for k in FLAGS)
        ):
            details[cluster].append((reader.line_num, row))
        else:
            raise ValueError(f"Unresolved observation at line {reader.line_num}")
    if not summaries or summaries.keys() != details.keys():
        raise ValueError("Summary and observation clusters differ")
    return summaries, details


def qualify(path):
    summaries, details = read_table(path)
    result = {
        "rule": "protcid_tim_recurrence@1",
        "sha256": SHA256,
        "group": GROUP,
        "clusters": {},
        "1TCD": [],
    }
    for cluster, rows in details.items():
        summary = summaries[cluster]
        entries = {r["PdbID"] for _, r in rows}
        forms = {r["CfGroupID"] for _, r in rows}
        pairs = Counter((r["PdbID"], r["InterfaceID"]) for _, r in rows)
        flagged = {
            key: len({r["PdbID"] for _, r in rows if r[key] == "1"}) for key in FLAGS
        }
        if (
            len(entries) != int(summary["#Entry/Cluster"])
            or len(forms) != int(summary["#CFG/Cluster"])
            or any(flagged[k] != int(summary[k]) for k in FLAGS)
        ):
            raise ValueError(f"Counts disagree for cluster {cluster}")
        result["clusters"][cluster] = {
            "rows": len(rows),
            "interfaces": len(pairs),
            "entries": len(entries),
            "crystal_forms": len(forms),
            "family_entries": int(summary["#Entry/Family"]),
            "family_crystal_forms": int(summary["#CFG/Family"]),
            "flagged_entries": flagged,
            "repeated_interfaces": [
                [pdb, interface, count]
                for (pdb, interface), count in pairs.items()
                if count > 1
            ],
        }
        for line, row in rows:
            if row["PdbID"] == "1tcd":
                result["1TCD"].append(
                    {
                        "line": line,
                        "cluster": cluster,
                        "group": row["GroupSeqID"],
                        "interface": row["InterfaceID"],
                        "crystal_form": row["CfGroupID"],
                        "flags": {k: row[k] for k in FLAGS},
                    }
                )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    report = qualify(parser.parse_args().capture)
    print(json.dumps(report, indent=2))
