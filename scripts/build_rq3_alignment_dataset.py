#!/usr/bin/env python3
"""Build binary human-LLM alignment instances from the final dataset."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

import pandas as pd


PACKAGE_ROOT = Path(__file__).resolve().parents[1]

BINARY_FIELDS = [
    {
        "field": "source_code_available",
        "field_label": "Source Code Available",
        "human_col": "human_source_code_available",
        "llm_col": "source_code_available",
        "rq": "RQ1",
        "mode": "yes_no",
    },
    {
        "field": "steps_available",
        "field_label": "Steps to Reproduce Available",
        "human_col": "human_steps_available",
        "llm_col": "steps_available",
        "rq": "RQ2",
        "mode": "yes_no",
    },
    {
        "field": "input_test_available",
        "field_label": "Input/Test Case Available",
        "human_col": "human_input_test_available",
        "llm_col": "input_test_available",
        "rq": "RQ2",
        "mode": "input_test_availability",
    },
    {
        "field": "is_concurrent",
        "field_label": "Is Bug Concurrent",
        "human_col": "human_is_concurrent",
        "llm_col": "is_concurrent",
        "rq": "RQ2",
        "mode": "yes_no",
    },
]

MODEL_PREFIXES = {
    "GPT-OSS-120b": "gpt",
    "Nemotron-3-Super": "nemotron",
}


def clean(value: Any) -> str:
    if pd.isna(value):
        return ""
    text = str(value).strip()
    return "" if text.lower() == "nan" else text


NEGATIVE_PATTERNS = [
    r"^\s*(?:no|false|0)\b",
    r"\bnot\s+(?:provided|available|specified|present|included|mentioned)\b",
    r"\bno\s+(?:source\s+code|code|input|test\s+case|test|command|dataset|configuration|example|reproducer|steps?)\b",
    r"\bdoes\s+not\s+(?:contain|include|provide|mention)\b",
    r"\bdo\s+not\s+(?:contain|include|provide|mention)\b",
    r"\bnone\b",
    r"\bn/?a\b",
]

AFFIRMATIVE_PATTERNS = [
    r"^\s*(?:yes|true|1)\b",
    r"\b(?:available|provided|present|included|contains|contain|includes|include)\b",
    r"\b(?:command|script|test\s+case|input|dataset|configuration|reproducer|source\s+code|code\s+snippet)\b",
]


def normalize_binary(value: Any, mode: str) -> str:
    text = clean(value).lower()
    if not text:
        return "Unknown"
    if any(re.search(pattern, text) for pattern in NEGATIVE_PATTERNS):
        return "No"
    if mode in {"availability", "input_test_availability"}:
        return "Yes"
    if any(re.search(pattern, text) for pattern in AFFIRMATIVE_PATTERNS):
        return "Yes"
    return "Unknown"


def make_input_text(field_label: str, rq: str, report_text: str) -> str:
    return f"Annotation field: {field_label}. Research question: {rq}. Bug report: {report_text}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Build final RQ3 binary alignment dataset.")
    parser.add_argument("--final-dataset", type=Path, default=PACKAGE_ROOT / "data" / "study_dataset.csv")
    parser.add_argument("--out-dir", type=Path, default=PACKAGE_ROOT / "data")
    parser.add_argument("--max-report-chars", type=int, default=10000)
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(args.final_dataset)
    rows: list[dict[str, Any]] = []
    for _, row in df.iterrows():
        bug_id = int(row["bug_id"])
        raw_report_text = row.get("report_text")
        report_text = "" if pd.isna(raw_report_text) else str(raw_report_text)[: args.max_report_chars]
        for model_name, prefix in MODEL_PREFIXES.items():
            for spec in BINARY_FIELDS:
                human = normalize_binary(row.get(spec["human_col"]), spec["mode"])
                llm = normalize_binary(row.get(f"{prefix}_{spec['llm_col']}"), spec["mode"])
                if human == "Unknown" or llm == "Unknown":
                    continue
                different = int(human != llm)
                rows.append(
                    {
                        "model": model_name,
                        "bug_id": bug_id,
                        "rq": spec["rq"],
                        "field": spec["field"],
                        "field_label": spec["field_label"],
                        "task_type": "binary",
                        "human_text": human,
                        "llm_text": llm,
                        "similarity_metric": "exact_match",
                        "similarity_score": 1.0 if human == llm else 0.0,
                        "different": different,
                        "alignment_group": "different" if different else "similar",
                        "bug_report_text": report_text,
                        "input_text": make_input_text(spec["field_label"], spec["rq"], report_text),
                    }
                )

    out = pd.DataFrame(rows).sort_values(["model", "bug_id", "field_label"]).reset_index(drop=True)
    out.to_csv(args.out_dir / "rq3_alignment_instances.csv", index=False)
    summary = (
        out.groupby(["model", "rq", "field_label", "alignment_group"], dropna=False)
        .size()
        .reset_index(name="n")
    )
    summary.to_csv(args.out_dir / "rq3_label_summary.csv", index=False)
    config = {
        "source_dataset": str(args.final_dataset),
        "binary_fields": [spec["field_label"] for spec in BINARY_FIELDS],
        "models": list(MODEL_PREFIXES.keys()),
        "n_instances": int(len(out)),
        "label_counts": out["alignment_group"].value_counts().to_dict(),
        "per_question_label_counts": summary.to_dict("records"),
    }
    (args.out_dir / "rq3_config.json").write_text(json.dumps(config, indent=2) + "\n")
    print(json.dumps(config, indent=2))


if __name__ == "__main__":
    main()
