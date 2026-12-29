"""Exact SAMPL7 and ExpansionRx records, solubility limits and stability conditions."""

import io
import json
import socket
from collections import Counter
from email.message import Message
from pathlib import Path
from urllib.parse import parse_qs

import ackredit
import pytest
import pyunitwizard as puw

import sabueso as sab
from sabueso.core.card import Card
from sabueso.core.deck import Deck
from sabueso.core.errors import ArgumentError, ConnectorError, RecordNotFoundError
from sabueso.mappings import openadmet as kinetic
from sabueso.mappings import sampl7 as intrinsic
from sabueso.mappings._compound_table import concentration, reading
from sabueso.tools.db import _http, openadmet, pubchem, sampl7

DATA = Path("temp_data/solubility")
CASES = [
    (
        "SM26",
        "14947392",
        intrinsic,
        sampl7,
        sampl7.SnapshotSAMPL7Client,
        sampl7.OnlineSAMPL7Client,
        "sampl7_client",
    ),
    (
        "E-0010600",
        "162755169",
        kinetic,
        openadmet,
        openadmet.SnapshotOpenADMETClient,
        openadmet.OnlineOpenADMETClient,
        "openadmet_client",
    ),
]


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def reject(*args, **kw):
        pytest.fail("Unexpected network access")

    monkeypatch.setattr(socket.socket, "connect", reject)
    with ackredit.session("Solubility tables"):
        yield


@pytest.fixture
def pc():
    return pubchem.FixturePubChemClient(DATA, retrieved_at="2026-12-29")


def compound(cid, pc):
    return sab.get_card(f"pubchem:{cid}", pubchem_client=pc, unichem=False)


def test_intrinsic_is_an_estimate_with_exact_native_links():
    client = sampl7.SnapshotSAMPL7Client(DATA)
    release = sampl7.get_records(client)
    assert len(release["record"]) == len(release["links"]) == 22
    assert set(release["release_files"]) == set(sampl7.FILES)
    for i, row in enumerate(release["record"], 1):
        fact = intrinsic.map_reading(release, i)
        item = fact["asserted_value"]
        assert item["compound_id"] == row["Molecule ID"]
        assert item["microstate_id"] == row["Molecule ID"] + "_micro000"
        assert item["measurement_kind"] == "source_derived"
        assert item["method"] == "general_solubility_equation"
        assert item["method_source"].endswith("113399")
        assert item["reported_value"] == row[intrinsic.COLUMN]
        assert item["pH"] is item["temperature"] is item["solvent"] is None
        assert fact["source_metadata"]["original"] == row and "logP " in row
        assert fact["source_metadata"]["link"] == release["links"][i - 1]
    entry = sampl7.get_intrinsic_solubility("SM26", client=client)
    assert entry["row"] == 2 and entry["reading"]["experimental_id"] == "12"
    assert puw.get_value(
        entry["reading"]["value"], to_unit="millimolar"
    ) == pytest.approx(86.5)
    assert entry["assertion"]["asserted_value"]["value"] == {
        "value": 0.0865,
        "unit": "mole / liter",
    }
    # Source readings remain available without a PubChem identity.
    assert (
        sampl7.get_intrinsic_solubility("SM28", client)["reading"]["reported_value"]
        == "1.62E-02"
    )
    with pytest.raises(RecordNotFoundError):
        sampl7.get_intrinsic_solubility("12", client)
    with pytest.raises(ArgumentError):
        sampl7.get_intrinsic_solubility(" SM26", client)


