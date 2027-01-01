"""Follow active sites from the source sequence to 1TCD copies and back offline."""

import socket
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import molsysmt as msm

import sabueso as sab
from sabueso.resolver import EntityResolver
from sabueso.tools.db import pdbe_kb, rcsb, uniprot


def inputs(fixtures):
    native = fixtures / "rcsb_structural_context"
    protein_client = uniprot.FixtureUniProtClient(fixtures)
    sites = pdbe_kb.FixturePDBeKBClient(fixtures)
    panel = sab.get_deck(
        "1TCD",
        rcsb_client=rcsb.FixtureRCSBClient(native),
        uniprot_client=protein_client,
    )
    panel = panel.enrich(
        card_type="protein", interfaces=True, ligand_sites=True, pdbe_kb_client=sites
    )
    human = sab.get_card(
        "P60174",
        resolver=EntityResolver(protein_client),
        ligand_sites=True,
        pdbe_kb_client=sites,
    )
    return panel, human, native / "coordinates/1tcd.bcif.gz"


def locate(panel, path):
    model = msm.convert(str(path))
    bound = panel.query(molecular_system=model, coordinate_source=path)
    active = bound.proteins.at_positions("active")
    print(active)
    indices = active.group_indices()
    assert indices == [92, 164, 341, 413]
    names, copies = msm.get(
        model, element="group", selection=indices, group_name=True, molecule_index=True
    )
    assert names == ["HIS", "GLU", "HIS", "GLU"] and copies == [0, 0, 1, 1]
    inverse = bound.proteins.at_groups(indices)
    for row, original in zip(active, inverse, strict=True):
        assert (row["reference_position"], row["protein_ref"]) == (
            original["reference_position"],
            original["protein_ref"],
        )

    # The ligand observation belongs to 1SUX. Its reference residues also occur in 1TCD.
    for row in bound.proteins.at_positions(71):
        (bts,) = [
            obs
            for obs in row["observations"]
            if obs["property"] == "reported_sites"
            and obs["value"]["site_ligand_ref"] == "pdb.ligand:BTS"
        ]
        print(
            "BTS reported in",
            bts["value"]["structures"],
            "1TCD group",
            row["group_index"],
        )
        assert bts["value"]["structures"] == ["pdb:1SUX"]
    return sab.KnowledgeQuery("P52270", aspects=["identity"]).capture(
        deck=panel,
        molecular_system=model,
        coordinate_source=path,
        group_indices=indices,
        canonical_sequence=True,
        reported_sites=True,
        interfaces=True,
    )


def compare(tc, human):
    question = sab.KnowledgeQuery("P52270", "P60174", aspects=["sequence_features"])
    # These are caller-selected pairs for inspection, without an alignment claim.
    return question.capture(
        tc,
        human,
        residue_map={96: 96, 168: 166},
        canonical_sequence=True,
        reported_sites=True,
        site_mutations=True,
        enzyme_activity=True,
        interfaces=True,
    )


def inspect(store, local_pin, pair_pin):
    local = store.load_reading(local_pin)
    saved = local.at_positions("active")
    assert saved.group_indices() == [92, 341, 164, 413]  # grouped by requested position
    for row in saved:
        for pointer in row["captured_groups"]:
            original = local.groups[pointer["item_index"]]
            assert original["reference_position"] == row["reference_position"]
    pair = store.load_reading(pair_pin)
    print(pair.paired_positions())
    (point,) = pair.at_positions(105, role="comparator")
    (change,) = [
        item for item in point["observations"] if item["property"] == "site_mutations"
    ]
    original = change["value"]
    source = next(
        c
        for c in change["sources"]
        if c.assertion_id in original["source_assertion_ids"]
    )
    statement = pair.source_assertion(source)
    assert (
        statement["asserted_value"]["description"]
        == original["annotation"]["description"]
    )
    print(
        point["reference"],
        point["residue"],
        point["reference_position"],
        original["kind"],
    )
    print(statement["asserted_value"]["description"])
    print(source.name, source.record_id, source.assertion_id)


if __name__ == "__main__":
    with (
        TemporaryDirectory() as folder,
        patch.object(socket.socket, "connect", side_effect=AssertionError("network")),
    ):
        panel, human, path = inputs(Path("temp_data"))
        database = Path(folder) / "positions.sqlite"
        store = sab.KnowledgeStore(database)
        local_pin = locate(panel, path).save(store, "local")
        pair_pin = compare(panel.cards[0], human).save(store, "comparison")
        inspect(sab.KnowledgeStore(database), local_pin, pair_pin)
