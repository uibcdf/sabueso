"""A source-free reading of a Tile and its explicitly retained destinations."""

import json
import secrets
from copy import copy, deepcopy
from pathlib import Path
from types import SimpleNamespace

from sabueso.core.card_exploration_render import preview
from sabueso.core.errors import (
    ArgumentError,
    RecordNotFoundError,
    ResolverError,
    StorageError,
)
from sabueso.core.snapshot import canonical_json, digest
from sabueso.core.tile import Tile

from ._session import PAGE_SIZE


class _TileSession:
    def __init__(self, root, related_tiles=()):
        self.root = root
        self.links = {
            relationship["id"]: relationship
            for relationship in root.relationships()
            if relationship["subject_ref"] == root.subject_ref
        }
        subjects = {link["object_ref"] for link in self.links.values()}
        self.destinations = {}
        for tile in related_tiles:
            if tile.subject_ref not in subjects or tile.subject_ref == root.subject_ref:
                raise ArgumentError(
                    "A related Tile must match an original outgoing link."
                )
            if tile.subject_ref in self.destinations:
                raise ArgumentError(
                    "Supply one retained capture per linked Tile subject."
                )
            if root.kind == "interface":
                context = root.fields["interface_context"]["value"]
                if (
                    tile.pinned_ref() != context["assembly_tile_ref"]
                    or tile.interface(int(context["interface_id"])).pinned_ref()
                    != root.pinned_ref()
                ):
                    raise ArgumentError(
                        "The interface requires its exact assembly capture."
                    )
            if root.kind == "pdb_entry" and tile.kind == "pdb_assembly":
                from sabueso.core.assembly_corroboration import declaration_document
                from sabueso.core.pisa_tile import base_document

                assembly_id = tile.subject_ref.rsplit(":", 1)[-1]
                original = root.assembly(assembly_id)
                saved = declaration_document(
                    base_document(tile.to_dict()), original.pinned_ref()
                )
                if canonical_json(saved) != canonical_json(
                    base_document(original.to_dict())
                ):
                    raise ArgumentError(
                        "The assembly belongs to a different entry capture."
                    )
            self.destinations[tile.subject_ref] = tile
        self.offset = 0
        self.path = ()
        self.revision = secrets.token_hex(16)

    def fork(self):
        return copy(self)

    def record(self):
        captures = (self.root, *self.destinations.values())
        return {
            "kind": "tile",
            "root": self.root.pinned_ref(),
            "tiles": {tile.pinned_ref(): tile.to_dict() for tile in captures},
            "offset": self.offset,
            "path": list(self.path),
        }

    @classmethod
    def restore(cls, record):
        if set(record) != {"kind", "root", "tiles", "offset", "path"} or not isinstance(
            record["tiles"], dict
        ):
            raise StorageError("Malformed original Tile reading.")
        tiles = {key: Tile.from_dict(value) for key, value in record["tiles"].items()}
        if record["root"] not in tiles or any(
            key != tile.pinned_ref() for key, tile in tiles.items()
        ):
            raise StorageError("The Tile reading holds a foreign capture pin.")
        root = tiles.pop(record["root"])
        try:
            session = cls(root, tiles.values())
        except (ArgumentError, RecordNotFoundError, ResolverError) as error:
            raise StorageError(
                "The Tile reading holds a foreign destination."
            ) from error
        offset = record["offset"]
        if not session.valid_page(offset):
            raise StorageError("Unknown page in the original Tile reading.")
        session.offset = offset
        path = record["path"]
        if (
            not isinstance(path, list)
            or len(path) > 2
            or (path and path[0] not in session.visible_links())
            or (
                len(path) == 2
                and (path[1] != "source" or session.destination(path[0]) is None)
            )
        ):
            raise StorageError(
                "Foreign citation position in the original Tile reading."
            )
        session.path = tuple(path)
        return session

    def valid_page(self, offset):
        return (
            type(offset) is int
            and 0 <= offset < max(1, len(self.links))
            and offset % PAGE_SIZE == 0
        )

    def visible_links(self):
        return tuple(self.links)[self.offset : self.offset + PAGE_SIZE]

    def destination(self, link_ref):
        return self.destinations.get(self.links[link_ref]["object_ref"])

    def panel(self):
        link = self.links[self.path[0]] if self.path else None
        destination = self.destination(self.path[0]) if link else None
        source = link and (destination is None or len(self.path) == 2)
        active = destination if link and not source else self.root
        context = {
            "tile_ref": active.pinned_ref(),
            "origin_tile_ref": self.root.pinned_ref(),
        }
        body = {name: field["value"] for name, field in active.fields.items()}
        if not link and active.kind in ("pdb_assembly", "interface"):
            body["source_assertions"] = active.source_assertions
        rows, title, summary = [], _title(active), _summary(active.kind, body)
        result = context["tile_ref"]
        if link:
            is_assembly = link["predicate"] == "has_assembly"
            citation_label = {
                "has_assembly": "assembly declaration",
                "interface_of": "interface report",
            }.get(link["predicate"], "citation")
            claim_tile = (
                destination if is_assembly and destination is not None else self.root
            )
            ids = link["source_assertion_ids"] if claim_tile is self.root else None
            claims = [
                row
                for row in claim_tile.source_assertions
                if ids is None or row["id"] in ids
            ]
            context.update(
                relationship=deepcopy(link),
                source_refs=[
                    claim_tile.pinned_ref() + "#" + row["id"] for row in claims
                ],
            )
            if source:
                title = f"Original {citation_label} · {link['object_ref']}"
                summary = None
                body = {"relationship": link, "source_assertions": claims}
                context["tile_ref"] = claim_tile.pinned_ref()
                result = context["source_refs"][0]
            else:
                rows.append(
                    {
                        "ref": "source",
                        "kind": "source",
                        "label": (
                            "PDBePISA and RCSB PDB"
                            if link["predicate"] == "interface_of"
                            else f"Declared in {self.root.subject_ref}"
                            if is_assembly
                            else f"Cited by {self.root.subject_ref}"
                        ),
                        "open_label": f"View original {citation_label}",
                    }
                )
        else:
            for key in self.visible_links():
                row = self.links[key]
                role = row["qualifiers"].get("role")
                target = self.destination(key)
                is_assembly = row["predicate"] in ("has_assembly", "interface_of")
                assembly_id = row["qualifiers"].get("assembly_id")
                rows.append(
                    {
                        "ref": key,
                        "kind": "citation"
                        if row["predicate"] == "cites"
                        else "relationship",
                        "label": (
                            f"Assembly {assembly_id}"
                            if is_assembly
                            else f"{row['object_ref']} · {role}"
                            if role
                            else row["object_ref"]
                        ),
                        "open_label": "View original interface report"
                        if row["predicate"] == "interface_of" and target is None
                        else _link_action(target, assembly_id if is_assembly else None),
                    }
                )
        view_ref = "TV_" + digest(
            canonical_json(
                [
                    self.root.pinned_ref(),
                    sorted(tile.pinned_ref() for tile in self.destinations.values()),
                    self.offset,
                    list(self.path),
                    result,
                ]
            )
        ).removeprefix("sha256:")
        return {
            "format": "sabueso.explorer_panel@1",
            "workspace": "tile",
            "mode": "saved",
            "profile": active.kind,
            "revision": self.revision,
            "title": title,
            "text": json.dumps(body, indent=2, ensure_ascii=False),
            "tile_summary": summary,
            "tile_context": context,
            "result_ref": result,
            "view_ref": view_ref,
            "full_text": None,
            "topics": [],
            "items": rows,
            "offset": 0 if link else self.offset,
            "count": len(rows) if link else len(self.links),
            "has_previous": not link and self.offset > 0,
            "has_next": not link and self.offset + PAGE_SIZE < len(self.links),
            "can_back": bool(link),
            "can_related": False,
            "can_save": False,
            "saved_file": None,
            "outcome": {"status": "ok", "reason": None},
        }

    def dispatch(self, request):
        actions = {
            "back": set(),
            "overview": set(),
            "open": {"item_ref"},
            "page": {"offset"},
        }
        name = request.get("name") if isinstance(request, dict) else None
        if (
            not isinstance(name, str)
            or name not in actions
            or (
                set(request) != {"name", "revision", *actions[name]}
                or request["revision"] != self.revision
            )
        ):
            raise ArgumentError("Choose an action from the current Tile reading.")
        if name == "back" and self.path:
            self.path = self.path[:-1]
        elif name == "overview":
            self.path = ()
        elif name == "page" and not self.path and self.valid_page(request["offset"]):
            self.offset = request["offset"]
        elif name == "open":
            ref = request["item_ref"]
            if not self.path and isinstance(ref, str) and ref in self.visible_links():
                self.path = (ref,)
            elif (
                len(self.path) == 1
                and ref == "source"
                and self.destination(self.path[0]) is not None
            ):
                self.path = (*self.path, "source")
            else:
                raise ArgumentError("Choose an original link from this Tile reading.")
        else:
            raise ArgumentError("This action is unavailable at the current Tile.")
        self.revision = secrets.token_hex(16)
        return self.panel()


