"""Read and validate the immutable input data and its catalog."""

import hashlib
import json
from pathlib import Path

import pandas as pd

RESOURCES = Path(__file__).parent / "resources"
RAW = RESOURCES / "raw"


def catalog() -> dict:
    return json.loads((RESOURCES / "catalog.json").read_text(encoding="utf-8"))


def load_tables() -> dict[str, pd.DataFrame]:
    """Load CSV mirrors; retain missing values and textual annotations."""
    return {
        t["id"]: pd.read_csv(
            RAW / t["csv"], keep_default_na=False, na_values=[""]
        )
        for t in catalog()["tables"]
    }


def validate(*, check_parquet: bool = False) -> dict:
    tables = load_tables()
    ids = set()
    for t in catalog()["tables"]:
        d = tables[t["id"]]
        for file, digest in [
            (t["csv"], t["csv_sha256"]),
            (t["parquet"], t["sha256"]),
        ]:
            if hashlib.sha256((RAW / file).read_bytes()).hexdigest() != digest:
                raise ValueError(f"Hash mismatch: {file}")
        columns = [c for c in t["columns"] if c["kind"] != "reconstructed"]
        if (
            list(d.columns) != [c["name"] for c in columns]
            or len(d) != t["rows"]
        ):
            raise ValueError(f"Schema or row count mismatch: {t['id']}")
        if (
            d.year.isna().any()
            or d.year.duplicated().any()
            or not d.year.is_monotonic_increasing
        ):
            raise ValueError(f"Invalid year key: {t['id']}")
        if (d.year.min(), d.year.max()) != (t["year_min"], t["year_max"]):
            raise ValueError(f"Year coverage mismatch: {t['id']}")
        for c in t["columns"]:
            if c.get("series_id"):
                if c["series_id"] in ids:
                    raise ValueError(
                        f"Duplicate series identifier: {c['series_id']}"
                    )
                ids.add(c["series_id"])
            if c["kind"] == "reconstructed":
                continue
            s = d[c["name"]]
            if not c["nullable"] and s.isna().any():
                raise ValueError(f"Unexpected null: {t['id']}.{c['name']}")
            if c["dtype"] in {
                "integer",
                "number",
            } and not pd.api.types.is_numeric_dtype(s):
                raise ValueError(f"Non-numeric column: {c['name']}")
        if check_parquet:
            p = pd.read_parquet(RAW / t["parquet"], engine="pyarrow")
            pd.testing.assert_frame_equal(
                d, p, check_dtype=False, check_exact=True
            )
    return {
        "tables": len(tables),
        "rows": sum(map(len, tables.values())),
        "series": len(ids),
        "parquet_crosscheck": check_parquet,
    }
