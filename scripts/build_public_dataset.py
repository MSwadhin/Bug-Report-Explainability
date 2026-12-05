#!/usr/bin/env python3
"""Export the public human, LLM, and combined datasets from the final table."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd


REPORT_COLUMNS = [
    "bug_id", "bug_link", "report_summary", "report_description",
    "report_comments", "report_text", "report_status", "report_resolution",
    "report_severity", "report_priority", "report_component",
]
HUMAN_COLUMNS = [
    "human_root_cause", "human_factual_evidence",
    "human_conceptual_reasoning", "human_source_code_available",
    "human_steps_available", "human_steps_of_reproduction",
    "human_input_test_available", "human_is_concurrent",
    "human_why_concurrent",
]
GPT_COLUMNS = [
    "gpt_raw_annotation", "gpt_model", "gpt_root_cause",
    "gpt_factual_evidence", "gpt_conceptual_reasoning",
    "gpt_source_code_available", "gpt_steps_available",
    "gpt_steps_of_reproduction", "gpt_input_test_available",
    "gpt_is_concurrent", "gpt_why_concurrent",
]
NEMOTRON_COLUMNS = [
    "nemotron_raw_annotation", "nemotron_model", "nemotron_root_cause",
    "nemotron_factual_evidence", "nemotron_conceptual_reasoning",
    "nemotron_source_code_available", "nemotron_steps_available",
    "nemotron_steps_of_reproduction", "nemotron_input_test_available",
    "nemotron_is_concurrent", "nemotron_why_concurrent",
]


def write_pair(df: pd.DataFrame, stem: Path) -> None:
    df.to_csv(stem.with_suffix(".csv"), index=False)
    records = json.loads(df.to_json(orient="records", force_ascii=False))
    stem.with_suffix(".json").write_text(
        json.dumps(records, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def select(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    missing = [column for column in columns if column not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    return df[columns].copy()


def clean(value: object) -> str:
    if pd.isna(value):
        return ""
    return str(value).strip()


def reconstruct_report_text(row: pd.Series) -> str:
    parts: list[str] = []
    summary = clean(row.get("report_summary"))
    description = clean(row.get("report_description"))
    comments = clean(row.get("report_comments"))
    if summary:
        parts.append(f"Summary: {summary}")
    if description:
        parts.append(f"Description:\n{description}")
    if comments:
        parts.extend(["Comments:", comments])
    return "\n\n".join(parts)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument(
        "--rq3-instances",
        type=Path,
        help="Optional released RQ3 instances used to preserve the exact formatted report text.",
    )
    parser.add_argument("--out-dir", type=Path, default=Path("data"))
    args = parser.parse_args()

    source = pd.read_csv(args.source)
    if source["bug_id"].duplicated().any():
        duplicates = source.loc[source["bug_id"].duplicated(), "bug_id"].tolist()
        raise ValueError(f"Duplicate bug IDs in source dataset: {duplicates[:10]}")
    source["report_text"] = source.apply(reconstruct_report_text, axis=1)
    if args.rq3_instances is not None:
        instances = pd.read_csv(args.rq3_instances, usecols=["bug_id", "bug_report_text"])
        exact_text = instances.drop_duplicates("bug_id").set_index("bug_id")["bug_report_text"]
        missing = set(source["bug_id"]) - set(exact_text.index)
        if missing:
            raise ValueError(f"RQ3 instances lack report text for bug IDs: {sorted(missing)[:10]}")
        source["report_text"] = source["bug_id"].map(exact_text)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    human = select(source, REPORT_COLUMNS + HUMAN_COLUMNS)
    primary = select(
        source,
        ["bug_id", "bug_link", "report_text"] + GPT_COLUMNS + NEMOTRON_COLUMNS,
    )
    study = select(
        source,
        REPORT_COLUMNS + HUMAN_COLUMNS + GPT_COLUMNS + NEMOTRON_COLUMNS,
    )

    write_pair(human, args.out_dir / "human_annotations")
    write_pair(primary, args.out_dir / "primary_llm_annotations")
    write_pair(study, args.out_dir / "study_dataset")
    print(
        json.dumps(
            {
                "reports": int(len(study)),
                "unique_bug_ids": int(study["bug_id"].nunique()),
                "human_columns": len(human.columns),
                "primary_llm_columns": len(primary.columns),
                "study_columns": len(study.columns),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
