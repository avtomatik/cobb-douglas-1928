# Contributing

Open an issue with the paper page, table, year, column, old value, proposed value and evidence.
Never rewrite an original Parquet file in place: retain the original as provenance and record corrections
in a new version. Add regression tests and update catalog metadata and hashes for approved new inputs.
Run `uv run pytest`, `uv run cd1928 validate --parquet` and `uv run cd1928 build` before review.
Separate scientific changes from formatting. Do not introduce third-party data without rights review.
