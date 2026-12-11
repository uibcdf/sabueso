from sabueso._private.argdigest._shared import refuse


def digest_identity_cutoff(identity_cutoff, caller=None):
    if type(identity_cutoff) in (int, float) and 0 <= identity_cutoff <= 1:
        return float(identity_cutoff)
    raise refuse(
        "identity_cutoff",
        identity_cutoff,
        caller,
        "expected an identity fraction between 0 and 1",
    )
