"""Read confidence for a pinned, explicitly supplied prediction."""

import gzip
import json
import math
import zlib
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from sabueso._private.argdigest import arg_digest
from sabueso._private.argdigest.argument.max_decoded_bytes import (
    digest_max_decoded_bytes,
)
from sabueso._private.argdigest.argument.max_encoded_bytes import (
    digest_max_encoded_bytes,
)
from sabueso._private.argdigest.argument.prediction_bundle import (
    digest_prediction_bundle,
)
from sabueso.mappings.alphafold_modelcif_v1 import _gemmi

from .errors import ArgumentError, ConnectorError
from .source_assertion_store import make_source_assertion
from .tile import PREDICTION_CONFIDENCE_FORMAT, Tile

BYTE_LIMIT = 32 * 1024**2
CELL_LIMIT = 100_000
_COLUMN_ORDER = ["aligned_on", "predicted_position"]


def _error(message):
    return ConnectorError(message)


def _read(path, expected, encoded, decoded):
    try:
        with Path(path).open("rb") as stream:
            raw = stream.read() if encoded is None else stream.read(encoded + 1)
        if encoded is not None and len(raw) > encoded:
            raise _error("Prediction artifact exceeds max_encoded_bytes.")
        if sha256(raw).hexdigest() != expected:
            raise _error("Prediction artifact does not match its declared SHA-256.")
        if raw.startswith(b"\x1f\x8b"):
            with gzip.GzipFile(fileobj=BytesIO(raw)) as stream:
                raw = stream.read() if decoded is None else stream.read(decoded + 1)
        if decoded is not None and len(raw) > decoded:
            raise _error("Prediction artifact exceeds max_decoded_bytes.")
        return raw.decode("utf-8")
    except (OSError, EOFError, UnicodeError, ValueError, zlib.error) as exc:
        raise _error("Prediction artifact is unavailable or malformed.") from exc


def _json(body):
    try:
        return json.loads(body)
    except (ValueError, RecursionError) as exc:
        raise _error("Malformed prediction confidence JSON.") from exc


def _table(block, category):
    data = block.get_mmcif_category(f"_{category}.")
    return [
        dict(zip(data, row, strict=True)) for row in zip(*data.values(), strict=True)
    ]


def _number(value, maximum=None):
    return (
        type(value) in (int, float)
        and math.isfinite(value)
        and value >= 0
        and (maximum is None or value <= maximum)
    )


def _positions(block):
    atoms = _table(block, "atom_site")
    if not atoms or {row.get("pdbx_PDB_model_num") for row in atoms} != {"1"}:
        raise _error("Confidence requires one explicit coordinate sample.")
    if len({row["id"] for row in atoms}) != len(atoms):
        raise _error("Coordinate atom identifiers are ambiguous.")
    residues = {}
    atom_axis = []
    for atom in atoms:
        chain, seq = atom["label_asym_id"], atom["label_seq_id"]
        if not isinstance(chain, str) or not all(
            math.isfinite(float(atom[f"Cartn_{axis}"])) for axis in "xyz"
        ):
            raise _error("Coordinate chain identifier or atom position is missing.")
        position = int(seq) if isinstance(seq, str) and seq.isdecimal() else None
        if position is not None:
            key = (chain, position)
            residue = {
                "chain_id": chain,
                "position": position,
                "component_id": atom["label_comp_id"],
                "auth_chain_id": atom.get("auth_asym_id"),
                "auth_position": atom.get("auth_seq_id"),
                "insertion_code": atom.get("pdbx_PDB_ins_code") or None,
            }
            if residues.setdefault(key, residue) != residue:
                raise _error("Coordinate residue identifiers are ambiguous.")
        atom_axis.append(
            {"chain_id": chain, "position": position, "atom_id": atom["id"]}
        )
    return atoms, list(residues.values()), atom_axis


def _matrix(value, size, limit=None):
    if (
        not isinstance(value, list)
        or len(value) != size
        or not all(
            isinstance(row, list)
            and len(row) == size
            and all(_number(cell, limit) for cell in row)
            for row in value
        )
    ):
        raise _error("Confidence matrix does not match its declared axes or scale.")
    return value


