"""Physical quantities in cards (uibcdf/sabueso#32).

Every stored quantity is a node ``{"value": x, "unit": "<canonical name>"}``; a number
never carries its unit in a field name, in metadata, or in documentation only. When a
card is written, all its quantity nodes are sealed together by one PyUnitWizard
``QuantityRecordBundle`` (``Card.to_dict()["quantities"]``) whose entries are *columns*:
every value of one quantity path in one unit, in a deterministic order. When a card is
read, PyUnitWizard verifies the bundle and Sabueso checks every node against its column,
so a change made outside Sabueso, to a node or to the seal, is refused. It is a
cross-checked redundancy, never a fallback.

The format itself belongs to PyUnitWizard (uibcdf/pyunitwizard#82, design in #83); this
module only decides which Sabueso values are quantities, in which unit, and where they
live. Sabueso never configures PyUnitWizard's session policy and converts only with an
explicit target unit (uibcdf/moli#11).
"""

from __future__ import annotations

from copy import deepcopy
from functools import lru_cache
from typing import Any, Dict, Iterator, List, Mapping, Optional, Tuple

from .errors import SchemaError, StorageError

#: Negotiated unit of each section field that holds a quantity.
FIELD_UNITS: Dict[str, str] = {
    "sequence.molecular_weight": "dalton",
    "properties.physchem.molecular_weight": "dalton",
    "properties.physchem.tpsa": "angstrom ** 2",
}
#: Unit of normalized bioactivity concentrations (DECISIONS: homogeneous nanomolar).
CONCENTRATION_UNIT = "nanomolar"
LENGTH_UNIT = "angstrom"

# Use reported units. Normalized columns and original spellings stay in the assertion.
KINETIC_UNITS = {
    "M": "molar",
    "mM": "millimolar",
    "µM": "micromolar",
    "μM": "micromolar",
    "uM": "micromolar",
    "nM": "nanomolar",
    "pM": "picomolar",
    "s^(-1)": "1/s",
    "min^(-1)": "1/minute",
    "U/mg": "enzyme_unit/milligram",
    "U/g": "enzyme_unit/gram",
    "µmol/(min*mg)": "micromole/minute/milligram",
    **{
        f"{name}^(-1)*{time}^(-1)": f"1/({concentration}*{duration})"
        for name, concentration in (
            ("M", "molar"),
            ("mM", "millimolar"),
            ("µM", "micromolar"),
        )
        for time, duration in (("s", "second"), ("min", "minute"))
    },
}
KINETIC_TEMPERATURES = {"°C": "degree_Celsius", "K": "kelvin"}

#: Every place a card stores quantities (a path template, as the seal names its columns)
#: and the units negotiated for it. The writer refuses a quantity anywhere else, and the
#: reader declares these, not what the card says, as the fields and dimensionalities it
#: expects (MOLI quantity integrity policy, guarantee 2).
NEGOTIATED_UNITS: Dict[str, Tuple[str, ...]] = {
    **{path: (unit,) for path, unit in FIELD_UNITS.items()},
    "relationships.has_structure.resolution": (LENGTH_UNIT,),
    **{
        f"annotations.road_sites.value.{key}": (LENGTH_UNIT,)
        for key in (
            "resolution",
            "minimum_distance",
            "median_distance",
            "mean_distance",
        )
    },
    **{
        f"annotations.enzyme_kinetics.value.parameters.{part}": tuple(
            dict.fromkeys(KINETIC_UNITS.values())
        )
        for part in ("start", "end", "standard_deviation")
    },
    **{
        f"annotations.enzyme_kinetics.value.conditions.{kind}.{part}": units
        for kind, units in (
            ("ph", ("dimensionless",)),
            ("temperature", tuple(KINETIC_TEMPERATURES.values())),
        )
        for part in ("start", "end")
    },
    # KLIFS's structures of a kinase (#83, schema 0.3.8).
    "annotations.kinase_structures.value.resolution": (LENGTH_UNIT,),
    # GPCRdb's structures of a receptor (#83, schema 0.3.8).
    "annotations.gpcr_structures.value.resolution": (LENGTH_UNIT,),
    "relationships.has_structure.ligands.instances.contacts.min_distance": (
        LENGTH_UNIT,
    ),
    "relationships.has_bioactivity.measurement.normalized": (
        CONCENTRATION_UNIT,
        "percent",
    ),
    # A range: the upper end, normalized like the lower one (#37, schema 0.3.2).
    "relationships.has_bioactivity.measurement.normalized_upper": (
        CONCENTRATION_UNIT,
        "percent",
    ),
    # An uncertainty a publication states, in the measurement's normalized unit (#37).
    **{
        f"relationships.has_bioactivity.measurement.normalized_uncertainty.{part}": (
            CONCENTRATION_UNIT,
            "percent",
        )
        for part in ("half_width", "lower", "upper")
    },
    # SKEMPI's interface mutations, as stated (#83, schema 0.3.7).
    **{
        f"annotations.interface_mutations.value.{path}": (unit,)
        for path, unit in {
            "affinity.mutant": "molar",
            "affinity.wild_type": "molar",
            "kinetics.kon_mutant": "1/(M*s)",
            "kinetics.kon_wild_type": "1/(M*s)",
            "kinetics.koff_mutant": "1/s",
            "kinetics.koff_wild_type": "1/s",
            "thermodynamics.dh_mutant": "kcal/mol",
            "thermodynamics.dh_wild_type": "kcal/mol",
            "thermodynamics.ds_mutant": "cal/(mol*K)",
            "thermodynamics.ds_wild_type": "cal/(mol*K)",
            "temperature": "kelvin",
        }.items()
    },
}

