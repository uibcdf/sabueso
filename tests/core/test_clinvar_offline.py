"""ClinVar: variants of a human gene and their classification (#83).

Fixture: 21 of the 249 ClinVar variation summaries of TPI1 (GeneID 7167), build
Build260924-0125.1: canonical-transcript missense, nonsense and frameshift changes,
intronic and UTR changes, a copy-number variant, and conflicting classifications.
"""

import collections

import pytest

import sabueso
from sabueso._private.smonitor.warnings import EnrichmentTruncatedWarning
from sabueso.core.card import Card
from sabueso.mappings._hgvs import place
from sabueso.resolver import EntityResolver, FixtureUniProtClient
from sabueso.tools.db.clinvar import FixtureClinVarClient

FIELD = "annotations.clinical_variants"


@pytest.fixture(scope="module")
def card():
    resolver = EntityResolver(FixtureUniProtClient("temp_data"))
    with pytest.warns(EnrichmentTruncatedWarning):  # 21 saved records of 249
        card, _ = sabueso.resolve(
            "P60174",
            resolver=resolver,
            clinvar={},
            clinvar_client=FixtureClinVarClient("temp_data"),
        )
    return card


def _by_accession(card):
    return {v["accession"]: v for v in card.get(FIELD)["value"]}


def test_classifications_are_kept_as_clinvar_states_them(card):
    variants = _by_accession(card)
    e105d = variants["VCV000012468"]
    assert e105d["classification"] == "Pathogenic/Likely pathogenic"
    assert e105d["review_status"] == (
        "criteria provided, multiple submitters, no conflicts"
    )
    assert "Triosephosphate isomerase deficiency" in {
        c["name"] for c in e105d["conditions"]
    }
    # A disagreement among submitters is ClinVar's own statement, never resolved.
    assert variants["VCV001685182"]["classification"] == (
        "Conflicting classifications of pathogenicity"
    )


def test_a_variant_is_placed_only_through_the_canonical_transcript(card):
    variants = _by_accession(card)
    e105d = variants["VCV000012468"]
    # ClinVar's protein_change lists every isoform ("E142D, E105D, E23D"); the title's
    # transcript, which UniProt states for the canonical isoform, places it.
    assert (e105d["transcript"], e105d["numbering"]) == ("NM_000365.6", "uniprot")
    assert e105d["location"] == {"start": 105, "end": 105}
    assert e105d["substitution"] == {"original": "E", "change": "D"}
    assert variants["VCV000012473"]["substitution"]["change"] == "*"  # p.Glu146Ter
    counts = collections.Counter(
        v.get("not_placed", "placed") for v in variants.values()
    )
    assert counts == {"placed": 15, "no_protein_change": 6}
    # The placed positions include the natural variants UniProt states.
    natural = {
        i["location"]["sequence"]["start"]
        for i in card.get("features_positional.natural_variant")["value"]
    }
    placed = {v["location"]["start"] for v in variants.values() if "location" in v}
    assert {42, 105, 171, 241} <= placed & natural


@pytest.mark.parametrize(
    "hgvs_p, transcript, reason",
    [
        (None, "NM_000365.6", "no_protein_change"),
        ("p.Lys105Asp", "NM_000365.6", "residue_mismatch"),  # E at 105, not K
        ("p.Glu999Asp", "NM_000365.6", "residue_mismatch"),  # past the sequence
        ("p.Ter250Cysext*55", "NM_000365.6", "stop_codon"),  # one past 249 residues
        ("p.AspGly4_?9", "NM_000365.6", "unparsed_protein_change"),
        ("p.Glu105Asp", "NM_999999.1", "transcript_not_canonical"),
    ],
)
def test_what_cannot_be_placed_says_why(card, hgvs_p, transcript, reason):
    sequence = card.get("sequence.primary")["value"]
    assert place(hgvs_p, transcript, ["NM_000365.6"], sequence) == {
        "not_placed": reason
    }


def test_clinvar_does_not_cover_a_parasite_protein():
    resolver = EntityResolver(FixtureUniProtClient("temp_data"))
    card, _ = sabueso.resolve(
        "P52270",
        resolver=resolver,
        clinvar={},
        clinvar_client=FixtureClinVarClient("temp_data"),
    )
    states = {
        (r["area"], r["source"]): r["state"] for r in card.knowledge_state()["rows"]
    }
    assert states[(FIELD, "ClinVar")] == "not_queried"


