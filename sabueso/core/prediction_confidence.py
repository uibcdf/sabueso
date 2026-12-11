"""Read confidence for a pinned, explicitly supplied prediction."""

import gzip
import json
import math
import zlib
from collections import Counter, defaultdict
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
# AlphaFold Server may differ by 0.10 between the two pLDDT exports.
_AF3_PLDDT_EXPORT_TOLERANCE = 0.1 + 1e-8
# Older Server PAE uses tenths of an angstrom, while its summary uses hundredths.
_AF3_PAE_EXPORT_TOLERANCE = 0.05 + 0.005 + 1e-8
_AF3_SUMMARY_AXIS_RULE = "af3_summary_token_chain_order@1"
_AF3_PAIR_METRICS = {"chain_pair_iptm": 1, "chain_pair_pae_min": None}
_STANDARD_AMINO_ACIDS = frozenset(
    "ALA CYS ASP GLU PHE GLY HIS ILE LYS LEU MET ASN PRO GLN ARG SER THR VAL TRP TYR".split()
)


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


def _db_chain_axes(bundle, block, atoms, residues):
    model_id, accession = bundle["model_id"], bundle["accession"]
    if [{"database_code": model_id, "database_id": "AlphaFoldDB"}] != _table(
        block, "database_2"
    ) or not residues:
        raise _error("The coordinate file does not declare this AlphaFold DB model.")
    axes = defaultdict(list)
    for row in sorted(residues, key=lambda r: r["position"]):
        axes[row["chain_id"]].append(row)
    multi = len(axes) > 1
    refs = _table(block, "ma_target_ref_db_details")
    accessions = {
        row.get("db_accession") for row in refs if row.get("db_name") == "UNP"
    }
    if (
        accession not in accessions
        or (not multi and accessions != {accession})
        or {atom.get("pdbx_sifts_xref_db_acc") for atom in atoms}
        - {None, False, *accessions}
    ):
        raise _error("The model file does not declare this UniProt accession.")
    if multi:
        instances = _table(block, "struct_asym")
        chains = [row["id"] for row in instances]
        if (
            len(chains) != len(axes)
            or set(chains) != axes.keys()
            or {atom["label_asym_id"] for atom in atoms} != axes.keys()
        ):
            raise _error("The declared chain inventory disagrees with coordinates.")
        axes = {chain: axes[chain] for chain in chains}
    else:
        instances = []
    ref_by_id = {row["id"]: row for row in _table(block, "struct_ref")}
    instance_entities = {row["id"]: row["entity_id"] for row in instances}
    alignments = _table(block, "struct_ref_seq")
    for chain, axis in axes.items():
        spans = [row for row in alignments if row.get("pdbx_strand_id") == chain]
        if len(spans) != 1:
            continue
        row = spans[0]
        ref = ref_by_id.get(row.get("ref_id"), {})
        declared = row.get("pdbx_db_accession")
        reference = ref.get("pdbx_db_accession")
        if multi:
            if (
                not reference
                or ref.get("db_name") != "UNP"
                or ref.get("entity_id") != instance_entities[chain]
                or (declared and declared != reference)
            ):
                continue
        elif declared != accession:
            continue
        if (declared or reference) not in accessions or any(
            row.get(f"pdbx_{key}_ins_code") not in (None, False)
            for key in (
                "seq_align_beg",
                "seq_align_end",
                "db_align_beg",
                "db_align_end",
            )
        ):
            continue
        begin, end, first, last = (
            int(row[key])
            for key in (
                "seq_align_beg",
                "seq_align_end",
                "db_align_beg",
                "db_align_end",
            )
        )
        if end - begin == last - first == len(axis) - 1 and all(
            item["position"] == i for i, item in enumerate(axis, start=begin)
        ):
            for item in axis:
                item["reference_position"] = first + item["position"] - begin
                if multi:
                    item["reference_accession"] = reference
    return axes


