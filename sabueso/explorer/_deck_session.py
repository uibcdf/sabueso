"""Application Deck navigation over the native captured contract."""

import json
import secrets
from copy import copy
from pathlib import Path

from sabueso.core.errors import ArgumentError

from ._session import _Session


def _member_presentation(item):
    """Compact declared IDs and a bounded literal original membership preview."""
    reference = item.get("card_ref")
    nature = item.get("nature")
    label = None
    if (
        isinstance(reference, str)
        and reference.startswith("sabueso:")
        and isinstance(nature, str)
    ):
        label = (
            nature.replace("_", " ")
            + " · "
            + reference.partition("@")[0].split(":", 2)[-1]
        )
    basis = item.get("membership")
    occurrence = item.get("entity_occurrence")
    if occurrence:
        label = occurrence.get("description") or label
        basis = {
            "state": "recorded",
            "scope": "Original molecular entity and instance declarations",
            "value": {
                key: occurrence[key]
                for key in (
                    "entity_id",
                    "kind",
                    "component_id",
                    "instances",
                    "alignments",
                    "resolution",
                )
                if key in occurrence
            },
        }
    if not isinstance(basis, dict):
        return {"display_label": label, "membership_preview": None}
    raw = json.dumps(basis.get("value"), ensure_ascii=False, indent=2)
    return {
        "display_label": label,
        "membership_preview": {
            "state": basis.get("state"),
            "scope": basis.get("scope"),
            "text": raw[:2048],
            "complete": len(raw) <= 2048,
        },
    }


def _protein_pin(item):
    return item.get("card_ref") if item.get("nature") == "protein" else None


