"""Keep the JSON view of a reading and a sparse, closed set of type annotations.

Only positions tagged during capture can become quantities. A source's own
dictionary with keys 'value' and 'unit' remains a dictionary.
"""

from copy import deepcopy
from dataclasses import fields

from .errors import StorageError
from .molecular_properties import Alternative, PropertyAnswer, SourceCitation
from .packets import as_stated
from .quantities import to_quantity

_RECORDS = {cls.__name__: cls for cls in (Alternative, PropertyAnswer, SourceCitation)}


def encode(value):
    """Return the JSON value and a sparse tree of non-JSON types."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value, None
    tag = None
    if type(value) in _RECORDS.values():
        tag = type(value).__name__
        value = {
            f.name: getattr(value, f.name)
            for f in fields(value)
            if not f.name.startswith("_")
        }
    if isinstance(value, dict):
        data, children = {}, {}
        for k, v in value.items():
            if type(k) not in (int, str) or str(k) in data:
                raise StorageError("Cannot preserve a reading dictionary key.")
            data[str(k)], child = encode(v)
            if child or type(k) is int:
                children[str(k)] = ["int_key", child] if type(k) is int else child
    elif isinstance(value, (tuple, list)):
        if isinstance(value, tuple):
            tag = "tuple"
        data, children = [], {}
        for i, v in enumerate(value):
            item, child = encode(v)
            data.append(item)
            if child:
                children[str(i)] = child
    else:
        # as_stated only accepts quantities beyond the basic collection types.
        if isinstance(value, (set, frozenset)):
            ordered = as_stated(value)
            if not all(
                isinstance(x, (str, float, int, bool, type(None))) for x in value
            ):
                raise StorageError("Unsupported set in a reading.")
            return ordered, [type(value).__name__, {}]
        return as_stated(value), ["quantity", {}]
    return data, [tag, children] if tag or children else None


def _restore(data, shape):
    if shape is None:
        return data
    tag, children = shape
    for key, child in children.items():
        if isinstance(data, list):
            index = int(key)
            data[index] = _restore(data[index], child)
        elif child[0] == "int_key":
            data[int(key)] = _restore(data.pop(key), child[1])
        else:
            data[key] = _restore(data[key], child)
    if tag is None:
        return data
    if tag in _RECORDS:
        return _RECORDS[tag](**data)
    if tag == "quantity":
        return to_quantity(data)
    if tag in ("tuple", "set", "frozenset") and isinstance(data, list):
        return {"tuple": tuple, "set": set, "frozenset": frozenset}[tag](data)
    raise StorageError("Unknown value type in a protein reading.")


def restore(value, shape):
    """Reconstruct only the requested cell. Never run a Card reader."""
    try:
        return _restore(deepcopy(value), shape)
    except (KeyError, IndexError, TypeError, ValueError, AttributeError) as exc:
        raise StorageError("Malformed type information in a protein reading.") from exc
