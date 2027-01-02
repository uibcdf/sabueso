"""Check selective acquisition and local BindingDB replay using the shared inputs."""

import sys
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path
from resource import RUSAGE_SELF, getrusage
from time import perf_counter

import sabueso as sab
from sabueso import mirrors
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db import bindingdb, unichem
from sabueso.tools.db.bindingdb_mirror import MirrorBindingDBClient

if __package__ is None:
    # The documented script invocation starts with only this folder on sys.path.
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from devtools.verify_shared_data import shared_data_root

BASE = shared_data_root() / "sources/bindingdb-egfr-2026-12-31"
OPTIONS = {"ligand_ref": "bindingdb:50029668", "endpoint": "IC50"}


def measurement(row):
    """Compare source numbers at their stated precision without guessing a match."""
    value = row["affinity"].strip()
    try:
        value = Decimal(value)
    except InvalidOperation:
        pass
    return str(row["monomerid"]), row["affinity_type"], value, str(row["pmid"] or "")


def compare(archive, client):
    with archive.replaying():
        complete = bindingdb.get_affinities("P00533", limit=100000)
        result = bindingdb.get_affinities("P00533", **OPTIONS)
        expected = [
            row
            for row in complete["record"]
            if str(row["monomerid"]) == "50029668" and row["affinity_type"] == "IC50"
        ]
        assert not complete["truncated"] and result["record"] == expected
        assert result["matched_count"] == 285 and not result["selection_truncated"]
        assert result["total_count"] == 32728
        local = bindingdb.get_affinities("P00533", client=client, **OPTIONS)
        assert Counter(map(measurement, expected)) == Counter(
            map(measurement, local["record"])
        )
        print(
            "Matched rows",
            len(expected),
            "DOIs supplied",
            sum(bool(r["doi"]) for r in expected),
            sum(bool(r["doi"]) for r in local["record"]),
        )
        selected = sab.get_card("P00533", bindingdb=OPTIONS)
        rows = selected.ligand_table(endpoint="IC50")
        # Repeated, identical native rows share assertion and relationship IDs.
        assert len(rows) == len({r["activity_assertion_id"] for r in rows}) == 270
        assert all(row["molecule_ref"] == OPTIONS["ligand_ref"] for row in rows)
        for row in rows:
            original = selected.source_assertion_store.get(row["activity_assertion_id"])
            assert original["asserted_value"]["record"] in expected
        print("Card relationships", len(rows), "native rows", len(expected))
        print("Selection", selected.quality["enrichments"][-1])
        print("Full target", len(complete["record"]), "mirror", local["total_count"])
        stored = bindingdb.get_affinities("P00533", client=client, limit=100000)
        left = Counter(map(measurement, complete["record"]))
        right = Counter(map(measurement, stored["record"]))
        print(
            "Common observations",
            sum((left & right).values()),
            "REST only",
            sum((left - right).values()),
            "mirror only",
            sum((right - left).values()),
        )
        print(
            "No network attempts",
            all(
                not r["network_attempts"] for r in selected.acquisition_trace["records"]
            ),
        )
        return selected


def tim(mirror_dir):
    fixtures = Path("temp_data")
    identity = unichem.FixtureUniChemClient(fixtures)
    with mirrors.using(mirror_dir, mode="offline", releases={"bindingdb": "202612"}):
        card = sab.get_card(
            "P52270",
            resolver=EntityResolver(FixtureUniProtClient(fixtures)),
            bindingdb={},
            unichem_client=identity,
        )
        source = card.quality["enrichments"][-1]
        assert source["access"] == "mirror" and source["version"] == "202612"
        assert source["count"] == 17
        refs = sorted({r["object_ref"] for r in card.relationships("has_bioactivity")})
        deck = sab.ligand_deck(
            card, ligand_refs=refs, structure_ligands=None, unichem_client=identity
        )
        print("TcTIM", source["count"], "rows", len(deck.cards), "molecular Cards")
        assert deck.cards
        assert not any(r["network_attempts"] for r in card.acquisition_trace["records"])
        assert not any(r["network_attempts"] for r in deck.acquisition_trace["records"])
        return card, deck


def focused(archive):
    start = perf_counter()
    with archive.replaying():
        card = sab.get_card("P00533", bindingdb=OPTIONS)
    records = card.acquisition_trace["records"]
    print(
        "Seconds",
        round(perf_counter() - start, 2),
        "peak KiB",
        getrusage(RUSAGE_SELF).ru_maxrss,
    )
    print(
        "Requests", [(r["source"], r["access"], r["network_attempts"]) for r in records]
    )
    assert all(not r["network_attempts"] for r in records)
    return card


if __name__ == "__main__":
    archive = sab.RetrievalArchive(BASE / "egfr.sqlite")
    mirror = BASE / "mirrors"
    selected = focused(archive)
    assert (
        selected.pinned_ref()
        == compare(
            archive, MirrorBindingDBClient(mirror / "bindingdb/202612")
        ).pinned_ref()
    )
    tim(mirror)
