import csv
import json
from hashlib import sha256
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

import sabueso as sab
from sabueso import mirrors
from sabueso.core.deck import Deck
from sabueso.core.errors import (
    ArgumentError,
    NotArchivedError,
    OfflineError,
    RecordNotFoundError,
)
from sabueso.tools.db import bigsoldb, pubchem, rcsb, uniparc, uniprot
from sabueso.tools.db._http import Answer, _answered_at

DATA = Path("temp_data")
ARCHIVE = DATA / "rcsb_structural_context"
CAFFEINE = "smiles:Cn1c(=O)c2c(ncn2C)n(C)c1=O"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Direct lookup attempted a network connection.")

    monkeypatch.setattr("socket.socket.connect", forbidden)


def check_output_modes(read, requests):
    """All projections must use the same acquisitions and return the same facts."""
    requests.clear()
    detail = read("both")
    expected_requests = requests.copy()
    assert expected_requests

    def project(answers, attribute):
        if isinstance(answers, dict):
            return {key: project(answer, attribute) for key, answer in answers.items()}
        if isinstance(answers, list):
            return [getattr(answer, attribute) for answer in answers]
        return getattr(answers, attribute)

    for mode, attribute in (("value", "value"), ("source", "sources")):
        requests.clear()
        assert read(mode) == project(detail, attribute)
        assert requests == expected_requests
    return detail, expected_requests


def assert_same_knowledge(direct, captured):
    assert direct.value == captured.value
    assert direct.sources == captured.sources
    assert direct.status == captured.status
    assert direct.coverage == captured.coverage
    assert direct.alternatives == captured.alternatives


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

    record = sab.create_protein_card_from_file(
        DATA / "P52270.json", entries.retrieved_at
    )
    captured = Deck([record]).get(canonical_sequence=True, taxon_id=True, output="both")
    requests = []

    class CountModel(Model):
        def fetch_coordinate_reference(self, accession):
            requests.append(("model", accession))
            return super().fetch_coordinate_reference(accession)

        def fetch_structure(self, accession):
            requests.append(("structure", accession))
            return super().fetch_structure(accession)

        def fetch_entry_header(self, accession):
            requests.append(("header", accession))
            return super().fetch_entry_header(accession)

    class CountEntries(uniprot.FixtureUniProtClient):
        def fetch_entry(self, accession):
            requests.append(("entry", accession))
            return super().fetch_entry(accession)

    def read(output):
        return sab.get(
            "1TCD",
            selection=[1, 0, 1],
            canonical_sequence=True,
            taxon_id=True,
            rcsb_client=CountModel(ARCHIVE),
            uniprot_client=CountEntries(DATA),
            output=output,
        )

    direct, acquired = check_output_modes(read, requests)
    assert acquired == [
        ("model", "1TCD"),
        ("structure", "1TCD"),
        ("header", "1TCD"),
        ("entry", "P52270"),
    ]
    for key, answers in direct.items():
        for answer in answers:
            assert_same_knowledge(answer, captured[key][0])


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


