"""Normalize one absolute temperature or two inclusive bounds to kelvin."""

from math import isfinite
from numbers import Real
from re import fullmatch

from sabueso._private.argdigest._shared import refuse


def _kelvin(value):
    import pyunitwizard as puw

    from sabueso.core.quantities import converted, is_quantity_node, to_quantity

    if is_quantity_node(value):
        value = to_quantity(value)
    elif isinstance(value, str):
        # Parse the magnitude and the unit separately for absolute temperatures.
        # Multiplying a scalar by an offset unit is ambiguous in Pint.
        match = fullmatch(
            r"([+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?)\s*([a-zA-Z°_]+)",
            value.strip(),
        )
        if match:
            value = puw.quantity(float(match[1]), match[2])
    if not puw.is_quantity(value):
        raise ValueError
    amount = puw.get_value(value, to_unit="kelvin")
    if (
        isinstance(amount, bool)
        or not isinstance(amount, Real)
        or not isfinite(amount)
        or amount <= 0
    ):
        raise ValueError
    return converted(float(amount))


def digest_temperature(temperature, caller=None):
    if temperature is None:
        return None
    try:
        if isinstance(temperature, (tuple, list)):
            low, high = temperature
            bounds = _kelvin(low), _kelvin(high)
            if bounds[0] > bounds[1]:
                raise ValueError
            return bounds
        value = _kelvin(temperature)
        return value, value
    except Exception:
        raise refuse(
            "temperature",
            temperature,
            caller,
            "expected a positive absolute temperature with units or two ordered temperature bounds",
        ) from None