def test_uniprots_isoform_edits_give_a_position_map():
    import json
    from pathlib import Path

    from sabueso.mappings._hgvs import isoform_map, transcript_context

    # A deletion of canonical 1-82 (isoform 3 of P60174) and a replacement of Met1 by
    # 38 residues (isoform 2).
    assert isoform_map(249, [(1, 82, "")])[23] == 105
    extended = isoform_map(249, [(1, 1, "M" * 38)])
    assert (extended.get(38), extended[142]) == (None, 105)
    context = transcript_context(json.loads(Path("temp_data/P60174.json").read_text()))
    assert context["canonical"] == {"NM_000365.6", "ENST00000396705"}
    assert context["isoform_of"]["NM_001159287.1"] == "P60174-3"
    # ClinVar's "E142D, E105D, E23D": one change, three numberings, one position.
    sequence = context["sequence"]
    for transcript, stated in (("NM_001159287.1", 142), ("NM_001258026.2", 23)):
        placed = place(
            f"p.Glu{stated}Asp",
            transcript,
            context["canonical"],
            sequence,
            context["isoform_of"],
            context["maps"],
        )
        assert placed["location"] == {"start": 105, "end": 105}


def _coverage(card):
    (row,) = card.explain_knowledge_state(FIELD, "ClinVar")["rows"]
    assert row["row"] in card.knowledge_state()["rows"]
    return row


def test_selected_cut_survives_storage_and_keeps_all_21_originals(card, tmp_path):
    before = card.to_dict()
    result = _coverage(card)
    assert result["row"]["state"] == "partial"
    assert result["row"]["count"] == 21
    assert result["row"]["basis"] == {"truncated_for": ["uniprot:P60174"]}
    assert len(result["source_assertions"]) == 21
    for record in result["source_assertions"]:
        assert record["source_metadata"] == {
            "truncated": True,
            "count": 21,
            "total_count": 249,
        }
    store = sabueso.KnowledgeStore(tmp_path / "clinvar.sqlite")
    reopened = store.load(store.save(card))
    assert _coverage(reopened) == result
    assert reopened.get(FIELD) == card.get(FIELD)
    assert card.to_dict() == before


def test_cut_is_local_to_the_selected_capture_and_preserves_conflicts(card):
    legacy = card._detached_copy()
    for key in legacy.get(FIELD)["source_assertion_ids"]:
        legacy.source_assertion_store.get(key).pop("source_metadata")
    assert _coverage(legacy)["row"]["state"] == "known"
    assert legacy.get(FIELD) == card.get(FIELD)
    assert legacy.pinned_ref() != card.pinned_ref()
    (delta,) = card.compare_knowledge(legacy)["knowledge_states"]
    assert delta["self"][0]["state"] == "partial"
    assert delta["other"][0]["state"] == "known"
    disputed = card._detached_copy()
    disputed.quality.setdefault("conflicts", []).append({"field": FIELD})
    row = _coverage(disputed)["row"]
    assert row["state"] == "conflicting"
    assert row["basis"]["truncated_for"] == ["uniprot:P60174"]


def test_complete_list_ignores_unrelated_request_cuts():
    class Complete(FixtureClinVarClient):
        def variants(self, genes, limit):
            reply = super().variants(genes, limit)
            return dict(reply, truncated=False, total_count=len(reply["record"]))

    c = sabueso.get_card(
        "P60174",
        resolver=EntityResolver(FixtureUniProtClient("temp_data")),
        clinvar={},
        clinvar_client=Complete("temp_data"),
    )
    c.quality["enrichments"].append(
        {
            "source": "ClinVar",
            "status": "added",
            "data": "other",
            "identifier": "other",
            "truncated": True,
        }
    )
    assert _coverage(c)["row"]["state"] == "known"


def test_selected_cut_saved_coverage_and_comparison(tmp_path, card, monkeypatch):
    # A compact capture uses one real assertion. Keep its original list limit.
    key = card.get(FIELD)["source_assertion_ids"][0]
    sample = Card(meta={"card_id": card.id, "entity_type": "protein"})
    sample.source_assertion_store.add(card.source_assertion_store.get(key).copy())
    sample.set(FIELD, [card.get(FIELD)["value"][0]], [key])
    previous = sample._detached_copy()
    previous.source_assertion_store.get(key).pop("source_metadata")
    coverage = sample.explore().view("coverage")
    explorer = sample.explore(related_cards=[previous])
    comparison = explorer.view(
        "comparative_context",
        options={"mode": "knowledge", "other_ref": explorer.context["inputs"][1]},
    )
    assert (
        comparison.native_payload["knowledge_states"][0]["self"][0]["state"]
        == "partial"
    )
    for name, view in (("coverage", coverage), ("comparison", comparison)):
        path = tmp_path / (name + ".json")
        view.save(path)
        with monkeypatch.context() as guard:

            def blocked(*args, **kwargs):
                pytest.fail("Reopening must use only frozen expectations")

            guard.setattr("sabueso.core.knowledge_state.knowledge_state", blocked)
            guard.setattr("sabueso.enrichers.knowledge_areas", blocked)
            assert sabueso.read_exploration(path).native_payload == view.native_payload
