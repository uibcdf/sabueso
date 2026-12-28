"""Exact pH or inclusive bounds for measured distribution coefficients."""

from math import isfinite
from numbers import Real

from sabueso._private.argdigest._shared import refuse


def _number(value):
    if isinstance(value, (str, bytes)):
        raise ValueError
    if not isinstance(value, Real):
        import pyunitwizard as puw

        from sabueso.core.quantities import is_quantity_node, to_quantity

        if is_quantity_node(value):
            value = to_quantity(value)
        if not puw.is_quantity(value):
            raise ValueError
        value = puw.get_value(value, to_unit="dimensionless")
    if isinstance(value, bool) or not isinstance(value, Real) or not isfinite(value):
        raise ValueError
    return float(value)


def digest_ph(ph, caller=None):
    if ph is None:
        return None
    try:
        if isinstance(ph, (list, tuple)):
            low, high = ph
            bounds = _number(low), _number(high)
            if bounds[0] > bounds[1]:
                raise ValueError
            return bounds
        x = _number(ph)
        return x, x
    except Exception as error:
        raise refuse(
            "ph", ph, caller, "expected a finite pH or ordered pair of pH bounds"
        ) from error
