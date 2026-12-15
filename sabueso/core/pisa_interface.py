"""One source-numbered PDBePISA interface from a specific assembly capture."""

from sabueso.mappings.pdbe_pisa import SOURCE, report_assertion

from .errors import (
    ArgumentError,
    ConnectorError,
    RecordNotFoundError,
    ResolverError,
    StorageError,
)
from .pisa_tile import (
    MAX_INTERFACES,
    _area,
    check_declaration,
    contact_counts,
    contact_pairs,
)
from .relationship_store import make_relationship
from .snapshot import canonical_json
from .source_assertion_store import make_source_assertion
from .tile import PISA_INTERFACE_FORMAT, Tile, tile_reference

BURIAL_RULE = "positive_pisa_residue_burial@1"


def _declaration(statement, assembly, pdb_id, assembly_id):
    """Bind entry revision and native assembly number to their original RCSB source."""
    native = statement["asserted_value"]
    metadata = statement["source_metadata"]
    entry, pin = tile_reference(metadata["entry_tile_ref"])
    path = metadata["record_path"]
    if (
        not pin
        or entry != f"sabueso:tile/pdb_entry/pdb:{pdb_id}"
        or native["rcsb_assembly_container_identifiers"]["assembly_id"] != assembly_id
        or len(path) != 2
        or path[0] != "assemblies"
        or type(path[1]) is not int
        or path[1] < 0
    ):
        raise StorageError("Foreign assembly declaration for the PDBePISA interface.")
    claim = make_source_assertion(
        "pdb_assembly.declaration",
        native,
        "RCSB PDB",
        pdb_id,
        statement["retrieved_at"],
        subject_ref=assembly,
    )
    claim["source_metadata"] = metadata
    if canonical_json(claim) != canonical_json(statement):
        raise StorageError("Inconsistent RCSB declaration for the PDBePISA interface.")
    return claim


def _document(parent, statement, records):
    owner, pin = tile_reference(parent)
    if not pin or not owner.startswith("sabueso:tile/pdb_assembly/"):
        raise StorageError("An interface requires a pinned assembly.")
    assembly = owner.split("/")[-1]
    _, pdb_id, assembly_id = assembly.split(":")
    declaration = _declaration(statement, assembly, pdb_id, assembly_id)
    revision = declaration["source_metadata"]["entry_revision"]
    summary, detail = records
    native_id = detail["query"]["interface_id"]
    if not isinstance(native_id, str) or not native_id.isdecimal():
        raise StorageError("Invalid native interface number.")
    number = int(native_id)
    overview = report_assertion(summary, pdb_id, assembly_id, 0)
    report = report_assertion(detail, pdb_id, assembly_id, number)
    header = overview["asserted_value"][pdb_id.lower()]
    binding_rule = check_declaration(declaration["asserted_value"], pdb_id, records)
    if not 1 <= number <= header["assembly"]["interface_count"] <= MAX_INTERFACES:
        raise StorageError("Interface is outside the declared PISA report.")
    subject = f"pdbe_pisa:{pdb_id}:{assembly_id}:{number}"
    refs = [declaration["id"], overview["id"], report["id"]]
    context = {
        "assembly_tile_ref": parent,
        "entry_revision": revision,
        "pdb_id": pdb_id,
        "assembly_id": assembly_id,
        "interface_id": str(number),
        "source": SOURCE,
        "pisa_version": header["pisa_version"],
    }
    if binding_rule:
        context["reported_assembly_id"] = header["assembly"]["id"]
        context["binding_rule"] = binding_rule
    return {
        "format": PISA_INTERFACE_FORMAT,
        "id": f"sabueso:tile/interface/{subject}",
        "subject_ref": subject,
        "revision": revision,
        "assembly_tile_ref": parent,
        "pisa_records": records,
        "fields": {
            "interface_context": {"value": context, "source_assertion_ids": refs},
            "report": {
                "value": report["asserted_value"],
                "source_assertion_ids": [report["id"]],
            },
        },
        "source_assertions": [declaration, overview, report],
        "relationships": [
            make_relationship(subject, "interface_of", assembly, context, refs)
        ],
    }


