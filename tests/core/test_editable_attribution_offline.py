"""Keep editable source provenance separate from installed and scientific labels."""

import json
import subprocess

import pytest

import sabueso as sab
from sabueso.core import _producer
from sabueso.resolver import EntityResolver, FixtureUniProtClient

HEAD = "b" * 40
LABEL = "0.17.0+10.gaaaaaaaa"


@pytest.fixture
def checkout(tmp_path, monkeypatch):
    root = tmp_path / "checkout@site"
    root.mkdir()
    (root / ".git").mkdir()
    monkeypatch.setattr(_producer, "_ROOT", root)
    monkeypatch.setattr(sab, "__version__", LABEL)
    origin = {"dir_info": {"editable": True}, "url": root.as_uri()}

    class Distribution:
        def read_text(self, name):
            assert name == "direct_url.json"
            return json.dumps(origin)

    monkeypatch.setattr(_producer.metadata, "distribution", lambda name: Distribution())
    return origin


def test_detached_producer_is_observed_once_per_run(checkout, monkeypatch):
    called = []

    def status(root):
        called.append(root)
        return f"# branch.oid {HEAD}\n# branch.head private\n? secret.py\n".encode()

    monkeypatch.setattr(_producer, "_git_status", status)
    resolver = EntityResolver(FixtureUniProtClient("temp_data"))
    before = sab.get_card("P52270", resolver=resolver)
    assert not called
    with sab.attribution() as run:
        card = sab.get_card("P52270", resolver=resolver)
        card.sequence_differences(sab.get_card("P60174", resolver=resolver))
        packet = sab.compose_packet(
            sab.KnowledgeQuery("P52270", aspects=("literature",)), card
        )
    assert called == [_producer._ROOT]
    expected = {
        "name": "sabueso",
        "version": LABEL,
        "version_basis": "runtime_package_metadata",
        "editable_at_run_start": {
            "status": "observed",
            "commit": HEAD,
            "package_modified": True,
            "build_commit_matches": False,
        },
    }
    run.producer["editable_at_run_start"].clear()
    assert run.producer == expected
    assert run.acquisitions and run.operations and run.records
    assert all(
        r["producer"] == expected
        for r in run.acquisitions + run.operations + run.records
    )
    assert card.acquisition_trace["records"][0]["producer"] == expected
    assert packet.attribution["producer"] == expected
    assert card.pinned_ref() == before.pinned_ref()
    assert card.knowledge_state()["rule"]["sabueso_version"] == LABEL
    assert "editable_at_run_start" not in json.dumps(card.to_dict())


@pytest.mark.parametrize(
    "label, matches", [("0.17.0", None), ("0.17.0+114.gbbbbbbbb", True)]
)
def test_clean_editable_reports_only_comparable_build_commits(
    checkout, monkeypatch, label, matches
):
    monkeypatch.setattr(sab, "__version__", label)
    monkeypatch.setattr(
        _producer, "_git_status", lambda root: f"# branch.oid {HEAD}\n".encode()
    )
    with sab.attribution() as run:
        observed = run.producer["editable_at_run_start"]
    assert observed["package_modified"] is False
    assert observed["build_commit_matches"] is matches


def test_installed_or_unrelated_package_never_inspects_git(checkout, monkeypatch):
    def forbidden(root):
        pytest.fail("Unrelated checkout inspected")

    monkeypatch.setattr(_producer, "_git_status", forbidden)
    checkout["url"] = "file:///some/other/checkout"
    with sab.attribution() as run:
        assert run.producer["editable_at_run_start"] == {"status": "checkout_mismatch"}
    checkout["dir_info"].clear()
    with sab.attribution() as run:
        assert "editable_at_run_start" not in run.producer
        assert run.producer["version"] == LABEL


@pytest.mark.parametrize(
    "failure", [FileNotFoundError(), subprocess.TimeoutExpired("git", 2)]
)
def test_git_failure_never_fabricates_a_revision(checkout, monkeypatch, failure):
    def fail(root):
        raise failure

    monkeypatch.setattr(_producer, "_git_status", fail)
    with sab.attribution() as run:
        assert run.producer["editable_at_run_start"] == {"status": "unavailable"}