def _db_confidence(bundle, block, atoms, residues, pae):
    model_id, accession = bundle["model_id"], bundle["accession"]
    if (
        [{"database_code": model_id, "database_id": "AlphaFoldDB"}]
        != _table(block, "database_2")
        or not residues
        or len({row["chain_id"] for row in residues}) != 1
    ):
        raise _error("The coordinate file does not declare this AlphaFold DB monomer.")
    if {atom.get("pdbx_sifts_xref_db_acc") for atom in atoms} - {
        None,
        False,
        accession,
    }:
        raise _error("Coordinate accession differs from the bundle.")
    refs = _table(block, "ma_target_ref_db_details")
    if {r.get("db_accession") for r in refs if r.get("db_name") == "UNP"} != {
        accession
    }:
        raise _error("The model file does not declare this UniProt accession.")
    chain = residues[0]["chain_id"]
    axis = sorted(residues, key=lambda row: row["position"])
    span = [
        row
        for row in _table(block, "struct_ref_seq")
        if row.get("pdbx_db_accession") == accession
        and row.get("pdbx_strand_id") == chain
    ]
    if len(span) == 1 and all(
        span[0].get(f"pdbx_{key}_ins_code") in (None, False)
        for key in ("seq_align_beg", "seq_align_end", "db_align_beg", "db_align_end")
    ):
        row = span[0]
        begin, end, first, last = [
            int(row[key])
            for key in (
                "seq_align_beg",
                "seq_align_end",
                "db_align_beg",
                "db_align_end",
            )
        ]
        if end - begin == last - first == len(axis) - 1 and all(
            p["position"] == i for i, p in enumerate(axis, start=begin)
        ):
            for p in axis:
                p["reference_position"] = first + p["position"] - begin
    models = _table(block, "ma_model_list")
    if len(models) != 1:
        raise _error("Confidence metric rows require one ModelCIF model ID.")
    native_id = models[0]["model_id"]
    mode_by_metric = {
        row["id"]: row["mode"]
        for row in _table(block, "ma_qa_metric")
        if row["type"] == "pLDDT"
    }
    key = {(r["chain_id"], str(r["position"])): r for r in axis}
    scores, global_scores = {}, {}
    for row in _table(block, "ma_qa_metric_local"):
        if mode_by_metric.get(row["metric_id"]) != "local":
            continue
        locator = (row["label_asym_id"], row["label_seq_id"])
        value = float(row["metric_value"])
        if (
            row["model_id"] != native_id
            or locator not in key
            or locator in scores
            or key[locator]["component_id"] != row["label_comp_id"]
            or not _number(value, 100)
        ):
            raise _error("Local pLDDT rows disagree with this coordinate model.")
        scores[locator] = value
    for row in _table(block, "ma_qa_metric_global"):
        if mode_by_metric.get(row["metric_id"]) != "global":
            continue
        value = float(row["metric_value"])
        if (
            row["model_id"] != native_id
            or "mean_plddt" in global_scores
            or not _number(value, 100)
        ):
            raise _error("Global pLDDT rows disagree with this coordinate model.")
        global_scores["mean_plddt"] = value
    positions = [
        {**row, "value": scores.get((chain, str(row["position"])))} for row in axis
    ]
    if pae is not None:
        if not all("reference_position" in row for row in axis):
            raise _error(
                "AlphaFold DB PAE requires a complete contiguous model residue axis."
            )
        _matrix(_pae_matrix("AlphaFold DB", pae), len(axis))
    return axis, positions, global_scores, {}


def _pae_matrix(provider, record):
    if provider == "AlphaFold DB":
        if (
            not isinstance(record, list)
            or len(record) != 1
            or not isinstance(record[0], dict)
        ):
            raise _error("Expected the single-model AlphaFold DB PAE format.")
        return record[0].get("predicted_aligned_error")
    if not isinstance(record, dict):
        raise _error("Expected an AlphaFold 3 confidence JSON object.")
    return record.get("pae")


