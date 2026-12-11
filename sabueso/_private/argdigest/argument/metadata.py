from sabueso._private.argdigest._shared import refuse


def digest_metadata(metadata, caller=None):
    if isinstance(metadata, dict) and isinstance(metadata.get("record"), dict):
        return metadata
    raise refuse("metadata", metadata, caller, "expected a native metadata envelope")
