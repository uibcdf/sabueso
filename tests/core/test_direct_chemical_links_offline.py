"""Direct chemical properties from public vincristine records and altered controls."""

import io
import json
from email.message import Message
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

import sabueso as sab
from sabueso.core.direct_query_chemistry import normalized_smiles
from sabueso.core.errors import ArgumentError
from sabueso.tools.card.small_molecule import single_molecule_card
from sabueso.tools.db import _http, chebi, chembl, pubchem, unichem

DATA = Path("temp_data")
KEY = "OGWKCGZFUXNPDA-XQKSVPLYSA-N"
CHEMBL = {"chembl_id": True, "aromatic_rings": True}
CHEBI = {"chebi_id": True, "chemical_classes": True, "chemical_roles": True}


def saved(path):
    return json.loads((DATA / path).read_bytes())


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected network access in chemical lookup.")

    monkeypatch.setattr("socket.socket.connect", forbidden)


@pytest.fixture
def smiles():
    return next(
        r["query"]
        for r in saved("pubchem/structures.json")["lookups"]
        if r["kind"] == "smiles"
        and r["response"].get("IdentifierList", {}).get("CID") == [5978]
    )


@pytest.fixture
def clients(smiles):
    calls = []

    class PubChem(pubchem.FixturePubChemClient):
        def structure(self, notation, structure):
            # The saved request uses a different traversal of the same graph.
            assert notation == "smiles" and normalized_smiles(smiles) == structure
            calls.append("structure")
            return super().structure(notation, smiles)

        def compound(self, cid):
            calls.append(cid)
            return super().compound(cid)

    class UniChem(unichem.FixtureUniChemClient):
        def compound(self, inchikey):
            calls.append(inchikey)
            return super().compound(inchikey)

    class ChEMBL(chembl.FixtureChEMBLClient):
        def molecules(self, identifiers):
            calls.extend(identifiers)
            return super().molecules(identifiers)

    class ChEBI(chebi.FixtureChEBIClient):
        def compounds(self, identifiers):
            calls.extend(identifiers)
            return super().compounds(identifiers)

    return calls, dict(
        pubchem_client=PubChem(DATA),
        unichem_client=UniChem(DATA),
        chembl_client=ChEMBL(DATA),
        chebi_client=ChEBI(DATA),
    )


def test_shared_verified_links_and_source_only_cards(smiles, clients):
    calls, options = clients
    flags = dict(pubchem_cid=True, rotatable_bonds=True, **CHEMBL, **CHEBI)

    def lookup(mode):
        calls.clear()
        answers = sab.get(
            "smiles:" + smiles, selection=[0, 0], output=mode, **flags, **options
        )
        assert calls == ["structure", "5978", KEY, "CHEMBL90555", "CHEBI:28445"]
        return answers

    results = lookup("both")
    for mode, attribute in (("source", "sources"), ("value", "value")):
        projected = lookup(mode)
        assert projected == {
            k: [getattr(a, attribute) for a in col] for k, col in results.items()
        }
    assert results["chembl_id"][0].value == "CHEMBL90555"
    assert results["chebi_id"][0].value == "CHEBI:28445"
    assert results["aromatic_rings"][0].value == 3
    assert len(results["chemical_classes"][0].value) == 8
    assert len(results["chemical_roles"][0].value) == 7
    # Asking for a second source cannot change an existing PubChem column.
    assert results["rotatable_bonds"][0].value == [
        {"method": "pubchem:RotatableBondCount", "value": 10}
    ]
    for fields, entry in (
        (
            CHEMBL,
            single_molecule_card(
                chembl=chembl.FixtureChEMBLClient(DATA).molecules(["CHEMBL90555"])
            ),
        ),
        (
            CHEBI,
            single_molecule_card(
                chebi=chebi.FixtureChEBIClient(DATA).compounds(["CHEBI:28445"])
            ),
        ),
    ):
        for key, captured in entry.get(**fields, output="both").items():
            answer, repeated = results[key]
            assert answer == repeated
            assert (
                answer.value == captured.value
                and answer.status == captured.status == "known"
            )
            assert (
                answer.sources == captured.sources
                and answer.coverage == captured.coverage
            )
            link = answer.binding["chemical_link"]
            assert (
                link["source_ref"]
                == entry.pinned_ref()
                == answer.sources[0].capture_ref
            )
            assert (
                link["inchikey"] == link["unichem"]["record"]["standardInchiKey"] == KEY
            )
            assert link["entry"]["source"] == link["source"] == answer.sources[0].name
            assert (
                link["anchor_assertion_ids"]
                and link["rule"] == "unichem_record_identity@1"
            )
    results["chemical_roles"][0].value.clear()
    assert results["chemical_roles"][1].value


