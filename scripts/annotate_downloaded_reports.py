#!/usr/bin/env python3
"""
Annotate downloaded bug reports with Ollama.

Usage:
  cd Bug-Report-Explainability
  python3 scripts/annotate_downloaded_reports.py
"""

import json
import re
import time
from pathlib import Path

import pandas as pd
import requests

OLLAMA_URL = "http://localhost:11434"
OLLAMA_MODEL = "gpt-oss:120b-cloud"
MERGED_FILE = "Dataset/merged_annotations.xlsx"
REPORTS_DIR = Path("Dataset/bug_reports")
OUTPUT_FILE = "Dataset/llm_annotations.xlsx"
PROMPT_FILE = "Dataset/prompts/annotation_prompt.md"

OLLAMA_DELAY = 0.5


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


def load_prompt():
    with open(PROMPT_FILE, "r") as f:
        return f.read()


def load_report(bug_id):
    report_path = REPORTS_DIR / f"{bug_id}.json"
    if not report_path.exists():
        raise FileNotFoundError(f"missing cached report: {report_path}")
    with open(report_path, "r") as f:
        return json.load(f)


def format_bug_report(report):
    # LLM should only see the bug description text.
    return str(report.get("description", ""))[:4000]


def call_ollama(report_text, prompt_template):
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt_template.format(bug_report_content=report_text),
        "stream": False,
        "options": {"temperature": 0.1},
    }
    try:
        resp = requests.post(f"{OLLAMA_URL}/api/generate", json=payload, timeout=120)
        if resp.ok:
            return resp.json().get("response", "No response")
        return f"HTTP {resp.status_code}: {resp.text[:200]}"
    except requests.ConnectionError:
        return "ERROR: Ollama not reachable. Run: ollama serve"
    except Exception as e:
        return f"ERROR: {e}"


def row_bug_id(row):
    for col in ["Bug Id", "Bug Link"]:
        if col in row:
            try:
                return parse_bug_id(row.get(col))
            except Exception:
                continue
    raise ValueError("row has no parseable bug id")


def main():
    print("Annotate Downloaded Bug Reports")
    print("=" * 40)

    try:
        requests.get(f"{OLLAMA_URL}/api/tags", timeout=5).raise_for_status()
        print(f"Ollama OK ({OLLAMA_MODEL})")
    except Exception:
        print(f"Cannot reach Ollama at {OLLAMA_URL}. Run: ollama serve")
        return

    df = pd.read_excel(MERGED_FILE)
    prompt = load_prompt()

    records = []
    missing = 0

    for idx, (_, row) in enumerate(df.iterrows(), start=1):
        try:
            bug_id = row_bug_id(row)
        except Exception as e:
            print(f"[{idx}/{len(df)}] skip row ({e})")
            continue

        print(f"[{idx}/{len(df)}] Bug {bug_id} ...", end=" ", flush=True)

        try:
            report = load_report(bug_id)
            report_text = format_bug_report(report)
        except Exception as e:
            report_text = ""
            missing += 1
            print("missing", end=" ")

        annotation = call_ollama(report_text, prompt)
        time.sleep(OLLAMA_DELAY)

        rec = dict(row)
        rec["bug_id_parsed"] = bug_id
        rec["bug_report_text"] = report_text
        rec["llm_annotation"] = annotation
        rec["annotation_timestamp"] = pd.Timestamp.now().isoformat()
        records.append(rec)

        print("done")

    out = pd.DataFrame(records)
    out.to_excel(OUTPUT_FILE, index=False)

    print("\nDone")
    print(f"Rows annotated: {len(out)}")
    print(f"Rows missing cached reports: {missing}")
    print(f"Saved: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
