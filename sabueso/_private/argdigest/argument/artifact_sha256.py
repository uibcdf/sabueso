from sabueso._private.argdigest._shared import optional_sha256


def digest_artifact_sha256(artifact_sha256, caller=None):
    return optional_sha256("artifact_sha256", artifact_sha256, caller)