# Original output contexts of relationship derivations use the same units as the
# corresponding relationship qualifiers. Keep separate columns: alternatives
# must not silently borrow the selected output's seal (#156).
NEGOTIATED_UNITS.update(
    {
        f"relationships.{predicate}.derivation_applications.{scope}.{rest}": units
        for path, units in list(NEGOTIATED_UNITS.items())
        if path.startswith("relationships.")
        for _, predicate, rest in [path.split(".", 2)]
        for scope in ("qualifiers", "qualifier_conflicts")
    }
)
NEGOTIATED_UNITS.update(
    {
        f"relationships.{predicate}.qualifier_conflicts.{rest}": units
        for path, units in list(NEGOTIATED_UNITS.items())
        if path.startswith("relationships.") and ".derivation_applications." not in path
        for _, predicate, rest in [path.split(".", 2)]
    }
)

#: ChEMBL ``standard_units`` spellings Sabueso normalizes, and to what. Source strings are
#: never handed to a unit parser: ``nM`` and ``nm`` differ only in case, and ChEMBL's
#: ``ug.mL-1`` is not a valid pint expression. Anything else is left unnormalized.
CHEMBL_UNITS: Dict[str, str] = {
    "pM": "picomolar",
    "nM": "nanomolar",
    "uM": "micromolar",
    "µM": "micromolar",
    "mM": "millimolar",
    "M": "molar",
    "%": "percent",
}
_CONCENTRATIONS = {"picomolar", "nanomolar", "micromolar", "millimolar", "molar"}


#: Significant digits kept after a unit conversion. pint converts through SI base units,
#: so 20 µM becomes 19999.999999999996 nM; a measurement exactly on a threshold would
#: then fall on either side depending on how the threshold was written, and stored
#: values would carry the noise. No source states more than a few digits; 12 keeps every
#: stated digit and drops the noise.
SIGNIFICANT_DIGITS = 12


def converted(value: float) -> float:
    """A converted value without floating-point noise (see SIGNIFICANT_DIGITS)."""
    return float(f"{value:.{SIGNIFICANT_DIGITS}g}")


@lru_cache(maxsize=None)
def canonical_unit(unit: str) -> str:
    """PyUnitWizard's canonical spelling of ``unit`` (``"nM"`` → ``"nanomolar"``)."""
    import pyunitwizard as puw

    return puw.convert(unit, to_form="record", to_type="unit")