def test_native_assignment_and_selective_access(smiles, clients):
    msm = pytest.importorskip("molsysmt")
    calls, options = clients
    model = msm.convert("smiles:" + smiles)
    assignment = dict(
        identifier="pubchem:5978", source="fixture", record="5978", locator="molecule 0"
    )
    indices, answers = sab.get(
        model,
        selection=[0, 0],
        entity_assignments={0: assignment},
        return_indices=True,
        output="both",
        **CHEBI,
        **options,
    )
    assert indices == [0, 0] and calls == ["5978", KEY, "CHEBI:28445"]
    assert answers["chemical_roles"][0].binding["assignment"] == assignment
    assert answers["chebi_id"][1].value == "CHEBI:28445"
    calls.clear()
    sab.get("smiles:" + smiles, chembl_id=True, **options)
    assert calls == ["structure", "5978", KEY, "CHEMBL90555"]
    calls.clear()
    sab.get("smiles:" + smiles, pubchem_cid=True, **options)
    assert calls == ["structure", "5978"]


@pytest.mark.parametrize(
    "fault, status, reason",
    [
        ("foreign_key", "unassigned", "unichem_identity_unverified"),
        ("missing", "not_stated", "unichem_link_not_stated"),
        ("multiple", "ambiguous", "multiple_unichem_links"),
        ("invalid_id", "unavailable", "invalid_unichem_identifier"),
        ("invalid_list", "unavailable", "invalid_unichem_links"),
    ],
)
def test_links_never_choose_an_arbitrary_record(
    smiles, clients, monkeypatch, fault, status, reason
):
    calls, options = clients
    client = options["unichem_client"]
    original = client.compound

    def altered(key):
        answer = original(key)
        compound = answer["compound"]
        if fault == "foreign_key":
            compound["standardInchiKey"] = "ASCFNMCAHFUBCO-UHFFFAOYSA-N"
        elif fault == "missing":
            compound["sources"] = []
        elif fault == "multiple":
            compound["sources"].append(
                {"shortName": "chembl", "compoundId": "CHEMBL42"}
            )
        elif fault == "invalid_id":
            compound["sources"] = [
                {"shortName": "chembl", "compoundId": "unrecognized"}
            ]
        else:
            compound["sources"] = None
        return answer

    monkeypatch.setattr(client, "compound", altered)
    results = sab.get(
        "smiles:" + smiles, pubchem_cid=True, output="both", **options, **CHEMBL
    )
    assert calls == ["structure", "5978", KEY]
    assert results["pubchem_cid"][0].value == "5978"
    for field in CHEMBL:
        (answer,) = results[field]
        assert (answer.value, answer.status, answer.reason) == (None, status, reason)
        assert not answer.sources
        if fault == "multiple":
            assert answer.binding["chemical_link"]["identifiers"] == [
                "CHEMBL42",
                "CHEMBL90555",
            ]


