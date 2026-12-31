"""The early dependency-contract preflight (uibcdf/sabueso#76, MOLI distribution policy).

Each negative case copies the repository's real routes into a temporary root, breaks one
thing, and checks that the preflight names the route and the constraint.
"""

import importlib.util
import shutil
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "dependency_preflight", ROOT / "devtools" / "dependency_preflight.py"
)
preflight_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(preflight_module)
preflight = preflight_module.preflight


@pytest.fixture
def root(tmp_path):
    for relative in (
        "pyproject.toml",
        "devtools/dependency_routes.toml",
        "devtools/conda-build/meta.yaml",
        "devtools/conda-build/verify_staged_install.py",
        "devtools/conda-envs",
        ".github/workflows",
    ):
        source, target = ROOT / relative, tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, target)
        else:
            shutil.copy(source, target)
    return tmp_path


def _edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, old
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


@pytest.fixture
def source_root(root):
    """Rehearse a future unpublished sibling without depending on current delivery."""
    inventory = root / "devtools/dependency_routes.toml"
    text = inventory.read_text().split("[unpublished_required_dependencies.", 1)[0]
    text += "[source_routes]\napplicable = true\n"
    text += 'routes = [".github/workflows/ci.yml:ackredit-pilot", ".github/workflows/ci.yml:test"]\n'
    text += "\n[unpublished_required_dependencies.ackredit]\n"
    text += 'reason = "Synthetic unpublished-provider rehearsal"\n'
    text += 'issue = "https://github.com/uibcdf/sabueso/issues/108"\n'
    text += "\n[[source_routes.candidates]]\n"
    text += 'dependency = "ackredit"\nconstraint = ">=0.9.0"\n'
    text += 'commit = "' + "a" * 40 + '"\n'
    text += 'python = ">=3.11,<3.15"\npath = ".ackredit-candidate"\n'
    inventory.write_text(text)
    workflow = root / ".github/workflows/ci.yml"
    step = "      - uses: mamba-org/setup-micromamba@v3.2.1"
    checkout = (
        "      - uses: actions/checkout@v6\n        with:\n"
        "          ref: " + "a" * 40 + "\n"
        "      - run: python -m pip install --no-deps --no-build-isolation .ackredit-candidate\n"
    )
    text = workflow.read_text()
    # The two current environment-installing jobs rehearse source candidates;
    # the macOS-only codec job is outside the prospective support matrix (#194).
    assert text.count(step) == 2
    workflow.write_text(text.replace(step, checkout + step, 2))
    assert preflight(root) == []
    return root


def test_the_repository_passes():
    assert preflight(ROOT) == []


def test_release_waits_for_the_public_pyunitwizard_build():
    (problem,) = preflight(ROOT, release=True)
    assert "Release blocked: pyunitwizard" in problem
    assert "0.29.8" in problem


def test_release_is_blocked_for_a_future_unpublished_required_provider(source_root):
    problems = preflight(source_root, release=True)
    assert len(problems) == 1
    assert "Release blocked: ackredit" in problems[0]


def test_required_source_cannot_exclude_a_supported_python_minor(source_root):
    root = source_root
    _edit(
        root / "devtools/dependency_routes.toml",
        'python = ">=3.11,<3.15"',
        'python = ">=3.11,<3.14"',
    )
    (problem,) = preflight(root)
    assert "ackredit: source candidate does not cover Python >=3.11,<3.15" in problem


def test_required_source_installation_cannot_bypass_interpreter_metadata(source_root):
    root = source_root
    _edit(
        root / ".github/workflows/ci.yml",
        "pip install --no-deps --no-build-isolation .ackredit-candidate",
        "pip install --no-deps --no-build-isolation --ignore-requires-python .ackredit-candidate",
    )
    (problem,) = preflight(root)
    assert "ackredit-pilot: source installation must respect Requires-Python" in problem


def test_source_overlay_needs_the_actual_pinned_provider_install(source_root):
    root = source_root
    inventory = tomllib.loads((root / "devtools/dependency_routes.toml").read_text())
    commit = inventory["source_routes"]["candidates"][0]["commit"]
    _edit(
        root / ".github/workflows/ci.yml",
        f"ref: {commit}",
        "ref: main",
    )
    (problem,) = preflight(root)
    assert "ackredit-pilot: does not install the pinned ackredit source" in problem


def test_the_published_ackredit_pin_cannot_be_silently_omitted(root):
    _edit(
        root / ".github/workflows/test_staged_conda_package.yaml",
        "uibcdf::ackredit=0.9.0=py_0",
        "",
    )
    (problem,) = preflight(root)
    assert "missing required runtime dependency ackredit" in problem