def test_uniprot_selection_preserves_source_errors_and_shares_the_entry(tmp_path):
    pytest.importorskip("molsysmt")
    options = {"selection": "group_index == 0", "canonical_sequence": True}
    with mirrors.using(tmp_path, mode="offline"), pytest.raises(OfflineError):
        sab.get("uniprot_id:P52270", **options)
    with (
        sab.RetrievalArchive(tmp_path / "empty.sqlite").replaying(),
        pytest.raises(NotArchivedError),
    ):
        sab.get("uniprot_id:P52270", **options)
    with pytest.raises(RecordNotFoundError):
        sab.get(
            "uniprot_id:P00001",
            uniprot_client=uniprot.FixtureUniProtClient(DATA),
            **options,
        )

    requests = []

    class Entries(uniprot.FixtureUniProtClient):
        def fetch_entry(self, accession):
            requests.append(accession)
            return super().fetch_entry(accession)

    client = Entries(DATA)

    def read(output):
        return sab.get(
            "uniprot_id:P52270",
            taxon_id=True,
            annotated_active_sites=True,
            uniprot_client=client,
            output=output,
            **options,
        )

    direct, acquired = check_output_modes(read, requests)
    assert acquired == ["P52270"]
    card = sab.create_protein_card_from_file(DATA / "P52270.json", client.retrieved_at)
    captured = card.get(
        canonical_sequence=True,
        taxon_id=True,
        annotated_active_sites=True,
        output="both",
    )
    for key, answers in direct.items():
        assert len(answers) == 1
        assert_same_knowledge(answers[0], captured[key])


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

    requests = []

    class OneFailure(uniprot.FixtureUniProtClient):
        def fetch_entry(self, accession):
            requests.append(accession)
            return super().fetch_entry(accession)

    source = OneFailure(DATA, failing={"P60174"})

    def read(output):
        return sab.get(
            system,
            canonical_sequence=True,
            entity_assignments=assignments,
            uniprot_client=source,
            output=output,
        )

    details, acquired = check_output_modes(read, requests)
    assert acquired == ["P52270", "P60174"]
    assert [a.status for a in details] == [
        "known",
        "unavailable",
        "not_applicable",
        "known",
        "unavailable",
        "known",
        "unavailable",
    ]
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
    requests = []

    def frozen(url, **kwargs):
        assert parse_qs(urlsplit(url).query)["query"] == [expected]
        requests.append(url)
        _answered_at("2026-12-08T20:13:28Z")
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

    def read(output):
        return sab.get(
            hints=hints, uniprot_accession=True, taxon_id=True, output=output
        )

    result, acquired = check_output_modes(read, requests)
    assert len(acquired) == 1
    assert result["uniprot_accession"].value == "P52270"
    assert result["taxon_id"].value == 5693
    card = sab.create_protein_card_from_json(
        json.loads(capture.read_bytes())["results"][0], "2026-12-08T20:13:28Z"
    )
    captured = card.get(uniprot_accession=True, taxon_id=True, output="both")
    for key, answer in result.items():
        assert_same_knowledge(answer, captured[key])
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
    requests = []

    class UniParc(uniparc.FixtureUniParcClient):
        def records(self, checksum, limit):
            requests.append(("UniParc", checksum))
            return super().records(checksum, limit)

    class Entries(uniprot.FixtureUniProtClient):
        def fetch_entry(self, accession):
            requests.append(("UniProt", accession))
            return super().fetch_entry(accession)

    entries = Entries(DATA)
    controls = dict(
        uniparc_client=UniParc(),
        uniprot_client=entries,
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

    def read(output):
        return sab.get(
            seq, selection=[0, 0], sequence_changes=True, output=output, **controls
        )

    details, acquired = check_output_modes(read, requests)
    assert acquired[0][0] == "UniParc" and acquired[1:]
    assert len(acquired) == len(set(acquired))
    for candidate in details[0].binding["candidates"]:
        accession = candidate["record_id"]
        card = sab.create_protein_card_from_file(
            DATA / f"{accession}.json", entries.retrieved_at
        )
        assert_same_knowledge(
            candidate["answer"], card.get(sequence_changes=True, output="both")
        )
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
    requests.clear()
    (answer,) = sab.get(seq, molecular_weight=True, output="both", **controls)
    assert answer.status == "not_applicable" and answer.value is None
    with pytest.raises(ArgumentError):
        sab.get(seq, molecular_weigth=True, **controls)
    assert requests == []


def test_smiles_and_native_caffeine_share_measurements_and_citations():
    msm = pytest.importorskip("molsysmt")
    model = msm.convert(msm.systems["caffeine"]["caffeine.sdf"])
    assert msm.get(model, n_atoms=True, n_groups=True) == [24, 0]
    requests = []

    class PubChem(pubchem.FixturePubChemClient):
        def structure(self, notation, structure):
            requests.append(("structure", structure))
            return super().structure(notation, structure)

        def compound(self, cid):
            requests.append(("compound", cid))
            return super().compound(cid)

    class BigSolDB(bigsoldb.FixtureBigSolDBClient):
        def fetch_solubility(self, cid):
            requests.append(("measurements", cid))
            return super().fetch_solubility(cid)

    client = PubChem(DATA, retrieved_at="2026-12-08")
    options = dict(
        solubility=True,
        pubchem_client=client,
        bigsoldb_client=BigSolDB(DATA / "bigsoldb/caffeine_2_0.json"),
    )
    (answer,), acquired = check_output_modes(
        lambda output: sab.get(CAFFEINE, output=output, **options),
        requests,
    )
    assert acquired == [
        ("structure", CAFFEINE.removeprefix("smiles:")),
        ("compound", "2519"),
        ("measurements", "2519"),
    ]
    indices, (single_copy,) = sab.get(
        model, selection=[0], return_indices=True, output="both", **options
    )
    assert indices == [0]

    pair = msm.merge([model, model], keep_ids=False)
    entity = int(msm.get(pair, element="molecule", entity_index=True)[0])
    (assigned, native, repeat), acquired = check_output_modes(
        lambda output: sab.get(
            pair,
            selection=[0, 1, 0],
            output=output,
            entity_assignments={
                entity: {
                    "identifier": "pubchem:2519",
                    "source": "fixture",
                    "record": "2519",
                    "locator": "first copy",
                }
            },
            **options,
        ),
        requests,
    )
    assert acquired == [
        ("compound", "2519"),
        ("measurements", "2519"),
        ("structure", CAFFEINE.removeprefix("smiles:")),
    ]
    assert assigned.binding["assignment"]["identifier"] == "pubchem:2519"
    assert native.binding["assignment"] is None
    assert len(answer.value) == 103 and answer.status == "known"
    assert native.binding["input_smiles"] != answer.binding["input_smiles"]
    assert native.binding["source_smiles"] == answer.binding["source_smiles"]
    assert native.binding["cid"] == answer.binding["cid"] == "2519"
    card = sab.create_compound_card_from_file(
        DATA / "pubchem/2519.json", client.retrieved_at
    )
    captured = card.get(
        solubility=True, output="both", bigsoldb_client=options["bigsoldb_client"]
    )
    for detail in [answer, single_copy, assigned, native, repeat]:
        assert_same_knowledge(detail, captured)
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


@pytest.mark.parametrize(
    ("observed", "reference"),
    [
        ("[13CH3]n1c(=O)c2c(ncn2C)n(C)c1=O", CAFFEINE.removeprefix("smiles:")),
        ("Cn1c(=O)c2c([nH+]cn2C)n(C)c1=O", CAFFEINE.removeprefix("smiles:")),
        ("C[C@H](O)F", "C[C@@H](O)F"),
    ],
    ids=["isotope", "charge", "stereo"],
)
def test_selected_ligand_refuses_a_different_source_graph(
    tmp_path, observed, reference
):
    msm = pytest.importorskip("molsysmt")
    chem = pytest.importorskip("rdkit.Chem")
    sdf = tmp_path / "observed.sdf"
    sdf.write_text(
        chem.MolToMolBlock(chem.AddHs(chem.MolFromSmiles(observed))) + "$$$$\n"
    )
    system = msm.convert(str(sdf), stereo_engine="rdkit")
    calls = []

    class BroadMatch:
        """Simulate a source returning a different form for a structure query."""

        def structure(self, notation, structure):
            return {"retrieved_at": "fixture", "cids": ["1234"], "fault": None}

        def compound(self, cid):
            return {
                "retrieved_at": "fixture",
                "record": {
                    "PropertyTable": {
                        "Properties": [
                            {
                                "CID": int(cid),
                                "SMILES": reference,
                                "InChIKey": chem.MolToInchiKey(
                                    chem.MolFromSmiles(reference)
                                ),
                            }
                        ]
                    }
                },
            }

    class NoMeasurements:
        def fetch_solubility(self, cid):
            calls.append(cid)
            return [], True

    indices, (answer,) = sab.get(
        system,
        selection=[0],
        return_indices=True,
        solubility=True,
        pubchem_client=BroadMatch(),
        bigsoldb_client=NoMeasurements(),
        output="both",
    )
    assert indices == [0]
    assert (answer.status, answer.reason, answer.value) == (
        "unassigned",
        "source_chemical_representation_not_verified",
        None,
    )
    assert answer.binding["source_smiles"] == reference
    assert calls == []


def test_solubility_uses_the_installed_snapshot_and_distinguishes_empty_reads(
    tmp_path, monkeypatch
):
    import pyunitwizard as puw

    client = pubchem.FixturePubChemClient(DATA, retrieved_at="2026-12-08")
    fixture = DATA / "bigsoldb/caffeine_2_0.json"
    rows = json.loads(fixture.read_bytes())["compounds"]["2519"]
    first = next(r["record"] for r in rows if r["row"] == 3812)
    csv_path = tmp_path / "csv"
    with csv_path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=first)
        writer.writeheader()
        writer.writerow(first)
    # Check the actual installer and reader with a small, separately pinned snapshot.
    monkeypatch.setattr(bigsoldb, "SIZE", csv_path.stat().st_size)
    monkeypatch.setattr(bigsoldb, "SHA256", sha256(csv_path.read_bytes()).hexdigest())
    monkeypatch.setattr(bigsoldb, "ROW_COUNT", 1)
    info = mirrors.install("bigsoldb", from_file=csv_path, mirror_dir=tmp_path)
    options = dict(solubility=True, pubchem_client=client, output="both")
    with mirrors.using(tmp_path, mode="offline", releases={"bigsoldb": "2.0"}):
        (installed,) = sab.get(CAFFEINE, **options)
        (item,) = installed.value
        assert item["solvent"] == "ethanol"
        assert puw.get_value(item["temperature"], to_unit="kelvin") == pytest.approx(
            293.2
        )
        (citation,) = installed.sources
        assert citation.locator[1] == 1 and citation.revision == "2.0"

        snapshot = Path(info["directory"]) / bigsoldb.FILENAME
        snapshot.write_bytes(b"unreadable")
        (damaged,) = sab.get(CAFFEINE, **options)
        assert damaged.status == "unavailable" and damaged.value is None

        nonempty = tmp_path / "nonempty.json"
        nonempty.write_text(
            json.dumps({"release_sha256": bigsoldb.SHA256, "compounds": {"2519": rows}})
        )
        (supplied,) = sab.get(
            CAFFEINE,
            bigsoldb_client=bigsoldb.FixtureBigSolDBClient(nonempty),
            **options,
        )
        by_row = {
            cite.locator[1]: supplied.value[cite.item_indices[0]]
            for cite in supplied.sources
        }
        for row, kelvin in ((3812, 293.2), (3813, 298.2)):
            assert by_row[row]["solvent"] == "ethanol"
            assert puw.get_value(
                by_row[row]["temperature"], to_unit="kelvin"
            ) == pytest.approx(kelvin)
        assert by_row[26581]["solvent"] == "water"
        assert puw.get_value(
            by_row[26581]["value"], to_unit="dimensionless"
        ) == pytest.approx(0.00193)

        for compounds, status, value in (
            ({"2519": []}, "not_stated", []),
            ({}, "partial", None),
        ):
            source = tmp_path / "coverage.json"
            source.write_text(
                json.dumps({"release_sha256": bigsoldb.SHA256, "compounds": compounds})
            )
            (empty,) = sab.get(
                CAFFEINE,
                bigsoldb_client=bigsoldb.FixtureBigSolDBClient(source),
                **options,
            )
            assert (empty.status, empty.value, empty.sources) == (status, value, [])


