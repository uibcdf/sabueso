# Three protein questions for an independent reader

Use the Python or Jupyter development environment from the Sabueso
checkout. Work offline. Use the public inputs below and the ordinary
user guide. Keep your notes and any saved readings in a writable
directory. Leave the worked examples for the discussion.

## 1. TcTIM and a reported site

The supplied protein Card and ligand Deck contain an affinity and a
ligand observed in a protein structure. What does a query for affinities
with linked sites return? Find the measurement and its publication.
Explain the scope of the search. Which residues belong to the reported
BTS site and which protein copies can you locate them on?

## 2. Two TIMs

Compare the annotated active positions of TcTIM and human TIM. A
colleague asks whether E105D has an effect on activity. What did the
source report about activity, dimerization and temperature? Save a
comparison and recover the complete original statement in a new session.

## 3. Tafamidis

Which measurements describe a peptide complex? Which variant labels
need checking? Recover one value, its exact tested form and the
publication. Explain which observations lack descriptions and how you
would check a claimed site assignment.

## Inputs

Load the [verified review kit](tasks.md) using its supplied start.py.
The original data are in
`local_data/validation/python-review-2026-12-30`.
For the third question use the [shared archive](../../devguide/TTR_LIGANDS_20261229.md)
and a temporary working copy.

```python
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

import sabueso as sab

work = TemporaryDirectory()
path = Path(work.name) / "ttr.sqlite"
copyfile("local_data/sources/ttr-ligands-2026-12-29/ttr.sqlite", path)
with sab.RetrievalArchive(path).replaying():
    ttr = sab.get_card("P02766", ligand_sites=True, chembl={}, bindingdb={})
    tafamidis = sab.ligand_deck(
        ttr, ligand_refs="bindingdb:50197883", structure_ligands=None
    )
```

Record the question, the selected inputs, the result, its source and
any missing support. Note the first point at which you needed help.
