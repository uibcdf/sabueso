"""Card views as flat rows and DataFrames (uibcdf/sabueso#46).

Quantities stay quantities in rows and, by default, in DataFrames; numbers in a named
unit only when asked. pandas is optional, checked by DepDigest.
"""

import importlib.util
import inspect

import pytest
import pyunitwizard as puw

import sabueso
from sabueso.core.errors import ArgumentError, LibraryNotFoundError
from sabueso.core.tables import TABLES
from sabueso.resolver import EntityResolver, FixtureRCSBClient, FixtureUniProtClient
from sabueso.tools.db.alphafold import FixtureAlphaFoldClient
from sabueso.tools.db.chembl import FixtureChEMBLClient
from sabueso.tools.db.interpro import FixtureInterProClient
from sabueso.tools.db.pdb_ccd import FixtureCCDClient
from sabueso.tools.db.pdbe_kb import FixturePDBeKBClient

HAS_PANDAS = importlib.util.find_spec("pandas") is not None


@pytest.fixture(scope="module")
def tctim():
    resolver = EntityResolver(
        FixtureUniProtClient("temp_data"), rcsb_client=FixtureRCSBClient("temp_data")
    )
    card, _ = sabueso.resolve(
        "P52270",
        resolver=resolver,
        profile="structural_baseline@1",
        chembl_client=FixtureChEMBLClient("temp_data"),
        pdbe_kb_client=FixturePDBeKBClient("temp_data"),
        interpro_client=FixtureInterProClient("temp_data"),
        predicted_structures=True,
        alphafold_client=FixtureAlphaFoldClient("temp_data"),
    )
    card.add_literature_claim(  # constructed, under a placeholder DOI
        "interface", "A constructed claim.", "doi:10.0000/tables", "tables"
    )
    return card


@pytest.fixture(scope="module")
def deck(tctim):
    return sabueso.ligand_deck(
        tctim,
        chembl_client=FixtureChEMBLClient("temp_data"),
        ccd_client=FixtureCCDClient("temp_data"),
    )


def _flat(rows):
    """Every cell is one value: text, number, bool, None or a quantity."""
    for row in rows:
        for value in row.values():
            if value is None or isinstance(value, (str, int, float, bool)):
                continue
            assert puw.is_quantity(value), value


@pytest.mark.parametrize("view", sorted(v for v in TABLES if v != "ligands"))
def test_every_view_has_flat_rows(tctim, view):
    card = tctim
    if view == "site_mutations":
        # TcTIM has no change declarations in the retained UniProt entry.
        assert not tctim.table(view)
        card = sabueso.get_card(
            "P60174", resolver=EntityResolver(FixtureUniProtClient())
        )
    rows = card.table(view)
    assert rows
    assert len({tuple(r) for r in rows}) == 1  # the same columns in every row
    _flat(rows)
    if view in {
        "ligand_profiles",
        "ligand_site_links",
        "reported_sites",
        "site_mutations",
        "enzyme_activity",
    }:
        info = card.describe_property(view)["table"]
        assert info == sabueso.describe_property(view)["table"]
        assert info["method"] == TABLES[view][0]
        method = getattr(card, info["method"])
        assert info["filters"] == [
            k
            for k in inspect.signature(method).parameters
            if k not in {"skip_digestion", "ligand_deck"}
        ]
        info["filters"].clear()
        assert card.describe_property(view)["table"]["filters"]
        assert isinstance(rows, list)
        assert rows.explain()["property"] == view
        assert rows.explain()["matched"] == len(rows)
        assert rows.explain()["reason"] is None
        assert "fields" in repr(rows)
        summary = rows.summary()
        assert len(rows) == len(summary)
        _flat(summary)
        for short, full in zip(summary, rows):
            assert short and short.keys() < full.keys()
            assert short == {key: full[key] for key in short}


def test_selection_display_is_bounded_safe_and_keeps_full_rows(tctim):
    assert sabueso.describe_property("canonical_sequence")["table"] is None
    rows = tctim.ligand_table()
    rows[0]["molecule_ref"] = '<b>example & "text"</b>'
    rows[1]["molecule_ref"] = "<b>" + "a very long source name " * 3 + "</b>"
    rows[0]["uncertainty_n"] = 0
    rows[5]["molecule_ref"] = "outside preview"
    html = rows._repr_html_()
    assert "outside preview" not in html and "outside preview" not in repr(rows)
    assert "<b>" not in html and "&lt;b&gt;example &amp; &quot;text&quot;" in html
    assert "<details>" in html and "&lt;/b&gt;</details>" in html
    assert "[1]['molecule_ref']" in repr(rows)
    assert max(map(len, repr(rows).splitlines()[1:-1])) <= 100
    assert "more rows" in html
    assert rows.summary()[5]["molecule_ref"] == rows[5]["molecule_ref"]
    assert rows.summary()[0]["uncertainty_n"] == 0
    assert rows.explain()["matched"] == len(rows)
    rows.clear()
    assert "cleared" in repr(rows) and rows.explain()["matched"] > 0


def test_ligands_take_the_deck(tctim, deck):
    rows = tctim.table("ligands", deck=deck)
    _flat(rows)
    assert all(r["label"] for r in rows)


def test_one_row_per_measurement_with_its_quantity(tctim):
    rows = tctim.table("bioactivities", include_indirect=True)
    assert len(rows) == len(tctim.relationships("has_bioactivity"))
    potency = next(r for r in rows if r["units"] == "nM" and r["relation"] == "=")
    assert puw.is_quantity(potency["normalized"])


