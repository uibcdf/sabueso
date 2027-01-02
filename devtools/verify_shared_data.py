"""Verify the local copies of development bundles pinned in devguide/README.md."""

import argparse
import hashlib
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def shared_data_root():
    """Use the configured site root, an existing local copy or Ixtlilton's mount."""
    if configured := os.environ.get("SABUESO_DATA_ROOT"):
        return Path(configured)
    local = ROOT / "local_data"
    if local.is_dir():
        return local
    return Path("/fast_data_2/MolI/sabueso/local_data")


def verify(bundle, expected):
    bundle = bundle.resolve()
    index = bundle / "SHA256SUMS"
    if index.is_symlink():
        raise ValueError(f"Unexpected manifest link for {bundle.name}")
    manifest = index.read_bytes()
    if hashlib.sha256(manifest).hexdigest() != expected:
        raise ValueError(f"Unexpected manifest for {bundle.name}")
    seen = set()
    size = 0
    for line in manifest.decode().splitlines():
        digest, relative = line.split("  ", 1)
        member = Path(relative)
        path = (bundle / member).resolve()
        if (
            member.is_absolute()
            or ".." in member.parts
            or not path.is_relative_to(bundle)
            or path == index
            or path in seen
        ):
            raise ValueError(f"Invalid payload path {relative}")
        seen.add(path)
        checksum = hashlib.sha256()
        with path.open("rb") as stream:
            while chunk := stream.read(1024 * 1024):
                checksum.update(chunk)
                size += len(chunk)
        if checksum.hexdigest() != digest:
            raise ValueError(f"Changed payload {path}")
    if not seen:
        raise ValueError(f"Empty manifest for {bundle.name}")
    return len(seen), size


def inventory():
    text = (ROOT / "devguide/README.md").read_text(encoding="utf-8")
    table = text.split("| Shared bundle path |", 1)[1].split("\n\n", 1)[0]
    entries = {}
    for row in table.splitlines()[2:]:
        _, name, _, size, checksum, _ = row.split("|")
        name = name.strip().strip("`")
        checksum = checksum.strip().strip("`")
        if (
            not re.fullmatch(r"[a-z0-9_./-]+", name)
            or ".." in name
            or name.startswith("/")
            or name in entries
            or not re.fullmatch("[0-9a-f]{64}", checksum)
        ):
            raise ValueError(f"Invalid bundle record {name}")
        entries[name] = (checksum, int(size.replace(",", "")))
    if not entries:
        raise ValueError("Missing shared data inventory")
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=shared_data_root())
    args = parser.parse_args()
    entries = inventory()
    root = args.data_root.resolve()
    files = 0
    for name, (digest, size) in entries.items():
        bundle = (root / name).resolve()
        if not bundle.is_relative_to(root):
            raise ValueError(f"Bundle outside the shared data root: {name}")
        count, actual = verify(bundle, digest)
        if actual != size:
            raise ValueError(f"{name} has {actual} payload bytes, expected {size}")
        files += count
    print(f"Verified {len(entries)} bundles and {files} payload files")


if __name__ == "__main__":
    main()
