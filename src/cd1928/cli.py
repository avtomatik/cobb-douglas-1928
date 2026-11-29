"""Command-line interface."""

import argparse
import json
from pathlib import Path

from .data import validate
from .pipeline import build


def main():
    parser = argparse.ArgumentParser(prog="cd1928")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("validate")
    check.add_argument("--parquet", action="store_true")
    make = sub.add_parser("build")
    make.add_argument("--out", type=Path, default=Path("build"))
    export = sub.add_parser("export")
    export.add_argument("--out", type=Path, default=Path("build/distribution"))
    export.add_argument(
        "--license",
        choices=["cc0-1.0", "cc-by-4.0"],
        help="Only after confirming rights",
    )
    export.add_argument(
        "--owner", help="Actual Kaggle username; required for licensed export"
    )
    warehouse = sub.add_parser("warehouse")
    warehouse.add_argument("--build-dir", type=Path, default=Path("build"))
    warehouse.add_argument(
        "--database", type=Path, default=Path("build/cobb_douglas.duckdb")
    )
    args = parser.parse_args()
    if args.command == "validate":
        result = validate(check_parquet=args.parquet)
    elif args.command == "build":
        result = build(args.out)
    elif args.command == "warehouse":
        from .warehouse import materialize

        materialize(args.build_dir, args.database)
        result = {"database": str(args.database)}
    else:
        from .distribution import stage

        if args.license and not args.owner:
            parser.error("--owner is required with --license")
        result = stage(args.out, license_id=args.license, owner=args.owner)
    print(json.dumps(result, indent=2))
