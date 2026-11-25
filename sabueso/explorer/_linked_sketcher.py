"""Receive a declared development link for one retained Deck occurrence."""

import hashlib
import json
import re

from sabueso.core.errors import ArgumentError

from ._deck_session import _DeckSession


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _assertion_digest(record):
    return _digest(json.dumps(record, sort_keys=True, separators=(",", ":")).encode())


_PATH = "/api/sketcher/linked/"
_ASSETS = re.compile(
    r"(index\.html|structure\.html|linked\.mjs|structure\.mjs|linked\.json|viewer\.js"
    r"|assets/share/molsyssketcher/dist/[a-z-]+\.js)"
)


class _LinkedSketcher:
    def __init__(self, path):
        root = path.resolve().parent
        config = json.loads(path.read_bytes())
        raw_manifest = (root / "handoff-manifest.json").read_bytes()
        if _digest(raw_manifest) != config["handoffSha256"]:
            raise ArgumentError("The linked development handoff changed.")
        manifest = json.loads(raw_manifest)
        if manifest["kind"] != "linked-interaction-example":
            raise ArgumentError("Choose a linked development handoff.")
        self.assets = {}
        size = 0
        for row in manifest["files"]:
            name = row["path"]
            if not _ASSETS.fullmatch(name):
                continue
            path = root / name
            if name in self.assets or not path.is_file() or path.resolve() != path:
                raise ArgumentError("Invalid linked development asset.")
            size += path.stat().st_size
            if size > 16 * 1024**2:
                raise ArgumentError(
                    "Linked development assets exceed their size limit."
                )
            data = path.read_bytes()
            if _digest(data) != row["sha256"]:
                raise ArgumentError("A linked development asset changed.")
            self.assets[name] = data
        if (
            not {
                "index.html",
                "structure.html",
                manifest["module"],
                "linked.json",
                "viewer.js",
            }
            <= self.assets.keys()
        ):
            raise ArgumentError("The linked development handoff is incomplete.")
        fixture = json.loads(self.assets["linked.json"])
        if fixture["source"]["sha256"] != config["preparedSourceSha256"]:
            raise ArgumentError("The declared prepared source differs.")
        self.context = config

    def location(self, session):
        context = self.context
        if (
            not isinstance(session, _DeckSession)
            or session.card_session is None
            or session.visit.context["member_ref"] != context["deckOccurrence"]
        ):
            return None
        access = session.card_session.explorer.access
        if access.context["card_ref"] != context["cardRef"]:
            return None
        location = access._card_location(
            segments=[
                {"type": "Key", "value": "source_assertion_store"},
                {"type": "Record", "value": context["sourceAssertionId"]},
            ]
        )
        try:
            assertion, _ = access._resolve(location)
        except ArgumentError:
            return None
        return (
            location
            if _assertion_digest(assertion) == context["sourceAssertionSha256"]
            else None
        )

    def describe(self, session):
        location = self.location(session)
        if location is None:
            return None
        return {
            "url": _PATH + "index.html",
            "card_ref": location["card_ref"],
            "snapshot_id": location["snapshot_id"],
            "deck_occurrence": self.context["deckOccurrence"],
            "source_assertion_id": self.context["sourceAssertionId"],
        }