class _DeckSession:
    def __init__(self, deck, output_directory):
        self.explorer = deck.explore()
        self.current = self.explorer.overview()
        self.output_directory = output_directory
        self.revision = secrets.token_hex(16)
        self.card_session = None
        self.visit = None
        self.entry_position = None
        self.metadata_open = False
        self.cursor = None
        self.previous = []
        self.history = []
        self.saved = None
        self.tile_panel = None
        self._returned_from_tile_member = None

    @classmethod
    def from_saved(cls, path, output_directory, expected_digest=None):
        from sabueso import read_deck_exploration

        current = read_deck_exploration(path, expected_digest=expected_digest)
        session = cls._from_view(current, output_directory)
        session.saved = (Path(path), expected_digest) if expected_digest else None
        return session

    @classmethod
    def _from_view(cls, current, output_directory):
        session = object.__new__(cls)
        session.explorer, session.current = current._owner, current
        session.output_directory = output_directory
        session.revision = secrets.token_hex(16)
        session.card_session = session.visit = session.entry_position = None
        session.metadata_open = False
        session.cursor, session.previous, session.history = None, [], []
        session.saved = None
        session.tile_panel = None
        session._returned_from_tile_member = None
        application = session.explorer._saved_application
        if application:
            session.metadata_open = application["metadata_open"]
            session.current, session.cursor, session.previous = session._page_state(
                application["current"]
            )
            session.history = [
                session._page_state(state) for state in application["history"]
            ]
            tile = application.get("tile")
            if tile:
                if tile["return_member"] is not None:
                    session._open_member(session.current.member(tile["return_member"]))
                session.tile_panel = tile["panel"]
            journey = application.get("card_journey")
            if journey:
                if journey["return_via_tile"]:
                    if journey["tile_return_member"] is not None:
                        session._open_member(
                            session.current.member(journey["tile_return_member"])
                        )
                    session._returned_from_tile_member = (
                        session.card_session,
                        session.visit,
                        session.entry_position,
                    )
                session._open_member(session.current.member(journey["member"]))
        else:
            trail, origin = [], current._origin
            while origin is not None:
                trail.append((origin, None, []))
                origin = origin._origin
            session.history = list(reversed(trail))
        return session

    def _page_state(self, state):
        view = self.explorer._saved_views[state["view_ref"]]
        cursor, previous = None, []
        while True:
            page = view.page(limit=40, max_bytes=1048576, cursor=cursor)
            if page["offset"] == state["offset"]:
                return view, cursor, previous
            previous.append(cursor)
            cursor = page["next_cursor"]

    def _application_state(self, *, card_journey=False):
        def state(view, cursor):
            return {
                "view_ref": view.view_ref,
                "offset": view.page(limit=40, max_bytes=1048576, cursor=cursor)[
                    "offset"
                ],
            }

        result = {
            "format": "sabueso.deck_application@1",
            "metadata_open": self.metadata_open,
            "current": state(self.current, self.cursor),
            "history": [state(view, cursor) for view, cursor, _ in self.history],
        }
        if self.tile_panel:
            origin = (
                self.explorer._member_refs[self.entry_position]
                if self.entry_position is not None
                else None
            )
            result["format"] = "sabueso.deck_application@2"
            result["tile"] = {"panel": self.tile_panel, "return_member": origin}
        elif card_journey:
            origin = self._returned_from_tile_member
            position = origin[2] if origin is not None else None
            refs = self.explorer._member_refs
            result["format"] = "sabueso.deck_application@3"
            result["card_journey"] = {
                "member": refs[self.entry_position],
                "return_via_tile": origin is not None,
                "tile_return_member": refs[position] if position is not None else None,
            }
        return result

    def _save(self, path=None, *, card_journey=False):
        from sabueso.core.deck_exploration_storage import save_deck_exploration

        independent = path is None
        if independent:
            output = Path(self.output_directory)
            output.mkdir(parents=True, exist_ok=True)
            path = output / f"deck-reading-{secrets.token_hex(12)}.json.gz"
        receipt = save_deck_exploration(
            self.current,
            path,
            compression="gzip",
            application=self._application_state(card_journey=card_journey),
            additional=[view for view, _, _ in self.history],
        )
        if independent:
            self.saved = (path, receipt["bundle_digest"])
        return receipt

    def fork(self):
        result = copy(self)
        result.previous = list(self.previous)
        result.history = [
            (view, cursor, list(previous)) for view, cursor, previous in self.history
        ]
        result.card_session = self.card_session.fork() if self.card_session else None
        if self._returned_from_tile_member is not None:
            card, visit, position = self._returned_from_tile_member
            result._returned_from_tile_member = (
                card.fork() if card else None,
                visit,
                position,
            )
        return result

    def _comparison_available(self):
        if self.metadata_open or self.explorer.mode != "live":
            return False
        first = None
        for position in self.current._positions:
            capture = self.explorer._captures[self.explorer._inputs[position]]
            if not capture.pin or capture.data["meta"].get("entity_type") != "protein":
                continue
            if first is None:
                first = capture.pin
            elif capture.pin != first:
                return True
        return False

    def _compare(self, first_ref, second_ref):
        from sabueso.core.card_access import CardAccess
        from sabueso.core.card_exploration import CardExplorer

        if self.metadata_open or self.explorer.mode != "live":
            raise ArgumentError("Open the original Deck to start a comparison.")
        if not all(isinstance(ref, str) for ref in (first_ref, second_ref)):
            raise ArgumentError("Choose two exact Deck occurrences.")
        first = self.current.member(first_ref)
        second = self.current.member(second_ref)
        pins = (_protein_pin(first.context), _protein_pin(second.context))
        if not all(pins) or pins[0] == pins[1]:
            raise ArgumentError("Choose two distinct captured protein Cards.")

        # The comparison owns its ordered pair and its reading history. The
        # Deck keeps its original capture, ordering, page and entry context.
        captures = {pin: self.explorer._captures[pin] for pin in pins}
        access = CardAccess._from_captures(captures, pins, pins[0])
        comparison = CardExplorer._from_access(access).answer(
            "knowledge_differences", options={"other_ref": pins[1]}
        )
        visit = first.open()
        reader = _Session(comparison, self.output_directory)
        self.visit, self.card_session, self.entry_position = (
            visit,
            reader,
            first.position,
        )

    def _can_save_pdb_journey(self):
        if self.entry_position is None or self.card_session is None:
            return False
        if self.card_session.current.view_ref != self.visit.overview().view_ref:
            return False
        saved = self._returned_from_tile_member
        if (
            saved
            and saved[0]
            and saved[0].current.view_ref != saved[1].overview().view_ref
        ):
            return False
        return self.current.pdb_entry() is not None

    def panel(self):
        if self.tile_panel:
            return self._pdb_panel()
        if self.card_session is not None:
            panel = self.card_session.panel()
            panel.update(
                revision=self.revision,
                can_back=True,
                deck_context={
                    **self.visit.context,
                    "scope": "entry_occurrence",
                    "entry_position": self.entry_position,
                    "current_card": self.card_session.current.context,
                },
            )
            tile = self.current.pdb_entry()
            if tile and self.entry_position is not None:
                panel["pdb_entry"] = tile.subject_ref
                panel["can_save_deck_journey"] = self._can_save_pdb_journey()
                if not self.card_session.saved and self.saved:
                    panel["saved_file"] = self.saved[0].name
            return panel
        page = self.current.page(limit=40, max_bytes=1048576, cursor=self.cursor)
        can_compare = self._comparison_available()
        text = f"{self.current.context['selected_count']} selected from {self.explorer.context['input_count']} retained input occurrences. Choose a member to explore its original Card; membership and metadata remain separately inspectable."
        if self.metadata_open:
            text = json.dumps(self.current.inspect(), ensure_ascii=False, indent=2)
        return {
            "format": "sabueso.explorer_panel@1",
            "workspace": "deck",
            "revision": self.revision,
            "title": "Original Deck metadata" if self.metadata_open else "Deck members",
            "text": text,
            "full_text": None,
            "result_ref": self.explorer.context["capture_ref"],
            "view_ref": self.current.view_ref,
            "mode": self.explorer.mode,
            "profile": "deck",
            "topics": [],
            **(
                {"pdb_entry": self.current.pdb_entry().subject_ref}
                if self.current.pdb_entry()
                else {}
            ),
            **({"can_compare": True} if can_compare else {}),
            "items": []
            if self.metadata_open
            else [
                {
                    "ref": item["member_ref"],
                    "label": item.get("card_ref") or f"Member {item['position'] + 1}",
                    "kind": f"occurrence {item['position'] + 1}",
                    **_member_presentation(item),
                    **(
                        {"comparison_candidate": True}
                        if can_compare and _protein_pin(item)
                        else {}
                    ),
                }
                for item in page["items"]
            ],
            "offset": page["offset"],
            "count": self.current.context["selected_count"],
            "has_previous": bool(self.previous) and not self.metadata_open,
            "has_next": page["next_cursor"] is not None and not self.metadata_open,
            "can_back": bool(self.history) or self.metadata_open,
            "can_save": True,
            "can_related": False,
            "saved_file": self.saved[0].name if self.saved else None,
            "outcome": {
                "status": "ok" if self.current.context["selected_count"] else "empty",
                "reason": None,
            },
        }

    def _open_member(self, member):
        visit = member.open()
        self.visit = visit
        self.card_session = _Session(visit.overview(), self.output_directory)
        self.entry_position = member.position

    def _pdb_panel(self):
        tile = self.current.pdb_entry()
        source_open = self.tile_panel == "source"
        if source_open:
            records = tile.source_entry().sources
            text = {
                "captured_sources": [
                    {
                        key: record.get(key)
                        for key in ("source", "kind", "query", "retrieved_at")
                    }
                    for record in records
                ],
                "assertions": tile.source_assertions,
            }
        else:
            text = {key: node["value"] for key, node in tile.fields.items()}
            inventory = tile.inventory
            text["inventory_status"] = inventory["status"]
            if inventory["reason"]:
                text["inventory_reason"] = inventory["reason"]
        members = [] if source_open else self.current.items()
        return {
            "format": "sabueso.explorer_panel@1",
            "workspace": "deck",
            "revision": self.revision,
            "title": f"{tile.subject_ref.upper()} · "
            + ("Sources" if source_open else "PDB entry"),
            "text": json.dumps(text, ensure_ascii=False, indent=2),
            "full_text": None,
            "result_ref": tile.pinned_ref(),
            "view_ref": self.current.view_ref,
            "mode": self.explorer.mode,
            "profile": "pdb_entry",
            "topics": [],
            "items": [
                {
                    "ref": member.member_ref,
                    "label": member.label,
                    "kind": member.kind or "molecule",
                    **_member_presentation(member.context),
                }
                for member in members
            ],
            "offset": 0,
            "count": len(members),
            "has_previous": False,
            "has_next": False,
            "can_back": True,
            "can_save": True,
            "can_related": False,
            "pdb_entry_sources": not source_open,
            "pdb_entry_open": True,
            "saved_file": self.saved[0].name if self.saved else None,
            "outcome": {"status": "ok", "reason": None},
        }

    def _pdb_action(self, name, request):
        if (
            name == "open"
            and self.tile_panel == "entry"
            and set(request) == {"name", "revision", "item_ref"}
        ):
            if not isinstance(request["item_ref"], str):
                raise ArgumentError("Choose a captured molecule.")
            member = self.current.member(request["item_ref"])
            self._returned_from_tile_member = (
                self.card_session,
                self.visit,
                self.entry_position,
            )
            self._open_member(member)
            self.tile_panel = None
            return
        if set(request) != {"name", "revision"}:
            raise ArgumentError("Malformed PDB entry action.")
        if name == "pdb_source" and self.tile_panel == "entry":
            self.tile_panel = "source"
        elif name == "back":
            self.tile_panel = "entry" if self.tile_panel == "source" else None
        elif name == "overview":
            self.tile_panel = None
            self.card_session = self.visit = self.entry_position = None
            self._returned_from_tile_member = None
        elif name == "save":
            self._save()
        elif name == "reopen" and self.saved:
            self.__dict__.update(
                self.from_saved(
                    self.saved[0], self.output_directory, self.saved[1]
                ).__dict__
            )
        else:
            raise ArgumentError("Unknown PDB entry action.")

    def dispatch(self, request, *, drawing_source=None, topic_reader=None):
        if not isinstance(request, dict) or request.get("revision") != self.revision:
            raise ArgumentError("The Deck reading changed; reload before acting again.")
        name = request.get("name")
        if getattr(self, "read_only", False) and name in (
            "save",
            "reopen",
            "save_deck_journey",
        ):
            raise ArgumentError("The indexed prototype is read-only.")
        if self.tile_panel:
            self._pdb_action(name, request)
            self.revision = secrets.token_hex(16)
            return self.panel()
        if name == "pdb_entry":
            if (
                self.metadata_open
                or not self.current.pdb_entry()
                or set(request) != {"name", "revision"}
            ):
                raise ArgumentError("This reading has no captured PDB entry.")
            self.tile_panel = "entry"
            self.revision = secrets.token_hex(16)
            return self.panel()
        if self.card_session is not None:
            if name == "save_deck_journey":
                if not self._can_save_pdb_journey() or set(request) != {
                    "name",
                    "revision",
                }:
                    raise ArgumentError(
                        "Open the Card overview to save this Deck journey."
                    )
                self._save(card_journey=True)
                self.card_session.saved = None
            elif name == "reopen" and not self.card_session.saved and self.saved:
                if set(request) != {"name", "revision"}:
                    raise ArgumentError("Unexpected Deck reopen arguments.")
                self.__dict__.update(
                    self.from_saved(
                        self.saved[0], self.output_directory, self.saved[1]
                    ).__dict__
                )
            elif name == "deck" or name == "back" and not self.card_session.history:
                if set(request) != {"name", "revision"}:
                    raise ArgumentError("Unexpected Deck return arguments.")
                self.card_session = self.visit = None
                self.entry_position = None
                if self._returned_from_tile_member is not None:
                    if name == "back":
                        self.card_session, self.visit, self.entry_position = (
                            self._returned_from_tile_member
                        )
                        self.tile_panel = "entry"
                    self._returned_from_tile_member = None
            else:
                self.card_session.dispatch(
                    {**request, "revision": self.card_session.revision},
                    drawing_source=drawing_source,
                    topic_reader=topic_reader,
                )
            self.revision = secrets.token_hex(16)
            return self.panel()
        fields = {
            "open": {"item_ref"},
            "compare_cards": {"first_ref", "second_ref"},
            "search": {"text"},
            "sort": {"column", "descending"},
            "back": set(),
            "overview": set(),
            "metadata": set(),
            "deck_next": set(),
            "deck_previous": set(),
            "save": set(),
            "reopen": set(),
        }
        if (
            not isinstance(name, str)
            or name not in fields
            or set(request) != {"name", "revision", *fields[name]}
        ):
            raise ArgumentError("Unknown or malformed Deck action.")
        destination = None
        if name == "save":
            self._save()
        elif name == "reopen":
            if self.saved is None:
                raise ArgumentError("Save this Deck reading before reopening it.")
            reopened = self.from_saved(
                self.saved[0], self.output_directory, self.saved[1]
            )
            self.__dict__.update(reopened.__dict__)
        elif name == "open":
            if (
                self.metadata_open
                or not isinstance(request["item_ref"], str)
                or request["item_ref"]
                not in {row["ref"] for row in self.panel()["items"]}
            ):
                raise ArgumentError("Choose an occurrence from the current Deck page.")
            member = self.current.member(request["item_ref"])
            self._open_member(member)
        elif name == "compare_cards":
            self._compare(request["first_ref"], request["second_ref"])
        elif name == "metadata":
            self.metadata_open = True
        elif name == "back":
            if self.metadata_open:
                self.metadata_open = False
            elif self.history:
                self.current, self.cursor, self.previous = self.history.pop()
            else:
                raise ArgumentError("There is no previous Deck selection.")
        elif name == "deck_next":
            page = self.current.page(limit=40, max_bytes=1048576, cursor=self.cursor)
            if self.metadata_open or page["next_cursor"] is None:
                raise ArgumentError("There is no next Deck page.")
            self.previous.append(self.cursor)
            self.cursor = page["next_cursor"]
        elif name == "deck_previous":
            if self.metadata_open or not self.previous:
                raise ArgumentError("There is no previous Deck page.")
            self.cursor = self.previous.pop()
        elif name == "search":
            destination = self.current.filter(request["text"])
        elif name == "sort":
            destination = self.current.sort(
                request["column"], descending=request["descending"]
            )
        else:
            destination = self.explorer.overview()
        if destination is not None:
            if len(self.history) >= 256:
                raise ArgumentError(
                    "Deck history is full; return before opening another selection."
                )
            self.history.append((self.current, self.cursor, list(self.previous)))
            self.current, self.cursor, self.previous = destination, None, []
            self.metadata_open = False
        self.revision = secrets.token_hex(16)
        return self.panel()
