# Sabueso API review, 2026-12-28

[Audited revision](https://git.uibcdf.org/MolI/sabueso/commit/7edbf61a66580d59ec0378d8112f8b7a161620b9) · [December 11 baseline](GLOBAL_AUDIT_20261211.md) · [Development review #23](https://git.uibcdf.org/MolI/sabueso/issues/23)

## Where complexity grew

There were 88 commits from `355c6068` to `7edbf61a`. These counts locate
the parts a reader or contributor must navigate. They do not measure
usability or establish a target for deleting properties.

| Measure | Dec 11 | Dec 28 |
| --- | ---: | ---: |
| Distinct canonical properties across Cards and Tiles | 49 | 97 |
| Direct property flags | 9 | 60 |
| Protein properties | 15 | 46 |
| Names in `sabueso.__all__` | 52 | 62 |
| Public methods defined on `Card` | 77 | 96 |
| Public methods defined on `Deck` | 41 | 47 |
| Public methods defined on `ProteinQueries` | 6 | 43 |
| Python files under `sabueso/` | 1,057 | 1,206 |
| Lines in `docs/content/user/bioactivities.md` | 322 | 2,509 |

Use the union of `list_properties` by subject type, excluding aliases.
Use `direct=True` for the direct set. Count class-body function definitions
with a public name, excluding inherited members. Compare tracked files
on each revision.

## Which routes earn their place?

| Need | Entry point | Information to preserve |
| --- | --- | --- |
| Ask once about a molecular input | `sab.get` | Selected occurrences, failed assignments and request scope |
| Revisit a captured subject | `card.get`, `deck.get`, `tile.get` | Exact source pins, quantities and coverage |
| Reuse a molecular selection or discover protein questions | `query`, `proteins` | The same properties, rules and assignment basis |
| Filter observations or export them | [Five protein tables](../docs/content/user/bioactivities.md#choose-a-protein-table) | Complete rows, source indices and access to the detailed reading |

The named methods and `Card.table` are conveniences over the same
projections. A ligand profile spans direct assays, relays, sites, roles
and kinetic participants. The tested-form table answers a narrower
question about measurements, molecular copies and contacts. Collapsing
these grains could multiply a measurement by the number of sites or copies.

At the audited revision a BTS profile table printed 101 fields per row.
An exact-label mismatch, an unrequested kinetic source and a checked
affinity group without a measurement all returned an empty list.
The [selection decision](DECISIONS.md#separate-table-display-from-scientific-scope-2026-12-28)
addresses both problems. It also shares the signature lookup, detailed
argument validation and table presentation. Four projectors share
protein grouping. The tested-form table retains its per-form grouping.

## Offline comparison

Use the fixtures and four selected chemical references from the
[BTS walkthrough](../examples/user_journeys/reported_sites.py). Pass
that ligand Deck to the profile and tested-form readings of P52270.
Use the UniProt fixture alone for P60174 and P52789. Take each detailed
reading with `output="both"` and sockets blocked. Compare the five
projectors from `7edbf61a` on the same inputs with the current projectors.

| Protein | Profiles table | Tested forms | Sites | Changes | Activity |
| --- | ---: | ---: | ---: | ---: | ---: |
| P52270 | 520 | 510 | 21 | 0 | 13 |
| P60174 | 0 | 0 | 4 | 8 | 1 |
| P52789 | 3 | 0 | 30 | 16 | 4 |

All 1,130 rows matched by field, value, column order and row order.
The counts include overlapping projections. The 520 profile rows cover
279 ligand profiles. The [separate 526-row control](CHECKPOINT.md#ligand-profile-table)
also requested SABIO-RK. Reopening the three Cards and the selected
Deck through `KnowledgeStore` reproduced the detailed readings, complete
rows, compact copies and selection explanations. The original pins held.

## Remaining risks

- The return type is a list subclass. An exact type check or a consumer
  parsing printed Python literals needs `list(rows)`. Use iteration or
  the full DataFrame export for stable fields. Compact columns adapt
  to the available observations.
- The explanation describes the original selection, even after a list
  edit. Inspect the detailed answer for per-record locators. A missing
  identity bridge still limits cross-source conclusions.
- The controls establish preservation on public fixtures. They cannot
  establish that a new user can find an answer unaided. Check the route
  from an unresolved site to the exact missing records in a ligand Deck
  before extending the API again.
