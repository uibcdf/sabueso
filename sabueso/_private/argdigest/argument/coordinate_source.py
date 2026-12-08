from pathlib import Path

from sabueso._private.argdigest._shared import refuse


def digest_coordinate_source(coordinate_source, caller=None):
    if coordinate_source is None or isinstance(coordinate_source, (str, Path)):
        return coordinate_source
    raise refuse(
        "coordinate_source", coordinate_source, caller, "expected a local path"
    )