def _db_check_export_chains(record, axes):
    if len(axes) == 1 and "chains" not in record:
        return
    native = record.get("chains")
    if (
        not isinstance(native, list)
        or len(native) != len(axes)
        or any(
            not isinstance(row, dict)
            or row.get("label_asym_id") != chain
            or type(row.get("sequenceStart")) is not int
            or type(row.get("sequenceEnd")) is not int
            or row["sequenceEnd"] - row["sequenceStart"] + 1 != len(axis)
            or any(
                item["position"] != row["sequenceStart"] + offset
                for offset, item in enumerate(axis)
            )
            for row, (chain, axis) in zip(native, axes.items(), strict=True)
        )
    ):
        raise _error("AlphaFold DB confidence chain axes disagree with coordinates.")


def _db_metrics(block, native_id, axes, mode_by_metric):
    global_scores, metrics_by_pair = {}, defaultdict(dict)
    ambiguous = False
    for row in _table(block, "ma_qa_metric_global"):
        mode, name = mode_by_metric.get(row["metric_id"], (None, ""))
        if mode != "global":
            continue
        metric, _, suffix = name.partition("_")
        metric = metric.lower()
        if name.lower() in {"plddt", "iptm", "ptm"}:
            key = "mean_plddt" if metric == "plddt" else metric
            value = float(row["metric_value"])
            if (
                row["model_id"] != native_id
                or key in global_scores
                or not _number(value, 100 if key == "mean_plddt" else 1)
            ):
                raise _error(
                    "Global confidence rows disagree with this coordinate model."
                )
            global_scores[key] = value
        elif metric in {"ipsae", "pdockq2", "lis"} and suffix:
            # The provider names primary pair metrics with the ordered chain suffix.
            pairs = [
                (suffix[:i], suffix[i:])
                for i in range(1, len(suffix))
                if suffix[:i] in axes
                and suffix[i:] in axes
                and suffix[:i] != suffix[i:]
            ]
            if len(pairs) > 1 or (not pairs and "_" not in suffix):
                ambiguous = True
            if len(pairs) != 1:
                continue
            (pair,) = pairs
            values = metrics_by_pair[pair]
            value = float(row["metric_value"])
            if (
                row["model_id"] != native_id
                or metric in values
                or not _number(value, 1)
            ):
                raise _error(
                    "Interface confidence rows disagree with this coordinate model."
                )
            values[metric] = value
    pairs = {}
    if metrics_by_pair or ambiguous:
        pairs = {
            "axis_basis": "alphafold_db_modelcif_metric_chain_suffix@1",
            "native_pairs": [
                {"chain_pair": list(pair), "value": values}
                for pair, values in metrics_by_pair.items()
            ],
        }
        if ambiguous:
            pairs["status"] = "unavailable"
    return global_scores, pairs


