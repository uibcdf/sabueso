"""Synthetic files exercise the pinned OpenPLBind lookup without network or redistribution."""

import csv
import hashlib
import json

import pytest

from sabueso.core.errors import ArgumentError, NotArchivedError, RecordNotFoundError
from sabueso.mappings.openplbind import map_selected_affinity
from sabueso.tools.db import openplbind


@pytest.fixture
def snapshot(tmp_path, monkeypatch):
    def make(
        *,
        manifest_changes=None,
        index_changes=None,
        catalog_changes=None,
        meta_changes=None,
        duplicate=False,
    ):
        manifest = {
            "pdb_id": "1ABC",
            "release_class": "classic",
            "protein_name": "Fixture protein",
            "species": "Fixture species",
            "construct": "Domain 1",
            "mutation": "Na",
            "focal_ligand": "Fixture ligand",
            "focal_component_ids": '["LIG"]',
            "selected_annotation_index": "2",
            "activity_measurement_count": "3",
            "source_metric": "Kd",
            "primary_metric": "Kd",
            "source_qualifier": "=",
            "qualifier": "=",
            "value": "0.18 ± 0.04",
            "unit": "μM",
            "normalized_value_nM": "180",
            "normalized_lower_nM": "",
            "normalized_upper_nM": "",
            "assay_type": "direct_binding",
            "assay_context": "ITC, fixture buffer",
            "label_kind": "point",
            "selection_status": "auto_metric_priority",
            "evidence_page": "6",
            "evidence_statement": "Fixture Table 2, domain 1.",
            **(manifest_changes or {}),
        }
        index = {
            "pdb_id": "1ABC",
            "status": "success",
            "release_class": "classic",
            "selection_status": "selected_burial_tie",
            "component_type": "nonpolymer",
            "component_key": "LIG",
            "chain_id": "B",
            "asym_id": "X",
            "residue_number": "42",
            **(index_changes or {}),
        }
        catalog = {
            "id": "1ABC",
            "component": "LIG",
            "class": "classic",
            "doi": "10.0000/fixture.1",
            "activity": "Kd=180nM",
            "metric": manifest["primary_metric"],
            "qualifier": manifest["qualifier"],
            "raw": manifest["value"],
            "unit": manifest["unit"],
            "selection": manifest["selection_status"],
            **(catalog_changes or {}),
        }
        manifest_file, index_file, catalog_file = (
            tmp_path / name for name in openplbind.RELEASE_FILES
        )
        for path, row in ((manifest_file, manifest), (index_file, index)):
            with path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, row, delimiter="\t")
                writer.writeheader()
                writer.writerow(row)
                if duplicate and row is manifest:
                    writer.writerow(row)
        catalog_file.write_text(
            json.dumps(
                {
                    "meta": {
                        "version": openplbind.RELEASE,
                        "released": openplbind.RELEASED,
                        "processedStructures": 1,
                        "activityLabels": 1,
                        **(meta_changes or {}),
                    },
                    "records": [catalog],
                }
            ),
            encoding="utf-8",
        )
        paths = (manifest_file, index_file, catalog_file)
        monkeypatch.setattr(openplbind, "RECORD_COUNT", 1)
        for path in paths:
            raw = path.read_bytes()
            monkeypatch.setitem(
                openplbind.RELEASE_FILES,
                path.name,
                (len(raw), hashlib.sha256(raw).hexdigest()),
            )
        return openplbind.SnapshotOpenPLBindClient(*paths), paths

    return make