@pytest.mark.parametrize(
    "fault, status",
    [
        ("identifier", "unassigned"),
        ("different_structure", "unassigned"),
        ("missing_structure", "unavailable"),
        ("missing_entry", "unavailable"),
        ("failed", "unavailable"),
        ("unexpected_entry", "unavailable"),
    ],
)
def test_linked_source_failure_is_local(smiles, clients, monkeypatch, fault, status):
    calls, options = clients
    client = options["chembl_client"]
    original = client.molecules

    def altered(ids):
        if fault == "failed":
            client.failing.update(ids)
        response = original(ids)
        rows = response["molecules"]
        target = rows[ids[0]]
        if fault == "identifier":
            target["molecule_chembl_id"] = "CHEMBL1"
        elif fault == "different_structure":
            target["molecule_structures"]["standard_inchi_key"] = (
                "ASCFNMCAHFUBCO-UHFFFAOYSA-N"
            )
        elif fault == "missing_structure":
            target.pop("molecule_structures")
        elif fault == "missing_entry":
            rows.clear()
            response["missing"] = ids
        elif fault == "unexpected_entry":
            rows["CHEMBL1"] = target
        return response

    monkeypatch.setattr(client, "molecules", altered)
    results = sab.get(
        "smiles:" + smiles,
        pubchem_cid=True,
        output="both",
        **options,
        **CHEMBL,
        **CHEBI,
    )
    assert calls == ["structure", "5978", KEY, "CHEMBL90555", "CHEBI:28445"]
    assert results["pubchem_cid"][0].value == "5978"
    assert results["chebi_id"][0].value == "CHEBI:28445"
    for field in CHEMBL:
        (answer,) = results[field]
        assert answer.status == status and answer.value is None and not answer.sources


@pytest.mark.parametrize("confirmed", [False, True])
def test_chebi_secondary_accession_requires_a_confirmed_redirect(
    smiles, clients, monkeypatch, confirmed
):
    calls, options = clients

    def links(key):
        return {
            "retrieved_at": "fixture",
            "compound": {
                "standardInchiKey": key,
                "uci": 833090,
                "sources": [{"shortName": "chebi", "compoundId": "CHEBI:9987"}],
            },
        }

    def secondary(ids):
        assert ids == ["CHEBI:9987"]
        response = chebi.FixtureChEBIClient(DATA).compounds(["CHEBI:28445"])
        entry = response["compounds"].pop("CHEBI:28445")
        if not confirmed:
            entry["data"]["secondary_ids"] = []
        response["compounds"][ids[0]] = entry
        return response

    monkeypatch.setattr(options["unichem_client"], "compound", links)
    monkeypatch.setattr(options["chebi_client"], "compounds", secondary)
    results = sab.get("smiles:" + smiles, output="both", **options, **CHEBI)
    assert calls == ["structure", "5978"]
    if confirmed:
        assert results["chebi_id"][0].value == "CHEBI:28445"
        assert results["chemical_roles"][0].sources[0].record_id == "CHEBI:28445"
    else:
        assert all(
            column[0].reason == "linked_identifier_mismatch"
            for column in results.values()
        )


def test_invalid_inputs_and_unverified_form_do_not_reach_unichem(smiles, clients):
    calls, options = clients
    for option in ("unichem_client", "chebi_client", "chembl_client"):
        with pytest.raises(ArgumentError):
            sab.get(
                "smiles:" + smiles, **{**options, option: "invalid"}, **CHEMBL, **CHEBI
            )
    assert not calls

    class Foreign(pubchem.FixturePubChemClient):
        def structure(self, notation, structure):
            return super().structure(notation, smiles)

    options["pubchem_client"] = Foreign(DATA)
    results = sab.get("smiles:CO", output="both", **CHEMBL, **CHEBI, **options)
    assert all(
        column[0].reason == "source_chemical_representation_not_verified"
        for column in results.values()
    )
    assert not calls


@pytest.mark.parametrize(
    "fault, status", [("missing_key", "unavailable"), ("multiple", "ambiguous")]
)
def test_no_links_for_an_unverified_pubchem_record(
    smiles, clients, monkeypatch, fault, status
):
    calls, options = clients

    def record(cid):
        raw = saved("pubchem/2519.json")
        rows = raw["PropertyTable"]["Properties"]
        rows[0]["CID"] = int(cid)
        if fault == "multiple":
            rows.append(dict(rows[0]))
        else:
            rows[0].pop("InChIKey")
        return {"retrieved_at": "fixture", "record": raw}

    monkeypatch.setattr(options["pubchem_client"], "compound", record)
    results = sab.get("smiles:" + smiles, output="both", **CHEMBL, **CHEBI, **options)
    assert all(column[0].status == status for column in results.values())
    assert calls == ["structure"]


