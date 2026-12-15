"""Receive MolSysSketcher drawings for exact retained development captures."""

import hashlib
import io
import json
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

from sabueso.core.errors import ArgumentError

from ._deck_session import _DeckSession
from ._session import _Session
from ._sketcher_preparation import _archive_bytes, _FirstDrawing
from ._sketcher_source import retained_request

_ARCHIVE_SHA256 = "e46a4e106eecb0088b5d7d2ab3ddaf687e63ef495da2bee4b8b16257c790e0a5"
_MODULE_PREFIX = "assets/share/molsyssketcher/dist/"
_MODULE_URL = "/api/sketcher/module/"
_PGA_DRAWING = Path(__file__).parent / "_assets" / "pga_drawing.json"
_RENDERER_SHA256 = "d3155cd8dadedb10c844f4486ae807cff768c1c30ad5125ec232def6a950a19d"
_RENDERER_MANIFEST_SHA256 = (
    "7778057968f2f475a248f96042018096bbc2de313530337f0fcfb33385f25831"
)
# The public walkthrough Card contains the exact CCD projection from the fixture
# used in the handoff. The provider's independent fixture Card has another pin.
_CCD_MASS_CARD = (
    "sabueso:small_molecule:inchikey:XBNHRNFODJOFRU-UHFFFAOYSA-N"
    "@sha256:cbff0b66f56e44c21f651d67b6daf71eb9c8ce668b41195d0ee41d8f7f99cfd8"
)
_WALKTHROUGH_CARD = (
    "sabueso:small_molecule:inchikey:XBNHRNFODJOFRU-UHFFFAOYSA-N"
    "@sha256:73c5c059a128de3a40acd6835731cd4e62dcd0d5c1d90b0bf2427b4a4b29895e"
)


@dataclass(frozen=True)
class _DrawingProfile:
    component_id: str
    assertion_id: str
    source_sha256: str
    original: dict
    document: dict


def _renderer_modules(path):
    if not path.is_dir():
        candidate = _archive_bytes(path, limit=512 * 1024)
        if (
            candidate is None
            or hashlib.sha256(candidate).hexdigest() != _RENDERER_SHA256
        ):
            raise ArgumentError(
                "Choose the verified experimental Sketcher renderer ZIP."
            )
        with ZipFile(io.BytesIO(candidate)) as bundle:
            return {name: bundle.read(name) for name in bundle.namelist()}

    root = path.resolve() / "share" / "molsyssketcher"
    dist = root / "dist"
    if dist.resolve() != dist:
        raise ArgumentError("The Sketcher resource layout must use real directories.")
    manifest = root / "asset-manifest.json"
    raw = _archive_bytes(manifest, limit=32 * 1024)
    if raw is None or hashlib.sha256(raw).hexdigest() != _RENDERER_MANIFEST_SHA256:
        raise ArgumentError(
            "Choose the verified experimental Sketcher resource prefix."
        )
    # The admitted manifest pins metadata, declarations and the complete ESM tree.
    files = {row["path"]: row["sha256"] for row in json.loads(raw)["files"]}
    installed = {entry.relative_to(root).as_posix() for entry in dist.iterdir()}
    installed.update(entry.name for entry in root.iterdir() if entry != dist)
    if installed != files.keys() | {manifest.name}:
        raise ArgumentError("The Sketcher prefix has missing or unlisted resources.")
    modules = {}
    for name, digest in files.items():
        value = _archive_bytes(root / name)
        if value is None or hashlib.sha256(value).hexdigest() != digest:
            raise ArgumentError("A verified Sketcher resource changed.")
        if name.startswith("dist/") and name.endswith(".js"):
            modules[name.removeprefix("dist/")] = value
    return modules


