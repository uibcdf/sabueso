# Storage

Sabueso is designed for in-memory work first, with explicit persistence when the
user decides to save artifacts in a project directory.

## Supported Formats

- **Card**:
  - JSON
  - SQLite
- **Deck**:
  - JSONL (one Card per line)
  - SQLite

## API Methods

Card persistence:

- `card.to_json(path)`
- `card.to_sqlite(path, table='cards', id_field=None)`
- `Card.from_json(path, expected_ref=None)`
- `Card.from_sqlite(path, table='cards', card_id=None, expected_ref=None)`

Deck persistence:

- `deck.to_jsonl(path)`
- `deck.to_sqlite(path, table='cards', id_field=None)`
- `Deck.from_jsonl(path)`
- `Deck.from_sqlite(path, table='cards')`

## Knowledge Store: Versioned Cards

To keep cards over time and cite the exact state you used, save them in a knowledge
store. It is one SQLite file:

```python
import sabueso

store = sabueso.KnowledgeStore("project/knowledge.db")
ref = store.save(card, note="baseline for the docking run")
# 'sabueso:protein:uniprot:P52270@sha256:3b1f…' pins this exact state

store.load(ref)  # exactly that state, or StorageError
store.load(card.id)  # the latest state saved for the card
store.history(card.id)  # every revision: reference, time, note

# Which stored proteins was this molecule measured on?
store.relationships(object_ref="chembl:CHEMBL1288605", predicate="has_bioactivity")
```

- A snapshot id is the content address of the card. `card.snapshot_id()` and
  `card.pinned_ref()` compute it without a store, so a JSON copy of a card can be
  checked against a reference.
- A pinned reference never resolves to another state of the card. If that state is not
  in the store, you get a `StorageError`.
- An assertion or relationship is cited within a pinned state:
  `store.source_assertion(f"{ref}#SA_…")`.
- Decks are versioned too. `store.save_deck(deck, "ligands")` returns
  `sabueso:deck:ligands@sha256:…`. `store.load_deck("ligands")` gives the latest
  revision, and `store.load_deck(ref)` the exact one, each card in the state it was
  saved in. `store.deck_history("ligands")` lists the revisions.
- To bring in cards saved earlier with `card.to_sqlite`, use
  `store.import_card_table(path)`. Each row becomes a revision.
- Saving a card again when nothing it knows has changed costs little: each statement is
  stored once, with the time it was read kept per revision, and the store is
  compressed. A store written by Sabueso 0.7.0 or earlier is upgraded in place the
  first time a newer Sabueso opens it; older versions of Sabueso cannot open it after
  that.

### Reopen an older Card against its original reference

Keep the whole reference returned by `store.save(card)` or
`card.pinned_ref()` alongside your project record. The store checks
its own snapshot references automatically. To check a separate copy
against a reference you already trust, pass it as `expected_ref`.

```python
from sabueso.core.card import Card

reopened = Card.from_json("protein.card.json", expected_ref=ref)
assert reopened.pinned_ref() == ref
```

`Card.from_dict`, `Card.from_sqlite`, `load_card_json` and
`load_card_sqlite` accept the same keyword. The reference must name
one complete Card snapshot. Computing a new hash from the file being
checked cannot establish its original contents.

Two historical cases require this check. Some older files left physical
quantities in conflicting alternatives outside the quantity seal. Some
glossaries turned a nontext identifier into a record name. Without the
original reference Sabueso refuses these files. Recover the original
from a trusted store or rebuild from the sources if necessary.

When reopening an original, `card.entities()` reads typed identifiers.
The stored glossary remains available in the unchanged snapshot for
literal inspection. Writing a Card seals every quantity alternative.
The quantity seal is separate from the snapshot hash. Use
[explicit migration](upgrading.md) to save the current interpretation
as another revision.

### What the store knew on a date

```python
from datetime import date

store.as_of(card.id, date(2026, 9, 1))  # the card as stored by the end of that day
store.as_of("ligands", date(2026, 9, 1))  # a deck or a packet, the same way
store.changed_since(card.id, date(2026, 9, 1))
# {'changed': True, 'then': '…@sha256:…', 'latest': '…@sha256:…', …}
```

