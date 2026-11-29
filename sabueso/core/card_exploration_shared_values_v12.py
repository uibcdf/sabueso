"""Versioned sharing for explicit knowledge-comparison exploration @35, independent of identity.

The representation keeps every logical value and list occurrence. Its Merkle
records share storage only; equal records never establish molecular identity.
Original exploration verifiers receive the complete logical views unchanged.
"""

import hashlib
import math
from dataclasses import dataclass
from functools import lru_cache
from json.encoder import encode_basestring

from .errors import ArgumentError, StorageError
from .snapshot import ALGORITHM, canonical_json, digest

FORMAT = "sabueso.card_exploration@36"
RULE = "shared_exploration_values@12"
VERIFIER = "shared_exploration_values_binding@12"
LOGICAL_LIMIT = 256 * 1024**2
PACK_THRESHOLD = 16 * 1024**2
MIN_SAVING = 1024**2
TEXT_THRESHOLD = 256
MEMO_LIMIT = 4096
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
BASE_FORMATS = {"sabueso.card_exploration@35"}
BASE_MEMBERS = {
    "format",
    "producer",
    "root_view_ref",
    "root_navigation_ref",
    "cards",
    "inputs",
    "objects",
    "locations",
    "views",
    "navigation",
    "capabilities",
    "presentation_metadata",
    "knowledge_comparison_access_origins",
    "molecule_activity_crossings",
    "molecule_activity_operations",
    "molecule_activity_root_returns",
}
HEADER_NAVIGATIONS = {
    "protein_context_links@1",
    "knowledge_comparison_links@1",
    "variant_context_links@1",
    "clinical_context_links@1",
    "disease_association_context_links@1",
    "molecule_activity_context_links@1",
    "literature_context_links@1",
    "bioactivity_context_links@1",
    "structure_declaration_context_links@3",
    "assembly_generation_links@3",
    "assembly_component_list_links@1",
    "assembly_component_detail_links@1",
    "retained_context_links@5",
    "retained_context_links@6",
    "retained_context_links@7",
    "retained_context_links@8",
}


def _require(condition, message):
    if not condition:
        raise StorageError(message)


def _check_size(size, limit):
    if limit is not None and size > limit:
        raise ArgumentError(
            f"Exploration requires at least {size} logical JSON bytes, exceeding "
            f"max_logical_bytes={limit}; increase max_logical_bytes explicitly "
            "or pass max_logical_bytes=None deliberately. No partial result is returned."
        )


def _scalar_size(value):
    if type(value) is str:
        return len(encode_basestring(value).encode("utf-8"))
    if isinstance(value, float):
        _require(math.isfinite(value), "Nonfinite shared exploration value.")
    _require(
        value is None or isinstance(value, (str, bool, int, float)),
        "Unsupported shared exploration scalar.",
    )
    return len(canonical_json(value).encode("utf-8"))


def measure(value, limit=LOGICAL_LIMIT):
    """Count canonical logical bytes without constructing the expanded JSON text."""
    memo, active, scalars = {}, set(), {}

    def visit(node):
        if not isinstance(node, (dict, list, tuple)):
            _require(
                node is None or isinstance(node, (str, bool, int, float)),
                "Unsupported shared exploration scalar.",
            )
            key = (type(node), float(node).hex() if isinstance(node, float) else node)
            if key not in scalars:
                scalars[key] = _scalar_size(node)
            return scalars[key]
        identity = id(node)
        if identity in memo:
            return memo[identity]
        _require(identity not in active, "Cyclic logical exploration value.")
        active.add(identity)
        if isinstance(node, dict):
            _require(
                all(isinstance(key, str) for key in node),
                "Shared exploration mappings require string keys.",
            )
            size = 2 + max(0, len(node) - 1)
            for key, child in node.items():
                size += visit(key) + 1 + visit(child)
                _check_size(size, limit)
        else:
            size = 2 + max(0, len(node) - 1)
            for child in node:
                size += visit(child)
                _check_size(size, limit)
        active.remove(identity)
        memo[identity] = size
        return size

    try:
        size = visit(value)
        _check_size(size, limit)
        return size
    finally:
        memo.clear()
        active.clear()
        scalars.clear()


