"""Monochrome, journal-inspired analytical reconstructions (not facsimiles)."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def render(s, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    with plt.rc_context(
        {
            "font.family": "serif",
            "font.size": 11,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.dpi": 150,
        }
    ):

        def chart(name, title, y_label, curves, *, log=False, zero=False):
            fig, ax = plt.subplots(figsize=(7, 4.4), layout="constrained")
            styles = [
                ("-", "o", "black"),
                ("--", "s", "white"),
                ("-.", "^", "white"),
            ]
            for (col, label), (line, marker, fill) in zip(curves, styles):
                ax.plot(
                    s.year,
                    s[col],
                    label=label,
                    color="black",
                    linestyle=line,
                    marker=marker,
                    markerfacecolor=fill,
                    markersize=3.5,
                )
            if log:
                ax.set_yscale("log")
                ax.set_yticks(
                    [75, 100, 150, 200, 300, 400, 500],
                    labels=[75, 100, 150, 200, 300, 400, 500],
                )
            if zero:
                ax.axhline(0, color="0.5", linewidth=0.7)
            ax.set(
                title=title,
                xlabel="Year",
                ylabel=y_label,
                xlim=(1898.5, 1922.5),
            )
            ax.set_xticks(range(1899, 1923, 3))
            ax.grid(axis="y", color="0.85", linewidth=0.5)
            if len(curves) > 1:
                ax.legend(frameon=False)
            save(fig, name)

        def save(fig, name):
            fig.savefig(
                out / (name + ".pdf"),
                metadata={"CreationDate": None, "ModDate": None},
            )
            fig.savefig(out / (name + ".png"), dpi=180)
            plt.close(fig)

        chart(
            "chart-1",
            "I. Progress in manufacturing, 1899–1922",
            "Index (1899 = 100)",
            [
                ("capital", "Fixed capital"),
                ("labor", "Labor force"),
                ("output", "Physical product"),
            ],
            log=True,
        )
        chart(
            "chart-2",
            "II. Theoretical and actual production",
            "Index (1899 = 100)",
            [("output", "Recorded"), ("product_calculated", "1928 formula")],
            log=True,
        )
        chart(
            "chart-3",
            "III. Deviations from centered three-year trends",
            "(Series − trend) / trend (%)",
            [
                ("output_chart_gap_pct", "Recorded"),
                ("product_calculated_chart_gap_pct", "Calculated"),
            ],
            zero=True,
        )
        chart(
            "chart-4",
            "IV. Computed versus recorded product",
            "(Computed − recorded) / recorded (%)",
            [("product_calculated_error_pct", "Deviation")],
            zero=True,
        )
        fig, ax = plt.subplots(figsize=(5.5, 6), layout="constrained")
        x = np.linspace(s.labor_to_capital.min() * 0.9, 1.05, 200)
        ml, mc = 100 * x ** (-0.25), 100 * x**0.75
        ax.plot(100 * x, ml, "k-", label="Model: marginal labor")
        ax.plot(100 * x, mc, "k--", label="Model: marginal capital")
        ax.scatter(
            100 * s.labor_to_capital,
            100 * s.output_per_labor,
            marker="o",
            facecolors="none",
            edgecolors="black",
            label="Imputed labor",
        )
        ax.scatter(
            100 * s.labor_to_capital,
            100 * s.output_per_capital,
            marker="s",
            color="black",
            s=20,
            label="Imputed capital",
        )
        ax.set(
            title="V. Relative marginal productivities",
            xlabel="L / C (1899 = 100)",
            ylabel="Marginal productivity index (1899 = 100)",
        )
        ax.legend(frameon=False)
        save(fig, "chart-5")