def _db_confidence(bundle, block, atoms, residues, pae, plddt):
    axes = _db_chain_axes(bundle, block, atoms, residues)
    axis = [item for chain in axes.values() for item in chain]
    models = _table(block, "ma_model_list")
    if len(models) != 1:
        raise _error("Confidence metric rows require one ModelCIF model ID.")
    native_id = models[0].get("model_id")
    if not native_id and len(axes) > 1:
        # This AFDB export uses the single model list ordinal in the metric rows.
        native_id = models[0].get("ordinal_id")
    if not native_id:
        raise _error("Confidence metric rows require one ModelCIF model ID.")
    modes = {
        row["id"]: (row["mode"], "pLDDT" if row["type"] == "pLDDT" else row["name"])
        for row in _table(block, "ma_qa_metric")
    }
    key = {(r["chain_id"], str(r["position"])): r for r in axis}
    scores = {}
    for row in _table(block, "ma_qa_metric_local"):
        if modes.get(row["metric_id"]) != ("local", "pLDDT"):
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
    global_scores, pairs = _db_metrics(block, native_id, axes, modes)
    if plddt is not None:
        _db_check_export_chains(plddt, axes)
        numbers = plddt.get("residueNumber")
        values = plddt.get("confidenceScore")
        expected = (
            list(range(1, len(axis) + 1))
            if len(axes) > 1
            else [row["position"] for row in axis]
        )
        if (
            not isinstance(numbers, list)
            or any(type(i) is not int for i in numbers)
            or numbers != expected
            or not isinstance(values, list)
            or len(values) != len(axis)
            or any(not _number(value, 100) for value in values)
        ):
            raise _error("AlphaFold DB pLDDT does not match the verified residue axis.")
        for locator, score in zip(key, values, strict=True):
            if locator in scores and abs(scores[locator] - score) > 0.005 + 1e-8:
                raise _error("AlphaFold DB pLDDT disagrees with ModelCIF scores.")
            scores.setdefault(locator, score)
    positions = [
        {**row, "value": scores.get((row["chain_id"], str(row["position"])))}
        for row in axis
    ]
    if pae is not None:
        matrix = _pae_matrix("AlphaFold DB", pae)
        _db_check_export_chains(pae[0], axes)
        if len(axes) == 1 and not all("reference_position" in row for row in axis):
            raise _error(
                "AlphaFold DB PAE requires a complete contiguous model residue axis."
            )
        _matrix(matrix, len(axis))
    return axis, positions, global_scores, pairs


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


def _af3_summary_axis(pae, token_chains, summary_minima):
    """Check the exporter's chain order against the directional PAE minima."""
    chain_indices = defaultdict(list)
    for index, chain in enumerate(token_chains):
        chain_indices[chain].append(index)
    for i, rows in enumerate(chain_indices.values()):
        for j, columns in enumerate(chain_indices.values()):
            minimum = min(pae[r][c] for r in rows for c in columns)
            if abs(minimum - summary_minima[i][j]) > _AF3_PAE_EXPORT_TOLERANCE:
                raise _error(
                    "AlphaFold 3 summary and full PAE disagree on the chain-pair minima."
                )
    return list(chain_indices)


def _af3_metrics(summary, chains, *, pae=None, token_chains=None):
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
    metrics = {
        name: _matrix(summary[name], len(chains), maximum)
        for name, maximum in _AF3_PAIR_METRICS.items()
        if name in summary
    }
    if "chain_ids" in summary:
        axis = summary["chain_ids"]
        if (
            not isinstance(axis, list)
            or len(axis) != len(chains)
            or any(not isinstance(chain, str) for chain in axis)
            or set(axis) != set(chains)
        ):
            raise _error("Summary chain IDs disagree with coordinates.")
        metrics.update(chain_ids=axis, axis_basis="summary_chain_ids")
    elif pae is not None and "chain_pair_pae_min" in metrics:
        axis = _af3_summary_axis(pae, token_chains, metrics["chain_pair_pae_min"])
        metrics.update(chain_ids=axis, axis_basis=_AF3_SUMMARY_AXIS_RULE)
    elif metrics:
        metrics = {"status": "unavailable"}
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
    if record is None:
        globals_, pairs = _af3_metrics(summary, chains)
        return [], [], globals_, pairs
    pae = _pae_matrix("AlphaFold 3", record)
    values = record.get("atom_plddts")
    coordinate_scores = [float(atom["B_iso_or_equiv"]) for atom in atoms]
    if (
        not isinstance(values, list)
        or len(values) != len(atom_axis)
        or record.get("atom_chain_ids") != [row["chain_id"] for row in atom_axis]
        or not all(
            _number(v, 100)
            and _number(observed, 100)
            and abs(v - observed) <= _AF3_PLDDT_EXPORT_TOLERANCE
            for v, observed in zip(values, coordinate_scores, strict=True)
        )
    ):
        raise _error(
            "Atom pLDDT and coordinate B_iso_or_equiv disagree for the pinned sample."
        )
    positions = [
        {**row, "value": value} for row, value in zip(atom_axis, values, strict=True)
    ]
    axis = _af3_pae_axis(block, chains, residues, atom_axis, record)
    token_chains = record["token_chain_ids"]
    _matrix(pae, len(token_chains))
    globals_, pairs = _af3_metrics(summary, chains, pae=pae, token_chains=token_chains)
    return axis, positions, globals_, pairs


