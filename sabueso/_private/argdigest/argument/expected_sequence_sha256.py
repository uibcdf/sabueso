from sabueso._private.argdigest._shared import optional_sha256


def digest_expected_sequence_sha256(expected_sequence_sha256, caller=None):
    return optional_sha256("expected_sequence_sha256", expected_sequence_sha256, caller)
