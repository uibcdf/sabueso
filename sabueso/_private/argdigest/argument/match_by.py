from sabueso._private.argdigest._shared import refuse


def digest_match_by(match_by, caller=None):
    if isinstance(match_by, str) and match_by in ("deposited", "sequence", "auto"):
        return match_by
    raise refuse("match_by", match_by, caller, "expected deposited, sequence or auto")
