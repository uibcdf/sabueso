"""Canonical physical seal verification for packed Card readers."""

import hashlib
from dataclasses import dataclass
from json.encoder import encode_basestring

from .errors import StorageError
from .snapshot import ALGORITHM, canonical_json

_SEALED_MEMBERS = {
    "format",
    "producer",
    "representation",
    "logical_bytes",
    "root",
    "values",
    "digests",
    "bundle_digest",
}
_REPRESENTATIONS = {
    "sabueso.card_exploration@24": "shared_exploration_values@6",
    "sabueso.card_exploration@36": "shared_exploration_values@12",
}


@dataclass(frozen=True)
class _SharedWireBinding:
    bundle: dict
    members: dict
    digest: str


def _bind_enclosed_card(bundle):
    """Return one canonical encoding and its physical checks for this packet."""
    if (
        type(bundle) is not dict
        or bundle.keys() != _SEALED_MEMBERS
        or type(bundle["format"]) is not str
        or bundle["format"] not in _REPRESENTATIONS
        or bundle["representation"] != _REPRESENTATIONS[bundle["format"]]
    ):
        return None
    values = bundle["values"]
    if (
        type(values) is not dict
        or not values
        or any(type(key) is not str for key in values)
    ):
        return None
    wire = bytearray()
    try:
        members, actual = _physical_digests(bundle, values, wire=wire)
    except StorageError:
        # The whole workspace must still be checked before the native reader
        # reports a malformed record. Publish only a complete encoding.
        return None
    return wire, _SharedWireBinding(bundle, members, actual)


def _physical_digests(bundle, values, *, wire=None):
    """Verify record seals and hash the same canonical bytes into both bindings."""
    members = {}
    outer = hashlib.new(ALGORITHM, b"{")
    if wire is not None:
        # The closed format places the sealed digest first and values last.
        wire.extend(
            b'{"bundle_digest":'
            + canonical_json(bundle["bundle_digest"]).encode("utf-8")
            + b","
        )
    separator = b""
    for key in sorted(bundle.keys() - {"bundle_digest", "values"}):
        field = canonical_json(bundle[key]).encode("utf-8")
        if key != "digests":
            members[key] = f"{ALGORITHM}:{hashlib.new(ALGORITHM, field).hexdigest()}"
        prefix = separator + encode_basestring(key).encode("utf-8") + b":"
        outer.update(prefix)
        outer.update(field)
        if wire is not None:
            wire.extend(prefix)
            wire.extend(field)
        separator = b","

    # The closed outer key set places values last. Each verified value ID is
    # ASCII without JSON escapes, so the entry can reuse the encoded record.
    outer.update(b',"values":{')
    if wire is not None:
        wire.extend(b',"values":{')
    pool = hashlib.new(ALGORITHM, b"{")
    separator = b""
    for key in sorted(values):
        record = values[key]
        if type(record) is not dict:
            raise StorageError("Shared exploration value digest differs.")
        record_wire = canonical_json(record).encode("utf-8")
        expected = f"SV_{ALGORITHM}:{hashlib.new(ALGORITHM, record_wire).hexdigest()}"
        if key != expected:
            raise StorageError("Shared exploration value digest differs.")
        entry = separator + b'"' + expected.encode("ascii") + b'":' + record_wire
        pool.update(entry)
        outer.update(entry)
        if wire is not None:
            wire.extend(entry)
        separator = b","
    pool.update(b"}")
    outer.update(b"}}")
    if wire is not None:
        wire.extend(b"}}")
    members["values"] = f"{ALGORITHM}:{pool.hexdigest()}"
    return members, f"{ALGORITHM}:{outer.hexdigest()}"
