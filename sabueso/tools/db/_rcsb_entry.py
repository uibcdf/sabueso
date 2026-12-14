"""Native RCSB entry hierarchy and revision-checked deposited inventory."""

import xml.etree.ElementTree as ET
import zlib
from copy import deepcopy
from datetime import date
from gzip import GzipFile
from hashlib import sha256
from io import BytesIO
from types import MappingProxyType

from sabueso.core.errors import ConnectorError

HEADER_BYTES = 8 * 1024**2
HEADER_EXPANDED_BYTES = 64 * 1024**2
ENTITY_CATEGORIES = ("entity", "struct_asym", "entity_poly", "pdbx_entity_nonpoly")
SCHEMES = ("pdbx_poly_seq_scheme", "pdbx_nonpoly_scheme", "pdbx_branch_scheme")
REVISION_MISMATCH = "The GraphQL and archive header revisions differ."


class _HeaderBuilder(ET.TreeBuilder):
    def doctype(self, *_):
        raise ValueError("Unexpected document type in RCSB XML header.")


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _row(element):
    cells = dict(element.attrib)
    for child in element:
        value = child.text
        if len(child) or child.attrib:
            value = {"value": child.text, "fields": _row(child)}
        name = _local(child.tag)
        if name in cells:
            previous = cells[name]
            cells[name] = (
                [*previous, value] if isinstance(previous, list) else [previous, value]
            )
        else:
            cells[name] = value
    return cells


def read_header(raw, *, expected_entry=None):
    """Decode the coordinate-free XML archive, keeping all returned categories."""
    try:
        if len(raw) > HEADER_BYTES:
            raise ValueError("Encoded header exceeds its byte limit.")
        with GzipFile(fileobj=BytesIO(raw)) as stream:
            xml = stream.read(HEADER_EXPANDED_BYTES + 1)
        if len(xml) > HEADER_EXPANDED_BYTES:
            raise ValueError("Decoded header exceeds its byte limit.")
        root = ET.fromstring(xml, parser=ET.XMLParser(target=_HeaderBuilder()))
        if _local(root.tag) != "datablock":
            raise ValueError("Expected one PDBML datablock.")
        if expected_entry is not None and (
            root.get("datablockName", "").upper() != f"{expected_entry}-NOATOM"
        ):
            raise ValueError("Wrong PDBML header datablock.")
        categories = {}
        for group in root:
            category = _local(group.tag)
            if not category.endswith("Category"):
                raise ValueError("Unexpected PDBML category.")
            name = category.removesuffix("Category")
            if name in categories:
                raise ValueError(f"Repeated PDBML category {name}.")
            if expected_entry is not None and any(
                _local(element.tag) != name for element in group
            ):
                raise ValueError(f"Unexpected row in PDBML category {name}.")
            categories[name] = [_row(element) for element in group]
        result = {"sha256": sha256(raw).hexdigest(), "categories": categories}
        if expected_entry is not None:
            result["xml_sha256"] = sha256(xml).hexdigest()
        return result
    except (OSError, EOFError, ValueError, zlib.error, ET.ParseError) as exc:
        raise ConnectorError(f"Invalid RCSB archive header: {exc}") from exc


def revision(info):
    """The source-declared revision tuple, when all three fields are supplied."""
    try:
        return (
            int(info["major_revision"]),
            int(info["minor_revision"]),
            date.fromisoformat(info["revision_date"].split("T")[0]).isoformat(),
        )
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


def _by_id(rows, key):
    result = {}
    for row in rows:
        ident = row.get(key)
        if not ident or ident in result:
            raise ValueError(f"Missing or repeated {key} in RCSB archive header.")
        result[ident] = row
    return result


def _values(rows, key):
    return tuple(
        dict.fromkeys(row[key] for row in rows if row.get(key) not in (None, ".", "?"))
    )


def _entity_order(entity):
    key = entity["entity_id"]
    return (0, int(key), key) if key.isdecimal() else (1, key, key)


