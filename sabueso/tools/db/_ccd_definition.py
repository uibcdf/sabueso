"""Selected statements from one original wwPDB CCD component file."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from sabueso.core.errors import ConnectorError

MAX_BYTES = 4 << 20


def url(code):
    return f"https://files.rcsb.org/ligands/download/{code}.cif"


def read_definition(code, data):
    """Keep source values, including unknown charges and named stereo assignments."""
    from sabueso.core.molecular_query_native import _rows, provider

    if not data or len(data) > MAX_BYTES:
        raise ConnectorError(f"Empty or oversized CCD definition for {code}.")
    msm = provider()
    try:
        with TemporaryDirectory(prefix="sabueso-ccd-") as scratch:
            path = Path(scratch) / "component.cif"
            path.write_bytes(data)
            container = msm.convert(
                str(path), to_form="mmcif.PdbxContainers.DataContainer"
            )
        (component,) = _rows(container, "chem_comp")
        if container.getName() != code or component["id"] != code:
            raise ValueError("component identifier mismatch")

        def select(category, fields):
            rows = _rows(container, category)
            if not rows or any(r["comp_id"] != code for r in rows):
                raise ValueError(f"invalid {category}")
            return [{k: r[k] for k in fields} for r in rows]

        flags = ("pdbx_stereo_config", "pdbx_aromatic_flag")
        return {
            "url": url(code),
            "sha256": sha256(data).hexdigest(),
            "chem_comp": component,
            "chem_comp_atom": select(
                "chem_comp_atom", ("atom_id", "type_symbol", "charge", *flags)
            ),
            "chem_comp_bond": select(
                "chem_comp_bond", ("atom_id_1", "atom_id_2", "value_order", *flags)
            ),
            "pdbx_chem_comp_descriptor": select(
                "pdbx_chem_comp_descriptor", ("type", "program", "descriptor")
            ),
        }
    except (OSError, ValueError, KeyError, IndexError, TypeError, RuntimeError) as exc:
        raise ConnectorError(f"Invalid CCD definition for {code}.") from exc
