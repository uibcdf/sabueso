"""Invented kinetic entries for schema checks and disconnected tests."""

import json

from sabueso.mappings.sabio_rk import PAGE_SIZE


def entry(key=1, accession="P52270"):
    return {
        "id": key,
        "schema": "draft.v1.schema.json",
        "general": {
            "experiment_type": "InVitro",
            "organism": {"name": "Example", "ncbi_taxonomy_id": 1},
            "publication_id": 42,
            "comment": "Synthetic experiment",
        },
        "publication": {"publication_id": 42, "pubmed_id": "123"},
        "enzyme_description": {
            "ec_number": "1.2.3.4",
            "wildtype": "Wildtype",
            "mutant_spec": None,
            "proteins": [
                {"uniprot_id": f"({accession})*2", "stoch_value": None},
                {"uniprot_id": accession, "stoch_value": "2"},
            ],
            "is_recombinant": True,
            "expressed_in": "Example host",
        },
        "experimental_conditions": {
            "buffer": "Example buffer",
            "comment": "Example conditions",
            "envvar_temperature": {"start_value": 5, "end_value": 15, "unit": "°C"},
            "envvar_ph": {"start_value": 6, "end_value": 8},
        },
        "reaction": {
            "id": 71,
            "equation": "A = B",
            "species": [
                {
                    "compound": {"id": 10, "name": "A"},
                    "role": "Substrate",
                    "stoch_value": "1",
                },
                {
                    "compound": {"id": 11, "name": "B"},
                    "role": "Product",
                    "stoch_value": "1",
                },
            ],
        },
        "kineticlaw": {
            "reversible": "Reversible",
            "formula": "example",
            "kinlaw_type": {"name": "Example law"},
            "parameter": [
                {
                    "name": "rate",
                    "role": "Constant",
                    "parameter_type": {"name": "kcat", "sbo_term": "SBO:0000025"},
                    "species": {"species_key": None},
                    "unit": {"name": "min^(-1)"},
                    "start_value": 120,
                    "standard_deviation": 6,
                    "end_value": None,
                    "comment": None,
                },
                {
                    "name": "substrate",
                    "role": "Variable",
                    "parameter_type": {"name": "concentration"},
                    "species": {"species_key": "1 | A | Substrate"},
                    "unit": {"name": "µM"},
                    "start_value": 0,
                    "standard_deviation": None,
                    "end_value": 50,
                    "comment": "Interval",
                },
            ],
        },
    }


def page(rows, number=1, total=None):
    count = len(rows) if total is None else total
    return {
        "meta": {
            "page": number,
            "page_size": PAGE_SIZE,
            "total_count": count,
            "total_pages": (count + PAGE_SIZE - 1) // PAGE_SIZE,
        },
        "data": rows,
    }


def write(directory, *rows):
    from sabueso.tools.db.sabio_rk import FixtureSabioRKClient

    for i in range(0, max(1, len(rows)), PAGE_SIZE):
        index = i // PAGE_SIZE + 1
        filename = "P52270.json" if index == 1 else f"P52270.{index}.json"
        contents = page(rows[i : i + PAGE_SIZE], index, len(rows))
        (directory / filename).write_text(json.dumps(contents), encoding="utf-8")
    return FixtureSabioRKClient(directory)