def test_an_ackredit_pin_below_the_portable_api_floor_fails(root):
    _edit(
        root / ".github/workflows/test_staged_conda_package.yaml",
        "uibcdf::ackredit=0.9.0=py_0",
        "uibcdf::ackredit=0.8.0=py_0",
    )
    (problem,) = preflight(root)
    assert "ackredit =0.8.0 is weaker than the public floor >=0.9.0" in problem


def test_a_missing_recipe_dependency_fails(root):
    recipe = root / "devtools/conda-build/meta.yaml"
    lines = recipe.read_text(encoding="utf-8").splitlines(keepends=True)
    recipe.write_text(
        "".join(line for line in lines if "- argdigest" not in line), encoding="utf-8"
    )
    (problem,) = preflight(root)
    assert (
        "meta.yaml" in problem
        and "missing required runtime dependency argdigest" in problem
    )


def test_an_environment_with_a_stale_floor_fails(root):
    _edit(
        root / "devtools/conda-envs/development_env.yaml",
        "smonitor >=0.17.0",
        "smonitor >=0.16.0",
    )
    (problem,) = preflight(root)
    assert "development_env.yaml: smonitor >=0.16.0 is weaker" in problem


def test_an_unconstrained_dependency_is_weaker(root):
    _edit(
        root / "devtools/conda-envs/test_env.yaml",
        "pyunitwizard >=0.29.8",
        "pyunitwizard",
    )
    (problem,) = preflight(root)
    assert "test_env.yaml: pyunitwizard no constraint is weaker" in problem


def test_a_staged_pin_below_the_floor_fails(root):
    _edit(
        root / ".github/workflows/test_staged_conda_package.yaml",
        "uibcdf::depdigest=0.11.0=py_2",
        "uibcdf::depdigest=0.10.1=py_0",
    )
    (problem,) = preflight(root)
    assert "test_staged_conda_package.yaml: depdigest =0.10.1 is weaker" in problem


def test_a_missing_or_wider_python_constraint_fails(root):
    _edit(root / "devtools/conda-envs/docs_env.yaml", "  - python >=3.11,<3.15\n", "")
    _edit(
        root / "devtools/conda-envs/test_env.yaml",
        "python >=3.11,<3.15",
        "python >=3.10",
    )
    problems = preflight(root)
    assert any("docs_env.yaml: missing Python constraint" in p for p in problems)
    assert any("test_env.yaml: python >=3.10 is weaker" in p for p in problems)
    assert any("test_env.yaml: python >=3.10 allows versions" in p for p in problems)


def test_an_unlisted_route_fails_until_reviewed(root):
    (root / "devtools/conda-envs/gpu_env.yaml").write_text(
        "dependencies:\n  - python >=3.11,<3.15\n", encoding="utf-8"
    )
    (problem,) = preflight(root)
    assert (
        "gpu_env.yaml: installs packages but is not in dependency_routes.toml"
        in problem
    )


def test_an_exclusion_needs_a_reason(root):
    _edit(
        root / "devtools/dependency_routes.toml",
        'reason = "installs build_env.yaml only, to remove a label"',
        "",
    )
    (problem,) = preflight(root)
    assert "withdraw_conda_package.yaml: excluded without a reason" in problem


def test_the_preflight_never_rewrites_a_file(root):
    _edit(
        root / "devtools/conda-envs/development_env.yaml",
        "smonitor >=0.17.0",
        "smonitor >=0.16.0",
    )
    before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
    preflight(root)
    assert {p: p.read_bytes() for p in root.rglob("*") if p.is_file()} == before


def test_the_workflow_and_its_verifier_pin_the_same_public_builds():
    # Two places name the exact public builds of the installed-package gate. The
    # verifier's list was left behind once (smonitor 0.16.0 after the floor moved to
    # 0.17.0), which would have failed the next release: they must agree.
    import re

    workflow = (ROOT / ".github/workflows/test_staged_conda_package.yaml").read_text()
    pinned = set(re.findall(r"uibcdf::([a-z_]+)=([0-9.]+)=(py_\d+)", workflow))
    spec = importlib.util.spec_from_file_location(
        "verify_staged_install", ROOT / "devtools/conda-build/verify_staged_install.py"
    )
    verifier = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(verifier)
    assert pinned == set(verifier.PUBLIC_DEPENDENCIES)


def test_a_stale_verifier_pin_fails(root):
    target = root / "devtools/conda-build/verify_staged_install.py"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "devtools/conda-build/verify_staged_install.py", target)
    _edit(
        target,
        '("pyunitwizard", "0.29.8", "py_0")',
        '("pyunitwizard", "0.25.0", "py_0")',
    )
    (problem,) = preflight(root)
    assert "verify_staged_install.py: pyunitwizard =0.25.0 is weaker" in problem
