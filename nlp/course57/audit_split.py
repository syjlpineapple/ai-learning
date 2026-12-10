"""Read-only duplicate and label audit for development rows in a split manifest."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd


def audit(csv_path: Path, manifest_path: Path) -> dict:
    manifest = pd.read_csv(manifest_path, usecols=["row_id", "split"], dtype={"row_id": int, "split": str})
    manifest = manifest.sort_values("row_id", ignore_index=True)
    if manifest["row_id"].tolist() != list(range(len(manifest))):
        raise ValueError("Manifest row_id values must uniquely cover the original CSV rows from zero.")
    if set(manifest["split"]) != {"train", "validation", "test"}:
        raise ValueError("Manifest must contain train, validation, and test splits.")
    test_rows = set(manifest.loc[manifest["split"].eq("test"), "row_id"])
    members = manifest.loc[manifest["split"].ne("test")].reset_index(drop=True)
    # The CSV parser skips the test records before returning review and label values.
    dev = pd.read_csv(
        csv_path, engine="c", usecols=["review", "label"], dtype=str, keep_default_na=False,
        skiprows=lambda index: index > 0 and (index - 1) in test_rows,
    )
    if len(dev) != len(members):
        raise ValueError("CSV and manifest disagree about the number of development rows.")
    if not set(dev["label"]) <= {"0", "1"}:
        raise ValueError("Expected binary 0/1 labels in the development rows.")
    dev["split"] = members["split"]
    dev["normalized"] = dev["review"].str.split().str.join(" ")
    nonempty = dev.loc[dev["normalized"].ne("")]
    by_split = {}
    for split in ("train", "validation"):
        rows = nonempty.loc[nonempty["split"].eq(split)]
        groups = rows.groupby("normalized")["label"].agg(["size", "nunique"])
        by_split[split] = {
            "rows": int(dev["split"].eq(split).sum()),
            "duplicate_groups": int(groups["size"].gt(1).sum()),
            "conflicting_label_groups": int(groups["nunique"].gt(1).sum()),
        }
    groups = nonempty.groupby("normalized").agg(splits=("split", "nunique"), labels=("label", "nunique"))
    overlaps = groups.loc[groups["splits"].gt(1)]
    return {
        **by_split,
        "empty_reviews": len(dev) - len(nonempty),
        "train_validation_overlap_groups": len(overlaps),
        "train_validation_conflicting_label_groups": int(overlaps["labels"].gt(1).sum()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.csv, args.manifest), ensure_ascii=False, indent=2))
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
