#!/usr/bin/env python3
"""
Annotate bug reports using Ollama.

Steps:
  1. Load merged annotations file
  2. Build bug report text from each row
  3. Send to Ollama for LLM annotation
  4. Save results to llm_annotations.xlsx

Usage:
  # Terminal 1
  ollama serve

  # Terminal 2
  cd Bug-Report-Explainability
  python3 scripts/collect_and_annotate.py
"""

import pandas as pd
import requests
import time

OLLAMA_URL   = "http://localhost:11434"
OLLAMA_MODEL = "gpt-oss:120b-cloud"
MERGED_FILE  = "Dataset/merged_annotations.xlsx"
OUTPUT_FILE  = "Dataset/llm_annotations.xlsx"
PROMPT_FILE  = "Dataset/prompts/annotation_prompt.md"

ANNOTATION_COLUMNS = [
    "What is the root cause??",
    "Why with (factual evidence)?",
    " Conceptual reasoning??",
    "Source code available?",
    "steps to reproduce available?",
    "What are the steps of reproduction?",
    "Input/test case?",
    "Is this bug concurrent?",
    "why is it concurrent?\n",
]


def load_prompt():
    with open(PROMPT_FILE, "r") as f:
        return f.read()


def build_report_text(row):
    """Turn one spreadsheet row into a readable bug report string."""
    parts = [f"Bug ID: {row.get('Bug Id', 'Unknown')}"]
    for col in ANNOTATION_COLUMNS:
        val = row.get(col)
        if val and pd.notna(val):
            text = str(val).strip()[:500]
            parts.append(f"{col.strip()}: {text}")
    return "\n\n".join(parts)


def call_ollama(report_text, prompt_template):
    """Send report to Ollama and return the annotation string."""
    full_prompt = prompt_template.format(bug_report_content=report_text)
    payload = {
        "model":   OLLAMA_MODEL,
        "prompt":  full_prompt,
        "stream":  False,
        "options": {"temperature": 0.1},
    }
    try:
        r = requests.post(f"{OLLAMA_URL}/api/generate", json=payload, timeout=90)
        if r.ok:
            return r.json().get("response", "No response returned")
        return f"HTTP error {r.status_code}"
    except requests.ConnectionError:
        return "ERROR: Ollama not reachable. Run: ollama serve"
    except Exception as e:
        return f"ERROR: {e}"


def main():
    print("Bug Report Annotation Pipeline (Ollama)")
    print("=" * 50)

    # Verify Ollama is running
    try:
        requests.get(f"{OLLAMA_URL}/api/tags", timeout=5).raise_for_status()
        print(f"Ollama connected at {OLLAMA_URL}")
    except Exception:
        print(f"Cannot reach Ollama at {OLLAMA_URL}")
        print("Start it with:  ollama serve")
        return

    df = pd.read_excel(MERGED_FILE)
    print(f"Loaded {len(df)} bug reports from {MERGED_FILE}")

    prompt = load_prompt()
    records = []

    for i, (_, row) in enumerate(df.iterrows()):
        bug_id = row.get("Bug Id", "?")
        print(f"[{i+1}/{len(df)}] Bug {bug_id} ...", end=" ", flush=True)

        text = build_report_text(row)
        ann  = call_ollama(text, prompt)

        rec = dict(row)
        rec["llm_annotation"]       = ann
        rec["annotation_timestamp"] = pd.Timestamp.now().isoformat()
        records.append(rec)

        print("done")
        time.sleep(0.5)   # avoid hammering the local GPU

    out = pd.DataFrame(records)
    out.to_excel(OUTPUT_FILE, index=False)
    print(f"\nSaved {len(out)} annotations -> {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