def _af3_metrics(summary, chains):
    if summary is None:
        return {}, {}
    if not isinstance(summary, dict):
        raise _error("Expected an AlphaFold 3 summary JSON object.")
    global_scores = {
        k: summary[k]
        for k in ("ptm", "iptm")
        if k in summary and summary[k] is not None
    }
    if not all(_number(v, 1) for v in global_scores.values()):
        raise _error("Invalid global pTM or ipTM.")
    if len(chains) < 2:
        global_scores.pop("iptm", None)
    metrics = {}
    if "chain_ids" in summary:
        axis = summary["chain_ids"]
        if not isinstance(axis, list) or sorted(axis) != sorted(chains):
            raise _error("Summary chain IDs disagree with coordinates.")
        for key, maximum in (("chain_pair_iptm", 1), ("chain_pair_pae_min", None)):
            if key in summary:
                metrics[key] = _matrix(summary[key], len(axis), maximum)
        metrics["chain_ids"] = axis
    elif {"chain_pair_iptm", "chain_pair_pae_min"} & summary.keys():
        metrics["status"] = "unavailable"
    return global_scores, metrics


def _af3_confidence(bundle, block, atoms, residues, atom_axis, record, summary):
    native_name = block.find_value("_entry.id") or block.name
    if _gemmi().cif.as_string(native_name) != bundle["model_id"]:
        raise _error("Coordinate entry ID differs from the AlphaFold 3 bundle.")
    chains = list(dict.fromkeys(atom["chain_id"] for atom in atom_axis))
    for document in (record, summary):
        if isinstance(document, dict) and any(
            key in document and document[key] != bundle[key]
            for key in ("model_id", "sample", "rank")
        ):
            raise _error("The confidence JSON names a different sample or rank.")
    globals_, pairs = _af3_metrics(summary, chains)
    if record is None:
        return [], [], globals_, pairs
    pae = _pae_matrix("AlphaFold 3", record)
    values = record.get("atom_plddts")
    if (
        not isinstance(values, list)
        or len(values) != len(atom_axis)
        or record.get("atom_chain_ids") != [row["chain_id"] for row in atom_axis]
        or not all(
            _number(v, 100) and abs(v - float(atom["B_iso_or_equiv"])) <= 0.011
            for v, atom in zip(values, atoms, strict=True)
        )
    ):
        raise _error(
            "Atom pLDDT and coordinate B_iso_or_equiv disagree for the pinned sample."
        )
    positions = [
        {**row, "value": value} for row, value in zip(atom_axis, values, strict=True)
    ]
    # Standard proteins use one token per residue. Require the complete sequence
    # from the coordinate file and the source's token chain IDs in that order.
    entity_by_chain = {
        row["id"]: row["entity_id"] for row in _table(block, "struct_asym")
    }
    polytypes = {row["entity_id"]: row["type"] for row in _table(block, "entity_poly")}
    sequence = defaultdict(list)
    for row in _table(block, "entity_poly_seq"):
        sequence[row["entity_id"]].append((int(row["num"]), row["mon_id"]))
    by_chain = defaultdict(list)
    for row in residues:
        by_chain[row["chain_id"]].append((row["position"], row["component_id"]))
    standard = set(
        "ALA CYS ASP GLU PHE GLY HIS ILE LYS LEU MET ASN PRO GLN ARG SER THR VAL TRP TYR".split()
    )
    if not all(
        chain in entity_by_chain
        and polytypes.get(entity_by_chain[chain]) == "polypeptide(L)"
        and by_chain[chain]
        and by_chain[chain] == sorted(sequence[entity_by_chain[chain]])
        and all(component in standard for _, component in by_chain[chain])
        for chain in chains
    ):
        return [], positions, globals_, pairs
    if record.get("token_chain_ids") != [row["chain_id"] for row in residues] or (
        "token_res_ids" in record
        and record["token_res_ids"] != [row["position"] for row in residues]
    ):
        raise _error("Confidence token axes disagree with the coordinate sample.")
    _matrix(pae, len(residues))
    return residues, positions, globals_, pairs


def confidence_subject(provider, model_id):
    return f"{'alphafold' if provider == 'AlphaFold DB' else 'alphafold3'}:{model_id}"


