from sabueso._private.argdigest._shared import refuse


def digest_profile(profile, caller=None):
    """None or a packaged enrichment profile, named with its version (``name@1``)."""
    from sabueso.resolver.loader import load_enrichment_profiles

    if profile is None:
        return None
    known = load_enrichment_profiles()
    if isinstance(profile, str):
        name = {"minimal": "identity@1", "enzymology": "enzymology@1"}.get(
            profile, profile
        )
        if name in known:
            return name
    raise refuse("profile", profile, caller, f"expected one of {sorted(known)}")
