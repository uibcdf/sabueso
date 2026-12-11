"""Choose historical activity semantics by the verified logical file format."""


def remember_root_scope(root):
    """Remember the verified root's policy for navigation within its own subject."""
    session = root._explorer._session
    session.pop("activity_root_scope", None)
    if root._record_panel not in ("bioactivities", "activity_context"):
        return
    result = root._selection._scientific
    if result is not None:
        session["activity_root_scope"] = (
            root._explorer.access._focal_key,
            result.wire["context"]["adapter"],
            result.options["target_scope_rule"],
        )


def retained_options(access, options, *, adapter):
    """Fill an omitted scope from the verified root or a sole retained scope.

    Keep explicit requests exact. For mixed requests without an activity
    root, the historical reader retains its own default.
    """
    if options is not None and (
        not isinstance(options, dict) or "target_scope_rule" in options
    ):
        return options
    root = (access._exploration_session or {}).get("activity_root_scope")
    if root and root[:2] == (access._focal_key, adapter):
        scope = root[2]
    else:
        scopes = {
            result.options["target_scope_rule"]
            for selection in access._selections.values()
            if (result := selection._scientific) is not None
            and result.wire.get("context", {}).get("adapter") == adapter
        }
        if len(scopes) != 1:
            return options
        (scope,) = scopes
    return {**(options or {}), "target_scope_rule": scope}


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