def test_stability_links_the_native_percentage_to_a_separate_protocol():
    client = sampl7.SnapshotSAMPL7Client(DATA)
    release = sampl7.get_records(client)
    for number, row in enumerate(release["record"], 1):
        entry = sampl7.get_chemical_stability(row["Molecule ID"], client=client)
        assert entry["row"] == number and entry["record"] == row
        assert entry["kind"] == "chemical_stability" and entry["status"] == "known"
        assert entry["release_files"] == release["release_files"]
        fact = entry["assertion"]
        assert fact["source_metadata"]["record_path"] == [
            intrinsic.FILENAME,
            number,
            intrinsic.STABILITY_COLUMN,
        ]
        assert fact["source_metadata"]["link"] == release["links"][number - 1]
        assert "duration" not in fact["asserted_value"]
        protocol = entry["protocol_assertion"]
        assert protocol["acquisition"]["method"] == "curation"
        assert protocol["source"]["type"] == "literature"
        assert "value" not in protocol["asserted_value"]
        item = entry["reading"]
        assert item["reported_value"] == row[intrinsic.STABILITY_COLUMN]
        assert item["reported_unit"] == "%" and item["endpoint"] == "compound_remaining"
        assert item["experimental_id"] == str(number + 10)
        assert item["method"] == "relative_lc_ms_peak_area"
        assert item["measurement_kind"] == "experimental"
        assert puw.get_value(item["value"], to_unit="percent") == float(
            item["reported_value"]
        )
        assert "half_life" not in item and "solubility_type" not in item

    # Even compounds with no confirmed CID can be read by their exact SAMPL7 ID.
    item = sampl7.get_chemical_stability("SM28", client)["reading"]
    assert item["reported_value"] == "94.5" and item["microstate_id"] == "SM28_micro000"
    with pytest.raises(RecordNotFoundError):
        sampl7.get_chemical_stability("14", client)
    with pytest.raises(ArgumentError):
        sampl7.get_chemical_stability(" SM28", client)


@pytest.mark.parametrize("text", ["", "-1", "inf", "NaN", ">90", "91.4%", "101"])
def test_stability_does_not_clamp_or_guess_percentages(text):
    record = {"record": [{intrinsic.STABILITY_COLUMN: text}]}
    with pytest.raises(ConnectorError, match="stability percentage"):
        intrinsic.map_stability(record, 1)


def test_a_protocol_cannot_replace_a_reported_condition():
    entry = sampl7.get_chemical_stability("SM26", sampl7.SnapshotSAMPL7Client(DATA))
    protocol = entry["protocol_assertion"]
    protocol["asserted_value"]["ph"] = {"value": 7.6, "unit": "dimensionless"}
    with pytest.raises(ConnectorError, match="original observation"):
        reading(entry["assertion"], protocol)


def test_stability_without_a_matching_graph_has_no_protocol_assignment(pc):
    client = sampl7.SnapshotSAMPL7Client(DATA, pubchem_client=pc)
    a = compound("162755169", pc).get(
        chemical_stability=True, sampl7_client=client, output="both"
    )
    assert a.reason == "stability_no_matching_graph" and a.status == "not_stated"
    assert a.value == [] and a.sources == []
    assert a.binding["stability_identity"]["checks"] == []
    assert "protocol_assertion" not in a.coverage[0]
    assert "5 h" not in a.explain()["summary"]


