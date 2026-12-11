# Sabueso

[![MOLI: Knowledge](https://img.shields.io/badge/MOLI-Knowledge-blue.svg)](https://github.com/uibcdf/moli)
[![MOLI governance](https://github.com/uibcdf/sabueso/actions/workflows/moli-governance.yml/badge.svg)](https://github.com/uibcdf/sabueso/actions/workflows/moli-governance.yml)
[![Offline tests](https://github.com/uibcdf/sabueso/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/uibcdf/sabueso/actions/workflows/ci.yml)
[![Codecov](https://codecov.io/gh/uibcdf/sabueso/branch/main/graph/badge.svg)](https://app.codecov.io/gh/uibcdf/sabueso)
[![Python 3.11–3.14](https://img.shields.io/badge/Python-3.11%20%7C%203.12%20%7C%203.13%20%7C%203.14-blue.svg)](https://github.com/uibcdf/moli/blob/main/devguide/policies/python_policy.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Sabueso is the **Knowledge** component of the MOLI platform: a scientific Python library for aggregating and normalizing biomolecular data across multiple public databases.

The development API lets you [ask for a property](docs/content/user/direct_properties.md)
with `sabueso.get` or keep the subjects for further questions. A **Card**
represents a molecular entity, a **Deck** collects Cards and a **Tile**
holds a reusable record such as a PDB entry. Values link back to what
their sources asserted. Try the [offline 1TCD walkthrough](docs/content/user/quickstart.md#development-walkthrough).

## Status

Active early-stage implementation. Sabueso is directly governed by MOLI for shared platform and engineering contracts while retaining ownership of its implementation, scientific behavior, tests, and local API.

The compatibility range is Python 3.11–3.14. As of 2026-12-11 development
uses local Linux checks on Python 3.14. GitHub automation and package
publication are paused. The badges reflect historical hosted runs.
The 0.16.0 and 0.17.0 source tags precede the molecular getter and Tile
changes on the development branch. See the [current checkpoint](devguide/CHECKPOINT.md).

## Current release status

- **Latest release:** [0.14.0](https://github.com/uibcdf/sabueso/releases/tag/0.14.0)
  (2026-10-09), distributed through the `uibcdf` Conda channel.
  - One immutable `noarch` package for Linux, macOS Apple Silicon (arm64) and
    Windows on Python 3.11–3.14. All 12 installed lanes pass 1,277 receiving
    cases, one deliberate local-only native-input exclusion, and the public
    attribution workflow. A clean public Linux/Python 3.14 installation verifies
    bytes, origins, API, frozen-card reading, the same cases, workflow and pip check.
  - Card schema 0.3.13 adds supported UniProt annotations and positional context.
    Bounded native/supplied-file access, residue and sequence knowledge, notebook
    reports and independent protein/molecule/disease journeys preserve original
    assertions, named rules, quantities and historical pins.
  - Required Ackredit >=0.9.0 observation covers 35 source families, including
    bounded disease/clinical routes and NCBI Taxonomy. Missing fixtures remain
    unavailable; bibliography never follows unasked links. Broader #108 coverage,
    full private-consumer acceptance (#132) and SQLite lifetime (#133) remain open.
  - Native access does not imply card enrichment, current live qualification or
    redistribution rights. Protected local originals remain outside publication.
  - Zenodo [10.5281/zenodo.23263488](https://doi.org/10.5281/zenodo.23263488):
    all 1,318 source files verified against the qualified tag; the Conda archive
    is published separately and preserves the tested staging bytes.
  - Complete [publication receipt](devtools/conda-build/receipts/sabueso_0.14.0_public_2026-10-09.json).
  - 0.13.0 remains archived on Zenodo, identical to its tag:
    [10.5281/zenodo.23162373](https://doi.org/10.5281/zenodo.23162373).
  - 0.12.0 remains archived on Zenodo, identical to its tag:
    [10.5281/zenodo.23134375](https://doi.org/10.5281/zenodo.23134375).
  - 0.11.0 is archived on Zenodo, verified to be identical to its tag:
    [10.5281/zenodo.23099139](https://doi.org/10.5281/zenodo.23099139).
  - Users who exported literature extractions with earlier versions: upgrade.
    `CurationStore` now keeps rule/model extractions out of human-curation export;
    already-exported records need their original acquired state to recover omitted
    provenance (#105; see the release notes).
  - 0.10.0 is archived on Zenodo, verified to be identical to its tag:
    [10.5281/zenodo.23089116](https://doi.org/10.5281/zenodo.23089116).
  - 0.9.0 is archived on Zenodo, verified to be identical to its tag:
    [10.5281/zenodo.23084553](https://doi.org/10.5281/zenodo.23084553).
  - 0.8.1 is archived on Zenodo, verified to be identical to its tag:
    [10.5281/zenodo.23079157](https://doi.org/10.5281/zenodo.23079157).
  - Users of 0.8.0 who read OMA orthologs: upgrade. An ortholog could be named by a
    retired UniProt accession (see the release notes).
  - 0.8.0 is archived on Zenodo, verified to be identical to its tag:
    [10.5281/zenodo.23077926](https://doi.org/10.5281/zenodo.23077926).
  - Users of 0.7.0 who read gnomAD variants: upgrade. Some changes were placed on
    canonical residues the canonical protein never carries (see the release notes).
  - Users of 0.6.0: see the 0.7.0 release notes about cut answers (#88).
  - Users of 0.3.0: see the 0.3.1 release notes about copies of cards (#64).
  - Users of 0.2.0: see the 0.3.0 release notes about curated ids (#62).
- **0.7.0 to 0.3.0** are archived on Zenodo, each verified to be identical to its tag:
  - 0.7.0: [10.5281/zenodo.23048186](https://doi.org/10.5281/zenodo.23048186);
  - 0.6.0: [10.5281/zenodo.23038465](https://doi.org/10.5281/zenodo.23038465);
  - 0.5.0: [10.5281/zenodo.23001265](https://doi.org/10.5281/zenodo.23001265);
  - 0.4.0: [10.5281/zenodo.22969742](https://doi.org/10.5281/zenodo.22969742);
  - 0.3.1: [10.5281/zenodo.22959360](https://doi.org/10.5281/zenodo.22959360);
  - 0.3.0: [10.5281/zenodo.22958049](https://doi.org/10.5281/zenodo.22958049);
  - concept DOI, which covers all versions and resolves to the latest:
    [10.5281/zenodo.22937375](https://doi.org/10.5281/zenodo.22937375).
- **0.2.0** is archived and verified on Zenodo
  ([10.5281/zenodo.22948384](https://doi.org/10.5281/zenodo.22948384)).
- **0.1.1** is archived too
  ([10.5281/zenodo.22937715](https://doi.org/10.5281/zenodo.22937715)).

  Each Zenodo record holds the source snapshot of its tag only. The conda package is
  published separately on the `uibcdf` channel.
- **0.1.0** is archived too ([10.5281/zenodo.22937376](https://doi.org/10.5281/zenodo.22937376)),
  but its package cannot build cards (#35).

To cite Sabueso, see [`CITATION.cff`](CITATION.cff).

## Installation

Sabueso is distributed through the `uibcdf` conda channel, like the other UIBCDF Python
components:

```bash
conda install -c uibcdf -c conda-forge sabueso
```

The prospective development targets are Linux and Windows with Python
3.11–3.14. Native Windows testing is deferred. Prospective macOS support is temporarily suspended under
[#194](https://github.com/uibcdf/sabueso/issues/194): no suitable qualification
route is currently available. Review this bounded exception before each later
release and restore support only after the applicable Apple Silicon source and
installed-package gates pass. The [exception record](devguide/pending_proposals/macos_support_exception.md)
owns its exit conditions and pending central registry update. macOS may work but
is outside this prospective supported scope; `noarch` alone supplies no guarantee.
The published 0.14.0 macOS qualification above remains unchanged. Intel-based macOS
(x86_64) is not part of the supported platform matrix. Support may be
reconsidered if there is demonstrated user demand. `pandas` is optional; install
it (`conda install -c conda-forge pandas`) to turn tables into DataFrames. Avoid 0.1.0:
its package lacks a data file and cannot build cards (#35). Sabueso is not published on
PyPI.

For development, provision the Conda environment with public runtime dependencies,
including Ackredit >=0.9.0. Python 3.14 is the routine development version:

```bash
conda env create -n sabueso-dev -f devtools/conda-envs/development_env.yaml
conda activate sabueso-dev
```

Follow [the development provisioning instructions](devtools/conda-envs/README.md),
then install the local checkout:

```bash
pip install --no-deps --editable .
```

## Development

The optional [development explorer](frontend/explorer/README.md) now provides
Qt Card/Deck/source navigation, explicit identifier entry, original saved reading
and separate presentation layouts. Its opt-in molecular panel uses Viewer's
experimental public service and establishes no Card/model identity. The
[0.16.0 implementation checkpoint](devguide/pending_proposals/interactive_implementation_0160.md)
records received scope and remaining work; this is not a public GUI release or
installation route.

Start with:

- `AGENTS.md` and `MOLI_GUIDE.md` for governance;
- `devguide/README.md`, the index of the developer guide;
- `devguide/VISION.md` and `devguide/ARCHITECTURE.md` for Sabueso's scientific design;
- `devguide/CHECKPOINT.md` for the current repository baseline, and
  `devguide/ROADMAP.md` for the plan (the foundational plan and the pilot-driven route,
  integrated);
- `devguide/SCHEMA.md` for the current versioned schema and compatibility policy, and
  `schemas/card_schema.yaml` for the conceptual draft it grew from.

Common quality gates:

```bash
ruff format --check .
ruff check .
pytest -m "not online"
```

If `sabueso.__version__` reports an old version when Python runs from the repository
root, delete the stale `sabueso.egg-info/` left by an earlier in-tree build. Python finds
that metadata before the metadata of the editable install.

## Repository layout

```text
sabueso/
  core/
  resolver/
  tools/
    db/
    card/
    deck/
  ops/
  mappings/
  utils/
docs/
tests/
```

## Documentation

Sphinx documentation lives in `docs/` and uses the **pydata_sphinx_theme**.

## Governance

Sabueso follows MOLI's shared engineering and platform governance. Local bugs and proposals belong to this repository; shared contracts involving other MOLI components belong to `uibcdf/moli`.

See `MOLI_GUIDE.md` for the concise governance contract.
