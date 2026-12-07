from sabueso._private.argdigest._shared import refuse


def digest_scope(scope, caller=None):
    if isinstance(scope, str) and scope in ("all", "deposited"):
        return scope
    raise refuse("scope", scope, caller, "expected 'all' or 'deposited'")