@arg_digest()
def get_prediction_confidence(
    prediction_bundle,
    *,
    max_encoded_bytes=BYTE_LIMIT,
    max_decoded_bytes=BYTE_LIMIT,
    skip_digestion=False,
):
    """Capture local and global confidence from an explicit prediction bundle."""
    bundle = digest_prediction_bundle(prediction_bundle)
    encoded = digest_max_encoded_bytes(max_encoded_bytes)
    decoded = digest_max_decoded_bytes(max_decoded_bytes)
    artifacts, declarations, records = bundle.pop("artifacts"), {}, {}
    provider = bundle["provider"]
    subject = confidence_subject(provider, bundle["model_id"])
    for role, ref in artifacts.items():
        content = _read(ref["path"], ref["sha256"], encoded, decoded)
        if role == "coordinates":
            records[role] = content
        else:
            value = _json(content)
            if not isinstance(value, list if role == "pae" else dict):
                raise _error("Confidence artifact does not match its declared format.")
            records[role] = value
        declarations[role] = {"sha256": ref["sha256"], "url": ref["url"]}
    try:
        cif = _gemmi().cif.read_string(records.pop("coordinates"))
        cif.check_for_duplicates()
        block = cif.sole_block()
        atoms, residues, atom_axis = _positions(block)
        if provider == "AlphaFold DB":
            axis, scores, global_scores, pairs = _db_confidence(
                bundle, block, atoms, residues, records.get("pae")
            )
            pae_role, local_axis = "pae", "residue"
        else:
            axis, scores, global_scores, pairs = _af3_confidence(
                bundle,
                block,
                atoms,
                residues,
                atom_axis,
                records.get("confidence"),
                records.get("summary"),
            )
            pae_role, local_axis = "confidence", "atom"
    except (TypeError, RuntimeError, KeyError, ValueError, OverflowError) as exc:
        raise _error("The coordinate or confidence fields are malformed.") from exc
    native = {
        "coordinates": {
            name: _table(block, name)
            for name in (
                "entry",
                "database_2",
                "ma_model_list",
                "ma_target_ref_db_details",
                "ma_qa_metric",
                "ma_qa_metric_local",
                "ma_qa_metric_global",
                "struct_ref_seq",
            )
        },
    }
    if "confidence" in records:
        native["confidence"] = {
            k: v
            for k, v in records["confidence"].items()
            if k
            in (
                "model_id",
                "sample",
                "rank",
                "atom_chain_ids",
                "atom_plddts",
                "token_chain_ids",
                "token_res_ids",
            )
        }
    if "summary" in records:
        native["summary"] = {
            k: v
            for k, v in records["summary"].items()
            if k
            in (
                "model_id",
                "sample",
                "rank",
                "ptm",
                "iptm",
                "chain_ids",
                "chain_pair_iptm",
                "chain_pair_pae_min",
            )
        }
    if "pae" in records:
        native["pae"] = {
            k: v
            for k, v in records["pae"][0].items()
            if k == "max_predicted_aligned_error"
        }
    assertions = {}
    for role, value in native.items():
        assertion = make_source_assertion(
            "prediction_confidence.artifact." + role,
            value,
            provider,
            bundle["model_id"],
            None,
            subject_ref=subject,
        )
        assertion["source_metadata"] = {
            "artifact": declarations[role],
            "binding": "supplied_manifest",
        }
        assertions[role] = assertion
    model = {**bundle, "identity_basis": "supplied_manifest_and_native_coordinate_id"}
    fields = {}
    for name, value, roles in (
        ("model", model, ["coordinates"]),
        ("artifacts", declarations, list(declarations)),
        (
            "chains",
            list(dict.fromkeys(row["chain_id"] for row in atom_axis)),
            ["coordinates"],
        ),
        (
            "plddt",
            {
                "axis": local_axis,
                "items": scores,
                "status": "acquired"
                if scores and any(row["value"] is not None for row in scores)
                else "not_stated",
            },
            ["coordinates", *(["confidence"] if "confidence" in declarations else [])],
        ),
        (
            "global_confidence",
            global_scores,
            ["coordinates", *(["summary"] if "summary" in declarations else [])],
        ),
        (
            "interface_confidence",
            pairs,
            ["coordinates", *(["summary"] if "summary" in declarations else [])],
        ),
        (
            "pae",
            {
                "axis": axis,
                "orientation": _COLUMN_ORDER,
                "unit": "angstrom",
                "status": "not_stated"
                if pae_role not in declarations
                else "acquired"
                if axis
                else "unavailable",
                "artifact": declarations.get(pae_role),
            },
            ["coordinates", *([pae_role] if pae_role in declarations else [])],
        ),
    ):
        fields[name] = {
            "value": value,
            "source_assertion_ids": [assertions[role]["id"] for role in roles],
        }
    return Tile(
        {
            "format": PREDICTION_CONFIDENCE_FORMAT,
            "id": f"sabueso:tile/prediction_confidence/{subject}",
            "subject_ref": subject,
            "revision": {k: bundle[k] for k in ("version", "sample", "rank")},
            "fields": fields,
            "source_assertions": list(assertions.values()),
            "relationships": [],
        }
    )


