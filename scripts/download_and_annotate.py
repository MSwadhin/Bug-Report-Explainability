#!/usr/bin/env python3
"""
Download bug reports from Red Hat Bugzilla REST API and annotate with Ollama.

Steps:
  1. Read merged_annotations.xlsx for unique Bug IDs
  2. Fetch bug summary + comments from bugzilla.redhat.com/rest
  3. Save raw reports to Dataset/bug_reports/<id>.json
  4. Send each report to Ollama for annotation
  5. Save results to Dataset/llm_annotations.xlsx

Usage:
  cd Bug-Report-Explainability
  python3 scripts/download_and_annotate.py
"""

import json
import re
import time
import pandas as pd
import requests
from pathlib import Path

# ── Config ──────────────────────────────────────────────────────────────────
BUGZILLA_API = "https://bugzilla.redhat.com/rest"
OLLAMA_URL   = "http://localhost:11434"
OLLAMA_MODEL = "gpt-oss:120b-cloud"

MERGED_FILE   = "Dataset/merged_annotations.xlsx"
REPORTS_DIR   = Path("Dataset/bug_reports")
OUTPUT_FILE   = "Dataset/llm_annotations.xlsx"
PROMPT_FILE   = "Dataset/prompts/annotation_prompt.md"

FETCH_DELAY  = 1.0   # seconds between Bugzilla requests (be polite)
OLLAMA_DELAY = 0.5   # seconds between Ollama calls

BUGZILLA_FIELDS = "summary,status,resolution,severity,priority,component,description"


# ── Bugzilla helpers ─────────────────────────────────────────────────────────

def fetch_bug(bug_id: int) -> dict:
    """Return a dict with summary + first comment (description) + all comments."""
    cache = REPORTS_DIR / f"{bug_id}.json"
    if cache.exists():
        with open(cache) as f:
            return json.load(f)

    # Bug metadata
    r = requests.get(f"{BUGZILLA_API}/bug/{bug_id}",
                     params={"include_fields": BUGZILLA_FIELDS},
                     timeout=30)
    r.raise_for_status()
    meta = r.json()["bugs"][0]

    # Comments (description is comment 0)
    time.sleep(FETCH_DELAY)
    r2 = requests.get(f"{BUGZILLA_API}/bug/{bug_id}/comment", timeout=30)
    r2.raise_for_status()
    comments = r2.json()["bugs"][str(bug_id)]["comments"]

    report = {
        "id":          bug_id,
        "summary":     meta.get("summary", ""),
        "status":      meta.get("status", ""),
        "resolution":  meta.get("resolution", ""),
        "severity":    meta.get("severity", ""),
        "priority":    meta.get("priority", ""),
        "component":   meta.get("component", ""),
        "description": comments[0]["text"] if comments else "",
        "comments":    [c["text"] for c in comments[1:6]],  # up to 5 follow-ups
    }

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(cache, "w") as f:
        json.dump(report, f, indent=2)

    return report


def format_bug_report(report: dict) -> str:
    """Return only bug description text for LLM annotation."""
    return str(report.get("description", ""))[:4000]


def parse_bug_id(raw_id) -> int:
    """Parse bug ID from numeric cells or Bugzilla URL strings."""
    if pd.isna(raw_id):
        raise ValueError("empty bug id")

    text = str(raw_id).strip()

    # Direct numeric value (e.g., 126300, 126300.0)
    try:
        return int(float(text))
    except ValueError:
        pass

    # Bugzilla URL or free text containing id=12345
    match = re.search(r"id=(\d+)", text)
    if match:
        return int(match.group(1))

    # Fallback: first long digit sequence in string
    match = re.search(r"(\d{3,})", text)
    if match:
        return int(match.group(1))

    raise ValueError(f"invalid bug id format: {text}")


# ── Ollama helpers ────────────────────────────────────────────────────────────

def load_prompt() -> str:
    with open(PROMPT_FILE) as f:
        return f.read()


def call_ollama(report_text: str, prompt_template: str) -> str:
    payload = {
        "model":   OLLAMA_MODEL,
        "prompt":  prompt_template.format(bug_report_content=report_text),
        "stream":  False,
        "options": {"temperature": 0.1},
    }
    try:
        r = requests.post(f"{OLLAMA_URL}/api/generate", json=payload, timeout=120)
        return r.json().get("response", "No response") if r.ok else f"HTTP {r.status_code}: {r.text[:200]}"
    except requests.ConnectionError:
        return "ERROR: Ollama not reachable – run `ollama serve`"
    except Exception as e:
        return f"ERROR: {e}"


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print("Bug Report Download + Annotation Pipeline")
    print("=" * 50)

    # Verify Ollama
    try:
        requests.get(f"{OLLAMA_URL}/api/tags", timeout=5).raise_for_status()
        print(f"Ollama OK ({OLLAMA_MODEL})")
    except Exception:
        print(f"Cannot reach Ollama at {OLLAMA_URL}. Run: ollama serve")
        return

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_excel(MERGED_FILE)
    print(f"Loaded {len(df)} rows, {df['Bug Id'].nunique()} unique bug IDs")

    prompt = load_prompt()
    records = []

    for i, (_, row) in enumerate(df.iterrows()):
        raw_id = row.get("Bug Id")
        if pd.isna(raw_id):
            continue

        try:
            bug_id = parse_bug_id(raw_id)
        except ValueError as e:
            print(f"[{i+1}/{len(df)}] Skipping row: {e}")
            continue

        print(f"[{i+1}/{len(df)}] Bug {bug_id} ...", end=" ", flush=True)

        # Fetch from Bugzilla (uses cache if already downloaded)
        try:
            report = fetch_bug(bug_id)
            report_text = format_bug_report(report)
            time.sleep(FETCH_DELAY)
        except Exception as e:
            report_text = ""
            print(f"fetch error ({e})", end=" ")

        # Annotate with Ollama
        annotation = call_ollama(report_text, prompt)
        time.sleep(OLLAMA_DELAY)

        rec = dict(row)
        rec["bug_report_text"]      = report_text
        rec["llm_annotation"]       = annotation
        rec["annotation_timestamp"] = pd.Timestamp.now().isoformat()
        records.append(rec)

        print("done")

    out = pd.DataFrame(records)
    out.to_excel(OUTPUT_FILE, index=False)
    print(f"\nSaved {len(out)} rows -> {OUTPUT_FILE}")
    print(f"Raw reports cached in {REPORTS_DIR}/")


if __name__ == "__main__":
    main()
