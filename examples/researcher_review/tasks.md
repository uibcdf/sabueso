# Three questions for the Sabueso Python review

Use the prepared environment offline. Open a terminal in a separate,
writable folder for your work and run `python -i /path/to/start.py` with
the supplied script's path. In Jupyter, use `%run /path/to/start.py`
in the first cell. The script verifies the files and loads these objects.

| Name | Contents |
| --- | --- |
| `tc` | TcTIM protein Card, UniProt P52270 |
| `human` | Human TIM protein Card, UniProt P60174 |
| `ligands` | Ligand Deck for the TcTIM capture |
| `deposit` | Deck for PDB entry 1TCD |
| `model` | Local path to the original 1TCD coordinates |
| `molsys` | Molecular system read from that file |
| `sab`, `msm` | Sabueso and MolSysMT |

Use the user guide and Python help as you normally would. Leave worked
examples for the discussion. These are bounded public captures. Keep
your notes and outputs in your working folder. The source notice and
manifest accompany the inputs.

## 1. What can we say about BTS and TcTIM?

A colleague wants to report a binding affinity for BTS. What does the
capture say about inhibition, affinity and the binding site? Find the
measurements, their units, the tested forms and the publications behind
them. Check what a search for affinity across the protein turns up.
Explain which values you would put in the colleague's report and why.

## 2. Where are the active residues in 1TCD?

Find the annotated active residues for each protein copy. Give the
reference positions and the group indices you would select in MolSysMT.
Check the selected groups against the molecular system. Try the same
question with just the protein Card and the molecular system, then
with the deposited Deck and original file. What supports each assignment?
Explain any gaps you encounter.

## 3. Compare two proteins and reopen a cited result

Compare TcTIM with human TIM. Find one shared annotation and a difference.
What can you say about residue correspondence from those observations?
Save the two Card states and the references for a result you would cite.
Start a fresh Python session and recover that result and its supporting
source statement from your saved references. Record how you checked
that you recovered the intended state.

## Notes for each question

Record what you tried, your conclusion and the source you used. Include
the first place you got stuck, the help you sought and what changed after
that help. An unfinished task is useful feedback. Note any previous
exposure to these examples and any parts of Sabueso you already know.
