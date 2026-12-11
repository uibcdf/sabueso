from sabueso._private.argdigest._shared import refuse


def digest_evalue_cutoff(evalue_cutoff, caller=None):
    if type(evalue_cutoff) in (int, float) and 0 < evalue_cutoff <= 1e308:
        return float(evalue_cutoff)
    raise refuse(
        "evalue_cutoff",
        evalue_cutoff,
        caller,
        "expected a finite positive E-value cutoff",
    )