def test_incomplete_chebi_role_scope_does_not_invent_flags_or_inheritance(
    smiles, clients, monkeypatch
):
    _, options = clients
    original = options["chebi_client"].compounds

    def altered(ids):
        response = original(ids)
        row = response["compounds"][ids[0]]
        data = row["data"]
        data.pop("ontology_relations")
        data["roles_classification"][0].pop("application")
        row["data"] = chebi._kept(data)
        return response

    monkeypatch.setattr(options["chebi_client"], "compounds", altered)
    results = sab.get("smiles:" + smiles, output="both", **CHEBI, **options)
    assert results["chebi_id"][0].value == "CHEBI:28445"
    (roles,) = results["chemical_roles"]
    assert (
        roles.status == "partial" and roles.reason == "chemical_role_scope_incomplete"
    )
    assert len(roles.value) == 7
    assert all(r["assignment"] == "not_stated" for r in roles.value)
    by_id = {item["chebi_id"]: item for item in roles.value}
    assert by_id["CHEBI:35610"]["application"] is None
    assert by_id["CHEBI:35610"]["chemical_role"] is False


@pytest.mark.parametrize("field, value", [("application", "false"), ("id", 42)])
def test_invalid_role_flags_and_foreign_ids_cannot_supply_claims(
    smiles, clients, monkeypatch, field, value
):
    _, options = clients
    original = options["chebi_client"].compounds

    def altered(ids):
        response = original(ids)
        data = response["compounds"][ids[0]]["data"]
        data["roles_classification"][0][field] = value
        return response

    monkeypatch.setattr(options["chebi_client"], "compounds", altered)
    results = sab.get(
        "smiles:" + smiles, output="both", chemical_roles=True, **CHEMBL, **options
    )
    assert results["chembl_id"][0].value == "CHEMBL90555"
    (roles,) = results["chemical_roles"]
    assert roles.status == "unavailable" and roles.value is None


class Response(io.BytesIO):
    status = 200

    def __init__(self, payload):
        super().__init__(json.dumps(payload).encode())
        self.headers = Message()


def serve_records(monkeypatch, smiles, *, multiple=False):
    """Recreate the HTTP envelopes locally around the captured public records."""
    calls = []

    def serve(request, timeout):
        url = request.full_url
        calls.append(url)
        if "/smiles/cids/" in url:
            assert parse_qs(request.data.decode())["smiles"] == [
                normalized_smiles(smiles)
            ]
            return Response({"IdentifierList": {"CID": [5978]}})
        if "/cid/5978/property/" in url:
            return Response(saved("5978.json"))
        if url == unichem.UNICHEM_API:
            assert json.loads(request.data) == {"type": "inchikey", "compound": KEY}
            row = saved(f"unichem/{KEY}.json")
            row["inchi"] = {"inchi": row["inchi"]}
            rows = [row, {**row, "uci": 2}] if multiple else [row]
            return Response({"compounds": rows})
        if url == chebi.COMPOUNDS:
            assert json.loads(request.data) == {"chebi_ids": ["CHEBI:28445"]}
            return Response(
                {
                    "CHEBI:28445": saved("chebi/compounds.json")["compounds"][
                        "CHEBI:28445"
                    ]
                }
            )
        if "/molecule.json?" in url:
            assert parse_qs(urlsplit(url).query)["molecule_chembl_id__in"] == [
                "CHEMBL90555"
            ]
            return Response(
                {
                    "molecules": [
                        saved("chembl/molecules.json")["molecules"]["CHEMBL90555"]
                    ]
                }
            )
        if url.endswith("/status.json"):
            return Response(
                {"chembl_db_version": saved("chembl/molecules.json")["version"]}
            )
        pytest.fail(f"Unexpected source request {url}")

    monkeypatch.setattr(_http, "_urlopen", serve)
    monkeypatch.setattr(_http, "_wait", lambda *args: 0)
    return calls


def test_multiple_unichem_compounds_stop_before_any_target(smiles, monkeypatch):
    calls = serve_records(monkeypatch, smiles, multiple=True)
    data = sab.get("smiles:" + smiles, output="both", **CHEMBL, **CHEBI)
    assert len(calls) == 3
    for (answer,) in data.values():
        assert (
            answer.status == "ambiguous"
            and answer.reason == "multiple_unichem_compounds"
        )
        assert answer.value is None and not answer.sources