def test_ligand_table_card_deck_and_reusable_reading_agree(tctim, deck):
    answer = tctim.proteins.ligand_site_links(ligand_deck=deck, output="both")
    rows = sabueso.ligand_table(answer, endpoint="IC50", presence="not_checked")
    assert rows and all(r["type"] == "IC50" and not r["protein_indices"] for r in rows)
    assert rows == tctim.table("ligand_site_links", endpoint="IC50", ligand_deck=deck)
    assert rows == tctim.to_deck().proteins.ligand_table(
        endpoint="IC50", ligand_deck=deck
    )
    assert not sabueso.ligand_table(answer, presence="verified")
    assert sabueso.ligand_table([]) == []
    assert sabueso.ligand_table([]).explain()["reason"] == "empty_input"
    if HAS_PANDAS:
        assert list(sabueso.to_dataframe(rows).columns) == list(rows[0])
        assert list(sabueso.to_dataframe(rows.summary()).columns) == list(
            rows.summary()[0]
        )
        df = sabueso.to_dataframe(rows, units={"normalized": "micromolar"})
        assert df.attrs["units"] == {"normalized [micromolar]": "micromolar"}
        assert len(df) == len(rows)


@pytest.mark.skipif(not HAS_PANDAS, reason="DataFrame export requires pandas")
def test_profile_table_unit_conversion_requires_compatible_endpoints(tctim):
    from sabueso.core.errors import SchemaError

    profiles = tctim.proteins.ligand_profiles(output="both")
    rows = sabueso.ligand_profile_table(profiles, endpoint="IC50")
    assert rows
    df = sabueso.to_dataframe(rows, units={"value": "micromolar"})
    assert df.attrs["units"] == {"value [micromolar]": "micromolar"}
    assert len(df) == len(rows)
    mixed = sabueso.ligand_profile_table(profiles, endpoint="inhibition_assays")
    with pytest.raises(SchemaError, match="percent"):
        sabueso.to_dataframe(mixed, units={"value": "micromolar"})


@pytest.mark.parametrize(
    "bad",
    [
        {"endpoint": "IC-50"},
        {"site": "unknown"},
        {"presence": False},
        {"presence": "absent"},
        {"endpoint": ["Kd", "Ki"]},
    ],
)
def test_ligand_filters_refuse_mistakes_before_lookup(tctim, bad, monkeypatch):
    family = tctim.proteins
    monkeypatch.setattr(
        family, "ligand_site_links", lambda **kw: pytest.fail("queried")
    )
    with pytest.raises(ArgumentError):
        family.ligand_table(**bad)
    with pytest.raises(ArgumentError):
        tctim.table("ligand_site_links", **bad)
    with pytest.raises(ArgumentError):
        sabueso.ligand_table([], **bad)


def test_ligand_table_requires_detailed_answers_with_the_same_support(tctim):
    from copy import deepcopy

    family = tctim.proteins
    for option in ({"output": "both"}, {"return_indices": True}):
        with pytest.raises(ArgumentError):
            family.ligand_table(**option)
    detailed = family.ligand_site_links(output="both")
    for invalid in (detailed.value, None, family.canonical_sequence(output="both")):
        with pytest.raises(ArgumentError, match="ligand_site_links"):
            sabueso.ligand_table(invalid)
    edited = deepcopy(detailed)
    edited.value[0]["ligand_measurements"][0]["relation"] = "changed"
    with pytest.raises(ArgumentError, match="copies disagree"):
        sabueso.ligand_table([detailed, edited])


def test_view_options_are_passed_and_checked(tctim):
    with pytest.raises(ArgumentError):
        tctim.table("nonexistent")
    import argdigest

    with pytest.raises(argdigest.UnknownArgumentError):
        tctim.table("structures", include_indirect=True)  # a bioactivities option


@pytest.mark.skipif(not HAS_PANDAS, reason="pandas is optional")
def test_a_dataframe_keeps_quantities_unless_a_unit_is_named(tctim):
    rows = tctim.table("bioactivities", include_indirect=True)
    df = sabueso.to_dataframe(rows)
    assert puw.is_quantity(df["normalized"].dropna().iloc[0])
    # Potencies and single-point percentages share the column: no silent partial
    # conversion.
    from sabueso.core.errors import SchemaError

    with pytest.raises(SchemaError, match="percent"):
        sabueso.to_dataframe(rows, units={"normalized": "micromolar"})
    rows = [r for r in rows if r["units"] == "nM"]
    df = sabueso.to_dataframe(rows)
    nm = sabueso.to_dataframe(rows, units={"normalized": "micromolar"})
    assert "normalized [micromolar]" in nm.columns
    assert nm.attrs["units"] == {"normalized [micromolar]": "micromolar"}
    first = df["normalized"].dropna().index[0]
    assert nm["normalized [micromolar]"][first] == pytest.approx(
        puw.get_value(puw.convert(df["normalized"][first], to_unit="micromolar"))
    )


def test_without_pandas_the_error_says_what_to_install(monkeypatch, tctim):
    import depdigest.core.checker as checker

    real = checker.is_installed
    monkeypatch.setattr(
        checker, "is_installed", lambda name: False if name == "pandas" else real(name)
    )
    import depdigest.core.decorator as decorator

    if hasattr(decorator, "is_installed"):
        monkeypatch.setattr(
            decorator,
            "is_installed",
            lambda name: False if name == "pandas" else real(name),
        )
    with pytest.raises(LibraryNotFoundError, match="pandas") as info:
        sabueso.to_dataframe(tctim.table("structures"))
    assert isinstance(info.value, ImportError)
    assert "conda install" in str(info.value)
