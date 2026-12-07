"""Retain the exact ClinicalTrials.gov citation and captured publication."""

from pathlib import Path

import pytest

import sabueso
from sabueso.core.errors import ArgumentError, StorageError
from sabueso.explorer._service import _Service
from sabueso.explorer._workspace import _decode, _encode_workspace
from sabueso.explorer._workspace_save import _BackgroundSave, _SaveCapture
from sabueso.tools.db import clinicaltrials, europepmc

DATA = Path("temp_data")
NCT = "NCT00123916"
PMID = "18585495"


def act(service, name, **fields):
    return service.action(
        {"name": name, "revision": service.session.revision, **fields}
    )


@pytest.fixture(scope="module")
def paper():
    return sabueso.get_tile(
        f"pubmed:{PMID}", europepmc_client=europepmc.FixtureEuropePMCClient(DATA)
    )


def test_ordinary_workspace_opens_and_reopens_the_exact_study_citation(
    tmp_path, paper, monkeypatch
):
    registry = clinicaltrials.FixtureClinicalTrialsClient(DATA)
    study = sabueso.get_tile(f"nct:{NCT}", clinicaltrials_client=registry)
    records = registry.study_references([NCT])["record"][NCT]["protocolSection"][
        "referencesModule"
    ]["references"]
    assert study.fields["references"]["value"] == records
    citation = study.relationships()[0]
    assert citation["object_ref"] == paper.subject_ref
    assert citation["qualifiers"] == {"role": "BACKGROUND", "occurrence": 0}
    statement = next(
        row
        for row in study.source_assertions
        if row["id"] == citation["source_assertion_ids"][0]
    )
    assert statement["asserted_value"] == records[0]
    assert statement["source_metadata"]["record_path"][-2:] == ["references", 0]

    def no_acquisition(*args, **kwargs):
        pytest.fail("The Tile reading must use only retained captures.")

    for module, names in [
        (clinicaltrials, ["get_studies", "get_study_references"]),
        (europepmc, ["get_article"]),
    ]:
        for name in names:
            monkeypatch.setattr(module, name, no_acquisition)
    initial = tmp_path / "study.json.gz"
    study.save_reading(initial, related_tiles=[paper])
    service = _Service(tmp_path)
    root = service.load_reading(initial.read_bytes())
    assert root["result_ref"] == study.pinned_ref()
    assert [row["ref"] for row in root["items"]] == [
        row["id"] for row in study.relationships()
    ]
    assert root["items"][0]["open_label"] == "Open cited publication"
    assert root["items"][1]["open_label"] == "View original citation"
    article = act(service, "open", item_ref=citation["id"])
    assert article["result_ref"] == paper.pinned_ref()
    assert article["tile_context"]["relationship"] == citation
    assert article["tile_context"]["source_refs"] == [
        study.pinned_ref() + "#" + statement["id"]
    ]

    saved = tmp_path / "reopened.json.gz"
    _BackgroundSave(service.workspace_state()["state_ref"]).write(
        _SaveCapture.detach(service), saved, None
    )
    fresh = _Service(tmp_path)
    restored = fresh.load_reading(saved.read_bytes())
    assert restored["view_ref"] == article["view_ref"]
    original = act(fresh, "open", item_ref="source")
    assert original["result_ref"] == article["tile_context"]["source_refs"][0]
    assert original["tile_context"]["relationship"] == citation
    assert act(fresh, "back")["view_ref"] == article["view_ref"]
    assert act(fresh, "back")["view_ref"] == root["view_ref"]
    uncaptured = act(fresh, "open", item_ref=root["items"][1]["ref"])
    assert uncaptured["tile_context"]["relationship"]["object_ref"] == "pubmed:26323937"
    assert uncaptured["tile_context"]["tile_ref"] == study.pinned_ref()

    bundle = _decode(saved.read_bytes())
    bundle.pop("bundle_digest")
    bundle["current"]["session"]["path"] = ["foreign citation"]
    _, changed = _encode_workspace(bundle)
    with pytest.raises(StorageError, match="Foreign citation"):
        fresh.load_reading(changed)
    assert fresh.panel()["view_ref"] == uncaptured["view_ref"]


def test_separate_registry_occurrences_survive_a_shared_publication(tmp_path, paper):
    class RepeatedReferences(clinicaltrials.FixtureClinicalTrialsClient):
        def study_references(self, identifiers):
            original = super().study_references(identifiers)
            refs = original["record"][NCT]["protocolSection"]["referencesModule"][
                "references"
            ]
            refs.append({**refs[0], "type": "DERIVED"})
            refs.append(
                {"type": "BACKGROUND", "citation": "Synthetic citation without a PMID"}
            )
            return original

    study = sabueso.get_tile(NCT, clinicaltrials_client=RepeatedReferences(DATA))
    assert (
        study.fields["references"]["value"][-1]["citation"]
        == "Synthetic citation without a PMID"
    )
    assert len(study.relationships()) == 4
    file = tmp_path / "study.json.gz"
    study.save_reading(file, [paper])
    service = _Service(tmp_path)
    root = service.load_reading(file.read_bytes())
    first = act(service, "open", item_ref=root["items"][0]["ref"])
    act(service, "back")
    repeated = act(service, "open", item_ref=root["items"][3]["ref"])
    assert first["result_ref"] == repeated["result_ref"] == paper.pinned_ref()
    assert first["view_ref"] != repeated["view_ref"]
    assert first["tile_context"]["relationship"]["qualifiers"] == {
        "role": "BACKGROUND",
        "occurrence": 0,
    }
    assert repeated["tile_context"]["relationship"]["qualifiers"] == {
        "role": "DERIVED",
        "occurrence": 3,
    }
    assert (
        first["tile_context"]["source_refs"] != repeated["tile_context"]["source_refs"]
    )

    foreign_paper = sabueso.get_tile(
        "pubmed:40832834", europepmc_client=europepmc.FixtureEuropePMCClient(DATA)
    )
    with pytest.raises(ArgumentError, match="original outgoing link"):
        study.save_reading(tmp_path / "foreign.json.gz", [foreign_paper])
