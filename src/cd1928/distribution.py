"""Prepare self-contained upload folders; never contact external services."""

import json
import shutil
from pathlib import Path

import yaml

from .data import RAW, RESOURCES, catalog, validate
from .pipeline import build


def stage(
    out: Path, *, license_id: str | None = None, owner: str | None = None
) -> dict:
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"Use an empty output directory: {out}")
    if license_id not in {None, "cc0-1.0", "cc-by-4.0"} or (
        license_id and not owner
    ):
        raise ValueError(
            "A supported data license and actual owner are required for release"
        )
    validate()
    work = out / "analysis"
    build(work)
    hf, kg, zen = (out / name for name in ("huggingface", "kaggle", "zenodo"))
    for folder in (hf, kg, zen):
        folder.mkdir(parents=True)
        shutil.copy(RESOURCES / "catalog.json", folder / "catalog.json")
        shutil.copy(
            RESOURCES / "printed_reference.csv",
            folder / "printed_reference.csv",
        )
    configs = []
    for table in catalog()["tables"]:
        name = table["id"]
        p = hf / "raw" / table["parquet"]
        p.parent.mkdir(exist_ok=True)
        shutil.copy(RAW / table["parquet"], p)
        shutil.copy(RAW / table["csv"], p.with_suffix(".csv"))
        shutil.copy(RAW / table["csv"], kg / f"raw_{name}.csv")
        configs.append(
            {
                "config_name": name,
                "data_files": [
                    {"split": "train", "path": f"raw/{table['csv']}"}
                ],
            }
        )
    for p in sorted((work / "tables").glob("*.csv")):
        dest = hf / "reconstructed" / p.name
        dest.parent.mkdir(exist_ok=True)
        shutil.copy(p, dest)
        shutil.copy(p, kg / f"reconstructed_{p.name}")
        configs.append(
            {
                "config_name": "reconstructed_" + p.stem,
                "data_files": [
                    {"split": "train", "path": f"reconstructed/{p.name}"}
                ],
            }
        )
    for folder in (hf, kg):
        for name in (
            "annual_series.csv",
            "metrics.json",
            "printed_comparison.csv",
        ):
            shutil.copy(work / name, folder / name)
    configs.insert(
        0,
        {
            "config_name": "annual_series",
            "default": True,
            "data_files": [{"split": "train", "path": "annual_series.csv"}],
        },
    )
    body = """# Cobb–Douglas 1928
A historical research dataset reconstructed from Cobb & Douglas, *A Theory of Production*
(American Economic Review, 18(1), Supplement, 1928, pp. 139–165).
[Original article scan](https://msuweb.montclair.edu/~lebelp/CobbDouglasProdAER1928.pdf).
Curated by Alexander Mikhailov. Thirteen transcribed source extracts (234 table rows),
plus reconstructed tables I–XI and a 24-year annual analysis series (1899–1922).
Raw files preserve submitted data, including nulls; reconstructed fields are computational,
not verbatim transcriptions. `catalog.json` records page, labels, formulas, and original hashes.
`printed_reference.csv` is a separate reference transcription for selected published columns.
`printed_comparison.csv` reports differences rather than silently correcting the paper.
The default `annual_series` includes the historical 0.75 labor / 0.25 capital specification
and a separate modern log-OLS fit. HF's `train` split is a storage label, not an ML evaluation split.
Small, trending historical series: no causal inference or forecast benchmark is claimed.
Some source tables remain only partially transcribed; this is not a fully audited facsimile.
Citation: Alexander Mikhailov, *Cobb–Douglas 1928: Historical Data and Replication*, v0.2.0.
Also cite Cobb & Douglas (1928). No DOI has yet been assigned.
"""
    status = (
        f"\nData license selected by uploader: `{license_id}`.\n"
        if license_id
        else "\nDRAFT: data license not confirmed. Do not upload publicly.\n"
    )
    card = {
        "pretty_name": "Cobb–Douglas 1928",
        "language": ["en"],
        "tags": [
            "economics",
            "economic-history",
            "time-series",
            "tabular",
            "econometrics",
        ],
        "configs": configs,
    }
    if license_id:
        card["license"] = license_id
    (hf / "README.md").write_text(
        "---\n"
        + yaml.safe_dump(card, sort_keys=False)
        + "---\n"
        + body
        + status,
        encoding="utf-8",
    )
    (kg / "README.md").write_text(body + status, encoding="utf-8")
    if license_id:
        kaggle_license = {"cc0-1.0": "CC0-1.0", "cc-by-4.0": "CC-BY-4.0"}[
            license_id
        ]
        (kg / "dataset-metadata.json").write_text(
            json.dumps(
                {
                    "title": "Cobb–Douglas 1928: Data and Replication",
                    "id": f"{owner}/cobb-douglas-1928",
                    "licenses": [{"name": kaggle_license}],
                },
                indent=2,
            )
            + "\n"
        )
    shutil.copytree(RAW, zen / "raw")
    shutil.copytree(work, zen / "analysis")
    (zen / "README.md").write_text(body + status, encoding="utf-8")
    (zen / "metadata-draft.json").write_text(
        json.dumps(
            {
                "title": "Cobb–Douglas 1928: Historical Data and Replication",
                "creators": [{"name": "Mikhailov, Alexander"}],
                "version": "0.2.0",
                "upload_type": "dataset",
                "description": body,
                "license": license_id,
            },
            indent=2,
        )
        + "\n"
    )
    return {
        "output": str(out),
        "license_confirmed_by_argument": bool(license_id),
        "hf_configs": len(configs),
        "published": False,
    }