def quantity_node(value: Any, unit: str) -> Optional[Dict[str, Any]]:
    """A stored quantity, or ``None`` when there is no value."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SchemaError(f"A quantity value must be a number, not {value!r}.")
    return {"value": value, "unit": canonical_unit(unit)}


def field_node(
    field_path: str, value: Any, source_assertion_ids: List[str]
) -> Dict[str, Any]:
    """A detached section value/support list; negotiated quantity units stay explicit.

    A selected mutable value must not alias the original SourceAssertion or the
    caller's mapping. Explicit field and source edits remain independent states.
    """
    node: Dict[str, Any] = {
        "value": deepcopy(value),
        "source_assertion_ids": deepcopy(source_assertion_ids),
    }
    unit = FIELD_UNITS.get(field_path)
    if (
        unit is not None
        and isinstance(value, (int, float))
        and not isinstance(value, bool)
    ):
        node["unit"] = canonical_unit(unit)
    return node


def normalized_measurement(value: Any, units: Any) -> Optional[Dict[str, Any]]:
    """A ChEMBL measurement normalized to nanomolar (or kept in percent), if it can be.

    The conversion is explicit (``to_unit``); the session's standard units play no part.
    """
    if value is None or units not in CHEMBL_UNITS:
        return None
    unit = CHEMBL_UNITS[units]
    if unit == "percent":
        return quantity_node(value, "percent")
    import pyunitwizard as puw

    value_nM = puw.convert(
        puw.quantity(float(value), unit, form="pint"),
        to_unit=CONCENTRATION_UNIT,
        to_type="value",
    )
    return quantity_node(converted(float(value_nM)), CONCENTRATION_UNIT)


def is_quantity_node(obj: Any) -> bool:
    return (
        isinstance(obj, dict)
        and isinstance(obj.get("unit"), str)
        and isinstance(obj.get("value"), (int, float))
        and not isinstance(obj.get("value"), bool)
    )


def _walk(obj: Any, template: str) -> Iterator[Tuple[str, Dict[str, Any]]]:
    if is_quantity_node(obj):
        yield template, obj
        return
    if isinstance(obj, dict):
        for key in sorted(obj):
            yield from _walk(obj[key], f"{template}.{key}" if template else str(key))
    elif isinstance(obj, list):
        for item in obj:
            yield from _walk(item, template)


def iter_quantity_nodes(
    card_data: Mapping[str, Any],
    *,
    _legacy=False,
) -> Iterator[Tuple[str, Dict[str, Any]]]:
    """``(path template, node)`` for every quantity node, in deterministic order.

    Sections are walked in key order; relationships in id order, their qualifiers in key
    order, and lists in their stored order. List indices do not appear in templates, so
    one template names a whole column.
    """
    yield from _walk(card_data.get("sections") or {}, "")
    relationships = sorted(
        card_data.get("relationship_store") or [], key=lambda r: r.get("id", "")
    )
    for relationship in relationships:
        yield from _walk(
            relationship.get("qualifiers") or {},
            f"relationships.{relationship.get('predicate')}",
        )
        if not _legacy or "derivation_applications" in relationship:
            # The original inventory only covered alternatives on relationships
            # with applications. Reproduce that exact subset solely for replay.
            yield from _walk(
                relationship.get("qualifier_conflicts") or {},
                f"relationships.{relationship.get('predicate')}.qualifier_conflicts",
            )
        for application in relationship.get("derivation_applications", []):
            for scope in ("qualifiers", "qualifier_conflicts"):
                yield from _walk(
                    application.get(scope) or {},
                    f"relationships.{relationship.get('predicate')}"
                    f".derivation_applications.{scope}",
                )


def _columns(
    card_data: Mapping[str, Any], *, legacy=False
) -> Dict[str, Tuple[str, List[float]]]:
    columns: Dict[str, Tuple[str, List[float]]] = {}
    for template, node in iter_quantity_nodes(card_data, _legacy=legacy):
        key = f"{template}|{node['unit']}"
        columns.setdefault(key, (node["unit"], []))[1].append(float(node["value"]))
    return columns


def _negotiated(key: str) -> str:
    """The unit of column ``key`` if Sabueso negotiated it there; otherwise None."""
    template, unit = key.rsplit("|", 1)
    allowed = NEGOTIATED_UNITS.get(template, ())
    return unit if unit in {canonical_unit(u) for u in allowed} else None


def _dimensionality(unit: str) -> Dict[str, int]:
    import pyunitwizard as puw

    dims = puw.get_dimensionality(puw.quantity(1.0, unit, form="pint"))
    return {k: int(v) for k, v in dims.items()}


def seal(card_data: Mapping[str, Any]) -> Dict[str, Any]:
    """The ``quantities`` entry of a stored card: one bundle, one column per path and unit."""
    import numpy as np
    import pyunitwizard as puw
    from pyunitwizard import QuantityRecordBundle

    raw = _columns(card_data)
    unexpected = sorted(key for key in raw if _negotiated(key) is None)
    if unexpected:
        raise SchemaError(
            f"Quantities outside Sabueso's negotiated paths and units: {unexpected}. "
            "Register them in quantities.NEGOTIATED_UNITS."
        )
    columns = {
        key: puw.quantity(np.asarray(values, dtype=np.float64), unit, form="pint")
        for key, (unit, values) in raw.items()
    }
    return QuantityRecordBundle.from_quantities(columns).to_dict()


CONFLICT_COLUMNS_RULE = "relationship_conflict_columns@2"


def verify(card_data: Mapping[str, Any], sealed: Any, *, pinned_original=False) -> bool:
    """Verify the bundle. Return True only for the original, narrower inventory."""
    card_id = (card_data.get("meta") or {}).get("card_id")
    if sealed is None:
        raise StorageError(
            f"Card {card_id} has no quantities seal; cards since schema 0.3.0 are written with one, "
            "and there is no default unit."
        )
    columns = _columns(card_data)
    unexpected = sorted(key for key in columns if _negotiated(key) is None)
    if unexpected:
        raise StorageError(
            f"Card {card_id} stores quantities where Sabueso negotiated none, or in "
            f"another unit: {unexpected}."
        )
    try:
        _verify_columns(card_id, columns, sealed)
        return False
    except StorageError:
        # The independent Card pin covers the literal alternatives. It cannot
        # replace verification of any column that the original writer sealed.
        original = _columns(card_data, legacy=True)
        if original == columns:
            raise
        _verify_columns(card_id, original, sealed)
        if not pinned_original:
            raise StorageError(
                "Legacy qualifier_conflicts contain quantities outside the original seal. "
                "Supply the independently retained whole-Card pin as expected_ref."
            ) from None
        return True


def _verify_columns(card_id, columns, sealed):
    import numpy as np
    import pyunitwizard as puw
    from pyunitwizard import QuantityRecordBundle

    try:
        bundle = QuantityRecordBundle.from_dict(sealed)
        if set(sealed["entries"]) != set(columns):
            raise ValueError(
                "The stored quantity columns differ from the expected inventory."
            )
        # The expectation is Sabueso's, per column: the negotiated unit's dimensionality.
        stored = bundle.to_quantities(
            expected={key: _dimensionality(unit) for key, (unit, _) in columns.items()},
            form="pint",
        )
    except Exception as exc:  # RecordError, or a malformed bundle
        raise StorageError(
            f"Card {card_id}: the quantities seal does not verify ({exc})."
        ) from exc
    for key, (unit, values) in columns.items():
        q = stored[key]
        if str(puw.get_unit(q)) != unit or not np.array_equal(
            np.asarray(puw.get_value(q), dtype=np.float64).reshape(-1),
            np.asarray(values, dtype=np.float64),
        ):
            raise StorageError(
                f"Card {card_id}: the quantities at {key!r} were changed outside Sabueso; "
                "they no longer match their seal."
            )


def quantity_columns(card_data: Mapping[str, Any], template: str) -> Dict[str, Any]:
    """``{unit: array quantity}`` of every node at ``template``, as sealed.

    One column per unit, in stored order; units are never mixed or converted here.
    """
    import numpy as np
    import pyunitwizard as puw

    out: Dict[str, Any] = {}
    for key, (unit, values) in _columns(card_data).items():
        if key.rsplit("|", 1)[0] == template:
            out[unit] = puw.quantity(np.asarray(values, dtype=np.float64), unit)
    return out


#: Orders of magnitude that mark a probable unit slip, as in ChEMBL's "Potential
#: transcription error": nM written as µM or pM (3), or as mM (6).
SCALE_ORDERS = (3, 6)


def scale_discrepancy(a: Any, b: Any) -> int | None:
    """3 or 6 when two values of one quantity differ by exactly that many orders of
    magnitude; otherwise None. Values must already be in the same unit."""
    import math

    numbers = (int, float)
    if isinstance(a, bool) or isinstance(b, bool):
        return None
    if not (isinstance(a, numbers) and isinstance(b, numbers)) or a <= 0 or b <= 0:
        return None
    ratio = max(a, b) / min(a, b)
    for orders in SCALE_ORDERS:
        if math.isclose(ratio, 10.0**orders, rel_tol=10.0 ** -(SIGNIFICANT_DIGITS - 3)):
            return orders
    return None


def to_quantity(node: Any):
    """A PyUnitWizard quantity from a node, in the session's default form."""
    import pyunitwizard as puw

    if not is_quantity_node(node):
        raise SchemaError(f"Not a quantity: {node!r}.")
    return puw.quantity(node["value"], node["unit"])
