from sabueso._private.argdigest._shared import refuse


def digest_hit(hit, caller=None):
    from sabueso.mappings.rcsb_search import valid_hit

    if valid_hit(hit):
        return hit
    raise refuse(
        "hit", hit, caller, "expected an unchanged RCSB polymer entity search hit"
    )