def test_linked_properties_replay_exact_citations_and_preserve_archive_gaps(
    smiles, monkeypatch, tmp_path
):
    calls = serve_records(monkeypatch, smiles)
    archive = sab.RetrievalArchive(tmp_path / "linked.db")
    with archive.recording():
        observed = sab.get("smiles:" + smiles, output="both", **CHEMBL, **CHEBI)
    assert len(calls) == 6
    with archive.replaying():
        repeated = sab.get("smiles:" + smiles, output="both", **CHEMBL, **CHEBI)
    assert len(calls) == 6
    for key, (original,) in observed.items():
        (answer,) = repeated[key]
        assert answer.status == original.status == "known"
        assert answer.value == original.value and answer.sources == original.sources
        link = answer.binding["chemical_link"]
        assert link["source_ref"] == original.binding["chemical_link"]["source_ref"]
        assert link["unichem"]["acquisition_trace"]["records"][0]["access"] == "replay"
    limited = sab.RetrievalArchive(tmp_path / "only-chembl.db")
    with limited.recording():
        sab.get("smiles:" + smiles, **CHEMBL)
    count = len(calls)
    with limited.replaying():
        answers = sab.get(
            "smiles:" + smiles, pubchem_cid=True, output="both", **CHEMBL, **CHEBI
        )
    assert len(calls) == count
    assert answers["pubchem_cid"][0].value == "5978"
    assert answers["chembl_id"][0].value == "CHEMBL90555"
    for key in CHEBI:
        assert answers[key][0].status == "not_queried"


def test_tested_targets_follow_the_exact_form_with_original_support(
    smiles, clients, monkeypatch
):
    calls, options = clients

    def activities(identifier, limit):
        calls.append(("activities", identifier))
        return {
            "query": {"molecule_chembl_id": identifier, "limit": limit},
            "total_count": 3,
            "truncated": False,
            "pages": [{"total_count": 3, "offset": 0}],
            "activities": [
                {
                    "molecule_chembl_id": identifier,
                    "activity_id": i,
                    "target_chembl_id": target,
                    "parent_molecule_chembl_id": "CHEMBL1",
                    "value": "42",
                    "units": "nM",
                    "relation": "=",
                }
                for i, target in enumerate(["CHEMBL2", "CHEMBL3", "CHEMBL2"], start=1)
            ],
            "assays": {},
            "documents": {},
            "version": "synthetic",
        }

    monkeypatch.setattr(options["chembl_client"], "molecule_activities", activities)
    a, b = sab.get(
        "smiles:" + smiles,
        tested_targets=True,
        output="both",
        selection=[0, 0],
        **options,
    )
    assert calls.count(("activities", "CHEMBL90555")) == 1
    assert a.status == "known" and a.value == b.value
    assert [r["target_id"] for r in a.value] == ["CHEMBL2", "CHEMBL3"]
    assert [m["activity_id"] for m in a.value[0]["measurements"]] == [1, 3]
    assert a.binding["tested_form"] == "chembl:CHEMBL90555"
    assert a.sources[0].capture_ref == a.binding["activity_capture"]
    assert a.sources[0].assertion_id == a.value[0]["measurements"][0]["assertion"]["id"]
    card = single_molecule_card(
        chembl=options["chembl_client"].molecules(["CHEMBL90555"])
    )
    answer = card.get(
        tested_targets=True,
        source_policy="acquire_missing",
        chembl_client=options["chembl_client"],
        output="both",
    )
    assert answer.value == a.value
    import molsysmt as msm

    native = msm.convert("smiles:" + smiles)
    observed = sab.get(native, tested_targets=True, output="both", **options)
    assert observed[0].reason == "insufficient_chemical_state"
    assignment = dict(
        identifier="pubchem:5978", source="fixture", record="5978", locator="molecule 0"
    )
    assigned = sab.get(
        native,
        tested_targets=True,
        output="both",
        entity_assignments={0: assignment},
        **options,
    )
    assert assigned[0].value == a.value
    with pytest.raises(ArgumentError):
        card.get(tested_targets=True, chembl_client=options["chembl_client"])
