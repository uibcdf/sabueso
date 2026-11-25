"""Reuse private scientific expectations within one workspace admission."""

from contextlib import contextmanager
from contextvars import ContextVar

from .snapshot import canonical_json

_ACTIVE = ContextVar("saved_result_replay", default=None)
_RESULT_LIMIT = 8


class SavedResultReplay:
    """Keep a bounded set of expectations for one exact capture pool."""

    def __init__(self):
        self._captures = None
        self._results = {}

    def for_component(self, physical):
        # The shared-value decoder has already verified every referenced record.
        values = physical["values"]
        header = dict(values[physical["root"]["value_ref"]]["items"])
        captures = canonical_json((header["cards"], header["inputs"]))
        if captures != self._captures:
            self._captures = captures
            self._results = {}
        token = header["objects"]
        objects = values[token["value_ref"]] if type(token) is dict else {}
        wires = dict(objects["items"]) if objects.get("kind") == "mapping" else {}
        return self._results, wires


@contextmanager
def verification(replay, physical):
    results = None if physical is None else replay.for_component(physical)
    token = _ACTIVE.set(results)
    try:
        yield
    finally:
        _ACTIVE.reset(token)


def expected(verifier, ref, access, options, wire, materialize):
    active = _ACTIVE.get()
    if active is None:
        return materialize(access, options, original=wire)
    results, objects = active
    # Both historical materializers read detached captures, ordered inputs,
    # the focal pin and options/producer labels from this original wire.
    # The expected objects and their private native-crossing scratch stay here.
    token = objects[ref]
    key = verifier, ref, access._focal_key, token["value_ref"]
    if key in results:
        return results[key]
    original = materialize(access, options, original=wire)
    if len(results) < _RESULT_LIMIT:
        results[key] = original
    return original
