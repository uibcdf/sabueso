"""Compare independent PISA and EPPIC surfaces on a cited UniProt axis."""

from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256

from sabueso._private.argdigest.argument.pdb_entry import digest_pdb_entry
from sabueso._private.argdigest.argument.protein_card import digest_protein_card
from sabueso.mappings import eppic
from sabueso.mappings.pdbe_pisa import CONTACTS

from .curation import _THREE_TO_ONE
from .errors import ArgumentError
from .interface_correspondence import eppic_candidates
from .quantities import to_quantity
from .snapshot import canonical_json

RULE = "pisa_eppic_reference_residues@1"


def _positive(value):
    return type(value) is int and value > 0


def _construct_axis(constructs, chain):
    """Read positions only inside verified segments and observed scheme rows."""
    rows = [
        item
        for item in constructs["chains"]
        if item["label_asym_id"] == chain and item["auth_asym_ids"] == [chain]
    ]
    if len(rows) != 1:
        return {}, "missing_or_ambiguous_chain"
    item = rows[0]
    if item["status"] != "verified":
        return {}, item["reason"] or "construct_unverified"
    if item["graph_alignment_status"] == "different_spans":
        return {}, "conflicting_graph_alignment"
    if item["scheme"]["status"] != "acquired":
        return {}, "unverified_residue_scheme"
    positions = {}
    for span in item["segments"]:
        start, end = span["construct"]
        first = span["reference"][0]
        for label in range(start, end + 1):
            positions[str(label)] = first + label - start
    scheme = {
        row["seq_id"]: row
        for fact in constructs["source_assertions"]
        if fact["id"] in item["source_assertion_ids"]
        and fact["field_path"] == "pdb_entry.pdbx_poly_seq_scheme"
        for row in fact["asserted_value"]
    }
    return {
        "positions": positions,
        "scheme": scheme,
        "sequence_hash": item["construct_sha256"],
        "source_assertion_ids": item["source_assertion_ids"],
    }, None


def _cluster_axis(claims, chain, construct, accession, sequence):
    """Require explicit membership and both complete aligned sequences."""
    candidates = [
        c for c in claims if chain in c["asserted_value"]["memberChains"].split(",")
    ]
    if len(candidates) != 1:
        return {}, "missing_or_ambiguous_eppic_cluster"
    claim = candidates[0]
    cluster = claim["asserted_value"]
    members = cluster["memberChains"].split(",")
    if (
        not cluster["protein"]
        or cluster["repChain"] not in members
        or not all(members)
        or len(set(members)) != len(members)
        or not _positive(cluster.get("numMembers"))
        or len(members) != cluster["numMembers"]
    ):
        return {}, "cluster_membership_unverified"
    if not cluster["hasUniProtRef"] or cluster.get("refUniProtId") != accession:
        return {}, "uniprot_reference_unverified"
    pdb, ref = cluster.get("pdbAlignedSeq"), cluster.get("refAlignedSeq")
    if (
        not isinstance(ref, str)
        or not isinstance(pdb, str)
        or len(pdb) != len(ref)
        or ref.replace("-", "") != sequence
        or sha256(pdb.replace("-", "").encode()).hexdigest()
        != construct["sequence_hash"]
    ):
        return {}, "cluster_sequence_disagrees"
    # Only source-aligned columns count. Gaps never imply a constant offset.
    label = position = 0
    aligned = {}
    for left, right in zip(pdb, ref, strict=True):
        if left == right == "-":
            return {}, "invalid_alignment_column"
        label += left != "-"
        position += right != "-"
        if left != "-" and right != "-":
            aligned[position] = (str(label), left)
    if not aligned:
        return {}, "missing_aligned_positions"
    first, last = min(aligned), max(aligned)
    for name, expected in (
        ("refUniProtStart", first),
        ("refUniProtEnd", last),
        ("pdbStart", int(aligned[first][0])),
        ("pdbEnd", int(aligned[last][0])),
    ):
        if name in cluster and (
            type(cluster[name]) is not int or cluster[name] != expected
        ):
            return {}, "alignment_bounds_disagree"
    infos = cluster.get("residueInfos") or []
    by_serial = defaultdict(list)
    counts = Counter()
    for index, info in enumerate(infos):
        if _positive(info.get("residueNumber")):
            by_serial[info["residueNumber"]].append((index, info))
        if _positive(info.get("uniProtNumber")):
            counts[info["uniProtNumber"]] += 1
    return {
        "representative": cluster["repChain"],
        "aligned": aligned,
        "by_serial": by_serial,
        "counts": counts,
        "source_assertion_id": claim["id"],
    }, None


def _insertion(code):
    if isinstance(code, dict):
        code = code.get("value", "?")
    return "" if code in (None, "", ".") else code


