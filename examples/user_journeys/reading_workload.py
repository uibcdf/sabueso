"""Time repeated offline reads. Compare results outside the timed sections."""

import socket
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

import sabueso as sab

from . import egfr_bindingdb, paired_assays, ttr_constructs


def measure(label, run, signature):
    previous = None
    for _ in range(3):
        start = perf_counter()
        result = run()
        seconds = perf_counter() - start
        current = signature(result)
        assert previous is None or current == previous, label
        previous = current
        print(label, round(seconds, 3), flush=True)
    return result


def assays(rows):
    return rows.explain(), [
        (row["measurement"], row["normalized"], row["sources"], row["profile_sources"])
        for row in rows
    ]


def egfr():
    archive = sab.RetrievalArchive(egfr_bindingdb.BASE / "egfr.sqlite")

    def fetch(**options):
        with archive.replaying():
            return egfr_bindingdb.bindingdb.get_affinities("P00533", **options)[
                "record"
            ]

    selected = measure("EGFR one form", lambda: fetch(**egfr_bindingdb.OPTIONS), tuple)
    full = measure("EGFR full target", lambda: fetch(limit=100000), tuple)
    assert (len(selected), len(full)) == (285, 32728)
    assert selected == [
        r
        for r in full
        if str(r["monomerid"]) == "50029668" and r["affinity_type"] == "IC50"
    ]


def tim():
    initial, deck = paired_assays.inputs(Path("temp_data"))
    updated = initial.with_ligand_deck(deck)
    repeated = measure(
        "TIM extend",
        lambda: initial.with_ligand_deck(deck),
        lambda r: (r.snapshot_id(), r.ligand_changes),
    )
    assert repeated.snapshot_id() == updated.snapshot_id()
    # A detached Deck retains its scientific pin but carries no runtime trace.
    detached = updated.ligand_deck
    assert detached.snapshot_id() == deck.snapshot_id()
    assert updated.with_ligand_deck(detached) is updated
    local = initial.with_ligand_deck(detached)
    assert (
        local.answers == updated.answers
        and local.ligand_changes == updated.ligand_changes
    )
    assert updated.acquisitions["ligand_deck"] and not local.acquisitions["ligand_deck"]
    assert local.snapshot_id() != updated.snapshot_id()
    rows = measure(
        "TIM IC50",
        lambda: updated.assays(ligand_ref=paired_assays.FORM, endpoint="IC50"),
        assays,
    )
    assert len(rows) == 5


def ttr(directory):
    reading = ttr_constructs.replay(directory)
    pin = reading.snapshot_id()
    selected = measure(
        "TTR one form",
        lambda: reading.assays(ligand_ref=ttr_constructs.LIGAND, endpoint="Kd"),
        assays,
    )
    full = measure("TTR full reading", reading.assays, assays)
    assert (len(selected), len(full)) == (30, 3052)
    citations = [row["sources"][0] for row in selected[:3]]
    measure(
        "TTR three citations",
        lambda: [reading.source_assertion(c) for c in citations],
        tuple,
    )
    assert pin == reading.snapshot_id()


if __name__ == "__main__":
    with (
        patch.object(socket.socket, "connect", side_effect=AssertionError("network")),
        TemporaryDirectory() as directory,
    ):
        egfr()
        tim()
        ttr(directory)
