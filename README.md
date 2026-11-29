# Cobb–Douglas 1928

**Historical data and reproducible analysis of a foundational production-function paper.**

A compact open-research project curated by Alexander Mikhailov, based on Cobb & Douglas,
*A Theory of Production* (1928), American Economic Review 18(1), Supplement, pp. 139–165.
[Read the original article scan](https://msuweb.montclair.edu/~lebelp/CobbDouglasProdAER1928.pdf).

This release candidate (`0.2.0`) preserves 13 original Parquet extracts and provides CSV mirrors,
16 reconstructed tables/extracts (including Tables V, VII and VIII), a 24-year modeling series,
publication-quality monochrome charts, a runnable notebook and a provenance catalog.
It is intended for economic historians, econometrics teachers and data scientists interested
in the origins of empirical production functions—not as a large-scale machine-learning benchmark.

## Quick start

Install [uv](https://docs.astral.sh/uv/) and Python 3.12 or later. From the repository root:

```sh
uv sync
uv run cd1928 validate --parquet
uv run cd1928 build
uv run pytest
```

The first `uv sync` generates `uv.lock`; review and commit it before tagging a release.
A refreshed lock could not be generated in the offline development environment.
For a lighter local build without Arrow, `uv sync --no-dev` and `uv run cd1928 validate` suffice.

The build writes CSVs, metrics and five PDF/PNG charts to `build/`. No source data is changed.
For SQL exploration: `uv sync --extra warehouse`, then `uv run cd1928 warehouse`.
For interactive work: `uv sync --extra notebook`, then `uv run jupyter lab notebooks/`.

```python
from cd1928.data import load_tables
from cd1928.pipeline import reconstruct

tables, annual, metrics = reconstruct(load_tables())
print(annual[["year", "capital", "labor", "output", "product_calculated"]])
print(metrics)
```

## The scientific result

The historical specification is `P' = 1.01 L^0.75 C^0.25`, with labor, capital and output
indexes on 1899 = 100. The reconstructed fit has 4.1698% mean absolute percentage error,
0.97046 level correlation and 0.94256 correlation of centered trend gaps. The separate modern
constant-returns log-OLS fit estimates a labor exponent of 0.74587. Neither model establishes
causality. The original article's headline statistics are closely reproduced; its rounded
printed Table VI output is not reproduced cell for cell. See [audit](docs/REPLICATION.md).

![Reconstructed production curves](docs/chart-2.png)

## Data design

| Layer | Location | Meaning |
|---|---|---|
| Immutable source | `src/cd1928/resources/raw/` | Original Parquet bytes and CSV mirrors |
| Catalog | `src/cd1928/resources/catalog.json` | Labels, source page, units, keys, hashes, derived formulas |
| Printed comparison | `src/cd1928/resources/printed_reference.csv` | Selected published values, separately transcribed |
| Reconstructed | `build/tables/` | Source extracts with derived columns and three additional tables |
| Analysis | `build/annual_series.csv` | Complete 1899–1922 annual modeling panel |
| Figures | `build/figures/` | Monochrome analytical charts; not scans |

The legacy supplementary Douglas and US Census extracts are excluded from this release candidate
pending an independent provenance and rights audit. The older dbt workflow is superseded by one
small Python pipeline; optional DuckDB materialization preserves SQL access. See [migration](docs/MIGRATION.md).

## Distribution and citation

`uv run cd1928 export` stages local draft Hugging Face, Kaggle and Zenodo folders without making
network calls. See [publication guide](docs/PUBLISHING.md) for the license gate and upload steps.
Cite both the original economists and the dataset curator using [CITATION.cff](CITATION.cff).

## License and contributions

MIT covers software only. The historical source and digitized data have separate rights considerations;
no new data license is asserted yet. See [DATA_LICENSE.md](DATA_LICENSE.md).
Corrections with source page and row evidence are welcome; never silently alter a historical value.
See [CONTRIBUTING.md](CONTRIBUTING.md).
