"""Clone the native reader graph for a temporary, independently navigable pane."""

from copy import deepcopy

from sabueso.core.card_exploration import CardView
from sabueso.core.errors import ArgumentError

from ._deck_session import _DeckSession


def independent_reading(session):
    return independent_readings((session,))[0]


def independent_readings(sessions):
    """Share detached Card inputs and isolate mutable reader and save registries.

    Card views register outcomes, links and original navigation with their native
    owner. Copying only the application's trail would allow browsing a reference
    to change which originals the primary reader includes in a later save.
    """
    memo = {}
    for session in sessions:
        if isinstance(session, _DeckSession):
            captures = session.explorer._captures
            memo[id(captures)] = captures
            saved = session.explorer._saved_bundles
            if saved is not None:
                memo[id(saved)] = saved
            card_session = session.card_session
        else:
            card_session = session
        if card_session is not None:
            for view in [
                card_session.current,
                *(view for view, _, _ in card_session.history),
            ]:
                captures = view._explorer.access._captures
                memo[id(captures)] = captures

    try:
        reference = deepcopy(sessions, memo)
    except RecursionError as exc:
        raise ArgumentError("Open a shorter reading trail before pinning it.") from exc

    # Native registries use object identities internally. Rebind indices to the
    # copies while keeping stable view references and original navigation intact.
    native_sessions = {
        id(view._explorer._session): view._explorer._session
        for view in memo.values()
        if isinstance(view, CardView)
    }
    for native in native_sessions.values():
        views = native["views"]
        native["views"] = {id(view): view for view in views.values()}
        if "automatic_support_views" in native:
            native["automatic_support_views"] = {
                id(views[key])
                for key in native["automatic_support_views"]
                if key in views
            }
    return reference
