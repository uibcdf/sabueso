"""Attach original PDBePISA reports to an existing assembly capture."""

from copy import deepcopy

from sabueso.mappings.pdbe_pisa import CONTACTS, SOURCE, assertions
from sabueso.tools.db import pdbe_pisa

from .errors import ConnectorError, StorageError
from .pisa_scope import check_numbering
from .snapshot import canonical_json

FIELDS = ("pisa_summary", "pisa_interfaces")
MAX_INTERFACES = 64


def base_document(document):
    base = dict(document)
    base.pop("pin", None)
    if "pisa_records" in base:
        base.pop("pisa_records")
        base["fields"] = {
            key: row for key, row in base["fields"].items() if key not in FIELDS
        }
        base["source_assertions"] = [
            row for row in base["source_assertions"] if row["source"]["name"] != SOURCE
        ]
    return base


def check_declaration(declaration, entry, records):
    """Check the polymer count and original chain labels for the supplied reports."""
    stated_count = (declaration.get("pdbx_struct_assembly") or {}).get(
        "oligomeric_count"
    )
    header = records[0]["record"][entry.lower()]
    rule = check_numbering(header, declaration, records[1:])
    native_count = header["assembly"].get("macromolecular_size")
    if (
        type(stated_count) is int
        and native_count is not None
        and str(native_count) != str(stated_count)
    ):
        raise ConnectorError(
            "The PISA macromolecule count differs from the deposited assembly."
        )
    generators = declaration.get("pdbx_struct_assembly_gen") or []
    labels = {label for row in generators for label in row.get("asym_id_list") or []}
    for record in records[1:]:
        native = record["record"]
        for kind in CONTACTS:
            contacts = native[kind]
            observed = {
                label
                for side in (1, 2)
                for label in contacts.get(f"atom_site_{side}_orig_label_asym_ids", [])
                if label not in (None, "", ".", "?")
            }
            if labels and not observed <= labels:
                raise ConnectorError(
                    "PISA reports a contact outside the deposited assembly labels."
                )
    return rule


def _extend(document, records):
    _, entry, assembly_id = document["subject_ref"].split(":")
    claims = assertions(records, entry, assembly_id)
    check_declaration(document["fields"]["declaration"]["value"], entry, records)
    summary, *interfaces = claims
    return {
        **document,
        "pisa_records": records,
        "fields": {
            **document["fields"],
            "pisa_summary": {
                "value": summary["asserted_value"],
                "source_assertion_ids": [summary["id"]],
            },
            "pisa_interfaces": {
                "value": [row["asserted_value"] for row in interfaces],
                "source_assertion_ids": [row["id"] for row in interfaces]
                or [summary["id"]],
            },
        },
        "source_assertions": [*document["source_assertions"], *claims],
    }


def validate_pisa_tile(document):
    if "pisa_records" not in document:
        if set(FIELDS).intersection(document["fields"]):
            raise StorageError("PISA fields require the original report records.")
        return
    if not isinstance(document["pisa_records"], list) or not (
        1 <= len(document["pisa_records"]) <= MAX_INTERFACES + 1
    ):
        raise StorageError("Malformed or excessive PISA report records.")
    try:
        expected = _extend(base_document(document), document["pisa_records"])
    except (ConnectorError, AttributeError, KeyError, TypeError, ValueError) as exc:
        raise StorageError("Invalid original PISA report for the assembly.") from exc
    if canonical_json(expected) != canonical_json(document):
        raise StorageError(
            "PISA fields and citations differ from the original records."
        )


def with_pisa(tile, client=None):
    from .tile import Tile

    _, pdb_id, assembly_id = tile.subject_ref.split(":")
    summary = pdbe_pisa.get_assembly(pdb_id, assembly_id, client=client)
    count = summary["record"][pdb_id.lower()]["assembly"]["interface_count"]
    if count > MAX_INTERFACES:
        raise ConnectorError(
            f"The PISA report exceeds the {MAX_INTERFACES}-interface limit."
        )
    records = [summary]
    for interface_id in range(1, count + 1):
        records.append(
            pdbe_pisa.get_interface(pdb_id, assembly_id, interface_id, client=client)
        )
    native = [
        {k: v for k, v in row.items() if k != "acquisition_trace"} for row in records
    ]
    return Tile(_extend(base_document(tile.to_dict()), native))


def _area(value):
    from .quantities import quantity_node, to_quantity

    return (
        to_quantity(quantity_node(value, "angstrom ** 2"))
        if value is not None
        else None
    )


def _contacts(columns):
    from .quantities import quantity_node, to_quantity

    atom_fields = {
        "author_chain_id": "chains",
        "label_asym_id": "label_asym_ids",
        "original_label_asym_id": "orig_label_asym_ids",
        "residue_name": "residues",
        "author_residue_id": "seq_nums",
        "label_seq_id": "label_seq_ids",
        "insertion_code": "inscodes",
        "atom_name": "label_atom_ids",
        "uniprot_accession": "unp_accs",
        "uniprot_position": "unp_nums",
    }
    return [
        {
            "distance": to_quantity(quantity_node(distance, "angstrom")),
            "atoms": [
                {
                    name: columns[key][index]
                    for name, suffix in atom_fields.items()
                    if (key := f"atom_site_{side}_{suffix}") in columns
                }
                for side in (1, 2)
            ],
        }
        for index, distance in enumerate(columns["bond_distances"])
    ]


def contact_counts(report):
    return {kind: report["number_" + kind] for kind in CONTACTS}


def contact_pairs(report):
    return {kind: _contacts(report[kind]) for kind in CONTACTS}


def pisa_summary(tile, pin, *, cite):
    from .molecular_properties import PropertyAnswer, _tile_field

    if "pisa_summary" not in tile.fields:
        return PropertyAnswer(status="not_queried", reason="pisa_report_not_captured")

    def project(value):
        report = next(iter(value.values()))
        assembly = report["assembly"]
        return {
            "assembly_id": report["assembly_id"],
            "reported_assembly_id": assembly["id"],
            "pisa_version": report["pisa_version"],
            "interface_count": assembly["interface_count"],
            "composition": assembly.get("composition"),
            "buried_surface_area": _area(assembly.get("buried_surface_area")),
            "reported": deepcopy(assembly),
        }

    return _tile_field(
        tile,
        pin,
        cite=cite,
        field_name="pisa_summary",
        assertion_path="pdb_assembly.pisa_assembly",
        project=project,
    )


def pisa_interfaces(tile, pin, *, cite):
    from .molecular_properties import PropertyAnswer, _citations

    node = tile.fields.get("pisa_interfaces")
    if node is None:
        return PropertyAnswer(status="not_queried", reason="pisa_report_not_captured")
    records = node["value"]
    store = {row["id"]: row for row in tile.source_assertions}
    refs = {
        key: [i] if records else None
        for i, key in enumerate(node["source_assertion_ids"])
    }
    return PropertyAnswer(
        [
            {
                "interface_id": row["interface_id"],
                "chains": [molecule["chain_id"] for molecule in row["molecules"]],
                "interface_area": _area(row["interface_area"]),
                "contact_counts": contact_counts(row),
                "contacts": contact_pairs(row),
                "reported": deepcopy(row),
            }
            for row in records
        ],
        _citations(store, refs, pin) if cite else [],
        status="known" if records else "not_stated",
        coverage=[{"source": SOURCE, "count": len(records), "status": "complete"}],
    )
