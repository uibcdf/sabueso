"""Identify the installed build and, for explicit attribution, its editable tree."""

from __future__ import annotations

import json
import os
import re
import subprocess
from importlib import metadata
from pathlib import Path
from urllib.parse import unquote

_ROOT = Path(__file__).resolve().parents[2]


def _git_status(root):
    # A caller may run inside another repository or a Git hook. Never let
    # its index, work tree or repository variables select Sabueso's source.
    return subprocess.run(
        [
            "git",
            "--no-optional-locks",
            "-c",
            "core.fsmonitor=false",
            "status",
            "--porcelain=v2",
            "--branch",
            "--no-ahead-behind",
            "--untracked-files=normal",
            "--",
            "sabueso",
            "pyproject.toml",
        ],
        cwd=root,
        env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
        capture_output=True,
        check=True,
        timeout=2,
    ).stdout


def _checkout(version):
    """Return only revision facts. Never retain paths, branch names or Git output."""
    try:
        direct = metadata.distribution("sabueso").read_text("direct_url.json")
        origin = json.loads(direct) if direct else None
    except (metadata.PackageNotFoundError, OSError, ValueError):
        return None
    if not isinstance(origin, dict) or not isinstance(origin.get("dir_info"), dict):
        return None
    if origin["dir_info"].get("editable") is not True:
        return None
    url = origin.get("url")
    if not isinstance(url, str) or unquote(url.rstrip("/")) != unquote(_ROOT.as_uri()):
        return {"status": "checkout_mismatch"}
    if not (_ROOT / ".git").exists():
        return {"status": "unavailable"}
    try:
        lines = _git_status(_ROOT).splitlines()
    except (OSError, subprocess.SubprocessError):
        return {"status": "unavailable"}
    prefix = b"# branch.oid "
    oid = next(
        (line.removeprefix(prefix) for line in lines if line.startswith(prefix)), b""
    )
    if not re.fullmatch(rb"[0-9a-f]{40}|[0-9a-f]{64}", oid):
        return {"status": "unavailable"}
    commit = oid.decode("ascii")
    build = re.search(r"\.g([0-9a-f]{7,64})(?:\.|$)", version)
    return {
        "status": "observed",
        "commit": commit,
        "package_modified": any(not line.startswith(b"# ") for line in lines),
        "build_commit_matches": commit.startswith(build[1]) if build else None,
    }


def producer(*, inspect_checkout=False):
    from sabueso import __version__

    record = {
        "name": "sabueso",
        "version": __version__,
        "version_basis": "runtime_package_metadata",
    }
    if inspect_checkout:
        checkout = _checkout(__version__)
        if checkout is not None:
            record["editable_at_run_start"] = checkout
    return record
