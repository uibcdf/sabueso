"""Ask about the two protein copies in 1TCD and reopen their source locally."""

from pathlib import Path
from tempfile import TemporaryDirectory

import sabueso as sab
from sabueso.tools.db import rcsb, uniprot


def walkthrough(fixtures, directory):
    # Supply local clients to both reads. No network or sequence submission.
    clients = {
        "rcsb_client": rcsb.FixtureRCSBClient(fixtures / "rcsb_structural_context"),
        "uniprot_client": uniprot.FixtureUniProtClient(fixtures),
    }
    indices, copies = sab.get(
        "pdb_id:1TCD",
        selection='molecule_type == "protein"',
        return_indices=True,
        canonical_sequence=True,
        output="both",
        **clients,
    )
    deck = sab.get_deck("pdb_id:1TCD", **clients)
    (protein,) = deck.proteins.canonical_sequence(output="both")
    entry = deck.tile()
    assert indices == [0, 1]
    assert all(copy.value == protein.value for copy in copies)
    print(indices, protein.sources[0].record_id, len(protein.value))

    store = sab.KnowledgeStore(directory / "knowledge.sqlite")
    pin = store.save_deck(deck, "deposit")
    reopened = store.load_deck(pin)
    assert reopened.proteins.canonical_sequence(output="both") == [protein]
    assert reopened.tile().pinned_ref() == entry.pinned_ref()
    print(reopened.tile().get(experimental_methods=True))
    return reopened


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        walkthrough(Path("temp_data"), Path(folder))