- `as_of(ref, when)` gives the latest revision stored by `when`, loaded, or None when
  nothing had been stored yet. `when` is a date (up to the end of that day, UTC), a
  datetime or an ISO string. `revision_as_of(ref, when)` gives the revision entry.
- `changed_since(ref, when)` compares a card's or a packet's knowledge then and now,
  without retrieval times. `changed` is None when nothing had been stored by then.
- The store answers only from what it saved, to the second. It never reconstructs what
  a source said on a past date: for that, save the cards when you use them.

The reference forms are provisional until they are agreed across MOLI (uibcdf/moli#3).

### Comparing one property across saves

Did a refresh change the canonical sequence, or did it add information
about the source? For a protein Card in the store, compare the last two
revisions and open the exact statements behind the latest answer.

```python
change = store.compare_property(card.id, "canonical_sequence")
print(change["value_changed"], change["assertions_changed"], change["coverage_changed"])
for source in change["after"]["sources"]:
    original = store.source_assertion(source["source_assertion_ref"])
    print(source["source"], source["record"], source["version"], source["retrieved_at"])
```

Choose any name in `card.list_properties()`. Both readings use the
current getter on saved data alone. Each side includes its `ref`, local
`revision` and `stored_at`, the value, status, coverage, sources and any
alternatives. A source can record its own `version`, `entry_revision` and
`sequence_version` independently.

- `value_changed` compares two `known` answers exactly, including list
  order and units. Otherwise it is `None`. Check `reason` and both
  statuses before interpreting a missing or partial answer.
- `assertion_changes` lists supporting statements cited `only_before`
  or `only_after` and the changed fields of `updated` statements with
  the same ID. These lists describe support for this answer. A provider
  may still hold a record that the later answer no longer cites.
  A change to `retrieved_at` alone appears under `retrieval_only` and
  leaves `assertions_changed` false.
- `coverage_changed` compares status, reason and coverage rows. Inspect
  `request_gaps` on each side for requests that the saved data cannot
  satisfy. A release
  number or the order of those rows alone has no effect.

To pick a baseline, use a revision number from `history()`, a pinned
Card reference or a cutoff as in `as_of()`. A cutoff selects by local
save time. If the same snapshot occurs more than once, select its
revision number.

```python
first = store.history(card.id)[0]
assemblies = store.compare_property(
    card.id, "biological_assemblies", before=first["revision"]
)
print(assemblies["after"]["status"], assemblies["after"]["coverage"])
```

`after` defaults to the latest revision. Omitting `before` selects the
previous revision of that Card. When a cutoff predates the first save
or there is no previous revision, the missing side and the three change
flags are `None`. An unknown Card, a foreign revision or a damaged
snapshot raises an error.

### Following a saved sequence to a UniProtKB entry version

If a stored sequence cites UniProt and records the entry version, you
can explicitly ask [UniSave](https://www.uniprot.org/help/entry_history)
for that record. This is a separate source request. The local comparison
above always stays offline.

```python
from sabueso.tools.db import uniprot

for source in change["after"]["sources"]:
    if source["source"] != "UniProt" or source["version"] is None:
        continue
    entry = uniprot.explore_entry(source["record"], entry_version=source["version"])
    sequence = uniprot.get_canonical_sequence(entry)  # reads the capture
    print(entry.section("entry_date"), entry.section("sequence_version"))
    print(sequence["record"]["value"] == change["after"]["value"])
    print(entry.original["sha256"])
```

If you know the entry version already, use
`uniprot.get_entry_version("P52270", 120)` for the original text in
`["record"]`, or `uniprot.get_canonical_sequence("P52270", entry_version=120)`
for the sequence and its `source_assertion`. The version selects the
**entry**. UniProt maintains a separate sequence version.
Omit the keyword on the sequence or exploration call to request the
current entry. Passing an unknown version as `None` raises an error.

For TcTIM, [version 119](https://rest.uniprot.org/unisave/P52270?format=txt&versions=119)
and [version 120](https://rest.uniprot.org/unisave/P52270?format=txt&versions=120)
both report sequence version 1. Compare `entry.section("pdb_references")`
for 3Q37 to see how the reported chain ranges changed. Each row holds
the original line and its one-based line number. Those ranges describe
UniProt's annotation. Establishing a coordinate change would require
the corresponding PDB records.

The historical reader requires explicit entry and sequence versions,
a matching primary accession and a verifiable sequence checksum.
Unsupported older formats raise a connector error. Each historical
response is independent of the saved Card. Use `RetrievalArchive` to
record the request for disconnected replay.

### Which UniProtKB entry was recorded by a given date?

Ask for a day when you know the accession but lack the entry version.
Sabueso checks the [UniSave history](https://rest.uniprot.org/unisave/P52270?format=json)
and selects the last version first released on or before that day.

```python
from sabueso.tools.db import uniprot

result = uniprot.get_entry_as_of("P52270", "2026-09-02")
print(result["coverage"], result["file_status"])
if result["entry"] is not None:
    entry = uniprot.UniProtResult(result["entry"])
    print(entry.section("entry_version"), entry.section("sequence_version"))
    sequence = uniprot.get_canonical_sequence(entry)
    print(sequence["record"]["value"])
```

For TcTIM the selection changes from 119 on September 1 to 120 on
September 2, 2026. Both entries give the same sequence. You can compare
the 3Q37 lines above by reading the two verified entries offline.
The report preserves the selected row in `revision`, the following row
in `next_revision` and the index URL and SHA-256 in `basis["index"]`.

Use `include_entry=False` to select from the index alone.
`uniprot.get_entry_versions("P52270")["history"]` lists all returned
versions in chronological order. Before the first release, `revision`
is `None`. Beyond the final documented release, `last_recorded` leaves
later changes and the accession's continued activity unknown. A missing
file leaves the selected revision visible and `entry` empty. No current
entry or replacement accession is substituted.

### Comparing a UniProt annotation between two days

Use `compare_annotation` to check whether UniProt changed the chain
ranges it reports for one PDB entry. Both days use the same UniSave
index. The comparison reads each selected file at most once.

```python
from sabueso.tools.db import uniprot

days = {"before": "2026-09-01", "after": "2026-09-02"}
change = uniprot.compare_annotation("P52270", "pdb_chains", pdb_id="3Q37", **days)
print(change["value_changed"])  # True
for side in ("before", "after"):
    reading = change[side]
    print(reading["status"], reading["value"])
    for statement in reading["source_assertions"]:
        print(statement["source"]["version"], statement["source_metadata"]["original"])

sequence = uniprot.compare_annotation("P52270", "canonical_sequence", **days)
print(sequence["value_changed"])  # False
```

| UniProt entry | Chain ranges reported for 3Q37 |
| --- | --- |
| 119 | `A/B/C/D=37-92, A/B/C/D=121-251` |
| 120 | `A/B/C/D=3-18, A/B/C/D=44-100, A/B/C/D=123-251` |

The comparison concerns the literal UniProt annotation. A difference
alone says nothing about changes to the PDB coordinates. With
`pdb_id="1TCD"`, both entries give `A/B=3-251`.

Check for `value_changed is None` before interpreting `False` as agreement.
Inspect `reason`, then each side's `coverage`, `file_status` and `status`.
For example, an entry can be verified while its chain ranges are
`not_stated` or `ambiguous`. A date beyond the final recorded release
also leaves the comparison unknown, even if the last entry is readable.
Corrupt files and gaps in archive replay raise errors.

### Reading an exact PDB revision

Ask the [wwPDB versioned archive](https://www.wwpdb.org/ftp/pdb-versioned-ftp-site)
which coordinate-free PDBML headers it lists. Then request the revision
you need, using a string to keep `"1.10"` distinct from `"1.1"`.

```python
from sabueso.tools.db import rcsb

index = rcsb.get_entry_versions("pdb_id:1TCD")
print(index["versions"])

entry = rcsb.get_entry_version("1TCD", "1.4")
print(entry["history"][-1])
print(entry["record"]["pdbx_audit_revision_group"])
print(entry["sha256"])
```

The two calls are independent. The index lists filenames. The second
call checks the entry and its last `Structure model` revision inside
the requested file. The header preserves all native categories,
including the original audit rows. It contains no atom coordinates.

An audit row can outlive its file. For example, the 1TCD 1.4 header
mentions 1.3, but the [archive retains the last minor revision of each
major version](https://mmcif.wwpdb.org/docs/user-guide/resources/entry_revision_history.html).
A missing file (HTTP 404) raises `RecordNotFoundError`. Sabueso never
substitutes another revision. Record the original request with
`RetrievalArchive` for reproducible access. Passing `expected_sha256=`
checks the original gzip bytes. The separate `xml_sha256` fingerprints
the expanded XML.

The {download}`offline example <../../../examples/user_journeys/pdb_history.py>`
reads UniProtKB P52270 versions 119 and 120 alongside the 3Q37 1.3
header. Compare the UniProt lines with the deposited `struct_ref_seq`
rows on their own terms. The records alone cannot establish a change
in atomic coordinates.

### Which PDB revision was recorded by a given date?

Use `rcsb.get_entry_as_of` with a calendar day. Sabueso selects the
last model revision that the PDB records on or before that day. It
then tries to retrieve the corresponding coordinate-free PDBML header.

```python
from sabueso.tools.db import rcsb

result = rcsb.get_entry_as_of("1TCD", "2024-01-01")
print(result["revision"])  # 1.3, released 2023-08-09
print(result["next_revision"])  # 1.4, released 2024-05-22
print(result["file_status"])
if result["entry"] is not None:
    print(result["entry"]["record"]["entry"])
```

For 1TCD, the archive returned HTTP 404 for 1.3. The result still
identifies 1.3, with `file_status="not_found"` and `entry=None`.
For `rcsb.get_entry_as_of("4HHB", "2015-01-01")` we retrieved 1.2
and verified its revision history. Pass `include_entry=False` if
you only need the dates and version. This reads the audit history
and skips the separate request for an earlier file.

By default the audit comes from the highest version in the directory.
To use a specific history, pass `history_revision="1.4"` for 1TCD.
The result names that header and its hashes in `basis["header"]`.
For dates before the first row, `revision` is `None`. For dates after
the final row, `coverage="last_recorded"` means the answer stops at
the last revision this header can document. An older header cannot
rule out subsequent changes.

Use `RetrievalArchive` to repeat a source query offline. For the
separate question of what you had saved locally, use `store.as_of`.

### Comparing PDB reference segments between two days

Which part of a deposited entity did the PDB link to a UniProt accession?
Use `rcsb.compare_annotation` to read the alignment ranges that the
PDB recorded on two days. The accession filters the PDB records.
The comparison makes no UniProt request.

```python
from sabueso.tools.db import rcsb

change = rcsb.compare_annotation(
    "4HHB",
    "reference_segments",
    accession="P69905",
    before="2020-06-16",
    after="2020-06-17",
)
print(change["value_changed"])  # True
for side in ("before", "after"):
    reading = change[side]
    print(reading["revision"], reading["file_status"], reading["status"])
    for segment in reading["value"] or []:
        print(
            segment["pdbx_strand_id"],
            segment["seq_align_beg"],
            segment["seq_align_end"],
            segment["db_align_beg"],
            segment["db_align_end"],
        )
```

| 4HHB revision | Chains | Entity positions | Positions on the P69905 reference |
| --- | --- | --- | --- |
| 1.2 | A and C | 1–141 | 1–141 |
| 2.0 | A and C | 1–141 | 2–142 |

The [PDB alignment rows](https://mmcif.wwpdb.org/dictionaries/mmcif_pdbx_v50.dic/Categories/struct_ref_seq.html)
also retain the author's numbering and any insertion codes. Inspect
`reading["source_assertions"]` for the original reference and alignment
rows, their locations, revision and hashes. A changed alignment alone
cannot establish that atomic coordinates changed.

Use `history_revision="2.0"` to repeat this example against that specific
audit. The {download}`offline example <../../../examples/user_journeys/pdb_history.py>`
uses both archived headers. For 1TCD and P52270 on 2024-01-01 and
2024-05-22, the archive returned only the second header. The result keeps
both revision numbers, the verified 1.4 segments and `value_changed=None`.
An incomplete mapping, an unreported accession or either day outside the
audit also leaves the comparison unknown.

### Which source changed a protein reference?

For everyday work, use the current Card or Deck and save it if you need
to reproduce a result. If a later reading gives different chain ranges,
you can explicitly check the histories of both sources.

```python
from sabueso.tools.history import compare_reference

report = compare_reference("P52270", "3Q37", before="2026-09-01", after="2026-09-02")
for source in ("uniprot", "pdb"):
    result = report[source]
    print(source, result["value_changed"], result["reason"])
```

UniProt changed its chain ranges between entries 119 and 120. The
[3Q37 audit](https://files-versioned.rcsb.org/pdb_versioned/data/entries/q3/pdb_00003q37/)
in revision 1.3 ends on September 13, 2023. With that audit, the PDB
result is `None` with `date_outside_history`. The older header cannot
tell us whether the deposited alignment changed in September 2026.

Inspect each source's `before` and `after` for its own release dates and
statements. Both readings are `None` if that history is missing. The
{download}`offline example <../../../examples/user_journeys/pdb_history.py>`
uses `history_revision="1.3"` to repeat the comparison with that PDB audit.

### Refreshing a saved card

`card.refresh(store=store)` returns the refreshed Card. To keep the existing
capture and change only its optional protein sources, use
[enrich or prune](resolving.md#enrich-and-prune-a-protein-card).

Development `sabueso.refresh_card(card, store=store, **options)` builds a new card
from its anchor and recorded enrichment requests. It saves both original and new
states in the store; reading the original pin continues to return its exact facts
and supporting assertions. Refresh performs acquisition. Loading a saved card
does not.

Saved source options include failed and blocked requests. Explicit overrides can
change them: `oma=None` disables OMA, `gtex=False` disables GTEx, and
`oma={"limit": 20}` supplies a new OMA scope. Source clients can also be provided.
Inspect `refreshed.quality["migration"][-1]["request_restoration"]` for which
requests were restored or overridden, which historical parameters were not
recorded, and which source routes are unsupported and were omitted. Missing old
parameters use current defaults; this is not exact historical request replay.
Conflicting parameters or missing essential article/structure ids require an
explicit override before acquisition. New source responses can change facts and
produce a new pin; the original state is retained.

## What was downloaded

To keep what the sources answered, build inside a retrieval archive:

```python
archive = sabueso.RetrievalArchive("project/retrievals.db")
with archive.recording():
    card, _ = sabueso.resolve("P52270", chembl={}, structures=["1SUX"])
card.quality["retrievals"]["records"]  # every answer: URL, status, time, content hash
archive.get(ref)["content"]  # the response itself, checked against its hash
```

- Nothing is kept unless you ask. The archive is a file of yours, and each distinct
  response is stored once, compressed: building TcTIM with ChEMBL, BindingDB, PubChem
  BioAssay, three structures and Europe PMC kept 1.4 MB of responses in 158 KB.
- A 404 is an answer ("not found") and is kept too.

Each read verifies the request, HTTP status, retained headers, time and
response digest against the retrieval reference. A mismatch raises
`StorageError`, including during reuse or replay. The reference covers
the stored request and answer. The archive keeps the source label separately.

The same archive can rebuild a card offline or reuse recent responses.

```python
with archive.replaying(of=card):  # never asks the network
    same, _ = sabueso.resolve("P52270", chembl={}, structures=["1SUX"])
# same knowledge, and every statement keeps the time its answer was read

from datetime import timedelta

with archive.reusing(timedelta(days=30)):  # answers younger than 30 days are reused
    card, _ = sabueso.resolve("P52270", chembl={}, bindingdb={})
```

- `reusing(max_age)` checks the latest matching response for each request.
  A recent HTTP 404 or 429 remains available for reuse. For HTTP 500, 502,
  503 and 504 the next lookup asks the provider again. The archive retains
  the original error for audit and replay. A connection failure without an
  HTTP response leaves a gap. Use `recording()` when every request needs a
  new response, including during an explicit refresh.
- `replaying(of=card)` answers each request with what that card's build received. A
  request the archive does not hold is not asked: the source shows as `not_queried`
  (`not_in_archive`), never as absent.
- A damaged compressed response raises `StorageError`. Sabueso requires one
  complete stream with no trailing data and checks the original size and
  content hash. A response exceeding a caller's byte limit is reported separately.

- A replay rebuilds knowledge from the retained responses. Its mode and
  build metadata can produce a different pin. Load the original pin from
  the knowledge store for the exact saved state. See the
  [1TCD example](quickstart.md#reuse-responses-when-building-a-deck).
- Each answer is its source's. `archive.sources()` counts them per source, with what the
  source's licence allows with a copy: `keep` and `share`, with conditions such as
  attribution or share-alike. Sources whose terms are per record, or not recorded, are
  `keep: internal`, `share: unknown`: check them before passing a copy on.
- `card.explain([source_assertion_id])` names the answers the statement's source gave
  the build (`retrievals`).

## Local mirrors

Some sources publish their whole data as releases. A mirror installs one on your disk,
so that cards read it instead of asking the source record by record: faster, without
the network, and every card of a project on the same release.

```python
import sabueso.mirrors as mirrors

mirrors.install("bindingdb", mirror_dir="/data/mirrors")  # the latest monthly release
mirrors.status("/data/mirrors", check=True)  # installed releases, size, newer ones
with mirrors.using("/data/mirrors"):
    card, _ = sabueso.resolve("P00533", bindingdb={})  # BindingDB from the mirror
```

- Nothing is downloaded unless you ask, and only where you say (`mirror_dir=` or
  `$SABUESO_MIRROR_DIR`). BindingDB's release is about 600 MB to download and 700 MB
  once indexed. The download is checked against the checksum BindingDB publishes.
- `mirrors.update("bindingdb", policy)`: `"notify"` says whether a newer release exists;
  `"manual"` installs it; `"auto"` installs it and keeps the previous `keep` releases.
  Releases sit side by side; `using(..., releases={"bindingdb": "202609"})` pins one.
- Each card records how it read the source: `access: "mirror"` and the release.
- `using(..., mode="offline")` never asks the network: a source without a mirror, or an
  archived answer, is `not_queried` (`offline`). With a retrieval archive in
  `replaying()`, a whole build can run offline.
- The mirror states the values as BindingDB publishes them (e.g. 112.4 nM, where its
  web service rounds to 112), and a monthly release may differ slightly from the live
  service. Molecules are still identified through UniChem.

## Old Cards

Cards written by older versions are read, or migrated with what they lack reported; see
{doc}`upgrading`.

## What Sabueso stores

- **Cards and decks**, in the knowledge store or in files, where you choose. There are
  no default paths.
- **Curated statements**, in a curation store ({doc}`literature_and_curation`).
- **Not the raw source records.** Each SourceAssertion keeps what was taken from a
  record: the source, its release, the record id, the retrieval date and the asserted
  value. To keep raw records yourself, use the `get_*` functions
  ({doc}`tools/db/sources`), and check each source's terms before redistributing them.

## Recommended Project Layout

```text
project_root/
  data/
    knowledge.db        # KnowledgeStore: cards and decks with their revisions
    curation.jsonl      # CurationStore: curated statements, kept across rebuilds
    raw/                # optional: raw source records you keep yourself
    exports/            # optional: JSON/JSONL/SQLite files to share
```

The developer guide explains the reasons (`devguide/STORAGE_LAYOUT.md`,
`devguide/CACHE_POLICY.md`).

## Tradeoffs

- JSON/JSONL: easiest to inspect and diff.
- SQLite: best for larger collections and query performance.
- Knowledge store: the place to keep cards you will cite, with their history.
