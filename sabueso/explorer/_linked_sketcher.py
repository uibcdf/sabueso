"""Receive the verified MolSysSketcher 1BRS development profile."""

import hashlib
import json
import re

from sabueso.core.errors import ArgumentError

from ._sketcher import _drawing_access

URL = "/api/sketcher/linked/"
_HANDOFF_DIGESTS = frozenset(
    {
        "ff797e2591fb5905398ff1767f890b409ea047591d0e58b93894d1ef11e4fc53",
        "506ed7ce0b7f603e9ae4e10f02d3ffa4ba809efd588019f1838d2a8c217c88b9",
        "52273eff7f7a1f9cdc962453c99a164fd081e876b4e4cdaaf7f10b6322476a6c",
        "886bf28b17be3e0382a5f2ce7c7b7e59495dcb178d37150dcbb58605f353927b",
    }
)
_EXAMPLE_FILES = {
    "index.html",
    "structure.html",
    "linked.mjs",
    "structure.mjs",
    "linked.json",
    "viewer.js",
}
_MODULE = re.compile(r"assets/share/molsyssketcher/dist/[a-z-]+\.js")
_TOTAL_BYTES = 16 * 1024**2
_CONFIG_FIELDS = {
    "handoffSha256",
    "preparedSourceSha256",
    "cardRef",
    "deckOccurrence",
    "sourceAssertionId",
    "sourceAssertionSha256",
}


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _read(root, name, limit):
    path = root / name
    if not path.is_file() or path.resolve() != path or path.stat().st_size > limit:
        raise ArgumentError("The linked handoff has a missing or oversized resource.")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ArgumentError("The linked handoff exceeds its size limit.")
    return data


class _LinkedSketcher:
    def __init__(self, path):
        root = path.resolve().parent
        binding = json.loads(_read(root, path.name, 4096))
        if (
            not isinstance(binding, dict)
            or binding.keys() != _CONFIG_FIELDS
            or any(
                not isinstance(value, str) or not value for value in binding.values()
            )
        ):
            raise ArgumentError("Choose the linked 1BRS Deck binding JSON.")
        raw = _read(root, "handoff-manifest.json", 65536)
        admitted = binding["handoffSha256"]
        if admitted not in _HANDOFF_DIGESTS or _digest(raw) != admitted:
            raise ArgumentError("Choose the verified MolSysSketcher 1BRS handoff.")
        manifest = json.loads(raw)
        assets = {}
        remaining = _TOTAL_BYTES
        for row in manifest["files"]:
            name = row["path"]
            if name not in _EXAMPLE_FILES and not _MODULE.fullmatch(name):
                continue
            data = _read(root, name, remaining)
            if _digest(data) != row["sha256"]:
                raise ArgumentError("A verified MolSysSketcher 1BRS resource changed.")
            assets[name] = data
            remaining -= len(data)
        prepared = json.loads(assets["linked.json"])
        if prepared["source"]["sha256"] != binding["preparedSourceSha256"]:
            raise ArgumentError("The linked handoff has a different prepared model.")
        self.assets = assets
        self.binding = binding

    def location(self, session, panel):
        deck = panel.get("deck_context") or {}
        current = deck.get("current_card") or {}
        binding = self.binding
        if (
            deck.get("member_ref") != binding["deckOccurrence"]
            or current.get("card_ref") != binding["cardRef"]
            or panel["mode"] == "context"
        ):
            return None
        access = _drawing_access(session, {binding["cardRef"]})
        if access is None:
            return None
        location = access._card_location(
            segments=[
                {"type": "Key", "value": "source_assertion_store"},
                {"type": "Record", "value": binding["sourceAssertionId"]},
            ],
        )
        if location["snapshot_id"] != current.get("snapshot_id"):
            return None
        try:
            assertion, _ = access._resolve(location)
        except ArgumentError:
            return None
        if (
            assertion["subject_ref"] != "pdb:1BRS"
            or assertion["source"]["name"] != "RCSB PDB"
            or assertion["source"]["record_id"] != "1BRS"
            or assertion["field_path"] != "relationships.has_structure"
        ):
            return None
        raw = json.dumps(assertion, sort_keys=True, separators=(",", ":")).encode()
        return location if _digest(raw) == binding["sourceAssertionSha256"] else None

    def describe(self, session, panel):
        location = self.location(session, panel)
        if location is None:
            return None
        return {
            "url": URL + "index.html",
            "card_ref": location["card_ref"],
            "snapshot_id": location["snapshot_id"],
            "deck_occurrence": self.binding["deckOccurrence"],
            "source_assertion_id": self.binding["sourceAssertionId"],
        }