def test_stability_and_estimate_share_acquisition_but_keep_separate_support(pc):
    card = compound("14947392", pc)
    original = card.to_dict()
    info = card.describe_property("chemical_stability")
    assert info["direct"] and info["client"] == "sampl7_client"
    assert info["sources"] == ["SAMPL7", "Literature"]
    pending = card.get(chemical_stability=True, output="both")
    assert pending.status == "not_queried"
    (step,) = pending.explain()["next_steps"]
    assert step["required_inputs"] == ["sampl7_client"]
    client = sampl7.SnapshotSAMPL7Client(DATA, pubchem_client=pc)
    native = sampl7.get_chemical_stability("SM26", client)
    restored = Card.from_dict(original, expected_ref=card.pinned_ref())
    result = restored.get(
        **step["options"], intrinsic_solubility=True, sampl7_client=client
    )
    a, estimate = result["chemical_stability"], result["intrinsic_solubility"]
    assert a.value == [native["reading"]] and a.status == "known"
    (item,) = a.value
    assert puw.get_value(item["value"], to_unit="dimensionless") == pytest.approx(0.914)
    assert puw.get_value(item["duration"], to_unit="minute") == 300
    assert puw.get_value(item["test_concentration"], to_unit="micromolar") == 100
    assert puw.get_value(item["ph"]) == 7.4
    assert item["reported_ph"] == "7.4"
    assert [puw.get_value(x) for x in item["buffer_ph_range"]] == [7.4, 7.6]
    assert item["temperature"] is item["uncertainty"] is None
    assert item["reported_temperature"] == "room temperature"
    assert item["pancreatin"] is False and "intestinal fluid" in item["medium"]
    summary = a.explain()["summary"]
    assert "91.4% remained after 5 h" in summary
    assert "pH 7.4." in summary and "pH 7.40–7.60" in summary
    assert a.binding["stability_identity"]["checks"][0]["record"]["cids"] == [
        "14947392"
    ]
    measurement, protocol = a.sources
    assert measurement.item_indices == protocol.item_indices == (0,)
    assert measurement.assertion_id == native["assertion"]["id"]
    assert protocol.assertion_id == native["protocol_assertion"]["id"]
    assert a.coverage[0]["protocol_assertion"] == native["protocol_assertion"]
    assert measurement.locator == [intrinsic.FILENAME, 2, intrinsic.STABILITY_COLUMN]
    assert protocol.locator == ["Table 1, footnote b", "Stability Studies"]
    assert protocol.capture_ref == item["method_source"] == intrinsic.PAPER
    assert estimate.sources[0].assertion_id != measurement.assertion_id
    assert estimate.sources[0].record_id == measurement.record_id
    assert (
        "duration" not in estimate.value[0]
        and "protocol_assertion" not in estimate.coverage[0]
    )
    assert len(estimate.sources) == 1 and "solubility_identity" in estimate.binding
    assert card.small_molecules.chemical_stability(sampl7_client=client) == a.value
    assert (
        card.get(chemical_stability=True, sampl7_client=client, output="source")
        == a.sources
    )
    q = Deck([card, restored]).query(sampl7_client=client)
    first, second = q.small_molecules.chemical_stability(output="both")
    first.value[0]["buffer_ph_range"].clear()
    first.coverage[0]["protocol_assertion"].clear()
    assert second.value == a.value and second.coverage == a.coverage
    assert card.to_dict() == original
    smiles = "smiles:" + item["solute_smiles"]
    (direct,) = sab.get(
        smiles, pubchem_client=pc, sampl7_client=client, **step["options"]
    )
    assert direct.value == a.value and direct.sources == a.sources
    assert direct.explain() == a.explain()


def test_native_sm26_recovers_both_columns_and_conditions(pc):
    msm = pytest.importorskip("molsysmt")
    client = sampl7.SnapshotSAMPL7Client(DATA, pubchem_client=pc)
    smiles = "smiles:CC(=O)NS(=O)(=O)CCc1ccccc1"
    model = msm.convert(smiles)
    if msm.physchem.get_chemical_readiness(model).get("rule_version") != 2:
        pytest.skip(
            "Native aromatic recognition requires MolSysMT bond origin evidence."
        )
    options = dict(
        chemical_stability=True,
        intrinsic_solubility=True,
        output="both",
        pubchem_client=pc,
        sampl7_client=client,
    )
    literal = sab.get(smiles, **options)
    native = sab.get(model, **options)
    for key in ("chemical_stability", "intrinsic_solubility"):
        (a,), (b,) = literal[key], native[key]
        assert b.status == "known" and a.value == b.value
        assert a.sources == b.sources and a.coverage == b.coverage
        assert b.binding["chemistry"]["bond_evidence"] == "covalent_multiplicity"


def test_kinetic_raw_release_keeps_limits_and_empty_rows():
    client = openadmet.SnapshotOpenADMETClient(DATA)
    release = openadmet.get_records(client)
    counts = Counter()
    for i, row in enumerate(release["record"], 1):
        fact = kinetic.map_reading(release, i)
        if fact is None:
            assert not row["KSOL"].strip()
            counts["blank"] += 1
            continue
        item = fact["asserted_value"]
        relation = item["relation"]
        counts[relation] += 1
        assert item["reported_value"] == row["KSOL"]
        assert (
            item["measurement_kind"] == "experimental" and item["reported_unit"] == "uM"
        )
        assert item["pH"] is item["temperature"] is item["method"] is None
        assert (item["value"] is None) == (relation is not None)
        assert (item["limit"] is None) == (relation is None)
        assert fact["source_metadata"]["original"] == row
    assert counts == {None: 7298, "<": 121, ">": 4, "blank": 195}
    missing = openadmet.get_kinetic_solubility("E-0001829", client)
    assert missing["reading"] is missing["assertion"] is None
    assert missing["status"] == "not_stated" and missing["record"]["KSOL"] == ""
    for code, rel, threshold in [
        ("E-0014104", ">", 100),
        ("E-0010600", "<", 1.56),
        ("E-0015924", "<", 0.00190),
    ]:
        entry = openadmet.get_kinetic_solubility(code, client=client)
        row = entry["reading"]
        assert row["value"] is None and row["relation"] == rel
        assert puw.get_value(row["limit"], to_unit="micromolar") == pytest.approx(
            threshold
        )
    with pytest.raises(RecordNotFoundError):
        openadmet.get_kinetic_solubility("E-9999999", client)


