import os

from sabueso._private.argdigest._shared import refuse


def digest_index_path(index_path, caller=None):
    if isinstance(index_path, (str, os.PathLike)) and str(index_path):
        return index_path
    raise refuse("index_path", index_path, caller, "expected a file path")