def pack(
    bundle, limit=LOGICAL_LIMIT, *, threshold=PACK_THRESHOLD, min_saving=MIN_SAVING
):
    """Encode a large unsealed original bundle; smaller bundles keep their format."""
    _require(bundle.get("format") in BASE_FORMATS, "Unsupported original format.")
    _require(
        not ({"digests", "bundle_digest"} & set(bundle)),
        "Shared packing requires an unsealed original bundle.",
    )
    logical_bytes = measure(bundle, limit)
    if logical_bytes <= threshold:
        return bundle
    # Keep exact physical-encoding work local to this packing call.
    cached_text_size = lru_cache(maxsize=MEMO_LIMIT)(_scalar_size)
    values, memo = {}, {}
    pool_fields_size = 0

    from collections import OrderedDict

    record_refs = OrderedDict()

    def token_key(token):
        if token is None:
            return ("null",)
        kind = type(token)
        if kind is bool or kind is int or kind is str:
            return (kind.__name__, token)
        if kind is float:
            # Numeric equality must not merge signed zero or numeric kinds.
            return ("float", token.hex())
        if (
            kind is dict
            and set(token) == {"value_ref"}
            and type(token["value_ref"]) is str
        ):
            return ("reference", token["value_ref"])
        return None

    def record_key(record):
        if record["kind"] == "text":
            value = record["value"]
            return ("text", value) if type(value) is str else None
        entries = record["items"]
        # Large records retain the full original path without extra key storage.
        if len(entries) > 32:
            return None
        keys = []
        if record["kind"] == "mapping":
            for name, token in entries:
                key = token_key(token)
                if type(name) is not str or key is None:
                    return None
                keys.append((name, key))
        else:
            for token in entries:
                key = token_key(token)
                if key is None:
                    return None
                keys.append(key)
        return (record["kind"], tuple(keys))

    def encode(value):
        nonlocal pool_fields_size
        if not isinstance(value, (dict, list, tuple)):
            if (
                not isinstance(value, str)
                or (
                    cached_text_size(value)
                    if type(value) is str
                    else _scalar_size(value)
                )
                < TEXT_THRESHOLD
            ):
                return value
            record = {"kind": "text", "value": value}
        else:
            if len(memo) >= MEMO_LIMIT:
                memo.clear()
            identity = id(value)
            if identity in memo:
                return memo[identity]
            record = (
                {
                    "kind": "mapping",
                    "items": [[key, encode(value[key])] for key in sorted(value)],
                }
                if isinstance(value, dict)
                else {"kind": "array", "items": [encode(v) for v in value]}
            )
        key = record_key(record)
        ref = record_refs.get(key) if key is not None else None
        if ref is None:
            encoded_record = canonical_json(record)
            ref = "SV_" + digest(encoded_record)
            if key is not None and MEMO_LIMIT > 0:
                if len(record_refs) >= MEMO_LIMIT:
                    record_refs.popitem(last=False)
                record_refs[key] = ref
        else:
            record_refs.move_to_end(key)
        if ref in values:
            _require(values[ref] == record, "Shared value digest collision.")
        else:
            values[ref] = record
            pool_fields_size += (
                _scalar_size(ref) + 1 + len(encoded_record.encode("utf-8"))
            )
        token = {"value_ref": ref}
        if isinstance(value, (dict, list, tuple)):
            memo[id(value)] = token
        return token

    root = encode(bundle)
    record_refs.clear()
    cached_text_size.cache_clear()
    memo.clear()
    packed = {
        "format": FORMAT,
        "producer": {
            "sabueso_version": bundle["producer"]["sabueso_version"],
            "verifier": VERIFIER,
            "scope": "Exact shared JSON representation; original scientific and navigation bindings retain their own verifiers.",
        },
        "representation": RULE,
        "logical_bytes": logical_bytes,
        "root": root,
        "values": values,
    }
    pool_size = 2 + max(0, len(values) - 1) + pool_fields_size
    physical_size = (
        measure({key: value for key, value in packed.items() if key != "values"}, None)
        + _scalar_size("values")
        + 2
        + pool_size
    )
    return packed if logical_bytes - physical_size >= min_saving else bundle


def sealed_size(bundle):
    """Exact canonical size including integrity fields, before allocating that text."""
    placeholder = digest("")
    digests = {key: placeholder for key in bundle}
    return (
        measure(bundle, None)
        + _scalar_size("digests")
        + 1
        + measure(digests, None)
        + 1
        + _scalar_size("bundle_digest")
        + 1
        + _scalar_size(placeholder)
        + 1
    )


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
        or bundle["format"] != FORMAT
        or bundle["representation"] != RULE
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
        _require(type(record) is dict, "Shared exploration value digest differs.")
        record_wire = canonical_json(record).encode("utf-8")
        expected = f"SV_{ALGORITHM}:{hashlib.new(ALGORITHM, record_wire).hexdigest()}"
        _require(key == expected, "Shared exploration value digest differs.")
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


