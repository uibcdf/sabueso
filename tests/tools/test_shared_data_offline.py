"""Check pinned development bundles without depending on a workstation mount."""

import hashlib

import pytest

from devtools.verify_shared_data import verify


def test_bundle_manifest_uses_only_relative_payload_paths(tmp_path):
    payload = tmp_path / "data.txt"
    payload.write_bytes(b"test")
    digest = hashlib.sha256(payload.read_bytes()).hexdigest()
    manifest = tmp_path / "SHA256SUMS"
    for name in ("data.txt", str(payload), "folder/../data.txt", "../other"):
        manifest.write_text(f"{digest}  {name}\n")
        expected = hashlib.sha256(manifest.read_bytes()).hexdigest()
        if name == "data.txt":
            assert verify(tmp_path, expected) == (1, 4)
        else:
            with pytest.raises(ValueError, match="Invalid payload path"):
                verify(tmp_path, expected)