def test_solubility_conditions_share_rows_and_preserve_source_indices():
    import pyunitwizard as puw

    requests = []

    class Client(bigsoldb.FixtureBigSolDBClient):
        def fetch_solubility(self, cid):
            requests.append(cid)
            return super().fetch_solubility(cid)

    client = Client(DATA / "bigsoldb/caffeine_2_0.json")
    compound = pubchem.FixturePubChemClient(DATA, retrieved_at="2026-12-08")
    options = dict(
        solvent=" WaTeR ", temperature=("298 K", puw.quantity(298.15, "kelvin"))
    )
    flags = dict(solubility=True, molar_solubility=True)
    direct, acquired = check_output_modes(
        lambda mode: sab.get(
            CAFFEINE,
            pubchem_client=compound,
            bigsoldb_client=client,
            selection=[0, 0],
            output=mode,
            **flags,
            **options,
        ),
        requests,
    )
    assert acquired == ["2519"]
    requests.clear()
    card = sab.create_compound_card_from_file(
        DATA / "pubchem/2519.json", compound.retrieved_at
    )
    query = Deck([card, card]).query(bigsoldb_client=client)
    captured = query.get(**flags, **options, output="both")
    for key in flags:
        answer = captured[key][0]
        for other in (*direct[key], captured[key][1]):
            assert_same_knowledge(other, answer)
        assert answer.status == "known"
        assert [source.locator[1] for source in answer.sources] == [26581, 30310]
        rows = answer.coverage[0]["source_rows"]
        assert len(rows) == 103 and rows[0]["row"] == 3812
        assert rows[0]["original"]["Solvent"] == "ethanol"
        assert "LogS(mol/L)" in rows[0]["original"]
        assert [source.item_indices for source in answer.sources] == [(0,), (1,)]
        assert answer.coverage[0]["selection"] == {
            "rule": "solubility_conditions@1",
            "solvent": "water",
            "temperature_bounds": [
                {"value": x, "unit": "kelvin"} for x in (298, 298.15)
            ],
            "total_rows": 103,
            "matching_rows": 2,
        }
    measured = captured["solubility"][0]
    derived = captured["molar_solubility"][0]
    for left, right in zip(measured.sources, derived.sources, strict=True):
        assert left.capture_ref == right.capture_ref
        assert (
            left.record_id == right.record_id
            and left.assertion_id != right.assertion_id
        )
    original, concentration = measured.value[0], derived.value[0]
    assert original["publication_ref"] == concentration["publication_ref"]
    assert original["measurement_kind"] == "experimental"
    assert concentration["measurement_kind"] == "source_derived"
    assert concentration["basis"] == "solute_molar_concentration"
    assert puw.get_value(original["value"], to_unit="dimensionless") == pytest.approx(
        0.00193
    )
    assert puw.get_value(
        concentration["value"], to_unit="mole / liter"
    ) == pytest.approx(0.10691940550541532)
    family = query.small_molecules
    assert len(family.solubility(solvent="water")[0]) == 15
    assert family.molar_solubility(solvent="water", temperature="298 K")[0] == [
        concentration
    ]
    empty = family.solubility(solvent="water", temperature="25 celsius", output="both")[
        0
    ]
    assert empty.value == [] and empty.status == "not_stated"
    assert empty.reason == "no_matching_conditions" and not empty.sources
    all_rows = family.molar_solubility(output="both")[0]
    assert (
        all_rows.status == "partial"
        and len(all_rows.value) == len(all_rows.sources) == 96
    )
    absent = family.molar_solubility(solvent="cyclopentyl methyl ether", output="both")[
        0
    ]
    assert absent.status == "not_stated" and absent.value == []
    assert absent.reason == "molar_concentration_not_stated"
    assert absent.coverage[0]["selection"]["matching_rows"] == 7
    missing = absent.coverage[0]["missing_molar_values"]
    assert len(missing) == 7 and missing == all_rows.coverage[0]["missing_molar_values"]
    assert len(family.solubility()[0]) == 103
    assert requests == ["2519"]
    assert Deck([card]).small_molecules.molar_solubility(
        bigsoldb_client=client, output="source", **options
    ) == [derived.sources]
    assert (
        card.get(bigsoldb_client=client, **options, **flags)["solubility"]
        == measured.value
    )


