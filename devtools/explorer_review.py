"""Verify and open the shared public Explorer review inputs in the active environment."""

import argparse
import hashlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

if __package__:
    from .verify_shared_data import shared_data_root, verify
else:
    from verify_shared_data import shared_data_root, verify

BUNDLE = "visual-receiving-2026-12-01"
MANIFEST = "c498eceb8e4cce44e277e873a258e7df0124f646619eac79071580623ed02290"
WORKFLOWS = "researcher-workflows-0.17.0"
WORKFLOW_MANIFEST = "877a0fcec771df34bc3913982022a3017a99ea377002508203bd05984e19aaf5"
WORKSPACES = {
    "sources": "sources/workspace-e1dd5b5fe0b55da8923bd5dc.json.gz",
    "comparison": "comparison/workspace-16689f0ff171d7045580af81.json.gz",
}
CASES = {
    **{key: ("reading", name) for key, name in WORKSPACES.items()},
    "bts": ("deck", "walkthrough/public-mixed-deck.jsonl"),
    "bts-reading": ("reading", "bts-publication-reading.json.gz"),
    "sites": ("reading", "site-comparison-reading.json.gz"),
    "ligands": ("deck", "public-pga-so4.jsonl"),
    "1brs": ("deck", "linked-1brs-deck.jsonl"),
}


def options(inputs, case):
    mode, name = CASES[case]
    if case in WORKSPACES:
        return {mode: inputs / name}
    result = {
        mode: inputs / name,
        "sketcher-handoff": inputs / "bts_handoff_20261124.zip",
    }
    if case in ("bts", "bts-reading", "ligands"):
        result["sketcher-preparer"] = inputs / "molsyssketcher-preparer.pyz"
    if case == "ligands":
        result["experimental-sketcher-renderer"] = inputs / "renderer"
    if case == "1brs":
        result["linked-sketcher-handoff"] = (
            inputs / "linked-1brs-native-controls-v1/site/sabueso-link.json"
        )
        result["experimental-scope"] = None
        result["experimental-model"] = inputs / "1tcd.pdb"
    return result


def check(opts):
    from sabueso.explorer._linked_sketcher import _LinkedSketcher
    from sabueso.explorer._service import _Service
    from sabueso.explorer._sketcher import _Sketcher
    from sabueso.explorer._sketcher_preparation import WORKER_SHA256

    with tempfile.TemporaryDirectory() as tmp:
        service = _Service(Path(tmp))
        if handoff := opts.get("sketcher-handoff"):
            service.sketcher = _Sketcher(
                handoff, opts.get("experimental-sketcher-renderer")
            )
        if worker := opts.get("sketcher-preparer"):
            if hashlib.sha256(worker.read_bytes()).hexdigest() != WORKER_SHA256:
                raise ValueError("Unrecognized preparation worker")
        if linked := opts.get("linked-sketcher-handoff"):
            service.linked_sketcher = _LinkedSketcher(linked)
        panel = (
            service.load_deck(opts["deck"].read_bytes())
            if "deck" in opts
            else service.load_reading(opts["reading"])
        )
        if not panel:
            raise ValueError("The original review input did not restore a reading")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", nargs="?", choices=CASES)
    parser.add_argument(
        "--data-root",
        type=Path,
        default=shared_data_root(),
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Open the inputs in the service without starting Qt or running a worker.",
    )
    parser.add_argument(
        "--output-parent",
        type=Path,
        help="Parent directory for private session outputs",
    )
    args = parser.parse_args()
    root = (args.data_root / "explorer").resolve()
    verified = set()

    def inputs(case):
        folder, expected = (
            (WORKFLOWS, WORKFLOW_MANIFEST) if case in WORKSPACES else (BUNDLE, MANIFEST)
        )
        bundle = (root / folder).resolve()
        if folder not in verified:
            verify(bundle, expected)
            verified.add(folder)
        return bundle if case in WORKSPACES else bundle / "inputs"

    if args.check:
        for case in [args.case] if args.case else CASES:
            check(options(inputs(case), case))
            print(f"Verified {case}", flush=True)
        return
    if not args.case or not args.output_parent:
        parser.error("Choose a case and --output-parent for saved readings.")
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        parser.error("Use a graphical Linux session or run --check.")
    parent = args.output_parent.resolve()
    launch = options(inputs(args.case), args.case)
    if parent.is_relative_to(root):
        parser.error("Keep new session outputs outside the original bundle.")
    parent.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix=f"review-{args.case}-", dir=parent))
    print(f"Saving readings in {folder}", flush=True)
    command = [
        sys.executable,
        "-m",
        "sabueso.explorer",
        "--output-directory",
        str(folder),
    ]
    for key, value in launch.items():
        command.append(f"--{key}")
        if value is not None:
            command.append(str(value))
    subprocess.run(command, cwd=folder, check=True)


if __name__ == "__main__":
    main()