def _title(tile):
    return f"{tile.kind.replace('_', ' ').capitalize()} · {tile.subject_ref}"


def _link_action(target, assembly_id):
    if assembly_id is not None:
        return (
            f"Open assembly {assembly_id}"
            if target
            else "View original assembly declaration"
        )
    if target is None:
        return "View original citation"
    return (
        "Open cited publication"
        if target.kind == "publication"
        else "Open related Tile"
    )


def _summary(kind, fields):
    if kind == "clinical_study":
        protocol = fields.get("protocolSection") or {}
        values = [
            ("Title", protocol.get("identificationModule", {}).get("briefTitle")),
            ("Registry status", protocol.get("statusModule", {}).get("overallStatus")),
        ]
    elif kind == "publication":
        values = [
            ("Title", fields.get("title")),
            ("PubMed ID", fields.get("pmid")),
            ("DOI", fields.get("doi")),
        ]
    elif kind == "interface":
        context = fields["interface_context"]
        report = fields["report"]
        values = [
            ("PDB entry", context["pdb_id"]),
            ("Assembly", context["assembly_id"]),
            ("PDBePISA interface", context["interface_id"]),
            ("Chains", " / ".join(row["chain_id"] for row in report["molecules"])),
            ("Interface area", f"{report['interface_area']} Å²"),
            ("Hydrogen bonds", report["number_hydrogen_bonds"]),
            ("Salt bridges", report["number_salt_bridges"]),
        ]
    elif kind == "pdb_assembly":
        rows = fields.get("generators")
        if not isinstance(rows, list):
            return None
        values = []
        for i, row in enumerate(rows, start=1):
            if not isinstance(row, dict):
                continue
            labels = row.get("asym_id_list")
            values.extend(
                [
                    (
                        f"Label asym IDs · generator {i}",
                        ", ".join(labels)
                        if isinstance(labels, list)
                        and all(isinstance(label, str) for label in labels)
                        else None,
                    ),
                    (
                        f"Operator expression · generator {i}",
                        row.get("oper_expression"),
                    ),
                ]
            )
    else:
        return None
    return {
        "fields": [
            {"label": label, "text": preview(value, limit=400)}
            for label, value in values
            if isinstance(value, (str, int))
        ]
    }


def save_tile_reading(root, path, related_tiles, **options):
    from ._workspace import save_workspace

    workspace = SimpleNamespace(
        session=_TileSession(root, related_tiles),
        output_directory=Path(path).parent,
        resolution=None,
        resolution_history=(),
    )
    return save_workspace(workspace, path, **options)
