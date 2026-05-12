#!/usr/bin/env python3
"""
Build one JSON file per bug report by combining:
1) Downloaded bug report data from Dataset/bug_reports/<id>.json
2) Human annotation rows from Dataset/merged_annotations.xlsx

Output:
  Dataset/bug_dataset_json/<bug_id>.json
  Dataset/bug_dataset_manifest.csv
"""

import json
import re
from pathlib import Path

import pandas as pd

MERGED_FILE = Path("Dataset/merged_annotations.xlsx")
REPORTS_DIR = Path("Dataset/bug_reports")
OUTPUT_DIR = Path("Dataset/bug_dataset_json")
MANIFEST_FILE = Path("Dataset/bug_dataset_manifest.csv")


def parse_bug_id(raw_value):
    if pd.isna(raw_value):
        raise ValueError("empty bug id")

    text = str(raw_value).strip()

    # Numeric cell
    try:
        return int(float(text))
    except ValueError:
        pass

    # URL with query id
    match = re.search(r"id=(\d+)", text)
    if match:
        return int(match.group(1))

    # Fallback to a long number sequence
    match = re.search(r"(\d{3,})", text)
    if match:
        return int(match.group(1))

    raise ValueError(f"invalid bug id format: {text}")


def row_bug_id(row):
    for col in ["Bug Id", "Bug Link"]:
        if col in row.index:
            try:
                return parse_bug_id(row.get(col))
            except Exception:
                continue
    raise ValueError("row has no parseable bug id")


def clean_value(value):
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        try:
            return value.item()
        except Exception:
            pass
    return value


def build_human_annotation(row):
    # Keep all current human annotation columns except id/link (stored separately)
    fields = {
        "source_file": clean_value(row.get("_source_file")),
        "root_cause": clean_value(row.get("What is the root cause??")),
        "factual_evidence": clean_value(row.get("Why with (factual evidence)?")),
        "conceptual_reasoning": clean_value(row.get(" Conceptual reasoning??")),
        "source_code_available": clean_value(row.get("Source code available?")),
        "steps_to_reproduce_available": clean_value(row.get("steps to reproduce available?")),
        "steps_of_reproduction": clean_value(row.get("What are the steps of reproduction?")),
        "input_test_case": clean_value(row.get("Input/test case?")),
        "is_bug_concurrent": clean_value(row.get("Is this bug concurrent?")),
        "why_concurrent": clean_value(row.get("why is it concurrent?\n")),
        "bug_or_not": clean_value(row.get("bug/not a bug")),
        "additional_notes": clean_value(row.get("addl. notes")),
        "legacy_extra": clean_value(row.get("Unnamed: 10")),
    }

    # Drop keys with None values to keep JSON compact
    return {k: v for k, v in fields.items() if v is not None}


def main():
    if not MERGED_FILE.exists():
        raise FileNotFoundError(f"Missing merged file: {MERGED_FILE}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_excel(MERGED_FILE)

    grouped = {}
    skipped_rows = 0

    for _, row in df.iterrows():
        try:
            bug_id = row_bug_id(row)
        except Exception:
            skipped_rows += 1
            continue

        item = grouped.setdefault(
            bug_id,
            {
                "bug_id": bug_id,
                "bug_link_value": clean_value(row.get("Bug Link")),
                "bug_report": None,
                "human_annotations": [],
            },
        )

        item["human_annotations"].append(build_human_annotation(row))

    manifest_rows = []

    for bug_id in sorted(grouped.keys()):
        report_path = REPORTS_DIR / f"{bug_id}.json"
        report_data = None
        if report_path.exists():
            with open(report_path, "r") as f:
                report_data = json.load(f)

        record = grouped[bug_id]
        record["bug_report"] = report_data

        out_file = OUTPUT_DIR / f"{bug_id}.json"
        with open(out_file, "w") as f:
            json.dump(record, f, indent=2)

        manifest_rows.append(
            {
                "bug_id": bug_id,
                "annotations_count": len(record["human_annotations"]),
                "has_downloaded_report": report_data is not None,
                "output_file": str(out_file),
            }
        )

    manifest_df = pd.DataFrame(manifest_rows)
    manifest_df.to_csv(MANIFEST_FILE, index=False)

    total_bugs = len(manifest_rows)
    with_reports = int(manifest_df["has_downloaded_report"].sum()) if total_bugs else 0

    print("Build completed")
    print(f"Total bug JSON files: {total_bugs}")
    print(f"With downloaded reports: {with_reports}")
    print(f"Without downloaded reports: {total_bugs - with_reports}")
    print(f"Skipped spreadsheet rows: {skipped_rows}")
    print(f"Output dir: {OUTPUT_DIR}")
    print(f"Manifest: {MANIFEST_FILE}")


if __name__ == "__main__":
    main()
