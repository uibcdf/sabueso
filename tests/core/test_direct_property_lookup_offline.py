import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

import sabueso as sab
from sabueso import mirrors
from sabueso.core.errors import ArgumentError, NotArchivedError, OfflineError
from sabueso.tools.db import bigsoldb, pubchem, rcsb, uniparc, uniprot
from sabueso.tools.db._http import Answer

DATA = Path("temp_data")
ARCHIVE = DATA / "rcsb_structural_context"
CAFFEINE = "smiles:Cn1c(=O)c2c(ncn2C)n(C)c1=O"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Direct lookup attempted a network connection.")

    monkeypatch.setattr("socket.socket.connect", forbidden)


def test_deposit_keeps_copy_order_and_shares_one_entry():
    msm = pytest.importorskip("molsysmt")

    class Model(rcsb.FixtureRCSBClient):
        models = 0

        def fetch_coordinate_reference(self, pdb_id):
            self.models += 1
            return super().fetch_coordinate_reference(pdb_id)

    class Entries(uniprot.FixtureUniProtClient):
        requests = []

        def fetch_entry(self, accession):
            self.requests.append(accession)
            return super().fetch_entry(accession)

    model, entries = Model(ARCHIVE), Entries(DATA)
    for i, pdb in enumerate(("1TCD", "pdb_id:1TCD", "pdb:1TCD", "pdbid:1TCD"), 1):
        indices, columns = sab.get(
            pdb,
            selection=[1, 0, 1],
            canonical_sequences=True,
            uniprot_accession=True,
            output="both",
            return_indices=True,
            uniprot_client=entries,
            rcsb_client=model,
        )
        assert indices == [1, 0, 1]
        assert {len(a.value) for a in columns["canonical_sequence"]} == {251}
        assert {a.value for a in columns["uniprot_accession"]} == {"P52270"}
        assert [a.sources[0].name for a in columns["uniprot_accession"]] == [
            "RCSB PDB"
        ] * 3
        assert model.models == i and entries.requests == ["P52270"] * i
    original = msm.convert(
        str(ARCHIVE / "coordinates/1tcd.bcif.gz"), get_missing_bonds=False
    )
    indices, accessions = sab.get(
        "1TCD",
        selection='molecule_type == "protein"',
        uniprot_accession=True,
        return_indices=True,
        rcsb_client=model,
        uniprot_client=entries,
    )
    assert indices == list(
        msm.select(original, element="molecule", selection='molecule_type == "protein"')
    )
    assert accessions == ["P52270", "P52270"] and entries.requests == ["P52270"] * 4
    assert sab.get("1TCD", selection=[], uniprot_accession=True) == []


def test_deposit_reference_survives_failed_sequence_and_honours_access_policy(tmp_path):
    pytest.importorskip("molsysmt")
    answers = sab.get(
        "1TCD",
        selection=[0],
        canonical_sequence=True,
        uniprot_accession=True,
        output="both",
        rcsb_client=rcsb.FixtureRCSBClient(ARCHIVE),
        uniprot_client=uniprot.FixtureUniProtClient(DATA, failing={"P52270"}),
    )
    assert answers["canonical_sequence"][0].status == "unavailable"
    accession = answers["uniprot_accession"][0]
    assert accession.value == "P52270"
    assert (
        accession.binding["assignment_assertion"]["id"]
        == accession.sources[0].assertion_id
    )
    with mirrors.using(tmp_path, mode="offline"), pytest.raises(OfflineError):
        sab.get("1TCD", uniprot_accession=True)
    with (
        sab.RetrievalArchive(tmp_path / "retrievals.sqlite").replaying(),
        pytest.raises(NotArchivedError),
    ):
        sab.get("1TCD", uniprot_accession=True)

    class ReplayModel(rcsb.FixtureRCSBClient):
        def fetch_model(self, pdb_id):
            return rcsb.OnlineRCSBClient().fetch_model(pdb_id)

    archive = sab.RetrievalArchive(tmp_path / "recorded.sqlite")
    archive.record(
        "GET",
        "https://models.rcsb.org/1tcd.bcif.gz",
        None,
        200,
        {"Content-Type": "application/gzip"},
        (ARCHIVE / "coordinates/1tcd.bcif.gz").read_bytes(),
        source="RCSB PDB",
    )
    with archive.replaying(), mirrors.using(tmp_path, mode="offline"):
        assert sab.get(
            "1TCD",
            selection=[1],
            uniprot_accession=True,
            rcsb_client=ReplayModel(ARCHIVE),
        ) == ["P52270"]