@pytest.mark.parametrize("text", ["NaN", "-1", ">inf", "<1.2 uM", ">=3", "~8", "<"])
def test_malformed_limits_never_become_measurements(text):
    with pytest.raises(ConnectorError):
        concentration(text, "micromolar", allow_limits=True)


@pytest.mark.parametrize("code,cid,table,api,snapshot,online,option", CASES)
def test_lookup_support_guidance_and_independent_repeated_cells(
    pc, code, cid, table, api, snapshot, online, option
):
    key = table.PROPERTY
    card = compound(cid, pc)
    original = card.to_dict()
    (step,) = card.get(**{key: True}, output="both").explain()["next_steps"]
    assert step["required_inputs"] == [option]
    client = snapshot(DATA, pubchem_client=pc)
    restored = Card.from_dict(original, expected_ref=card.pinned_ref())
    answer = restored.get(**step["options"], **{option: client})
    native = getattr(api, "get_" + key)(code, client)
    assert answer.status == "known" and answer.value == [native["reading"]]
    assert answer.coverage[0]["source_rows"][0]["original"] == native["record"]
    assert answer.binding["solubility_identity"]["card"]["cid"] == cid
    assert answer.binding["solubility_identity"]["checks"][0]["record"]["cids"] == [cid]
    assert getattr(restored.small_molecules, key)(**{option: client}) == answer.value
    (citation,) = answer.sources
    assert citation.locator == [table.FILENAME, native["row"], table.COLUMN]
    assert citation.name == table.SOURCE and citation.item_indices == (0,)
    assert (
        table.SHA256 in citation.capture_ref
        and citation.assertion_id == native["assertion"]["id"]
    )
    assert citation.revision == table.RELEASE
    assert ("strict limit" if table is kinetic else "estimates") in answer.explain()[
        "summary"
    ]
    smiles = "smiles:" + native["reading"]["solute_smiles"]
    (direct,) = sab.get(
        smiles, pubchem_client=pc, output="both", **{key: True, option: client}
    )
    assert direct.value == answer.value and direct.sources == answer.sources
    assert direct.explain() == answer.explain()
    msm = pytest.importorskip("molsysmt")
    model = msm.convert(smiles)
    if msm.physchem.get_chemical_readiness(model).get("rule_version") == 2:
        (converted,) = sab.get(
            model, pubchem_client=pc, output="both", **{key: True, option: client}
        )
        assert converted.value == answer.value and converted.sources == answer.sources
        assert (
            converted.binding["chemistry"]["bond_evidence"] == "covalent_multiplicity"
        )
    q = Deck([card, restored]).query(**{option: client})
    first, second = getattr(q.small_molecules, key)(output="both")
    assert first.value == second.value == answer.value
    first.coverage[0]["source_rows"].clear()
    assert second.coverage == answer.coverage and card.to_dict() == original
    (observed,) = native["acquisition_trace"]["records"]
    assert observed["source"] == table.SOURCE and observed["count"] == table.ROWS
    assert observed["network_attempts"] == 0 and set(
        observed["response_identity"]["files"]
    ) == set(api.FILES)
    refs = ackredit.Attribution.from_dict(observed["provider"]["attribution"]).report(
        format="text"
    )
    assert table.DOI in json.dumps(observed["provider"]["attribution"])
    if table is intrinsic:
        assert "SAMPL7" in refs and "N-acylsulfonamides" in refs
    else:
        assert "OpenADMET-ExpansionRx" in refs