@pytest.mark.parametrize(
    "text,expected", [("25 celsius", 298.15), ("-40 degC", 233.15), ("32 degF", 273.15)]
)
def test_solubility_absolute_temperature_strings(text, expected):
    from sabueso.core.solubility import solubility_conditions

    assert solubility_conditions(["solubility"], None, text) == solubility_conditions(
        ["solubility"], None, f"{expected} K"
    )


@pytest.mark.parametrize(
    "options",
    [
        {"temperature": 298},
        {"temperature": "-273.15 degC"},
        {"temperature": "0 K"},
        {"temperature": "2 nm"},
        {"temperature": ["300 K", "290 K"]},
        {"temperature": ["298 K"]},
        {"solvent": "   "},
        {"solvent": 1},
    ],
)
def test_solubility_rejects_invalid_conditions_before_lookup(options):
    class NoReads(pubchem.FixturePubChemClient):
        def structure(self, *args):
            pytest.fail("Invalid filters must precede compound acquisition.")

    with pytest.raises(ArgumentError):
        sab.get(
            CAFFEINE, molar_solubility=True, pubchem_client=NoReads(DATA), **options
        )
    with pytest.raises(ArgumentError):
        Deck([]).query().small_molecules.solubility(**options)


def test_solubility_filters_have_explicit_scope_and_isolate_bad_concentrations():
    with pytest.raises(ArgumentError, match="solubility"):
        sab.get(CAFFEINE, pubchem_cid=True, solvent="water")
    with pytest.raises(ArgumentError, match="solubility"):
        Deck([]).get(molecular_weight=True, temperature="298 K")

    class Invalid(bigsoldb.FixtureBigSolDBClient):
        def fetch_solubility(self, cid):
            rows, complete = super().fetch_solubility(cid)
            rows[0]["record"]["Solubility(mol/L)"] = "NaN"
            return rows, complete

    compound = pubchem.FixturePubChemClient(DATA)
    options = dict(
        pubchem_client=compound, pubchem_cid=True, molar_solubility=True, output="both"
    )
    missing = sab.get(CAFFEINE, **options)
    assert missing["molar_solubility"][0].status == "not_queried"
    assert missing["pubchem_cid"][0].value == "2519"
    result = sab.get(
        CAFFEINE,
        bigsoldb_client=Invalid(DATA / "bigsoldb/caffeine_2_0.json"),
        solubility=True,
        **options,
    )
    assert result["molar_solubility"][0].status == "unavailable"
    assert len(result["solubility"][0].value) == 103
    assert result["pubchem_cid"][0].value == "2519"


