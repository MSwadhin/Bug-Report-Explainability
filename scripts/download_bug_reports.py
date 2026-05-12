#!/usr/bin/env python3
"""
Download bug reports from Red Hat Bugzilla and cache them as JSON files.

Usage:
  cd Bug-Report-Explainability
  python3 scripts/download_bug_reports.py
"""

import json
import re
import time
from pathlib import Path

import pandas as pd
import requests

BUGZILLA_API = "https://bugzilla.redhat.com/rest"
MERGED_FILE = "Dataset/merged_annotations.xlsx"
REPORTS_DIR = Path("Dataset/bug_reports")
INDEX_FILE = "Dataset/bug_report_index.csv"

FETCH_DELAY = 1.0
BUGZILLA_FIELDS = "summary,status,resolution,severity,priority,component,description"


def parse_bug_id(raw_value):
    if pd.isna(raw_value):
        raise ValueError("empty bug id")

    text = str(raw_value).strip()

    try:
        return int(float(text))
    except ValueError:
        pass

    match = re.search(r"id=(\d+)", text)
    if match:
        return int(match.group(1))

    match = re.search(r"(\d{3,})", text)
    if match:
        return int(match.group(1))

    raise ValueError(f"invalid bug id format: {text}")


def fetch_bug(bug_id):
    cache_path = REPORTS_DIR / f"{bug_id}.json"
    if cache_path.exists():
        with open(cache_path, "r") as f:
            return json.load(f), True

    meta_resp = requests.get(
        f"{BUGZILLA_API}/bug/{bug_id}",
        params={"include_fields": BUGZILLA_FIELDS},
        timeout=30,
    )
    meta_resp.raise_for_status()
    bugs = meta_resp.json().get("bugs", [])
    if not bugs:
        raise RuntimeError("bug not found")
    meta = bugs[0]

    time.sleep(FETCH_DELAY)

    comment_resp = requests.get(f"{BUGZILLA_API}/bug/{bug_id}/comment", timeout=30)
    comment_resp.raise_for_status()
    comments = comment_resp.json().get("bugs", {}).get(str(bug_id), {}).get("comments", [])

    report = {
        "id": bug_id,
        "summary": meta.get("summary", ""),
        "status": meta.get("status", ""),
        "resolution": meta.get("resolution", ""),
        "severity": meta.get("severity", ""),
        "priority": meta.get("priority", ""),
        "component": meta.get("component", ""),
        "description": comments[0].get("text", "") if comments else "",
        "comments": [c.get("text", "") for c in comments[1:6]],
    }

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(cache_path, "w") as f:
        json.dump(report, f, indent=2)

    return report, False


def collect_unique_bug_ids(df):
    ids = []
    for _, row in df.iterrows():
        parsed = None
        for col in ["Bug Id", "Bug Link"]:
            if col in row:
                try:
                    parsed = parse_bug_id(row.get(col))
                    break
                except Exception:
                    continue
        if parsed is not None:
            ids.append(parsed)
    return sorted(set(ids))


def main():
    print("Download Bug Reports")
    print("=" * 40)

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_excel(MERGED_FILE)
    bug_ids = collect_unique_bug_ids(df)
    print(f"Found {len(bug_ids)} unique bug IDs")

    rows = []
    downloaded = 0
    cached = 0
    failed = 0

    for idx, bug_id in enumerate(bug_ids, start=1):
        print(f"[{idx}/{len(bug_ids)}] {bug_id} ...", end=" ", flush=True)
        try:
            report, was_cached = fetch_bug(bug_id)
            rows.append(
                {
                    "bug_id": bug_id,
                    "status": "cached" if was_cached else "downloaded",
                    "summary": report.get("summary", ""),
                }
            )
            if was_cached:
                cached += 1
                print("cached")
            else:
                downloaded += 1
                print("downloaded")
            time.sleep(FETCH_DELAY)
        except Exception as e:
            failed += 1
            rows.append({"bug_id": bug_id, "status": f"error: {e}", "summary": ""})
            print(f"error ({e})")

    pd.DataFrame(rows).to_csv(INDEX_FILE, index=False)

    print("\nDone")
    print(f"Downloaded: {downloaded}")
    print(f"Cached: {cached}")
    print(f"Failed: {failed}")
    print(f"Index written: {INDEX_FILE}")
    print(f"Reports folder: {REPORTS_DIR}")


if __name__ == "__main__":
    main()