def _result(tile, field):
    if tile.kind != "prediction_confidence":
        raise ArgumentError("Expected a prediction confidence Tile.")
    return tile.fields[field]["value"]


def _select(axis, chain, region):
    from .region_requests import intervals

    bounds, _ = intervals(region)
    return [
        (i, row)
        for i, row in enumerate(axis)
        if row["chain_id"] == chain
        and (
            region is None
            or row["position"] is not None
            and any(start <= row["position"] <= end for start, end in bounds)
        )
    ]


def _check_chains(tile, chains):
    available = _result(tile, "chains")
    if any(chain not in available for chain in chains):
        raise ArgumentError("Unknown coordinate label asym ID.", argument="chain_id")
    return available


def confidence_plddt(tile, chain, region):
    _check_chains(tile, (chain,))
    result = _result(tile, "plddt")
    items = [row for _, row in _select(result["items"], chain, region)]
    status = result["status"]
    if status == "acquired":
        status = (
            "absent"
            if not items
            else "not_stated"
            if all(row["value"] is None for row in items)
            else "acquired"
        )
    return {**result, "items": items, "status": status}


def pae_block(
    tile, path, pair, aligned_region, predicted_region, encoded, decoded, budget
):
    import numpy as np
    import pyunitwizard as puw

    _check_chains(tile, pair)
    pae = _result(tile, "pae")
    if pae["status"] != "acquired":
        return {"status": pae["status"], "value": None}
    rows = _select(pae["axis"], pair[0], aligned_region)
    cols = _select(pae["axis"], pair[1], predicted_region)
    if not rows or not cols:
        return {"status": "absent", "value": None}
    if budget is not None and len(rows) * len(cols) > budget:
        raise ArgumentError(
            "PAE block exceeds operation_budget.", argument="operation_budget"
        )
    provider = _result(tile, "model")["provider"]
    record = _json(_read(path, pae["artifact"]["sha256"], encoded, decoded))
    matrix = _pae_matrix(provider, record)
    return {
        "status": "acquired",
        "orientation": pae["orientation"],
        "aligned_on": [row for _, row in rows],
        "predicted_position": [row for _, row in cols],
        "value": puw.quantity(
            np.array([[matrix[i][j] for j, _ in cols] for i, _ in rows]), "angstrom"
        ),
        "source": pae["artifact"],
    }


def interface_confidence(tile, pair):
    import pyunitwizard as puw

    if len(_result(tile, "chains")) < 2 or pair[0] == pair[1]:
        return {"status": "inapplicable", "value": None}
    _check_chains(tile, pair)
    metrics = _result(tile, "interface_confidence")
    if metrics.get("status") == "unavailable":
        return {
            "status": "unavailable",
            "value": None,
            "reason": "summary_chain_axis_not_stated",
        }
    if not ({"chain_pair_iptm", "chain_pair_pae_min"} & metrics.keys()):
        return {"status": "not_stated", "value": None}
    i, j = (metrics["chain_ids"].index(chain) for chain in pair)
    value = {key: matrix[i][j] for key, matrix in metrics.items() if key != "chain_ids"}
    if "chain_pair_pae_min" in value:
        value["chain_pair_pae_min"] = puw.quantity(
            value["chain_pair_pae_min"], "angstrom"
        )
    return {"status": "acquired", "value": value, "chain_pair": pair}