@pytest.mark.parametrize(
    "fault", ["duplicate", "bad_solvent", "invalid_row", "wrong_cid"]
)
def test_unreliable_solubility_rows_cannot_support_either_property(fault):
    class Invalid(bigsoldb.FixtureBigSolDBClient):
        calls = 0

        def fetch_solubility(self, cid):
            self.calls += 1
            rows, complete = super().fetch_solubility(cid)
            if fault == "duplicate":
                rows[0]["row"] = rows[1]["row"]
            elif fault == "bad_solvent":
                rows[0]["record"]["Solvent"] = True
            elif fault == "invalid_row":
                rows[0]["row"] = False
            else:
                rows[0]["record"]["PubChem_CID"] = "5978"
            return rows, complete

    client = Invalid(DATA / "bigsoldb/caffeine_2_0.json")
    card = sab.create_compound_card_from_file(DATA / "pubchem/2519.json", "2026-12-08")
    answers = card.get(
        solubility=True,
        molar_solubility=True,
        bigsoldb_client=client,
        solvent="water",
        output="both",
    )
    assert client.calls == 1
    for answer in answers.values():
        assert answer.status == "unavailable" and answer.value is None
        assert answer.sources == []


def test_direct_protein_fields_share_one_entry_without_opening_linked_tiles():
    requests = []

    class Entries(uniprot.FixtureUniProtClient):
        def fetch_entry(self, accession):
            requests.append(accession)
            return super().fetch_entry(accession)

    flags = dict(
        name=True,
        organism=True,
        pdb_entries=True,
        catalytic_activity=True,
        subcellular_locations=True,
        isoforms=True,
    )
    entries = Entries(DATA, retrieved_at="2026-12-08")
    direct, acquired = check_output_modes(
        lambda output: sab.get(
            "uniprot_id:P52270", output=output, uniprot_client=entries, **flags
        ),
        requests,
    )
    assert acquired == ["P52270"]
    card = sab.create_protein_card_from_json(
        json.loads((DATA / "P52270.json").read_text()),
        retrieved_at=entries.retrieved_at,
    )
    captured = card.get(output="both", **flags)
    for key in flags:
        assert_same_knowledge(direct[key][0], captured[key])
    assert direct["organism"][0].value == "Trypanosoma cruzi"
    assert "pdb:1TCD" in direct["pdb_entries"][0].value
    assert direct["isoforms"][0].status == "not_stated"

    requests.clear()
    indices, result = sab.get(
        "1TCD",
        selection=[1, 2, 0, 1],
        return_indices=True,
        rcsb_client=rcsb.FixtureRCSBClient(ARCHIVE),
        uniprot_client=entries,
        molecular_formula=True,
        output="both",
        **flags,
    )
    assert indices == [1, 2, 0, 1] and requests == ["P52270"]
    assert all(row.status == "not_applicable" for row in result["molecular_formula"])
    for key in flags:
        assert result[key][1].status == "not_applicable"
        for i in (0, 2, 3):
            assert_same_knowledge(result[key][i], captured[key])


