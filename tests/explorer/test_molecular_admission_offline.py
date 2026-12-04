"""Model input capture and explicit unknown correspondence need no renderer."""

import asyncio
import gzip
import hashlib
from pathlib import Path

import pytest

from sabueso.core.errors import ArgumentError
from sabueso.explorer import _molecular


def test_model_snapshot_is_detached_and_never_claims_card_identity(tmp_path):
    source = tmp_path / "local.pdb"
    original = b"HEADER    synthetic capture-only control\nEND\n"
    source.write_bytes(original)
    model = _molecular._Molecular(source)
    try:
        captured = model._capture()
        source.write_bytes(b"changed by the caller")
        assert captured.read_bytes() == original
        descriptor = model.descriptor()
        assert (
            descriptor["initial_input_digest"]
            == "sha256:" + hashlib.sha256(original).hexdigest()
        )
        assert descriptor["correspondence"] == "not_established"
        assert descriptor["client_url"] is None
        assert descriptor["initial_renderer_ready"] is None
        directory = captured.parent
    finally:
        asyncio.run(model.close())
    assert not directory.exists() and model.descriptor()["status"] == "closed"
    asyncio.run(model.close())


@pytest.mark.parametrize(
    "case",
    [
        "empty",
        "suffix",
        "encoded",
        "decoded",
        "invalid_gzip",
        "compressed_h5bdm",
        "oversize_h5bdm",
    ],
)
def test_model_admission_is_bounded_and_disposable(tmp_path, monkeypatch, case):
    monkeypatch.setattr(_molecular, "ENCODED_LIMIT", 128)
    monkeypatch.setattr(_molecular, "DECODED_LIMIT", 256)
    name, raw = {
        "empty": ("input.pdb", b""),
        "suffix": ("input.py", b"pass"),
        "encoded": ("input.bcif", b"x" * 129),
        "decoded": ("input.cif.gz", gzip.compress(b"x" * 257)),
        "invalid_gzip": ("input.pdb.gz", b"not gzip"),
        "compressed_h5bdm": ("input.h5bdm.gz", gzip.compress(b"archive")),
        "oversize_h5bdm": ("input.h5bdm", b"x" * 129),
    }[case]
    source = tmp_path / name
    source.write_bytes(raw)
    model = _molecular._Molecular(source)
    try:
        with pytest.raises((ArgumentError, OSError)):
            model._capture()
        directory = Path(model.directory.name) if model.directory else None
    finally:
        asyncio.run(model.close())
    assert source.read_bytes() == raw
    assert directory is None or not directory.exists()


@pytest.mark.parametrize(
    ("filename", "entry", "size", "accepted"),
    [
        ("input.h5bdm", "benzene_ensemble", 256, True),
        ("input.h5bdm", "benzene_ensemble", 257, False),
        ("input.h5bdm", None, 129, False),
        ("input.h5bdm", " ", 128, False),
        ("input.pdb", "benzene_ensemble", 128, False),
    ],
)
def test_named_study_limit_requires_an_explicit_h5bdm_entry(
    tmp_path, monkeypatch, filename, entry, size, accepted
):
    monkeypatch.setattr(_molecular, "ENCODED_LIMIT", 128)
    monkeypatch.setattr(_molecular, "NAMED_STUDY_LIMIT", 256)
    source = tmp_path / filename
    source.write_bytes(b"x" * size)
    model = _molecular._Molecular(source, entry=entry)
    try:
        if accepted:
            assert model._capture().read_bytes() == source.read_bytes()
        else:
            with pytest.raises(ArgumentError):
                model._capture()
    finally:
        asyncio.run(model.close())