def _graph_inventory(record):
    entities = {}
    for category, kind, prefix in (
        ("polymer_entities", "polymer", "polymer"),
        ("assembly_nonpolymer_entities", "non-polymer", "nonpolymer"),
        ("branched_entities", "branched", "branched"),
    ):
        ident = f"rcsb_{prefix}_entity_container_identifiers"
        instance_ident = f"rcsb_{prefix}_entity_instance_container_identifiers"
        for pos, record_row in enumerate(record.get(category) or []):
            ids = record_row.get(ident) or {}
            if ids.get("entity_id") is None:
                continue
            number = str(ids["entity_id"])
            records = {}
            for instance in record_row.get(f"{prefix}_entity_instances") or []:
                row = instance.get(instance_ident) or {}
                if row.get("asym_id"):
                    records[row["asym_id"]] = row.get("auth_asym_id")
            for label in ids.get("asym_ids") or []:
                records.setdefault(label, None)
            comp = ids.get("nonpolymer_comp_id")
            entities[number] = {
                "entity_id": number,
                "kind": "water" if comp == "HOH" else kind,
                "description": (record_row.get(f"rcsb_{prefix}_entity") or {}).get(
                    "pdbx_description"
                ),
                "polymer_type": (record_row.get("entity_poly") or {}).get("type"),
                "component_id": comp,
                "uniprot_ids": list(ids.get("uniprot_ids") or []),
                "alignments": record_row.get("rcsb_polymer_entity_align") or [],
                "auth_asym_ids": list(ids.get("auth_asym_ids") or []),
                "instances": [
                    {"asym_id": key, "auth_asym_ids": [val] if val else []}
                    for key, val in records.items()
                ],
                "locators": [{"representation": "graphql", "path": [category, pos]}],
            }
    return entities


def _merge_inventory(accession, graph_revision, entities, header):
    categories = header["categories"]
    (entry,) = categories.get("entry", [])
    if entry.get("id", "").upper() != accession:
        raise ValueError("Archive header belongs to a different entry.")
    revisions = _by_id(categories.get("pdbx_audit_revision_history", []), "ordinal")
    latest = revision(revisions[max(revisions, key=int)]) if revisions else None
    if graph_revision is None or latest is None:
        raise ValueError("The source revision is unavailable.")
    if latest != graph_revision:
        raise ValueError(REVISION_MISMATCH)
    declared = _by_id(categories["entity"], "id")
    asyms = _by_id(categories["struct_asym"], "id")
    polymers = _by_id(categories.get("entity_poly", []), "entity_id")
    compounds = _by_id(categories.get("pdbx_entity_nonpoly", []), "entity_id")
    if any(row.get("entity_id") not in declared for row in asyms.values()):
        raise ValueError("An archive label asym ID refers to an undeclared entity.")
    if not entities.keys() <= declared.keys():
        raise ValueError("GraphQL lists an entity absent from the archive header.")
    labels = {}
    for scheme in SCHEMES:
        for row in categories.get(scheme, []):
            label = row.get("asym_id")
            if label not in asyms or asyms[label]["entity_id"] != row.get("entity_id"):
                raise ValueError("An archive chain scheme disagrees with struct_asym.")
            labels.setdefault(label, []).append(row)
    result = []
    for number, native in declared.items():
        graph = entities.get(number, {})
        kind = native.get("type")
        if not kind:
            raise ValueError("A deposited entity has no type.")
        component = compounds.get(number, {}).get("comp_id")
        if graph.get("kind", kind) != kind or graph.get("component_id") not in (
            None,
            component,
        ):
            raise ValueError("GraphQL and archive declarations disagree on an entity.")
        instances = {
            label: list(_values(labels.get(label, []), "pdb_strand_id"))
            for label, row in asyms.items()
            if row["entity_id"] == number
        }
        for instance in graph.get("instances", []):
            label = instance["asym_id"]
            if (
                label not in instances
                or instances[label]
                and not set(instance["auth_asym_ids"]) <= set(instances[label])
            ):
                raise ValueError(
                    "GraphQL and archive declarations disagree on a chain."
                )
            if not instances[label]:
                instances[label] = instance["auth_asym_ids"]
        graph_authors = set(graph.get("auth_asym_ids", ()))
        authors = sorted({author for ids in instances.values() for author in ids})
        if graph_authors and authors and graph_authors != set(authors):
            raise ValueError(
                "GraphQL and archive declarations disagree on author labels."
            )
        result.append(
            {
                "entity_id": number,
                "kind": kind,
                "description": native.get("pdbx_description")
                or graph.get("description"),
                "polymer_type": polymers.get(number, {}).get("type"),
                "component_id": component,
                "uniprot_ids": graph.get("uniprot_ids", []),
                "alignments": graph.get("alignments", []),
                "auth_asym_ids": authors or sorted(graph_authors),
                "instances": [
                    {"asym_id": label, "auth_asym_ids": ids}
                    for label, ids in instances.items()
                ],
                "locators": [
                    *graph.get("locators", []),
                    {
                        "representation": "pdbml_header",
                        "category": "entity",
                        "id": number,
                    },
                ],
            }
        )
    return result