def test_direct_compound_fields_share_chemistry_and_keep_measurements_optional(
    monkeypatch,
):
    import pyunitwizard as puw

    from sabueso.core import direct_query_chemistry

    requests = []

    class Compounds(pubchem.FixturePubChemClient):
        def structure(self, notation, structure):
            requests.append(("structure", structure))
            return super().structure(notation, structure)

        def compound(self, cid):
            requests.append(("compound", cid))
            return super().compound(cid)

    def unused(*args):
        pytest.fail("A PubChem property requested an unrelated mirror.")

    monkeypatch.setattr(direct_query_chemistry, "client_for", unused)
    client = Compounds(DATA, retrieved_at="2026-12-08")
    flags = {
        key: True
        for key in sab.list_properties(direct=True, card_type="small_molecule")
        if key
        not in {
            "solubility",
            "molar_solubility",
            "logd",
            "partition_coefficients",
            "pka",
            "intrinsic_solubility",
            "chemical_stability",
            "kinetic_solubility",
            "microsomal_clearance",
            "caco2_permeability",
            "caco2_efflux_ratio",
            "fraction_unbound",
            "tested_targets",
            "chembl_id",
            "aromatic_rings",
            "chebi_id",
            "chemical_classes",
            "chemical_roles",
        }
    }
    direct, acquired = check_output_modes(
        lambda output: sab.get(CAFFEINE, output=output, pubchem_client=client, **flags),
        requests,
    )
    assert acquired == [
        ("structure", CAFFEINE.removeprefix("smiles:")),
        ("compound", "2519"),
    ]
    card = sab.create_compound_card_from_file(
        DATA / "pubchem/2519.json", client.retrieved_at
    )
    captured = card.get(output="both", **flags)
    for key in flags:
        assert_same_knowledge(direct[key][0], captured[key])
    assert direct["hydrogen_bond_donors"][0].value == 0
    assert (
        puw.get_value(direct["molecular_weight"][0].value, to_unit="dalton") == 194.19
    )
    assert puw.get_value(direct["tpsa"][0].value, to_unit="angstrom**2") == 58.4
    assert direct["molecular_formula"][0].value == "C8H10N4O2"
    assert direct["pubchem_cid"][0].value == "2519"
    assert direct["rotatable_bonds"][0].value == [
        {"method": "pubchem:RotatableBondCount", "value": 0}
    ]

    monkeypatch.setattr(direct_query_chemistry, "client_for", lambda *args: None)
    msm = pytest.importorskip("molsysmt")
    native = msm.convert(msm.systems["caffeine"]["caffeine.sdf"])
    requests.clear()
    result = sab.get(
        native,
        selection=[0, 0],
        pubchem_client=client,
        solubility=True,
        organism=True,
        output="both",
        **flags,
    )
    assert len(requests) == 2
    for i in (0, 1):
        assert result["solubility"][i].reason == "BigSolDB_not_configured"
        # The SDF has no native molecule type. A verified compound record
        # supplies no independent protein identity for the organism column.
        assert result["organism"][i].status == "unassigned"
        assert result["organism"][i].reason == "protein_identity_unverified"
        for key in flags:
            assert_same_knowledge(result[key][i], captured[key])
    result["logp"][0].value.clear()
    assert result["logp"][1].value