def _af3_pae_axis(block, chains, residues, atom_axis, record):
    """Keep matrix offsets while binding supported native protein tokens."""
    token_chains = record.get("token_chain_ids")
    token_positions = record.get("token_res_ids")
    if (
        not isinstance(token_chains, list)
        or any(not isinstance(chain, str) for chain in token_chains)
        or set(token_chains) != set(chains)
        or token_positions is not None
        and (
            not isinstance(token_positions, list)
            or len(token_positions) != len(token_chains)
            or any(type(pos) is not int or pos < 1 for pos in token_positions)
        )
    ):
        raise _error("Confidence token axes disagree with the coordinate sample.")
    entity_by_chain = {
        row["id"]: row["entity_id"] for row in _table(block, "struct_asym")
    }
    polytypes = {row["entity_id"]: row["type"] for row in _table(block, "entity_poly")}
    sequence = defaultdict(list)
    for row in _table(block, "entity_poly_seq"):
        sequence[row["entity_id"]].append((int(row["num"]), row["mon_id"]))
    by_chain = defaultdict(list)
    for row in residues:
        by_chain[row["chain_id"]].append(row)
    atom_counts = Counter((row["chain_id"], row["position"]) for row in atom_axis)
    token_indices = defaultdict(list)
    for index, chain in enumerate(token_chains):
        token_indices[chain].append(index)
    axis = [
        {
            "chain_id": chain,
            "position": token_positions[i] if token_positions else None,
            "binding": "unavailable",
        }
        for i, chain in enumerate(token_chains)
    ]
    for chain in chains:
        entity = entity_by_chain.get(chain)
        rows = by_chain[chain]
        if polytypes.get(entity) != "polypeptide(L)" or not rows:
            continue
        if [(r["position"], r["component_id"]) for r in rows] != sorted(
            sequence[entity]
        ):
            continue
        # Modified residues can contribute several atom tokens. Count them to
        # keep subsequent offsets, and bind only the standard residue tokens.
        count = [
            1
            if r["component_id"] in _STANDARD_AMINO_ACIDS
            else atom_counts[chain, r["position"]]
            for r in rows
        ]
        if token_positions is None and any(n != 1 for n in count):
            continue
        expected = [r for r, n in zip(rows, count, strict=True) for _ in range(n)]
        indices = token_indices[chain]
        if len(indices) != len(expected) or (
            token_positions is not None
            and [token_positions[i] for i in indices]
            != [r["position"] for r in expected]
        ):
            raise _error("Confidence token axes disagree with the coordinate sample.")
        for index, row in zip(indices, expected, strict=True):
            if row["component_id"] in _STANDARD_AMINO_ACIDS:
                axis[index] = row
    if token_positions is None and all(
        row.get("binding") != "unavailable" for row in axis
    ):
        if token_chains != [row["chain_id"] for row in residues]:
            raise _error("Confidence token axes disagree with coordinate order.")
    return axis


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
                bundle, block, atoms, residues, records.get("pae"), records.get("plddt")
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
            if k in ("max_predicted_aligned_error", "chains")
        }
    if provider == "AlphaFold DB" and len({row["chain_id"] for row in axis}) > 1:
        native["coordinates"].update(
            {name: _table(block, name) for name in ("struct_asym", "struct_ref")}
        )
    if "plddt" in records:
        native["plddt"] = {
            k: v
            for k, v in records["plddt"].items()
            if k in ("residueNumber", "confidenceScore", "confidenceCategory", "chains")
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
            [
                "coordinates",
                *[role for role in ("plddt", "confidence") if role in declarations],
            ],
        ),
        (
            "global_confidence",
            global_scores,
            ["coordinates", *(["summary"] if "summary" in declarations else [])],
        ),
        (
            "interface_confidence",
            pairs,
            [
                "coordinates",
                *(["summary"] if "summary" in declarations else []),
                *(
                    ["confidence"]
                    if pairs.get("axis_basis") == _AF3_SUMMARY_AXIS_RULE
                    else []
                ),
            ],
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
                if any(row.get("binding") != "unavailable" for row in axis)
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
    unmapped = {
        role: [i for i, row in axis if row.get("binding") == "unavailable"]
        for role, axis in zip(pae["orientation"], (rows, cols), strict=True)
    }
    rows = [(i, row) for i, row in rows if row.get("binding") != "unavailable"]
    cols = [(i, row) for i, row in cols if row.get("binding") != "unavailable"]
    if not rows or not cols:
        if any(unmapped.values()) or any(
            not any(
                row["chain_id"] == chain and row.get("binding") != "unavailable"
                for row in pae["axis"]
            )
            for chain in pair
        ):
            return {"status": "unavailable", "value": None, "unmapped_tokens": unmapped}
        return {"status": "absent", "value": None}
    if budget is not None and len(rows) * len(cols) > budget:
        raise ArgumentError(
            "PAE block exceeds operation_budget.", argument="operation_budget"
        )
    provider = _result(tile, "model")["provider"]
    record = _json(_read(path, pae["artifact"]["sha256"], encoded, decoded))
    matrix = _pae_matrix(provider, record)
    return {
        "status": "partial" if any(unmapped.values()) else "acquired",
        "orientation": pae["orientation"],
        "aligned_on": [row for _, row in rows],
        "predicted_position": [row for _, row in cols],
        "value": puw.quantity(
            np.array([[matrix[i][j] for j, _ in cols] for i, _ in rows]), "angstrom"
        ),
        "source": pae["artifact"],
        "unmapped_tokens": unmapped,
    }


def interface_confidence(tile, pair):
    import pyunitwizard as puw

    if len(_result(tile, "chains")) < 2 or pair[0] == pair[1]:
        return {"status": "inapplicable", "value": None}
    _check_chains(tile, pair)
    metrics = _result(tile, "interface_confidence")
    if _result(tile, "model")["provider"] == "AlphaFold DB":
        global_iptm = _result(tile, "global_confidence").get("iptm")
        info = (
            {"global_metrics": {"iptm": global_iptm}} if global_iptm is not None else {}
        )
        for row in metrics.get("native_pairs", ()):
            if tuple(row["chain_pair"]) == tuple(pair):
                return {
                    **info,
                    "status": "acquired",
                    "value": row["value"],
                    "chain_pair": pair,
                    "axis_basis": metrics["axis_basis"],
                }
        if metrics.get("status") == "unavailable":
            return {
                **info,
                "status": "unavailable",
                "value": None,
                "reason": "native_metric_chain_suffix_unbound",
            }
        return {**info, "status": "not_stated", "value": None}
    if metrics.get("status") == "unavailable":
        return {
            "status": "unavailable",
            "value": None,
            "reason": "summary_chain_axis_not_stated",
        }
    if not (_AF3_PAIR_METRICS.keys() & metrics.keys()):
        return {"status": "not_stated", "value": None}
    i, j = (metrics["chain_ids"].index(chain) for chain in pair)
    value = {key: metrics[key][i][j] for key in _AF3_PAIR_METRICS if key in metrics}
    if "chain_pair_pae_min" in value:
        value["chain_pair_pae_min"] = puw.quantity(
            value["chain_pair_pae_min"], "angstrom"
        )
    return {
        "status": "acquired",
        "value": value,
        "chain_pair": pair,
        "axis_basis": metrics.get("axis_basis", "summary_chain_ids"),
    }
