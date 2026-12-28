from sabueso._private.argdigest._shared import optional_label


def digest_construct(construct, caller=None):
    """An optional experimental construct label as supplied by SABIO-RK."""
    return optional_label("construct", construct, caller)