def validate_interface(document):
    """Check the assembly declaration and both reports without sibling interfaces."""
    try:
        expected = _document(
            document["assembly_tile_ref"],
            document["source_assertions"][0],
            document["pisa_records"],
        )
        if canonical_json(document) != canonical_json(expected):
            raise StorageError("Interface differs from its PDBePISA capture.")
    except (
        AttributeError,
        ConnectorError,
        IndexError,
        KeyError,
        TypeError,
        ValueError,
    ) as exc:
        raise StorageError("Malformed PDBePISA interface capture.") from exc


def select_interface(assembly, interface_id):
    if assembly.kind != "pdb_assembly":
        raise ArgumentError("Choose a PDB assembly before selecting an interface.")
    capture = assembly.to_dict()
    records = capture.get("pisa_records")
    if records is None:
        raise ResolverError("Open the assembly with pisa=True to capture interfaces.")
    if interface_id >= len(records):
        raise RecordNotFoundError("No such interface in this captured PISA report.")
    declaration = capture["source_assertions"][0]
    if (
        declaration["asserted_value"] != capture["fields"]["declaration"]["value"]
        or declaration["source_metadata"]["entry_revision"] != capture["revision"]
        or declaration["source_metadata"]["entry_tile_ref"] != capture["entry_tile_ref"]
    ):
        raise StorageError("The assembly differs from its RCSB declaration.")
    return Tile(
        _document(capture["pin"], declaration, [records[0], records[interface_id]])
    )


def _participant(molecule):
    return {
        key: molecule.get(key) for key in ("molecule_id", "chain_id", "molecule_class")
    }


def _residue_surfaces(report, *, buried_only):
    """Preserve every native row, including zero burial and insertion codes."""
    rows = []
    for molecule in report["molecules"]:
        names = molecule.get("residue_label_comp_ids")
        if not isinstance(names, list):
            return None
        columns = {
            "residue_name": names,
            "author_residue_id": molecule.get("residue_seq_ids"),
            "label_seq_id": molecule.get("residue_label_seq_ids"),
            "insertion_code": molecule.get("residue_ins_codes"),
            "accessible_surface_area": molecule.get("accessible_surface_areas"),
            "buried_surface_area": molecule.get("buried_surface_areas"),
        }
        if any(
            not isinstance(values, list) or len(values) != len(names)
            for values in columns.values()
        ):
            return None
        for index in range(len(names)):
            item = {name: values[index] for name, values in columns.items()}
            for key in ("accessible_surface_area", "buried_surface_area"):
                value = item[key]
                if type(value) not in (float, int) or value < 0:
                    return None
            if buried_only and item["buried_surface_area"] == 0:
                continue
            item["accessible_surface_area"] = _area(item["accessible_surface_area"])
            item["buried_surface_area"] = _area(item["buried_surface_area"])
            rows.append({**_participant(molecule), **item})
    return rows


def read(tile, pin, *, cite, name):
    from .molecular_properties import PropertyAnswer, _citations

    fields = tile.fields
    report = fields["report"]["value"]
    node = fields["report"]
    rule = None
    if name == "interface_context":
        node = fields[name]
        value = node["value"]
    elif name == "interface_participants":
        value = [_participant(row) for row in report["molecules"]]
    elif name == "interface_area":
        value = _area(report[name])
    elif name == "contact_counts":
        value = contact_counts(report)
    elif name == "contacts":
        value = contact_pairs(report)
    elif name in ("residue_surfaces", "buried_residues"):
        if name == "buried_residues":
            rule = BURIAL_RULE
        value = _residue_surfaces(report, buried_only=rule is not None)
    else:
        raise ArgumentError("Unknown PDBePISA interface property.")
    sources = []
    if cite:
        store = {row["id"]: row for row in tile.source_assertions}
        sources = _citations(store, dict.fromkeys(node["source_assertion_ids"]), pin)
    if value is None:
        return PropertyAnswer(
            sources=sources,
            status="unavailable",
            reason="incomplete_residue_arrays",
            selection_rule=rule,
        )
    return PropertyAnswer(value, sources, "known", selection_rule=rule)
