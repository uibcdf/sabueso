"""Reference positions on a protein are one-based, unlike local group indices."""

from numbers import Integral

from sabueso._private.argdigest._shared import refuse


def digest_positions(positions, caller=None):
    """Preserve the order and repetitions of explicit reference positions."""
    if isinstance(positions, str) and positions == "active":
        return positions
    if getattr(positions, "ndim", None) == 1 and callable(
        getattr(positions, "tolist", None)
    ):
        positions = positions.tolist()
    values = [positions] if isinstance(positions, Integral) else positions
    if (
        isinstance(values, (list, tuple))
        and values
        and all(
            isinstance(p, Integral) and not isinstance(p, bool) and p > 0
            for p in values
        )
    ):
        return [int(p) for p in values]
    raise refuse(
        "positions",
        positions,
        caller,
        "expected positive one-based protein positions or 'active'",
    )