def test_same_smiles_different_source_ids_and_missing_cell(pc):
    class Counted(openadmet.SnapshotOpenADMETClient):
        calls = 0

        def fetch_release(self):
            self.calls += 1
            return super().fetch_release()

    client = Counted(DATA, pubchem_client=pc)
    card = compound("162754873", pc)
    deck = Deck([card, compound("97618792", pc), card])
    result = deck.get(kinetic_solubility=True, openadmet_client=client, output="both")
    a, b, c = result
    assert client.calls == 1 and a.value == c.value
    assert a.status == "partial" and b.status == "known"
    assert [r["original"]["Molecule Name"] for r in a.coverage[0]["source_rows"]] == [
        "E-0001829",
        "E-0014119",
    ]
    assert a.coverage[0]["missing_value_rows"] == [4]
    assert (
        a.value[0]["row"] == 1211
        and puw.get_value(a.value[0]["value"], to_unit="micromolar") == 237
    )
    assert a.sources[0].locator[1] == 1211 and a.sources[0].item_indices == (0,)
    assert b.value[0]["reported_value"] == "89.1"
    assert "without a kinetic solubility value" in a.explain()["summary"]


@pytest.mark.parametrize(
    "ids,status",
    [([], "unavailable"), (["14947392", "17"], "ambiguous"), (["17"], "conflicting")],
)
@pytest.mark.parametrize("key", ["intrinsic_solubility", "chemical_stability"])
def test_graph_alone_never_assigns_a_challenge_result(pc, ids, status, key):
    class Other:
        def structure(self, *args):
            return {
                "retrieved_at": "2026-12-29",
                "cids": ids,
            }

    client = sampl7.SnapshotSAMPL7Client(DATA, pubchem_client=Other())
    answer = compound(14947392, pc).get(
        **{key: True}, sampl7_client=client, output="both"
    )
    assert answer.status == status and answer.value is None and not answer.sources
    assert "protocol_assertion" not in answer.coverage[0]
    assert (
        answer.coverage[0]["unassigned"][0]["link"]["identifiers"][
            "Experimental Molecule ID"
        ]
        == "12"
    )


def test_conditions_scope_and_incomplete_identity(pc):
    card = compound(14947392, pc)
    client = sampl7.SnapshotSAMPL7Client(DATA)
    args = dict(intrinsic_solubility=True, sampl7_client=client)
    a = card.get(**args, output="both")
    assert a.status == "not_queried" and a.reason == "solubility_identity_unchecked"
    pending = card.get(chemical_stability=True, sampl7_client=client, output="both")
    assert (
        pending.status == "not_queried"
        and pending.reason == "stability_identity_unchecked"
    )
    assert "unassigned" in pending.explain()["summary"]
    for invalid in (dict(ph=7.4), dict(solvent="water"), dict(temperature="298 K")):
        with pytest.raises(ArgumentError):
            card.get(**args, **invalid)
        with pytest.raises(ArgumentError):
            card.get(chemical_stability=True, sampl7_client=client, **invalid)
    with pytest.raises(ArgumentError):
        card.get(kinetic_solubility=True, openadmet_client="online")
    with pytest.raises(ArgumentError):
        sab.get("smiles:CO", intrinsic_solubility=True, sampl7_client=42)
    assert sab.get("smiles:CO", intrinsic_solubility=True, kinetic_solubility=True) == {
        "intrinsic_solubility": [None],
        "kinetic_solubility": [None],
    }
    result = card.get(
        intrinsic_solubility=True,
        kinetic_solubility=True,
        sampl7_client=sampl7.SnapshotSAMPL7Client(DATA, pubchem_client=pc),
        output="both",
    )
    assert result["intrinsic_solubility"].status == "known"
    assert result["kinetic_solubility"].reason == "openadmet_not_configured"
    a = compound(138650037, pc).get(
        kinetic_solubility=True,
        openadmet_client=openadmet.SnapshotOpenADMETClient(DATA, pubchem_client=pc),
        output="both",
    )
    assert a.reason == "solubility_no_matching_graph" and not a.sources