def _contact_conflicts(report, chain, positions, accession):
    """Use PISA atom-level UniProt statements as additional constraints."""
    conflicts = set()
    for kind in CONTACTS:
        columns = report[kind]
        for side in (1, 2):
            key = f"atom_site_{side}_"
            labels = columns.get(key + "label_seq_ids", [])
            for i, label in enumerate(labels):
                if not isinstance(label, str) or label not in positions:
                    continue
                if columns[key + "orig_label_asym_ids"][i] != chain:
                    continue
                for field, expected in (
                    ("unp_accs", accession),
                    ("unp_nums", str(positions[label])),
                ):
                    values = columns.get(key + field)
                    if values and values[i] not in (None, "", ".", "?", expected):
                        conflicts.add(label)
    return conflicts


def _pisa_position(row, axis, sequence):
    label = row["label_seq_id"]
    if not isinstance(label, str) or label not in axis["positions"]:
        return None, "unmapped_construct_position"
    position = axis["positions"][label]
    if label in axis["conflicts"]:
        return None, "pisa_contact_reference_disagrees"
    scheme = axis["scheme"].get(label)
    if not scheme or not scheme.get("pdb_mon_id"):
        return None, "unobserved_construct_position"
    insertion = _insertion(row["insertion_code"])
    if (
        not isinstance(row["author_residue_id"], str)
        or not row["author_residue_id"]
        or scheme.get("pdb_seq_num") != row["author_residue_id"]
        or insertion == "?"
        or _insertion(scheme.get("pdb_ins_code")) != insertion
        or scheme["pdb_mon_id"] != row["residue_name"]
        or _THREE_TO_ONE.get(row["residue_name"]) != sequence[position - 1]
    ):
        return None, "pisa_scheme_disagrees"
    return position, None


def _eppic_position(row, cluster, axis, sequence):
    serial = row["native_residue_number"]
    infos = cluster["by_serial"].get(serial, ())
    if len(infos) != 1:
        return None, "missing_or_ambiguous_serial"
    index, info = infos[0]
    row["residue_info_index"] = index
    position = info.get("uniProtNumber")
    if not _positive(position) or position not in cluster["aligned"]:
        return None, "no_aligned_reference_position"
    if cluster["counts"][position] != 1:
        return None, "ambiguous_reference_position"
    label, letter = cluster["aligned"][position]
    if (
        info.get("mismatchToRef") is not False
        or info.get("residueType") != row["residue_type"]
        or _THREE_TO_ONE.get(row["residue_type"]) != letter
        or sequence[position - 1] != letter
        or axis["positions"].get(label) != position
    ):
        return None, "eppic_reference_disagrees"
    # The cluster's PDB number describes the representative, not every copy.
    if row["native_chain"] == cluster["representative"]:
        scheme = axis["scheme"].get(label)
        if not scheme or not scheme.get("pdb_mon_id"):
            return None, "unobserved_representative"
        if info.get("pdbResidueNumber") != str(scheme.get("pdb_seq_num")) + str(
            _insertion(scheme.get("pdb_ins_code"))
        ):
            return None, "representative_number_disagrees"
    return position, None


def _join(pisa, other, axis, cluster, gap, sequence):
    """Keep the unmatched occurrences on each side, including repeated keys."""
    indexed = defaultdict(lambda: {"pisa": [], "eppic": []})
    unmatched, matches = [], []
    for source, rows in (("pisa", pisa), ("eppic", other)):
        for row in rows:
            if gap:
                position, reason = None, gap
            elif source == "pisa":
                position, reason = _pisa_position(row, axis, sequence)
            else:
                position, reason = _eppic_position(row, cluster, axis, sequence)
            if reason:
                unmatched.append({"source": source, "reason": reason, "row": row})
            else:
                indexed[position][source].append(row)
    for position in sorted(indexed):
        pair = indexed[position]
        sizes = [len(rows) for rows in pair.values()]
        if sizes != [1, 1]:
            reason = (
                "duplicate_position" if max(sizes) > 1 else "no_verified_counterpart"
            )
            for source, rows in pair.items():
                unmatched.extend(
                    {
                        "source": source,
                        "reason": reason,
                        "position": position,
                        "row": row,
                    }
                    for row in rows
                )
            continue
        left, right = pair["pisa"][0], pair["eppic"][0]
        burial = {
            (True, True): "both",
            (True, False): "pisa_only",
            (False, True): "eppic_only",
            (False, False): "neither",
        }[left["positive_burial"], right["positive_burial"]]
        matches.append(
            {
                "position": position,
                "residue": sequence[position - 1],
                "pisa": left,
                "eppic": right,
                "positive_burial": burial,
            }
        )
    return matches, unmatched


