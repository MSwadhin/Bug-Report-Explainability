#!/usr/bin/env python3
"""Analyze RQ3 phase-2 perturbation results."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "version2" / "scripts"))

from calculate_results import extract_llm_sections, normalize_binary, safe_text  # noqa: E402


RQ3_BINARY_SPECS = [
    {"field": "source_code_available", "label": "Source Code Available", "llm_q": "4", "mode": "yes_no"},
    {"field": "steps_available", "label": "Steps to Reproduce Available", "llm_q": "5", "mode": "yes_no"},
    {"field": "input_test_available", "label": "Input/Test Case Available", "llm_q": "7", "mode": "yes_no"},
    {"field": "is_concurrent", "label": "Is Bug Concurrent", "llm_q": "8", "mode": "yes_no"},
]
BINARY_FIELD_TO_SPEC = {spec["label"]: spec for spec in RQ3_BINARY_SPECS}


def quick_binary_candidate(line: str) -> str:
    compact = re.sub(r"[*_`>]+", "", safe_text(line)).strip().lower()
    if not compact:
        return "Unknown"
    if re.match(r"^(?:yes|true|1)\b", compact):
        return "Yes"
    if re.match(r"^(?:no|false|0)\b", compact):
        return "No"
    if re.match(r"^not\s+(?:provided|available|specified|present|included|mentioned)\b", compact):
        return "No"
    return "Unknown"


def fallback_ordered_answer(annotation: str, qnum: str) -> str:
    """Recover answers when an LLM returns the nine prompt answers as plain lines."""
    text = safe_text(annotation).replace("\r", "")
    if not text:
        return ""
    lines = []
    for raw in text.splitlines():
        line = re.sub(r"^[\s*\-•]+", "", raw).strip()
        line = re.sub(r"^\*{0,2}[1-9][.)]\s*\*{0,2}", "", line).strip()
        if line:
            lines.append(line)
    binary_lines = [line for line in lines if quick_binary_candidate(line) != "Unknown"]
    if qnum == "5" and len(binary_lines) >= 2:
        return binary_lines[1]
    if qnum == "8" and binary_lines:
        return binary_lines[-2] if len(binary_lines) >= 2 else binary_lines[-1]
    idx = int(qnum) - 1
    if len(lines) >= 9 and idx < len(lines):
        return lines[idx]
    return ""


def extract_target_answer(annotation: str, field_label: str) -> str:
    sections = extract_llm_sections(annotation)
    spec = BINARY_FIELD_TO_SPEC[field_label]
    answer = safe_text(sections.get(spec["llm_q"], ""))
    if answer:
        return answer
    if quick_binary_candidate(annotation) != "Unknown":
        return annotation
    return fallback_ordered_answer(annotation, spec["llm_q"])


def normalize_phase2_binary(value: str, mode: str) -> str:
    """Normalize binary answers while tolerating prose around the first token."""
    text = safe_text(value)
    compact = re.sub(r"[*_`>]+", "", text).strip()
    lowered = compact.lower()
    if not lowered:
        return "Unknown"
    if re.match(r"^(?:no|false|0)\b", lowered):
        return "No"
    if re.match(r"^(?:yes|true|1)\b", lowered):
        return "Yes"
    if re.match(r"^not\s+(?:provided|available|specified|present|included|mentioned)\b", lowered):
        return "No"
    if mode == "availability_text":
        if re.search(r"\bno\b.*\b(?:input|test case|provided|available|present)\b", lowered):
            return "No"
        if re.search(r"\bnot\s+(?:provided|available|specified|present|included|mentioned)\b", lowered):
            return "No"
    return normalize_binary(compact, mode)


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze RQ3 phase-2 results.")
    parser.add_argument("--annotations", type=Path, default=Path("version2/RQ3/results/phase2_perturbed_annotations.csv"))
    parser.add_argument("--out-dir", type=Path, default=Path("version2/RQ3/results"))
    args = parser.parse_args()

    df = pd.read_csv(args.annotations)
    df = df[~df["perturbed_llm_annotation"].fillna("").str.startswith("ERROR:")].copy()
    df = df[df["task_type"] == "binary"].copy()
    required_local_cols = {"requested_top_k", "requested_top_pct", "perturbation_scope"}
    missing = sorted(required_local_cols - set(df.columns))
    if missing:
        raise SystemExit(
            "Phase-2 annotations do not contain the corrected local percentage-sweep columns. "
            f"Missing: {', '.join(missing)}. Rebuild cases with build_phase2_perturbations.py "
            "and rerun run_phase2_llm_perturbations.py before analysis."
        )
    df["perturbed_target_answer"] = df.apply(
        lambda r: extract_target_answer(r["perturbed_llm_annotation"], r["field_label"]),
        axis=1,
    )

    detail = df.copy()
    detail["original_norm"] = detail.apply(
        lambda r: normalize_phase2_binary(r["original_llm_text"], BINARY_FIELD_TO_SPEC[r["field_label"]]["mode"]),
        axis=1,
    )
    detail["perturbed_norm"] = detail.apply(
        lambda r: normalize_phase2_binary(r["perturbed_target_answer"], BINARY_FIELD_TO_SPEC[r["field_label"]]["mode"]),
        axis=1,
    )
    detail["human_norm"] = detail.apply(
        lambda r: normalize_phase2_binary(r["human_text"], BINARY_FIELD_TO_SPEC[r["field_label"]]["mode"]),
        axis=1,
    )
    detail["answer_changed"] = detail["original_norm"] != detail["perturbed_norm"]
    detail["perturbed_matches_human"] = detail["perturbed_norm"] == detail["human_norm"]
    detail["original_matches_human"] = detail["original_norm"] == detail["human_norm"]
    detail["human_alignment_delta"] = detail["perturbed_matches_human"].astype(int) - detail["original_matches_human"].astype(int)
    detail["agreement_class"] = detail["alignment_group"].map({"similar": "same", "different": "different"}).fillna(detail["alignment_group"])

    args.out_dir.mkdir(parents=True, exist_ok=True)
    detail.to_csv(args.out_dir / "phase2_results_detailed.csv", index=False)

    def summarize(group_cols: list[str]) -> pd.DataFrame:
        rows = []
        for keys, sub in detail.groupby(group_cols, dropna=False):
            key_map = dict(zip(group_cols, keys if isinstance(keys, tuple) else (keys,)))
            rows.append(
                {
                    **key_map,
                    "n": int(len(sub)),
                    "changed": int(sub["answer_changed"].sum()),
                    "answer_change_rate": round(float(sub["answer_changed"].mean()), 4),
                    "mean_human_alignment_delta": round(float(sub["human_alignment_delta"].mean()), 4),
                    "mean_requested_top_k": round(float(sub["requested_top_k"].mean()), 2),
                    "mean_tokens_removed": round(float(sub["n_tokens_removed"].mean()), 2),
                    "capped_cases": int(sub["ranked_tokens_capped"].sum()) if "ranked_tokens_capped" in sub else 0,
                }
            )
        return pd.DataFrame(rows).sort_values(group_cols)

    summary_group_cols = ["perturbation_method", "requested_top_pct", "target_model", "alignment_group"]
    summary = summarize(summary_group_cols)
    summary.to_csv(args.out_dir / "phase2_summary.csv", index=False)

    field_summary = summarize(["perturbation_method", "requested_top_pct", "target_model", "field_label", "alignment_group"])
    field_summary.to_csv(args.out_dir / "phase2_field_summary.csv", index=False)

    primary = detail[detail["is_primary_pct"].astype(str).str.lower().isin({"true", "1"})].copy()
    if not primary.empty:
        primary_summary = (
            primary.groupby(["perturbation_method", "target_model", "field_label", "alignment_group"], dropna=False)
            .agg(
                n=("answer_changed", "size"),
                changed=("answer_changed", "sum"),
                answer_change_rate=("answer_changed", "mean"),
                mean_human_alignment_delta=("human_alignment_delta", "mean"),
                mean_tokens_removed=("n_tokens_removed", "mean"),
            )
            .reset_index()
        )
        primary_summary["changed"] = primary_summary["changed"].astype(int)
        primary_summary["answer_change_rate"] = primary_summary["answer_change_rate"].round(4)
        primary_summary["mean_human_alignment_delta"] = primary_summary["mean_human_alignment_delta"].round(4)
        primary_summary["mean_tokens_removed"] = primary_summary["mean_tokens_removed"].round(2)
        primary_summary.to_csv(args.out_dir / "phase2_primary_5pct_field_summary.csv", index=False)

    overall = {
        "n_cases": int(len(detail)),
        "task_types": sorted(detail["task_type"].dropna().unique().tolist()),
        "answer_change_rate": round(float(detail["answer_changed"].mean()), 4),
    }
    (args.out_dir / "phase2_summary.json").write_text(json.dumps(overall, indent=2) + "\n")
    lines = [
        "# RQ3 Phase 2 Summary",
        "",
        f"Analyzed phase-2 cases: {len(detail)}",
        f"Overall answer-change rate: {overall['answer_change_rate']}",
        "",
        "## Percentage-Sweep Ablation Summary",
        "",
        summary.to_markdown(index=False),
        "",
        "## Field-Level Ablation Summary",
        "",
        field_summary.to_markdown(index=False),
        "",
    ]
    (args.out_dir / "phase2_summary.md").write_text("\n".join(lines))
    print(json.dumps(overall, indent=2))


if __name__ == "__main__":
    main()
