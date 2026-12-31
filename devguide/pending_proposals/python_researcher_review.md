# Independent Python review of three TIM questions

The [participant sheet](../../examples/researcher_review/tasks.md) is for
a researcher with basic Python and molecular science experience. Keep this
guide for the observer until the discussion. Record prior exposure to
Sabueso and these examples. The review belongs to
[Sabueso #23](https://git.uibcdf.org/MolI/sabueso/issues/23).
The [Explorer session](interactive_researcher_review_0160.md) has its
own tasks under [#153](https://git.uibcdf.org/MolI/sabueso/issues/153).

## Before the session

The [three ligand questions](../../examples/researcher_review/ligand_questions.md)
provide an additional task sheet for TcTIM, human TIM and transthyretin.
Use the same verified kit and the separate TTR archive. Leave the worked
[notebook](../../examples/user_journeys/research_questions.ipynb) for the
discussion. For the tafamidis question, check whether the reader finds
the two complex descriptions and three variant discrepancies, distinguishes
missing descriptions from a negative result and recovers an exact citation.
Record these observations separately from the original session.

Use the editable checkout and MolSysMT in the prepared environment.
Check the actual imports and revisions. The distribution version can
reflect an earlier editable installation. Use the recorded source commit
for the Sabueso inputs. From the checkout root, choose an empty output
directory or use the [shared copy](../README.md#shared-development-data).

```bash
python -m examples.researcher_review.prepare_python --output /path/to/inputs
```

In the input directory run `sha256sum -c SHA256SUMS` and inspect
`manifest.json`. The preparation reads public fixtures with socket
access blocked. The loader checks hashes and Card and Deck identities.
Give the participant the input directory, a separate writable working
directory, the ordinary user guide and an offline Python session.
Check the loader once from the working directory. Let the reader
choose Python or Jupyter. Ask them to use their own route and describe
their reasoning. Record assistance at the point it occurs. Keep any
participant notes in the authorized session storage.

## Observer checks after the first attempt

Accept any route that supports the conclusion. Use these examples to
check the actual input states and recover the original sources.

### BTS and TcTIM

```python
bts = tc.ligand_profile_table(ligand_deck=ligands, ligand_ref="pdb.ligand:BTS")
affinity = tc.ligand_profile_table(ligand_deck=ligands, endpoint="affinity")
sites = tc.site_table(ligand_ref="pdb.ligand:BTS")
```

- The two IC50 rows give 33 µM each and cite PMID 35189560. ChEMBL
  CHEMBL1161789 declares inhibition. BindingDB 50597989 supplies
  a measurement with no action label. The shared citation alone
  leaves the independence of the measurements unresolved.
- The protein-wide Kd of 10.4 µM belongs to CHEMBL567076, PMID
  19733070. The BTS capture supplies no Kd or Ki. Check whether the
  reader limits this conclusion to the supplied records.
- The 1SUX instance links BTS to R71, F75 and Y102. The site evidence
  establishes a ligand association. A causal effect of that site
  would require separate support. The [source audit](../GLOBAL_AUDIT_20261229.md)
  gives the wider context.

### Active residues in 1TCD

```python
scope = dict(site="active", molecular_system=molsys)
alone = tc.proteins.site_table(**scope)
points = deposit.proteins.site_table(**scope, coordinate_source=model).placements()
groups = [p["group_index"] for p in points if p["status"] == "placed"]
print(msm.get(molsys, element="group", selection=groups, group_name=True))
```

The standalone Card yields sequence candidates for both copies.
Inspect `alone.explain()["inputs"]` for the reason placement is
unavailable. The reopened Deck needs the original file for the
coordinate check. Check the reference, construct and local axes.

| Chain | UniProt | Construct | MolSysMT group |
| --- | --- | ---: | ---: |
| A | H96 | 94 | 92 |
| A | E168 | 166 | 164 |
| B | H96 | 94 | 341 |
| B | E168 | 166 | 413 |

The group names are HIS and GLU on both copies. Check whether the
reader can explain why the two copies share annotations and have
different local indices.

### Compare and reopen

The two Cards annotate H96 as an electrophile. The proton acceptor
is E168 in TcTIM and E166 in human TIM. These are separate UniProt
axes. A residue correspondence needs a justified map. Other supported
comparisons, including the 251 and 249 residue sequence lengths, work
as well. One way to save a sequence citation is shown below.

```python
from pathlib import Path
import sabueso as sab

store = sab.KnowledgeStore("reading.sqlite")
pins = [store.save(card) for card in (tc, human)]
answer = tc.get(canonical_sequence=True, output="both")
source = answer.sources[0]
ref = f"{source.capture_ref}#{source.assertion_id}"
Path("references.txt").write_text("\n".join([*pins, ref]))
```

In a fresh interpreter in the same working directory, recover the
exact states and the supporting assertion.

```python
from pathlib import Path
import sabueso as sab

first, second, ref = Path("references.txt").read_text().splitlines()
store = sab.KnowledgeStore("reading.sqlite")
a, b = store.load(first), store.load(second)
assert [a.pinned_ref(), b.pinned_ref()] == [first, second]
answer = a.get(canonical_sequence=True, output="both")
statement = store.source_assertion(ref)
assert statement["asserted_value"] == answer.value
print(statement["source"], statement["field_path"])
```

## Record the session

For each task record the first route, the conclusion and its citation,
the first obstacle, the intervention and the outcome. Use independent,
assisted or unfinished for completion. Record scientific interpretation
separately. Describe the observed consequence of any mistake and the
smallest change that might have helped. Recheck that change on the
same task with a fresh reader. A successful software rehearsal leaves
independent acceptance pending.