def _surfaces(tile, assertions):
    pisa, other = defaultdict(list), defaultdict(list)
    answer = tile.get(residue_surfaces=True, output="both")
    if answer.status != "known":
        return None, None
    report = tile.fields["report"]["value"]
    surfaces = iter(answer.value)
    for side, molecule in enumerate(report["molecules"]):
        chain = molecule["chain_id"]
        for index, area in enumerate(molecule["buried_surface_areas"]):
            row = next(surfaces)
            pisa[chain].append(
                {
                    **row,
                    "side": side,
                    "row_index": index,
                    "positive_burial": area > 0,
                    "source_assertion_id": answer.sources[0].assertion_id,
                }
            )
    for assertion in assertions:
        row = assertion["asserted_value"]
        other[row["native_chain"]].append(
            {
                **row,
                "row_index": assertion["source_metadata"]["native_row_index"],
                "source_assertion_id": assertion["id"],
                "positive_burial": row["buried_surface_area"]["value"] > 0,
                "buried_surface_area": to_quantity(row["buried_surface_area"]),
                "accessible_surface_area": to_quantity(row["accessible_surface_area"]),
            }
        )
    return pisa, other


def compare_residues(tile, annotations, residues, sequences, entry, card):
    """Bind two surface tables to exactly one explicitly selected candidate."""
    context = eppic_candidates(tile, annotations)
    digest_protein_card(card)
    if (
        digest_pdb_entry(entry) is None
        or entry.pinned_ref()
        != tile.source_assertions[0]["source_metadata"]["entry_tile_ref"]
    ):
        raise ArgumentError(
            "Supply the exact PDB entry Tile used to open this interface."
        )
    if (
        entry.assembly(context["pisa"]["assembly_id"]).source_assertions[0]
        != tile.source_assertions[0]
    ):
        raise ArgumentError("The assembly declaration differs from the supplied entry.")
    assertions = eppic.map_interface_residues(residues)
    clusters = eppic.map_sequences(sequences)
    identifier = context["pisa"]["pdb_id"].lower()
    if (
        sequences["query"]["pdb_id"] != identifier
        or residues["query"]["pdb_id"] != identifier
        or canonical_json(residues["record"]["interfaces"])
        != canonical_json(annotations["record"]["interfaces"])
        or "selection_hash" not in residues["component_metadata"]["residues"]
    ):
        raise ArgumentError(
            "The EPPIC captures do not share a verified entry and interface context."
        )
    selected = residues["query"]["interface_id"]
    candidate = next(
        (r for r in context["candidates"] if r["interface_id"] == selected), None
    )
    if not candidate:
        raise ArgumentError(
            "The selected EPPIC interface is not a compatible candidate."
        )
    constructs = card.compare_constructs(entry)
    sequence = card.get(canonical_sequence=True)
    target = constructs["reference"]
    result = {
        "rule": RULE,
        "status": "unavailable",
        "reason": None,
        "revision_agreement": context["revision_agreement"],
        "pisa": context["pisa"],
        "eppic": context["eppic"],
        "candidate": candidate,
        "candidate_rule": context["rule"],
        "entry_ref": entry.pinned_ref(),
        "card_ref": constructs["card_ref"],
        "reference": {k: v for k, v in target.items() if k != "source_assertions"},
        "reference_assertion_ids": [
            a["id"]
            for a in target["source_assertions"]
            + constructs["link"]["source_assertions"]
        ],
        "construct_rule": constructs["rule"],
        "chains": [],
    }
    result["eppic"].update(
        residue_metadata=deepcopy(residues["component_metadata"]),
        sequences_hash=sequences["response_hash"],
        sequences_retrieved_at=sequences.get("retrieved_at"),
    )
    pisa, other = _surfaces(tile, assertions)
    if pisa is None:
        result["reason"] = "incomplete_pisa_residue_arrays"
        return result
    for chain in context["pisa"]["chains"]:
        axis, gap = _construct_axis(constructs, chain)
        cluster = {}
        if not gap:
            axis["conflicts"] = _contact_conflicts(
                tile.fields["report"]["value"],
                chain,
                axis["positions"],
                target["accession"],
            )
            cluster, gap = _cluster_axis(
                clusters, chain, axis, target["accession"], sequence
            )
        matched, unmatched = _join(
            pisa[chain], other[chain], axis, cluster, gap, sequence
        )
        counts = Counter(row["positive_burial"] for row in matched)
        result["chains"].append(
            {
                "chain_id": chain,
                "reason": gap,
                "construct_assertion_ids": axis.get("source_assertion_ids", []),
                "sequence_assertion_id": cluster.get("source_assertion_id"),
                "pisa_rows": len(pisa[chain]),
                "eppic_rows": len(other[chain]),
                "matched": matched,
                "unmatched": unmatched,
                "positive_burial": {
                    k: counts[k] for k in ("both", "pisa_only", "eppic_only", "neither")
                }
                if matched
                else None,
            }
        )
    if not any(c["matched"] for c in result["chains"]):
        result["reason"] = "no_verified_pairs"
    elif all(c["matched"] and not c["unmatched"] for c in result["chains"]):
        result["status"] = "complete"
    else:
        result.update(status="partial", reason="incomplete_correspondence")
    return result