def unpack(
    bundle,
    expected_digest=None,
    *,
    limit=LOGICAL_LIMIT,
    component_limit=64 * 1024**2,
    _wire_binding=None,
):
    """Verify the physical DAG and its logical work budget before reconstruction."""
    _require(
        type(bundle) is dict
        and bundle.keys() == _SEALED_MEMBERS
        and bundle["format"] == FORMAT
        and bundle["representation"] == RULE,
        "Unsupported shared exploration representation.",
    )
    producer = bundle["producer"]
    _require(
        type(producer) is dict
        and set(producer) == {"sabueso_version", "verifier", "scope"}
        and producer["verifier"] == VERIFIER
        and type(producer["sabueso_version"]) is str
        and bool(producer["sabueso_version"])
        and type(producer["scope"]) is str,
        "Unsupported shared exploration verifier.",
    )
    values = bundle["values"]
    _require(
        type(values) is dict and values and all(type(key) is str for key in values),
        "Missing or malformed shared exploration values.",
    )
    if _wire_binding is None:
        members, actual = _physical_digests(bundle, values)
    else:
        _require(_wire_binding.bundle is bundle, "Foreign Card wire binding.")
        members, actual = _wire_binding.members, _wire_binding.digest
    _require(
        members == bundle["digests"]
        and actual == bundle["bundle_digest"]
        and (expected_digest is None or actual == expected_digest),
        "Shared exploration integrity binding differs.",
    )

    cached_size = lru_cache(maxsize=MEMO_LIMIT)(_scalar_size)

    def scalar_size(token):
        kind = type(token)
        if kind is str or kind is int:
            return cached_size(token)
        if token is None:
            return 4
        if kind is bool:
            return 4 if token else 5
        # Floating equality does not distinguish 0.0 from -0.0.
        return _scalar_size(token)

    def reference(token):
        if type(token) is dict:
            target = token.get("value_ref")
            _require(
                len(token) == 1 and type(target) is str and target in values,
                "Unknown or malformed shared value reference.",
            )
            return target
        scalar_size(token)
        return None

    root = reference(bundle["root"])
    _require(root is not None, "Shared exploration requires an original object root.")
    children, local_size = {}, {}
    for key, record in values.items():
        kind = record.get("kind")
        if kind == "text":
            _require(
                set(record) == {"kind", "value"} and type(record["value"]) is str,
                "Invalid shared text.",
            )
            size = scalar_size(record["value"])
            _require(size >= TEXT_THRESHOLD, "Noncanonical shared text.")
            tokens = []
        elif kind in ("mapping", "array"):
            _require(
                set(record) == {"kind", "items"} and type(record["items"]) is list,
                "Invalid shared collection.",
            )
            items = record["items"]
            size = 2 + max(0, len(items) - 1)
            if kind == "mapping":
                previous = None
                tokens = []
                for pair in items:
                    _require(
                        type(pair) is list and len(pair) == 2 and type(pair[0]) is str,
                        "Invalid shared mapping entries.",
                    )
                    name, token = pair
                    _require(
                        previous is None or name > previous,
                        "Repeated or unordered shared mapping key.",
                    )
                    previous = name
                    size += scalar_size(name) + 1
                    tokens.append(token)
            else:
                tokens = items
        else:
            raise StorageError("Unsupported shared value kind.")
        refs = []
        for token in tokens:
            if type(token) is dict:
                refs.append(reference(token))
            else:
                size += scalar_size(token)
        children[key], local_size[key] = refs, size

    # Iterative traversal rejects cycles and computes logical bytes with repeated
    # references counted each time, before any decoded graph is instantiated.
    sizes, order, active = {}, [], set()
    pending = [(root, False)]
    while pending:
        key, leaving = pending.pop()
        if key in sizes:
            continue
        if leaving:
            size = local_size[key] + sum(sizes[ref] for ref in children[key])
            _check_size(size, limit)
            sizes[key] = size
            active.remove(key)
            order.append(key)
        else:
            _require(key not in active, "Cyclic shared exploration reference.")
            active.add(key)
            pending.append((key, True))
            pending.extend((ref, False) for ref in reversed(children[key]))
    _require(set(sizes) == set(values), "Unreachable shared exploration value.")
    _require(
        type(bundle["logical_bytes"]) is int and bundle["logical_bytes"] == sizes[root],
        "Shared logical byte count differs.",
    )
    root_record = values[root]
    _require(
        root_record["kind"] == "mapping", "Original exploration root must be an object."
    )
    header = dict(root_record["items"])
    base_format = header.get("format")
    _require(
        type(base_format) is str and base_format in BASE_FORMATS,
        "Unsupported original exploration format.",
    )
    expected_members = BASE_MEMBERS | (
        {"scientific_results"} if base_format != "sabueso.card_exploration@1" else set()
    )
    _require(
        set(header) == expected_members,
        "Missing or unsupported original bundle member.",
    )

    def token_size(token):
        return sizes[token["value_ref"]] if type(token) is dict else scalar_size(token)

    # A small graph cannot inflate one value/header beyond the original decoded
    # ceiling. Only repetition between views gets the separate logical budget.
    from .exploration_transport import _check

    non_views = sizes[root] - token_size(header["views"]) - scalar_size("views") - 2
    _check("max_decoded_bytes", non_views, component_limit)
    views_ref = reference(header["views"])
    _require(
        views_ref is not None and values[views_ref]["kind"] == "mapping",
        "Original views require an object.",
    )
    for _, token in values[views_ref]["items"]:
        _check("max_decoded_bytes", token_size(token), component_limit)
    decoded = {}

    def value(token):
        return decoded[token["value_ref"]] if type(token) is dict else token

    for key in order:
        record = values[key]
        decoded[key] = (
            record["value"]
            if record["kind"] == "text"
            else {k: value(v) for k, v in record["items"]}
            if record["kind"] == "mapping"
            else [value(v) for v in record["items"]]
        )
    logical = decoded[root]
    _require(
        type(logical) is dict
        and logical.get("format") in BASE_FORMATS
        and not ({"digests", "bundle_digest"} & set(logical))
        and type(logical.get("producer")) is dict
        and logical.get("producer", {}).get("sabueso_version")
        == producer["sabueso_version"],
        "Shared representation does not bind an original exploration bundle.",
    )
    return logical, {
        "representation_verifier": VERIFIER,
        "representation_rule": RULE,
        "storage_format": FORMAT,
        "logical_format": logical["format"],
        "logical_bytes": sizes[root],
        "shared_values": len(values),
        "physical_bundle_digest": actual,
    }