class EntrySection:
    """Detached view of a native section. Entity rows can be addressed by ID."""

    def __init__(self, records):
        self._records = deepcopy(records)

    @property
    def records(self):
        return deepcopy(self._records)

    def by_id(self, identifier):
        """Select one deposited entity and its label-asym instances."""
        for row in self._records:
            if row["entity_id"] == identifier:
                return _EntryEntity(row)
        raise KeyError(identifier)


class _EntryEntity:
    def __init__(self, row):
        self._row = row

    @property
    def record(self):
        return deepcopy(self._row)

    @property
    def instances(self):
        return deepcopy(self._row["instances"])


class EntryResult:
    """A captured RCSB entry. Section navigation never performs acquisition."""

    def __init__(
        self,
        entry,
        header=None,
        header_error=None,
        *,
        scope="all",
        resources=(),
        gaps=(),
    ):
        self._entry = deepcopy(
            {k: v for k, v in entry.items() if k != "acquisition_trace"}
        )
        self._header = deepcopy(header)
        self._scope = scope
        self._resources = deepcopy(list(resources))
        self._gaps = deepcopy(list(gaps))
        record = self._entry["record"]
        ident = self._entry["query"]["pdb_id"]
        if not isinstance(record, dict) or record.get("rcsb_id") != ident:
            raise ConnectorError("RCSB returned the wrong entry.")
        self.accession = ident
        self.revision = revision(record.get("rcsb_accession_info"))
        graph_entities = _graph_inventory(record)
        entities = graph_entities.values()
        reason = header_error
        if header is not None:
            try:
                entities = _merge_inventory(
                    ident, self.revision, graph_entities, header["record"]
                )
            except (KeyError, ValueError) as exc:
                reason = str(exc)
        else:
            reason = reason or "Archive header unavailable."
        inventory = sorted(entities, key=_entity_order)
        self._inventory = {
            "entry_id": ident,
            "scope": "deposited",
            "revision": list(self.revision) if self.revision else None,
            "status": "partial" if reason else "complete",
            "reason": reason,
            "entities": inventory,
        }
        native = {
            "graphql": record,
            "pdbml_header": (header or {}).get("record", {}).get("categories"),
        }
        self._sections = MappingProxyType(
            {
                "entities": inventory,
                "experiment": {
                    "methods": record.get("exptl"),
                    "refinement": record.get("refine"),
                    "entry_info": record.get("rcsb_entry_info"),
                },
                "assemblies": record.get("assemblies"),
                "citations": record.get("rcsb_primary_citation"),
                "core_records": self._resources,
                "files": [
                    {
                        "role": "coordinate_model",
                        "url": f"https://files.rcsb.org/download/{ident}.cif.gz",
                    },
                    {
                        "role": "entry_header",
                        "url": f"https://files.rcsb.org/download/{ident.lower()}-noatom.xml.gz",
                    },
                ],
                **native,
            }
        )

    @property
    def inventory(self):
        return deepcopy(self._inventory)

    @property
    def coverage(self):
        return {
            "requested_scope": self._scope,
            "deposited_inventory": self._inventory["status"],
            "archive_header": "acquired" if self._header else "unavailable",
            "graphql_projection": "partial"
            if self._entry["record"].get("_partial")
            else "acquired",
            "whole_resource": (
                "not_queried"
                if self._scope != "all"
                else "partial"
                if self._gaps or self._inventory["status"] != "complete"
                else "complete"
            ),
            "resource_gaps": deepcopy(self._gaps),
            "scope_basis": "RCSB core entry, declared entities, instances, assemblies and PDBML metadata",
        }

    @property
    def sources(self):
        return [
            deepcopy(x)
            for x in (self._entry, self._header, *self._resources)
            if x is not None
        ]

    @property
    def acquisition_trace(self):
        return deepcopy(getattr(self, "_acquisition_trace", None))

    def sections(self):
        return tuple(self._sections)

    def section(self, name):
        return EntrySection(self._sections[name])