def test_selected_native_records_and_statement(snapshot):
    client, paths = snapshot()
    result = openplbind.get_selected_affinity("1abc", client=client)
    reading = map_selected_affinity(result)
    assert result["query"] == {"pdb_id": "1ABC"}
    assert result["version"] == "2021+ v2"
    assert result["retrieved_at"] is None
    assert result["record"]["catalog"]["activity"] == "Kd=180nM"
    for path in paths:
        receipt = result["snapshot_receipts"][path.name]
        assert (
            receipt["document_sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
        )
        assert receipt["source_access_observed"] is False
    [trace] = result["acquisition_trace"]["records"]
    assert (trace["access"], trace["outcome"], trace["network_attempts"]) == (
        "supplied_file",
        "received",
        0,
    )
    assertion = reading["source_assertion"]
    assert assertion["source"] == {
        "type": "database",
        "name": "OpenPLBind",
        "record_id": "1ABC",
        "version": "2021+ v2",
    }
    assert assertion["asserted_value"]["ligand_instance"] == {
        "component_id": "LIG",
        "auth_asym_id": "B",
        "label_asym_id": "X",
        "auth_seq_id": "42",
        "selection_status": "selected_burial_tie",
    }
    measurement = assertion["asserted_value"]["reported_measurement"]
    assert (
        measurement["value"],
        measurement["unit"],
        measurement["annotation_index"],
        measurement["annotation_count"],
    ) == ("0.18 ± 0.04", "μM", "2", "3")
    assert (
        measurement["assay_context"],
        measurement["publication_doi"],
        measurement["evidence_page"],
    ) == ("ITC, fixture buffer", "10.0000/fixture.1", "6")
    assert reading["quantities"]["value"] == {"value": 180.0, "unit": "nanomolar"}
    assert reading["quantities"]["reported_uncertainty_half_width"] == {
        "value": 0.04,
        "unit": "micromolar",
    }


def test_publisher_interval_stays_an_interval(snapshot):
    client, _ = snapshot(
        manifest_changes={
            "value": "0.15–0.21",
            "source_qualifier": "range",
            "qualifier": "range",
            "label_kind": "interval",
            "normalized_value_nM": "",
            "normalized_lower_nM": "150",
            "normalized_upper_nM": "210",
        }
    )
    reading = map_selected_affinity(
        openplbind.get_selected_affinity("1ABC", client=client)
    )
    quantities = reading["quantities"]
    assert quantities["value"] is None
    assert quantities["reported_uncertainty_half_width"] is None
    assert quantities["lower"] == {"value": 150.0, "unit": "nanomolar"}
    assert quantities["upper"] == {"value": 210.0, "unit": "nanomolar"}


def test_complex_uncertainty_literal_survives_without_guessing(snapshot):
    literal = "(1.8 ± 0.4) × 10^-1"
    client, _ = snapshot(manifest_changes={"value": literal})
    reading = map_selected_affinity(
        openplbind.get_selected_affinity("1ABC", client=client)
    )
    assert (
        reading["source_assertion"]["asserted_value"]["reported_measurement"]["value"]
        == literal
    )
    assert reading["quantities"]["reported_uncertainty_half_width"] is None


def test_absent_id_requires_a_complete_unchanged_release(snapshot):
    client, (manifest, *_) = snapshot()
    with pytest.raises(RecordNotFoundError) as absence:
        openplbind.get_selected_affinity("1ABD", client=client)
    assert absence.value.version == openplbind.RELEASE
    assert absence.value.acquisition_trace["records"][0]["outcome"] == "not_found"
    original = manifest.read_bytes()
    manifest.write_bytes(original.replace(b"180", b"181"))
    with pytest.raises(openplbind.OpenPLBindIntegrityError, match="SHA-256 mismatch"):
        openplbind.get_selected_affinity("1ABD", client=client)
    manifest.unlink()
    with pytest.raises(NotArchivedError, match="training_manifest.tsv"):
        openplbind.get_selected_affinity("1ABD", client=client)


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"duplicate": True}, "Duplicate 1ABC"),
        ({"index_changes": {"pdb_id": "1ABD"}}, "different PDB ID sets"),
        ({"index_changes": {"asym_id": ""}}, "No single supported ligand instance"),
        (
            {"manifest_changes": {"focal_component_ids": '["LIG", "OTH"]'}},
            "No single supported ligand instance",
        ),
        ({"catalog_changes": {"metric": "IC50"}}, "selected annotation disagrees"),
    ],
)
def test_inconsistent_joins_refuse_instead_of_guessing(snapshot, changes, message):
    client, _ = snapshot(**changes)
    with pytest.raises(openplbind.OpenPLBindJoinError, match=message):
        openplbind.get_selected_affinity("1ABC", client=client)


def test_release_declaration_and_local_scope(snapshot):
    client, paths = snapshot(meta_changes={"version": "v3"})
    with pytest.raises(
        openplbind.OpenPLBindIntegrityError, match="catalogue release metadata"
    ):
        openplbind.get_selected_affinity("1ABC", client=client)
    paths[0].unlink()
    with pytest.raises(ArgumentError):
        openplbind.get_selected_affinity("2ABCD", client=client, skip_digestion=True)
    with pytest.raises(ArgumentError):
        openplbind.get_selected_affinity("1ABC")
