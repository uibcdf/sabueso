"""Launch the optional development desktop application."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from ._molecular import SAVED_DOCKING_SUFFIX


def main():
    parser = argparse.ArgumentParser(description="Explore retained Sabueso knowledge")
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--card", type=Path, help="Open a serialized Card JSON file")
    inputs.add_argument(
        "--reading", type=Path, help="Open an original saved exploration"
    )
    inputs.add_argument("--deck", type=Path, help="Open a stored Deck JSONL file")
    parser.add_argument(
        "--experimental-index",
        type=Path,
        help="Open --reading through its derived, read-only index",
    )
    parser.add_argument(
        "--experimental-scope",
        action="store_true",
        help="Reuse verified local workspaces through the read-only scope cache",
    )
    parser.add_argument(
        "--experimental-recovery",
        action="store_true",
        help="Keep a private verified recovery checkpoint under the output directory",
    )
    parser.add_argument(
        "--experimental-model",
        type=Path,
        help="Preview a local structure or BindingMT H5BDM file",
    )
    parser.add_argument(
        "--experimental-model-entry",
        help="Exact entry name in the supplied BindingMT H5BDM study",
    )
    parser.add_argument(
        "--sketcher-handoff",
        type=Path,
        help="Verified local MolSysSketcher BTS development ZIP for exact public captures",
    )
    parser.add_argument(
        "--sketcher-preparer",
        type=Path,
        help="Verified MolSysSketcher worker for optional retained ligand preparation",
    )
    parser.add_argument(
        "--experimental-sketcher-renderer",
        type=Path,
        help="Verified local renderer ZIP or resource prefix for first-time CCD preparation",
    )
    parser.add_argument(
        "--linked-sketcher-handoff",
        type=Path,
        help="Verified local 1BRS development binding for one exact Deck occurrence",
    )
    parser.add_argument(
        "--output-directory",
        type=Path,
        required=True,
        help="Directory for new saved readings",
    )
    parser.add_argument("--debug-port", type=int, help=argparse.SUPPRESS)
    parser.add_argument("--capture-directory", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.experimental_scope and args.experimental_index:
        parser.error("Choose either the indexed prototype or the scoped reader.")
    if args.experimental_recovery and (os.name != "posix" or args.experimental_index):
        parser.error(
            "Experimental recovery requires a POSIX host and a workspace reader."
        )
    if args.sketcher_preparer and (os.name != "posix" or not args.sketcher_handoff):
        parser.error(
            "The Sketcher worker requires a POSIX host and --sketcher-handoff."
        )
    if args.experimental_sketcher_renderer and not args.sketcher_preparer:
        parser.error("The experimental renderer requires --sketcher-preparer.")
    if args.experimental_index and (
        not args.reading
        or args.experimental_model
        or args.sketcher_handoff
        or args.linked_sketcher_handoff
    ):
        parser.error(
            "The indexed prototype requires --reading alone, without model or drawing providers."
        )
    saved_docking = (
        args.experimental_model
        and args.experimental_model.suffix.lower() == SAVED_DOCKING_SUFFIX
    )
    if args.experimental_model_entry is not None and not (
        saved_docking and args.experimental_model_entry.strip()
    ):
        parser.error(
            "--experimental-model-entry requires an H5BDM model and a nonempty name."
        )
    if (
        args.experimental_model
        and not saved_docking
        and not any((args.card, args.deck, args.reading))
    ):
        parser.error(
            "The bounded molecular preview requires --card, --deck or --reading."
        )
    from ._qt import _window

    with tempfile.TemporaryDirectory(prefix="sabueso-explorer-") as directory:
        bootstrap = Path(directory) / "bootstrap.json"
        command = [
            sys.executable,
            "-m",
            "sabueso.explorer._service",
            "--bootstrap",
            str(bootstrap),
            "--output-directory",
            str(args.output_directory.resolve()),
        ]
        if args.experimental_scope:
            command.append("--experimental-scope")
        if args.experimental_recovery:
            command.append("--experimental-recovery")
        if args.experimental_model_entry is not None:
            command.append(
                f"--experimental-model-entry={args.experimental_model_entry}"
            )
        for key in (
            "card",
            "reading",
            "deck",
            "experimental_model",
            "sketcher_handoff",
            "sketcher_preparer",
            "experimental_sketcher_renderer",
            "linked_sketcher_handoff",
            "experimental_index",
        ):
            path = getattr(args, key)
            if path:
                command.extend([f"--{key.replace('_', '-')}", str(path.resolve())])
        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE
            if args.experimental_recovery or args.sketcher_preparer
            else None,
        )
        clean_close = False
        try:
            deadline = time.monotonic() + 60
            while not bootstrap.exists():
                if process.poll() is not None:
                    raise SystemExit(
                        "The reading service could not start; inspect its diagnostic."
                    )
                if time.monotonic() >= deadline:
                    raise SystemExit(
                        "The reading service did not start within 60 seconds."
                    )
                time.sleep(0.05)
            configuration = json.loads(bootstrap.read_text())
            clean_close = _window(
                configuration["url"],
                args.debug_port,
                args.capture_directory,
                process,
                molecular_origin=configuration.get("molecular_origin"),
            )
        finally:
            if process.stdin is not None:
                try:
                    if clean_close and process.poll() is None:
                        from ._workspace_recovery import CLEAN_CLOSE

                        process.stdin.write(CLEAN_CLOSE)
                    process.stdin.close()
                except BrokenPipeError:
                    pass
            elif process.poll() is None:
                process.terminate()
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == "__main__":
    main()