def verify_header(logical):
    """Reuse frozen original header predicates through an explicitly bounded view projection.

    Physical integrity has already bound every complete view. Original per-view
    predicates subsequently verify the complete logical data, without projection.
    No digest of a fully expanded, repetitive JSON document is needed.
    """
    from .card_exploration_verification_v35 import verify_projection

    # Original headers only ask whether one of these finite marker types exists.
    # Keep one representative per type, rather than hashing all display state.
    # Every complete original view is verified separately after restoration.
    headers, seen = {}, set()
    for key, record in logical["views"].items():
        if record["flags"].get("_question_catalog", False):
            headers[key] = {
                "flags": {"_question_catalog": True},
                "selection": {"target": record["selection"]["target"]},
            }
            continue
        if record["flags"].get("_route_catalog", False):
            headers[key] = {
                "flags": {"_route_catalog": True},
                "focal": record["focal"],
                "selection": {"target": record["selection"]["target"]},
            }
            continue
        payload = record["native_payload"]
        rule = payload.get("rule") if isinstance(payload, dict) else None
        if (
            record["flags"]["_link_panel"]
            and isinstance(rule, str)
            and rule in HEADER_NAVIGATIONS
            and rule not in seen
        ):
            headers[key] = {
                "flags": {"_link_panel": True},
                "native_payload": {"rule": rule},
            }
            seen.add(rule)
    from .card_exploration_knowledge_comparison import sequence_context_display_ancestry

    for key in sequence_context_display_ancestry(logical):
        record = logical["views"][key]
        headers[key] = {
            **headers.get(key, {}),
            "flags": {
                **headers.get(key, {}).get("flags", {}),
                "_display_request": record["flags"]["_display_request"],
            },
            "selection": {
                **headers.get(key, {}).get("selection", {}),
                "scientific_result_ref": record["selection"].get(
                    "scientific_result_ref"
                ),
            },
            "origin": record["origin"],
            "explorer_origin": record["explorer_origin"],
        }
    from .card_exploration_knowledge_comparison import machine_request_witness

    key = machine_request_witness(logical)
    if key is not None:
        record = logical["views"][key]
        headers[key] = {
            "flags": {
                name: record["flags"][name]
                for name in ("_record_panel", "_machine_ref")
            },
            "selection": {
                name: record["selection"][name]
                for name in ("scientific_result_ref", "selection_ref", "operation")
            },
        }
    verify_projection({**logical, "views": headers})