def test_native_mixed_copies_without_deposit_assignment():
    msm = pytest.importorskip("molsysmt")
    model = msm.convert(
        str(ARCHIVE / "coordinates/1tcd.bcif.gz"), get_missing_bonds=False
    )
    a, b, water = [
        msm.extract(model, selection=f"molecule_index == {i}") for i in range(3)
    ]
    system = msm.merge([a, b, water, a, b, a, b], keep_ids=False)
    entities = msm.get(system, element="molecule", entity_index=True)
    assignments = {
        entity: {
            "identifier": f"uniprot:{accession}",
            "source": "fixture",
            "record": "assignments",
            "locator": str(entity),
        }
        for entity, accession in zip(
            entities,
            ["P52270", "P60174", None, "P52270", "P60174", "P52270", "P60174"],
            strict=True,
        )
        if accession is not None
    }
    assert sab.get(
        system,
        uniprot_accession=True,
        entity_assignments=assignments,
        uniprot_client=uniprot.FixtureUniProtClient(DATA),
    ) == ["P52270", "P60174", None, "P52270", "P60174", "P52270", "P60174"]
    (answer,) = sab.get(
        model,
        selection=[0],
        canonical_sequence=True,
        output="both",
        coordinate_source=ARCHIVE / "coordinates/1tcd.bcif.gz",
        rcsb_client=rcsb.FixtureRCSBClient(ARCHIVE),
        uniprot_client=uniprot.FixtureUniProtClient(DATA),
    )
    assert (
        len(answer.value) == 251 and answer.binding["coordinate"]["entry"] == "pdb:1TCD"
    )
    (answer,) = sab.get(
        model,
        selection=[0],
        uniprot_accession=True,
        output="both",
        uniparc_client=uniparc.FixtureUniParcClient(),
    )
    assert answer.value is None and not answer.sources


def test_uniprot_clues_require_declared_name_and_complete_coverage(monkeypatch):
    capture = DATA / "uniprot_search/tctim_exact_20261208.json"
    expected = (
        '(protein_name:"Triosephosphate isomerase, glycosomal") AND (organism_id:5693)'
    )
    total = 1

    def frozen(url, **kwargs):
        assert parse_qs(urlsplit(url).query)["query"] == [expected]
        return Answer(
            capture.read_bytes(),
            200,
            {
                "X-UniProt-Release": "2026_04",
                "X-Total-Results": str(total),
            },
            "2026-12-08T20:13:28Z",
        )

    monkeypatch.setattr(uniprot, "urlopen", frozen)
    hints = {"name": "Triosephosphate isomerase, glycosomal", "taxon_id": 5693}
    result = sab.get(hints=hints, uniprot_accession=True, taxon_id=True, output="both")
    assert result["uniprot_accession"].value == "P52270"
    assert result["taxon_id"].value == 5693
    total = 2
    answer = sab.get(hints=hints, uniprot_accession=True, output="both")
    assert (
        answer.value is None
        and answer.binding["search"]["coverage"]["status"] == "partial"
    )
    answer = sab.get(
        hints={**hints, "name": "triosephosphate isomerase"},
        uniprot_accession=True,
        uniprot_client=uniprot.FixtureUniProtClient(DATA),
        output="both",
    )
    assert answer.value is None and not answer.sources
    (candidate,) = answer.binding["candidates"]
    assert candidate["answer"].value == "P52270"


def test_sequences_keep_open_identity_and_annotations_per_record():
    msm = pytest.importorskip("molsysmt")
    native = json.loads((DATA / "P60174.json").read_text())
    seq = "amino_acids_1:" + native["sequence"]["value"]
    three = msm.convert(seq, to_form="string:amino_acids_3")
    controls = dict(
        uniparc_client=uniparc.FixtureUniParcClient(),
        uniprot_client=uniprot.FixtureUniProtClient(DATA),
    )
    for text in (seq, three):
        indices, readings = sab.get(
            text,
            sequence_changes=True,
            output="both",
            return_indices=True,
            selection=[0, 0],
            **controls,
        )
        assert indices == [0, 0] and readings[0] == readings[1]
        answer = readings[0]
        assert (
            answer.status == "unassigned"
            and answer.value is None
            and answer.sources == []
        )
        hits = answer.binding["candidates"]
        assert [h["record_id"] for h in hits] == ["P60175", "P60174", "V9HWK1"]
        human = hits[1]["answer"]
        assert human.value and {row["kind"] for row in human.value} == {
            "natural_variant"
        }
        assert {citation.record_id for citation in human.sources} == {"P60174"}
    (filtered,) = sab.get(
        seq, hints={"taxon_id": 9606}, taxon_id=True, output="both", **controls
    )
    assert [h["record_id"] for h in filtered.binding["candidates"]] == [
        "P60174",
        "V9HWK1",
    ]
    (lossy,) = sab.get(
        "amino_acids_3:AceAlaNme", canonical_sequence=True, output="both"
    )
    assert lossy.reason == "no_lossless_sequence_projection"
    (contradiction,) = sab.get(
        "uniprot_id:P60174",
        hints={"taxon_id": 5693},
        uniprot_accession=True,
        output="both",
        **controls,
    )
    assert (
        contradiction.value is None and contradiction.reason == "source_taxon_differs"
    )
    with pytest.raises(ArgumentError):
        sab.get("1TCD", molecular_weight=True)