class _Sketcher:
    first_drawing = None

    def __init__(self, path, renderer=None):
        with path.open("rb") as stream:
            archive = stream.read(128 * 1024)
        if hashlib.sha256(archive).hexdigest() != _ARCHIVE_SHA256:
            raise ArgumentError(
                "Choose the verified MolSysSketcher BTS development ZIP."
            )
        with ZipFile(io.BytesIO(archive)) as bundle:
            binding = json.loads(bundle.read("binding.json"))
            document = json.loads(bundle.read("document.json"))
            original = json.loads(bundle.read("source.json"))
            self.modules = {
                name.removeprefix(_MODULE_PREFIX): bundle.read(name)
                for name in bundle.namelist()
                if name.startswith(_MODULE_PREFIX) and name.endswith(".js")
            }
        provider_context = binding["consumerContext"]
        bts = _DrawingProfile(
            "BTS",
            provider_context["sourceAssertionId"],
            binding["sourceSha256"],
            original,
            document,
        )
        self.drawings = dict.fromkeys(
            (_WALKTHROUGH_CARD, provider_context["card"], _CCD_MASS_CARD), bts
        )
        pga = json.loads(_PGA_DRAWING.read_text(encoding="utf-8"))
        # The schema and formula-mass revisions each retain the original CCD declaration.
        pins = [pga.pop("card_ref"), *pga.pop("compatible_card_refs")]
        self.drawings.update(dict.fromkeys(pins, _DrawingProfile(**pga)))
        if renderer is not None:
            try:
                self.modules = _renderer_modules(renderer)
            except OSError as error:
                raise ArgumentError(
                    "The experimental Sketcher renderer is unavailable."
                ) from error
            self.first_drawing = _FirstDrawing(pga["document"]["provider"])

    def _match(self, session):
        access = _drawing_access(session, None if self.first_drawing else self.drawings)
        if access is None:
            return None
        pin = access.context["card_ref"]
        drawing = self.drawings.get(pin)
        request = None
        if drawing is None:
            try:
                retained = retained_request(pin, access._focal.data)
            except ArgumentError:
                return None
            request = retained["request"]
        assertion_id = (
            drawing.assertion_id if drawing else retained["source_assertion_id"]
        )
        location = access._card_location(
            segments=[
                {"type": "Key", "value": "source_assertion_store"},
                {"type": "Record", "value": assertion_id},
            ]
        )
        if drawing is None:
            return location, drawing, request
        try:
            assertion, _ = access._resolve(location)
        except ArgumentError:
            return None
        value = assertion["asserted_value"]
        if (
            assertion["subject_ref"] != f"pdb.ligand:{drawing.component_id}"
            or assertion["source"]["name"] != "PDB CCD"
            or assertion["source"]["record_id"] != drawing.component_id
            or assertion["field_path"] != "relationships.same_as"
            or not isinstance(value, dict)
            or value.get("chem_comp") != drawing.original["chem_comp"]
            or value.get("descriptors") != drawing.original["rcsb_chem_comp_descriptor"]
        ):
            return None
        return location, drawing, request

    def location(self, session):
        match = self._match(session)
        return None if match is None else match[0]

    def describe(self, session, panel):
        match = self._match(session)
        if match is None:
            return None
        location, drawing, request = match
        deck = panel.get("deck_context")
        description = {
            "module_url": _MODULE_URL + "index.js",
            "document": drawing.document if drawing else None,
            "card_ref": location["card_ref"],
            "snapshot_id": location["snapshot_id"],
            "deck_occurrence": deck["member_ref"] if deck else None,
            "source_assertion_id": location["segments"][-1]["value"],
        }
        if drawing:
            description["source_capture_sha256"] = drawing.source_sha256
        else:
            description["source_generation"] = request["original"]["source"][
                "generation"
            ]
        return description

    def preparation_request(self, session, panel):
        match = self._match(session)
        if match is None or not panel.get("orientation"):
            raise ArgumentError(
                "Open a supported retained ligand overview to prepare its drawing."
            )
        _, drawing, request = match
        if drawing is None:
            return request, self.first_drawing
        document = drawing.document
        return {
            "schemaVersion": 1,
            "kind": "molecular-preparation-request",
            "documentId": document["id"],
            "original": {
                "format": "smiles",
                "data": drawing.original["rcsb_chem_comp_descriptor"]["SMILES_stereo"],
                "source": document["original"]["source"],
            },
            "context": document["context"],
        }, document


def _drawing_access(session, pins):
    from ._workspace_scope import _RetainedTrail, _ScopedReading

    if isinstance(session, _ScopedReading):
        session = session.reading
    if isinstance(session, _RetainedTrail):
        return session.retained_card_access(pins)
    if isinstance(session, _DeckSession):
        session = session.card_session
    if isinstance(session, _Session) and session.explorer is not None:
        access = session.explorer.access
        if pins is None or access.context["card_ref"] in pins:
            return access
    return None
