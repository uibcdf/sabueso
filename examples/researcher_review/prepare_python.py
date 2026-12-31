"""Prepare public inputs for the independent Python review from the checkout."""

import argparse
import json
import subprocess
from contextlib import ExitStack
from importlib.metadata import version
from pathlib import Path
from shutil import copyfile
from unittest.mock import patch

from examples.researcher_review.prepare import forbidden, sha256
from examples.user_journeys.tctim_ligands import capture
from sabueso import get_card, get_deck
from sabueso.resolver import EntityResolver, FixtureRCSBClient, FixtureUniProtClient

HERE = Path(__file__).resolve().parent


def prepare(fixtures, output):
    """Write the participant files and an integrity manifest in an empty directory."""
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ValueError("Choose a new or empty output directory")
    notice = fixtures / "NOTICE.md"
    if not notice.is_file():
        raise ValueError("The public fixture NOTICE.md is required")
    checkout = HERE.parents[1]
    commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=checkout, text=True
    ).strip()
    dirty = bool(
        subprocess.check_output(["git", "status", "--porcelain"], cwd=checkout)
    )
    models = fixtures / "rcsb_structural_context"
    with ExitStack() as stack:
        for target in (
            "socket.getaddrinfo",
            "socket.create_connection",
            "socket.socket.connect",
            "socket.socket.connect_ex",
        ):
            stack.enter_context(patch(target, forbidden))
        tc, ligands, _ = capture(fixtures)
        uniprot = FixtureUniProtClient(fixtures)
        human = get_card("P60174", resolver=EntityResolver(uniprot))
        deposit = get_deck(
            "1TCD",
            rcsb_client=FixtureRCSBClient(models),
            uniprot_client=uniprot,
        )

    output.mkdir(parents=True, exist_ok=True)
    pins = {}
    for name, card in (("tc.json", tc), ("human.json", human)):
        card.to_json(str(output / name))
        pins[name] = card.pinned_ref()
    for name, deck in (("ligands.jsonl", ligands), ("deposit.jsonl", deposit)):
        deck.to_jsonl(str(output / name))
        pins[name] = deck.snapshot_id()
    for source, name in (
        (models / "coordinates/1tcd.bcif.gz", "1tcd.bcif.gz"),
        (notice, "SOURCE_NOTICE.md"),
        (HERE / "start.py", "start.py"),
        (HERE / "tasks.md", "tasks.md"),
    ):
        copyfile(source, output / name)

    manifest = {
        "format": "sabueso.python_review_inputs@1",
        "source_commit": commit,
        "source_tree_dirty": dirty,
        "versions": {name: version(name) for name in ("sabueso", "molsysmt")},
        "preparation_sha256": sha256(Path(__file__)),
        "sha256": {path.name: sha256(path) for path in sorted(output.iterdir())},
        "pins": pins,
        "acceptance": "pending_independent_review",
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    files = sorted(output.iterdir())
    (output / "SHA256SUMS").write_text(
        "".join(f"{sha256(path)}  {path.name}\n" for path in files)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path, default=Path("temp_data"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    prepare(args.fixtures, args.output)
