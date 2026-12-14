"""Normalize one absolute temperature or two inclusive bounds to kelvin."""

from math import isfinite
from numbers import Real

from sabueso._private.argdigest._shared import refuse


def _kelvin(value):
    import pyunitwizard as puw

    from sabueso.core.quantities import converted, is_quantity_node, to_quantity

    if is_quantity_node(value):
        value = to_quantity(value)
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
