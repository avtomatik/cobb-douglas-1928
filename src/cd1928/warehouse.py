"""Optional DuckDB materialization of generated CSV tables."""

from pathlib import Path

from .data import RAW, catalog


def materialize(build_dir: Path, database: Path):
    import duckdb

    if not (build_dir / "annual_series.csv").exists():
        raise FileNotFoundError("Run cd1928 build first")
    database.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(database)) as con:
        con.execute(
            "CREATE SCHEMA IF NOT EXISTS raw; CREATE SCHEMA IF NOT EXISTS reconstructed"
        )
        # Names are constrained to the source catalog and generated file stems.
        for table in catalog()["tables"]:
            name = table["id"]
            con.execute(
                f'CREATE OR REPLACE TABLE raw."{name}" AS SELECT * FROM read_parquet(?)',
                [str(RAW / table["parquet"])],
            )
        for file in sorted((build_dir / "tables").glob("*.csv")) + [
            build_dir / "annual_series.csv"
        ]:
            if not file.stem.replace("_", "").isalnum():
                raise ValueError(f"Invalid table name: {file.stem}")
            con.execute(
                f'CREATE OR REPLACE TABLE reconstructed."{file.stem}" AS SELECT * FROM read_csv_auto(?)',
                [str(file)],
            )