def test_smiles_and_native_caffeine_share_measurements_and_citations():
    msm = pytest.importorskip("molsysmt")
    model = msm.convert(msm.systems["caffeine"]["caffeine.sdf"])
    client = pubchem.FixturePubChemClient(DATA, retrieved_at="2026-12-08")
    options = dict(
        solubility=True,
        pubchem_client=client,
        bigsoldb_client=bigsoldb.FixtureBigSolDBClient(
            DATA / "bigsoldb/caffeine_2_0.json"
        ),
    )
    (answer,) = sab.get(CAFFEINE, output="both", **options)
    indices, (native,) = sab.get(
        model, selection=[0], output="both", return_indices=True, **options
    )
    assert indices == [0] and answer.status == native.status == "known"
    assert len(answer.value) == len(native.value) == 103
    assert answer.value == native.value and answer.sources == native.sources
    assert native.binding["input_smiles"] != answer.binding["input_smiles"]
    assert native.binding["source_smiles"] == answer.binding["source_smiles"]
    assert native.binding["cid"] == answer.binding["cid"] == "2519"
    assert sab.get(CAFFEINE, output="source", **options) == [answer.sources]
    assert sab.get(CAFFEINE, **options) == [answer.value]
    (unconfigured,) = sab.get(CAFFEINE, solubility=True, output="both")
    assert unconfigured.status == "not_queried"


def test_chemical_comparison_preserves_stereo_isotope_and_charge():
    pytest.importorskip("rdkit")
    from sabueso.core.direct_query_chemistry import normalized_smiles

    assert normalized_smiles("[H]OC") == normalized_smiles("CO")
    assert normalized_smiles("[2H]OC") != normalized_smiles("CO")
    assert normalized_smiles("C[O-]") != normalized_smiles("CO")
    assert normalized_smiles("C[C@H](O)F") != normalized_smiles("C[C@@H](O)F")
    assert normalized_smiles("[Na+].C[O-]") != normalized_smiles("C[O-]")
    assert normalized_smiles(r"[H]/N=C(/N)c1ccccc1") != normalized_smiles(
        "N=C(N)c1ccccc1"
    )


def test_overlapping_sequence_and_smiles_follow_molsysmt_form():
    msm = pytest.importorskip("molsysmt")
    forms = {"string:smiles": "not_applicable", "string:amino_acids_1": "not_queried"}
    for text in ("CCC", "amino_acids_1:CCC", "smiles:CCC"):
        (answer,) = sab.get(
            text,
            canonical_sequence=True,
            output="both",
            uniparc_client=uniparc.FixtureUniParcClient(),
        )
        expected = forms[msm.get_form(text)]
        if expected == "not_queried":
            assert (
                answer.value is None
                and answer.binding["search"]["input"]["sequence"] == "CCC"
            )
        else:
            assert answer.status == expected


def test_solubility_does_not_cross_chemical_state_or_unreadable_mirror(tmp_path):
    msm = pytest.importorskip("molsysmt")
    native = msm.convert(msm.systems["caffeine"]["caffeine.sdf"])
    client = pubchem.FixturePubChemClient(DATA)
    with mirrors.using(tmp_path, mode="offline", releases={"bigsoldb": "2.0"}):
        (missing,) = sab.get(
            CAFFEINE, solubility=True, pubchem_client=client, output="both"
        )
    assert missing.status == "unavailable"

    class NoMeasurements:
        def fetch_solubility(self, cid):
            pytest.fail("A molecule with unverified chemistry reached BigSolDB.")

    class TooBroadMatch(pubchem.FixturePubChemClient):
        def structure(self, notation, structure):
            return {"retrieved_at": "fixture", "cids": [2519], "fault": None}

    options = dict(
        solubility=True,
        output="both",
        bigsoldb_client=NoMeasurements(),
        pubchem_client=TooBroadMatch(DATA),
    )
    (mismatch,) = sab.get("smiles:CO", **options)
    assert mismatch.reason == "source_chemical_representation_not_verified"
    msm.set(native, element="bond", selection=[0], bond_order=None)
    (incomplete,) = sab.get(native, **options)
    assert incomplete.reason == "insufficient_chemical_state"
