from collections.abc import Mapping

from sabueso._private.argdigest._shared import refuse
from sabueso._private.argdigest.argument.expected_sha256 import digest_expected_sha256


def digest_expected_hashes(expected_hashes, caller=None):
    if expected_hashes is None:
        return {}
    if isinstance(expected_hashes, Mapping) and all(
        isinstance(role, str) and digest is not None
        for role, digest in expected_hashes.items()
    ):
        return {
            role: digest_expected_sha256(digest, caller=caller)
            for role, digest in expected_hashes.items()
        }
    raise refuse(
        "expected_hashes",
        expected_hashes,
        caller,
        "expected a mapping from artifact roles to SHA-256 digests",
    )
