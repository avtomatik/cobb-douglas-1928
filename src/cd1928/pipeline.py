"""Reconstruct published series without replacing original transcriptions."""

import json
from pathlib import Path

import pandas as pd

from .data import RESOURCES, load_tables, validate
from .model import fit_log_ols, production


def reconstruct(
    raw: dict[str, pd.DataFrame],
) -> tuple[dict, pd.DataFrame, dict]:
    t = {name: df.copy() for name, df in raw.items()}

    def get(prefix):
        return next(d for name, d in t.items() if name.startswith(prefix))

    a = get("p142")
    a["capital_total_musd"] = a.buildings_value_musd + a.machinery_value_musd
    a = get("p144")
    a["specified_capital_goods_pct"] = (
        100
        * a.specified_capital_goods_value_musd
        / a.specified_capital_goods_value_musd.sum()
    ).round(1)
    c, l, p = get("p145"), get("p148"), get("p149")  # NOQA:E741
    c["total_fixed_capital_1880_dollars"] = (
        4062 + c.annual_increase_1880usd_musd.cumsum()
    )
    c["capital_index_1899_100"] = (
        (100 * c.total_fixed_capital_1880_dollars / 4449).round().astype(int)
    )
    l["employment_index_1899_100"] = (
        (100 * l.employment_thousands / 4713).round().astype(int)
    )
    s = pd.DataFrame({"year": range(1899, 1923)})
    for frame, col, name in [
        (c, "capital_index_1899_100", "capital"),
        (l, "employment_index_1899_100", "labor"),
        (p, "manufacturing_output_index", "output"),
    ]:
        s = s.merge(
            frame[["year", col]].rename(columns={col: name}),
            on="year",
            how="left",
            validate="one_to_one",
        )
    if (
        s.isna().any().any()
        or (s[["capital", "labor", "output"]] <= 0).any().any()
    ):
        raise ValueError("Incomplete or invalid historical inputs")
    s["product_calculated"] = production(s.labor, s.capital)
    s["product_calculated_two_thirds"] = production(
        s.labor, s.capital, labor_exponent=2 / 3
    )
    for name in ("product_calculated", "product_calculated_two_thirds"):
        s[name + "_error_pct"] = 100 * (s[name] - s.output) / s.output
    for name in ("output", "product_calculated"):
        trend = s[name].rolling(3, center=True, min_periods=3).mean()
        s[name + "_trend"] = trend
        s[name + "_gap_index_points"] = s[name] - trend
        # Chart III expresses the same direction as Table VII in percentage units.
        s[name + "_chart_gap_pct"] = 100 * (s[name] - trend) / trend
    s["labor_to_capital"] = s.labor / s.capital
    s["output_per_labor"] = s.output / s.labor
    s["output_per_capital"] = s.output / s.capital
    s["imputed_marginal_labor"] = 0.75 * s.output_per_labor
    s["imputed_marginal_capital"] = 0.25 * s.output_per_capital
    a = get("p152")
    t[next(k for k in t if k.startswith("p152"))] = a.merge(
        s[
            [
                "year",
                "product_calculated",
                "output",
                "product_calculated_error_pct",
            ]
        ],
        on="year",
        validate="one_to_one",
    ).rename(columns={"output": "product_recorded"})
    a = get("p152")
    a["product_pct_deviation"] = -a.pop("product_calculated_error_pct")
    # Preserve exact computation; display rounding is never used for the model itself.
    a = get("p162")
    a["price_ratio_mfg_to_all_index"] = (
        100 * a.price_mfg_index / a.price_all_commodities_index
    ).round()
    a["value_product_total_index"] = (
        p.set_index("year")
        .manufacturing_output_index.reindex(a.year)
        .to_numpy()
        * a.price_ratio_mfg_to_all_index
        / 100
    ).round()
    a = get("p164")
    productivity = get("p163_t10")
    t[next(k for k in t if k.startswith("p164"))] = a.merge(
        productivity, on="year", validate="one_to_one"
    )
    a = get("p164")
    a["real_wages_deviation_from_productivity_pct"] = (
        100
        * (a.real_wages_index - a.value_product_per_worker_index)
        / a.value_product_per_worker_index
    )
    t["t05_factor_proportions"] = s[["year", "labor_to_capital"]].assign(
        labor_to_capital_index_1899_100=100 * s.labor_to_capital
    )
    t["t07_trend_deviations"] = s[
        [
            "year",
            "output_gap_index_points",
            "product_calculated_gap_index_points",
        ]
    ].dropna()
    t["t08_alternative_exponent"] = s[
        [
            "year",
            "output",
            "product_calculated_two_thirds",
            "product_calculated_two_thirds_error_pct",
        ]
    ].assign(table_deviation_pct=-s.product_calculated_two_thirds_error_pct)
    fit = fit_log_ols(s)
    s["product_log_ols"] = production(
        s.labor,
        s.capital,
        labor_exponent=fit["labor_exponent"],
        scale=fit["scale"],
    )
    metrics = {
        "historical": {
            "labor_exponent": 0.75,
            "capital_exponent": 0.25,
            "scale": 1.01,
            "n": len(s),
            "mean_absolute_percentage_error": float(
                s.product_calculated_error_pct.abs().mean()
            ),
            "correlation_levels": float(s.output.corr(s.product_calculated)),
            "correlation_centered_gaps": float(
                s.output_gap_index_points.corr(
                    s.product_calculated_gap_index_points
                )
            ),
        },
        "modern_fit": fit,
    }
    return t, s, metrics


def compare_printed(s: pd.DataFrame) -> pd.DataFrame:
    ref = pd.read_csv(RESOURCES / "printed_reference.csv")
    a = ref.merge(
        s[["year", "capital", "labor", "product_calculated"]],
        on="year",
        validate="one_to_one",
    )
    for key, col in [
        ("capital", "capital"),
        ("labor", "labor"),
        ("product", "product_calculated"),
    ]:
        a[key + "_difference"] = (
            a[col].round().astype(int) - a[key + "_printed"]
        )
    return a


def build(out: Path) -> dict:
    validate()
    out.mkdir(parents=True, exist_ok=True)
    tables, s, metrics = reconstruct(load_tables())
    table_dir = out / "tables"
    table_dir.mkdir(exist_ok=True)
    for name, df in tables.items():
        df.to_csv(table_dir / f"{name}.csv", index=False)
    s.to_csv(out / "annual_series.csv", index=False)
    compare_printed(s).to_csv(out / "printed_comparison.csv", index=False)
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    from .plots import render

    render(s, out / "figures")
    return metrics