@pytest.mark.parametrize("name", [*sampl7.FILES, *openadmet.FILES])
def test_every_file_is_pinned_even_with_injected_release(name, pc):
    sm = name in sampl7.FILES
    api = sampl7 if sm else openadmet
    data = {f: (DATA / f).read_bytes() for f in api.FILES}

    class Broken:
        def fetch_release(self):
            return data, None

    data[name] = data[name][:-1] + b"?"
    with pytest.raises(ConnectorError):
        api.get_records(Broken())
    opts = (
        {"intrinsic_solubility": True, "sampl7_client": Broken()}
        if sm
        else {"kinetic_solubility": True, "openadmet_client": Broken()}
    )
    answer = compound("14947392", pc).get(**opts, output="both")
    assert answer.reason == "solubility_release_unavailable" and answer.value is None
    if sm:
        failure = compound("14947392", pc).get(
            chemical_stability=True, sampl7_client=Broken(), output="both"
        )
        assert failure.reason == "stability_release_unavailable" and not failure.sources
    del data[name]
    with pytest.raises(ConnectorError):
        api.get_records(Broken())


@pytest.mark.parametrize(
    "code,cid,table,api,snapshot,online,option,with_pka",
    [(*case, False) for case in CASES] + [(*CASES[0], True)],
)
def test_online_and_archived_response_are_identical(
    pc, code, cid, table, api, snapshot, online, option, with_pka, tmp_path, monkeypatch
):
    requests = []
    files = {url: DATA / name for name, (url, *_) in api.FILES.items()}
    if with_pka:
        files.update({url: DATA / name for name, (url, *_) in api.PKA_FILES.items()})
    card = compound(cid, pc)

    class Response(io.BytesIO):
        status = 200
        headers = Message()

    def transport(request, timeout):
        requests.append(request.full_url)
        if request.full_url in files:
            return Response(files[request.full_url].read_bytes())
        assert request.get_method() == "POST"
        (smiles,) = parse_qs(request.data.decode())["smiles"]
        lookups = json.loads((DATA / "pubchem/structures.json").read_bytes())["lookups"]
        (raw,) = (item["response"] for item in lookups if item["query"] == smiles)
        return Response(json.dumps(raw).encode())

    monkeypatch.setattr(_http, "_urlopen", transport)
    archive = sab.RetrievalArchive(tmp_path / "solubility.db")

    def read():
        flags = {table.PROPERTY: True, option: online()}
        if table is intrinsic:
            flags["chemical_stability"] = True
        else:
            flags["microsomal_clearance"] = True
            flags.update(dict.fromkeys(kinetic.ENDPOINTS, True))
        if with_pka:
            flags["pka"] = True
        return card.get(output="both", **flags)

    with archive.recording():
        original = read()
    with archive.replaying():
        again = read()
    assert original == again
    if with_pka:
        pka = original["pka"]
        assert pka.value[0]["reported_error"] == "0.01"
        assert table.PKA_FILE in pka.coverage[0]["release_files"]
        assert (
            table.PKA_FILE
            not in original["chemical_stability"].coverage[0]["release_files"]
        )
    if table is intrinsic:
        assert original["chemical_stability"].value[0]["reported_value"] == "91.4"
    else:
        clearance = original["microsomal_clearance"]
        assert original["fraction_unbound"].value[0]["reported_value"] == "0.6"
        assert original["caco2_permeability"].status == "not_stated"
        assert original["caco2_efflux_ratio"].status == "not_stated"
        assert clearance.status == "partial"
        assert [row["reported_value"] for row in clearance.value] == ["112.1", "273.4"]
        assert clearance.explain() == again["microsomal_clearance"].explain()
    original = original[table.PROPERTY]
    assert original.value[0]["compound_id"] == code
    assert all(requests.count(url) == 1 for url in files)
    assert len(requests) == len(files) + (2 if with_pka else 1)
    with sab.RetrievalArchive(tmp_path / "absent.db").replaying():
        missing = read()
        if with_pka:
            assert missing["pka"].reason == "sampl7_pka_release_not_queried"
        if table is intrinsic:
            assert (
                missing["chemical_stability"].reason == "stability_release_not_queried"
            )
        else:
            assert (
                missing["microsomal_clearance"].reason
                == "clearance_release_not_queried"
            )
        assert missing[table.PROPERTY].reason == "solubility_release_not_queried"
