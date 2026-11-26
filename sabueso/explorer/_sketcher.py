"""Receive the exact local MolSysSketcher BTS development handoff."""

import hashlib
import io
import json
from zipfile import ZipFile

from sabueso.core.errors import ArgumentError

from ._deck_session import _DeckSession
from ._session import _Session

_ARCHIVE_SHA256 = "e46a4e106eecb0088b5d7d2ab3ddaf687e63ef495da2bee4b8b16257c790e0a5"
_MODULE_PREFIX = "assets/share/molsyssketcher/dist/"
_MODULE_URL = "/api/sketcher/module/"
# The public walkthrough Card contains the exact CCD projection from the fixture
# used in the handoff. The provider's independent fixture Card has another pin.
_WALKTHROUGH_CARD = (
    "sabueso:small_molecule:inchikey:XBNHRNFODJOFRU-UHFFFAOYSA-N"
    "@sha256:73c5c059a128de3a40acd6835731cd4e62dcd0d5c1d90b0bf2427b4a4b29895e"
)


class _Sketcher:
    def __init__(self, path):
        with path.open("rb") as stream:
            archive = stream.read(128 * 1024)
        if hashlib.sha256(archive).hexdigest() != _ARCHIVE_SHA256:
            raise ArgumentError(
                "Choose the verified MolSysSketcher BTS development ZIP."
            )
        with ZipFile(io.BytesIO(archive)) as bundle:
            self.binding = json.loads(bundle.read("binding.json"))
            self.document = json.loads(bundle.read("document.json"))
            self.original = json.loads(bundle.read("source.json"))
            self.modules = {
                name.removeprefix(_MODULE_PREFIX): bundle.read(name)
                for name in bundle.namelist()
                if name.startswith(_MODULE_PREFIX) and name.endswith(".js")
            }
        provider_context = self.binding["consumerContext"]
        self.cards = {_WALKTHROUGH_CARD, provider_context["card"]}
        self.assertion_id = provider_context["sourceAssertionId"]

    def location(self, session):
        from ._workspace_scope import _RetainedTrail, _ScopedReading

        if isinstance(session, _ScopedReading):
            session = session.reading
        if isinstance(session, _RetainedTrail):
            access = session.retained_card_access(self.cards)
        else:
            reading = (
                session.card_session if isinstance(session, _DeckSession) else session
            )
            access = (
                reading.explorer.access
                if isinstance(reading, _Session) and reading.explorer is not None
                else None
            )
        if access is None or access.context["card_ref"] not in self.cards:
            return None
        location = access._card_location(
            segments=[
                {"type": "Key", "value": "source_assertion_store"},
                {"type": "Record", "value": self.assertion_id},
            ]
        )
        try:
            assertion, _ = access._resolve(location)
        except ArgumentError:
            return None
        value = assertion["asserted_value"]
        if (
            assertion["subject_ref"] != "pdb.ligand:BTS"
            or assertion["source"]["name"] != "PDB CCD"
            or assertion["source"]["record_id"] != "BTS"
            or assertion["field_path"] != "relationships.same_as"
            or value["chem_comp"] != self.original["chem_comp"]
            or value["descriptors"] != self.original["rcsb_chem_comp_descriptor"]
        ):
            return None
        return location

    def describe(self, session, panel):
        location = self.location(session)
        if location is None:
            return None
        deck = panel.get("deck_context")
        return {
            "module_url": _MODULE_URL + "index.js",
            "document": self.document,
            "card_ref": location["card_ref"],
            "snapshot_id": location["snapshot_id"],
            "deck_occurrence": deck["member_ref"] if deck else None,
            "source_assertion_id": self.assertion_id,
            "source_capture_sha256": self.binding["sourceSha256"],
        }
