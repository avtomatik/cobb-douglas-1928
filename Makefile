.PHONY: data test validate export warehouse

data:
	uv run cd1928 build

test:
	uv run pytest

validate:
	uv run cd1928 validate --parquet

export:
	uv run cd1928 export

warehouse:
	uv run --extra warehouse cd1928 warehouse
