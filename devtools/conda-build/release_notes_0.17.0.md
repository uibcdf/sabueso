# Sabueso 0.17.0

This development milestone improves how researchers follow and compare
captured knowledge in the Card and Deck Explorer.

- From a retained publication, open its linked original assay in the same
  reading. Back restores the article, focus, scroll and disclosure state.
  The public BTS walkthrough connects PubMed `35189560` with ChEMBL assay
  `CHEMBL5138431` and returns to the exact filtered Deck occurrence.
- Open a retained source assertion, save the workspace with it open and
  reopen the same reading and return path. The restored workspace keeps the
  selected Card and Deck occurrence.
- Choose two exact captured protein Cards from the current Deck selection.
  The existing `card_knowledge_diff@2` rule shows each capture's original
  typed values, units and source assertions. The public TcTIM/HsTIM example
  compares molecular weights of 27329 and 26669 dalton. Return to Deck
  restores the original filter, order and page.
- With the verified MolSysSketcher profiles, Qt can announce selections and
  clears in the molecular and interaction inspectors. The browser fallback
  remains available. The development checkout delivered six matching Qt,
  AT-SPI and Orca announcements on Nauta with Qt WebEngine 6.11.2.
  [Connected-display evidence](https://git.uibcdf.org/MolI/molsyssketcher/src/commit/a01fd4a054eb996e710559b511c255bfbbf9b28c/devguide/evidence/sabueso_linked_inspector_orca_20261203.json)

## Data and delivery

The Card schema is `0.3.14`. The comparison uses the existing captured
Card, Deck and portable workspace formats. [Card schema](../../devguide/SCHEMA.md)

The intended delivery is an internal Forgejo source tag qualified locally
on Linux x86-64 with Python 3.14. GitHub, public Conda delivery and automated
CI are paused. The independent researcher review and qualification of the
supported molecular companion delivery remain tracked separately.
[Explorer milestone](https://git.uibcdf.org/MolI/sabueso/issues/153) ·
[Molecular companion](https://git.uibcdf.org/MolI/sabueso/issues/149) ·
[Accessibility](https://git.uibcdf.org/MolI/sabueso/issues/152)
