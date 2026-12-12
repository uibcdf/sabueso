"""Choose historical activity semantics by the verified logical file format."""

_POLICIES = ("target_scope_rule", "measurement_rule")


def remember_root_scope(root):
    """Remember the verified root's policies for navigation within its subject."""
    session = root._explorer._session
    session.pop("activity_root_scope", None)
    if root._record_panel not in ("bioactivities", "activity_context"):
        return
    result = root._selection._scientific
    if result is not None:
        session["activity_root_scope"] = (
            root._explorer.access._focal_key,
            result.wire["context"]["adapter"],
            {key: result.options[key] for key in _POLICIES},
        )


def retained_options(access, options, *, adapter):
    """Fill omitted policies from the verified root or unambiguous saved values.

    Explicit options always win. Without a matching activity root, keep the
    historical reader's default for each policy that varies across selections.
    The reader still requires an exact saved request before returning a result.
    """
    if options is not None and not isinstance(options, dict):
        return options
    if options and all(key in options for key in _POLICIES):
        return options
    root = (access._exploration_session or {}).get("activity_root_scope")
    if root and root[:2] == (access._focal_key, adapter):
        return {**root[2], **(options or {})}
    retained = {key: set() for key in _POLICIES}
    for selection in access._selections.values():
        result = selection._scientific
        if (
            result is not None
            and result.wire.get("context", {}).get("adapter") == adapter
        ):
            for key in _POLICIES:
                retained[key].add(result.options[key])
    defaults = {
        key: next(iter(values)) for key, values in retained.items() if len(values) == 1
    }
    return {**defaults, **(options or {})} if defaults else options


def _sdk202(access):
    session = access._exploration_session
    return (
        access.mode == "saved"
        and session is not None
        and session.get("format")
        in (
            "sabueso.card_exploration@19",
            "sabueso.card_exploration@21",
            "sabueso.card_exploration@23",
        )
    )


def history(access):
    if _sdk202(access):
        from . import card_bioactivity_history_v2

        return card_bioactivity_history_v2
    from . import card_bioactivity_history_v1

    return card_bioactivity_history_v1


def binding(access):
    if _sdk202(access):
        from . import card_exploration_bioactivity_v2

        return card_exploration_bioactivity_v2
    from . import card_exploration_bioactivity

    return card_exploration_bioactivity
