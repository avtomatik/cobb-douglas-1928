import json

import numpy as np
import pandas as pd
import pytest

from cd1928.data import catalog, load_tables, validate
from cd1928.model import fit_log_ols, marginal_products, production
from cd1928.pipeline import build, compare_printed, reconstruct


def test_catalog_and_raw():
    assert validate() == {
        "tables": 13,
        "rows": 234,
        "series": 36,
        "parquet_crosscheck": False,
    }


def test_parquet_mirrors():
    pytest.importorskip("pyarrow")
    assert validate(check_parquet=True)["parquet_crosscheck"]


def test_source_not_mutated_and_all_tables():
    raw = load_tables()
    snapshots = {name: d.copy() for name, d in raw.items()}
    t, s, m = reconstruct(raw)
    assert len(t) == 16
    for name, d in raw.items():
        pd.testing.assert_frame_equal(d, snapshots[name])
    for table in catalog()["tables"]:
        assert set(t[table["id"]].columns) == {
            c["name"] for c in table["columns"]
        }
    assert list(s.year) == list(range(1899, 1923))
    assert len(t["t07_trend_deviations"]) == 22
    assert s.iloc[[0, -1]].output_trend.isna().all()
    assert m["historical"]["mean_absolute_percentage_error"] == pytest.approx(
        4.169801075819142
    )
    assert m["historical"]["correlation_levels"] == pytest.approx(
        0.9704615113695437
    )
    assert m["historical"]["correlation_centered_gaps"] == pytest.approx(
        0.9425643186216918
    )
    compare = compare_printed(s)
    assert (compare.capital_difference == 0).all()
    assert (compare.labor_difference == 0).all()
    assert compare.product_difference.abs().max() == 1
    assert (compare.product_difference != 0).sum() == 17


def test_formula_and_exponents():
    assert production(100, 100) == pytest.approx(101)
    assert production(200, 200) == pytest.approx(202)
    l, c = np.array([1.0, 2.0, 3.0, 5.0]), np.array(  # NOQA: E741
        [5.0, 4.0, 2.0, 1.0]
    )
    p = production(l, c, labor_exponent=0.65, scale=1.2)
    fit = fit_log_ols(pd.DataFrame({"labor": l, "capital": c, "output": p}))
    assert fit["labor_exponent"] == pytest.approx(0.65)
    assert fit["scale"] == pytest.approx(1.2)
    ml, mc = marginal_products(l, c)
    np.testing.assert_allclose(ml * l + mc * c, production(l, c))
    with pytest.raises(ValueError):
        production(0, 1)


def test_export(tmp_path):
    import yaml

    from cd1928.distribution import stage

    out = tmp_path / "release"
    assert stage(out)["hf_configs"] == 30
    card = yaml.safe_load(
        (out / "huggingface/README.md").read_text().split("---")[1]
    )
    assert "license" not in card
    assert not (out / "kaggle/dataset-metadata.json").exists()
    for config in card["configs"]:
        assert (
            out / "huggingface" / config["data_files"][0]["path"]
        ).is_file()
    with pytest.raises(ValueError):
        stage(out)


def test_build(tmp_path):
    build(tmp_path)
    assert len(list((tmp_path / "figures").glob("*.pdf"))) == 5
    assert len(list((tmp_path / "figures").glob("*.png"))) == 5
    assert (
        json.loads((tmp_path / "metrics.json").read_text())["historical"]["n"]
        == 24
    )


def test_optional_warehouse(tmp_path):
    duckdb = pytest.importorskip("duckdb")
    from cd1928.warehouse import materialize

    build(tmp_path / "analysis")
    db = tmp_path / "test.duckdb"
    materialize(tmp_path / "analysis", db)
    with duckdb.connect(str(db), read_only=True) as con:
        assert (
            con.execute(
                "SELECT count(*) FROM reconstructed.annual_series"
            ).fetchone()[0]
            == 24
        )
