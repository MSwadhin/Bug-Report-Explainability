#!/usr/bin/env python3
"""Generate representative RQ3 ablation examples for paper interpretation."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd


def escape_tex(value: object) -> str:
    text = "" if pd.isna(value) else str(value)
    return (
        text.replace("\\", r"\textbackslash{}")
        .replace("&", r"\&")
        .replace("%", r"\%")
        .replace("$", r"\$")
        .replace("#", r"\#")
        .replace("_", r"\_")
        .replace("{", r"\{")
        .replace("}", r"\}")
        .replace("~", r"\textasciitilde{}")
        .replace("^", r"\textasciicircum{}")
    )


def compact(text: object, limit: int = 190) -> str:
    value = re.sub(r"\s+", " ", "" if pd.isna(text) else str(text)).strip()
    if len(value) <= limit:
        return value
    return value[: limit - 3].rstrip() + "..."


def first_snippet(report: str, tokens: str, radius: int = 125) -> str:
    for token in [t.strip() for t in str(tokens).split(",") if t.strip()]:
        match = re.search(re.escape(token), report, re.IGNORECASE)
        if match:
            start = max(0, match.start() - radius)
            end = min(len(report), match.end() + radius)
            return compact(report[start:end], 230)
    return compact(report, 230)


def mechanism_for(row: pd.Series, example_type: str) -> str:
    field = str(row.get("field_label", ""))
    tokens = compact(row.get("tokens_removed", ""), 90)
    if field == "Input/Test Case Available":
        basis = "artifact-like terms, commands, outputs, or configuration fragments"
    elif field == "Source Code Available":
        basis = "source-code indicators and code-adjacent technical fragments"
    elif field == "Steps to Reproduce Available":
        basis = "procedural words that frame the report as reproducible steps"
    elif field == "Is Bug Concurrent":
        basis = "concurrency, process, timing, or system-state cues"
    else:
        basis = "field-specific evidence"
    if example_type == "Correction":
        return f"Removing {basis} changed an originally human-disagreeing answer toward the human label. Key removed words: {tokens}."
    if example_type == "Degradation":
        return f"Removing {basis} broke an originally human-matching answer. Key removed words: {tokens}."
    return f"Removing {basis} did not change the LLM answer, suggesting redundant evidence remained in the report. Key removed words: {tokens}."


def pick_examples(detail: pd.DataFrame) -> pd.DataFrame:
    primary = detail[detail["is_primary_pct"].astype(str).str.lower().isin({"true", "1"})].copy()
    if primary.empty:
        primary = detail.copy()
    primary["abs_delta"] = primary["human_alignment_delta"].abs()
    selected = []
    used = set()
    used_bugs = set()

    targets = [
        ("Correction", primary[(primary["alignment_group"] == "different") & (primary["answer_changed"]) & (primary["human_alignment_delta"] > 0) & (primary["field_label"] == "Source Code Available")]),
        ("Correction", primary[(primary["alignment_group"] == "different") & (primary["answer_changed"]) & (primary["human_alignment_delta"] > 0) & (primary["field_label"] == "Is Bug Concurrent")]),
        ("Correction", primary[(primary["alignment_group"] == "different") & (primary["answer_changed"]) & (primary["human_alignment_delta"] > 0) & (primary["field_label"] == "Input/Test Case Available")]),
        ("Degradation", primary[(primary["alignment_group"] == "similar") & (primary["answer_changed"]) & (primary["human_alignment_delta"] < 0) & (primary["field_label"] == "Steps to Reproduce Available")]),
        ("Degradation", primary[(primary["alignment_group"] == "similar") & (primary["answer_changed"]) & (primary["human_alignment_delta"] < 0) & (primary["field_label"] == "Source Code Available")]),
        ("Robust disagreement", primary[(primary["alignment_group"] == "different") & (~primary["answer_changed"]) & (primary["field_label"].isin(["Input/Test Case Available", "Steps to Reproduce Available"]))]),
    ]

    for example_type, candidates in targets:
        candidates = candidates[~candidates["case_id"].isin(used)].copy()
        diverse = candidates[~candidates["bug_id"].isin(used_bugs)].copy()
        if not diverse.empty:
            candidates = diverse
        if candidates.empty:
            continue
        candidates = candidates.sort_values(
            ["abs_delta", "n_tokens_removed", "bug_id"],
            ascending=[False, False, True],
        )
        row = candidates.iloc[0].copy()
        row["example_type"] = example_type
        row["mechanism"] = mechanism_for(row, example_type)
        selected.append(row)
        used.add(row["case_id"])
        used_bugs.add(row["bug_id"])
        if len(selected) >= 6:
            break

    if len(selected) < 6:
        fallback = primary[~primary["case_id"].isin(used)].copy()
        diverse = fallback[~fallback["bug_id"].isin(used_bugs)].copy()
        if not diverse.empty:
            fallback = diverse
        fallback = fallback.sort_values(["answer_changed", "abs_delta", "n_tokens_removed"], ascending=[False, False, False])
        for _, row in fallback.head(6 - len(selected)).iterrows():
            row = row.copy()
            if row["alignment_group"] == "different" and row["answer_changed"] and row["human_alignment_delta"] > 0:
                example_type = "Correction"
            elif row["alignment_group"] == "similar" and row["answer_changed"] and row["human_alignment_delta"] < 0:
                example_type = "Degradation"
            else:
                example_type = "Robust case"
            row["example_type"] = example_type
            row["mechanism"] = mechanism_for(row, example_type)
            selected.append(row)

    return pd.DataFrame(selected)


def write_tex(df: pd.DataFrame, path: Path) -> None:
    cols = ["example_type", "target_model", "field_label", "labels", "removed_words", "mechanism"]
    lines = [
        r"\begin{table*}[t]",
        r"\centering",
        r"\small",
        r"\caption{Representative RQ3 ablation examples at the 5\% perturbation budget.}",
        r"\label{tab:rq3_ablation_examples}",
        r"\begin{tabular}{lllllp{0.34\textwidth}}",
        r"\toprule",
        "Type & LLM & Field & Human/Orig./Pert. & Removed Words & Mechanism \\\\",
        r"\midrule",
    ]
    for _, row in df[cols].iterrows():
        lines.append(" & ".join(escape_tex(row[c]) for c in cols) + r" \\")
    lines.extend([r"\bottomrule", r"\end{tabular}", r"\end{table*}", ""])
    path.write_text("\n".join(lines))


def write_md(df: pd.DataFrame, path: Path) -> None:
    lines = [
        "# RQ3 Ablation Change Examples",
        "",
        "These examples are selected from the primary 5% perturbation budget. They illustrate corrections, degradations, and a robust disagreement case.",
        "",
    ]
    for _, row in df.iterrows():
        lines.extend(
            [
                f"## {row['example_type']}: Bug {row['bug_id']} ({row['target_model']}, {row['perturbation_method']})",
                "",
                f"- Field: {row['field_label']}",
                f"- Labels: {row['labels']}",
                f"- Removed words: {row['removed_words']}",
                f"- Mechanism: {row['mechanism']}",
                f"- Report excerpt: {row['report_excerpt']}",
                f"- Original target answer: {row['original_answer']}",
                f"- Perturbed target answer: {row['perturbed_answer']}",
                "",
            ]
        )
    path.write_text("\n".join(lines))


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate RQ3 ablation example table.")
    parser.add_argument("--detail", type=Path, default=Path("version2/RQ3/results_bert/phase2_results_detailed.csv"))
    parser.add_argument("--tables-dir", type=Path, default=Path("version2/RQ3/tables_bert"))
    parser.add_argument("--results-dir", type=Path, default=Path("version2/RQ3/results_bert"))
    args = parser.parse_args()

    detail = pd.read_csv(args.detail)
    detail["answer_changed"] = detail["answer_changed"].astype(str).str.lower().isin({"true", "1"})
    detail["human_alignment_delta"] = pd.to_numeric(detail["human_alignment_delta"], errors="coerce").fillna(0)
    rows = []
    for _, selected in pick_examples(detail).iterrows():
        rec = selected.to_dict()
        tokens = compact(rec.get("tokens_removed", ""), 120)
        rows.append(
            {
                "case_id": rec["case_id"],
                "example_type": rec["example_type"],
                "bug_id": rec["bug_id"],
                "target_model": rec["target_model"],
                "perturbation_method": rec["perturbation_method"],
                "field_label": rec["field_label"],
                "labels": f"{rec['human_norm']}/{rec['original_norm']}/{rec['perturbed_norm']}",
                "removed_words": tokens,
                "mechanism": rec["mechanism"],
                "report_excerpt": first_snippet(str(rec.get("bug_report_text", "")), str(rec.get("tokens_removed", ""))),
                "original_answer": compact(rec.get("original_llm_text", ""), 180),
                "perturbed_answer": compact(rec.get("perturbed_target_answer", ""), 180),
                "human_alignment_delta": rec["human_alignment_delta"],
            }
        )

    out = pd.DataFrame(rows)
    args.tables_dir.mkdir(parents=True, exist_ok=True)
    args.results_dir.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.tables_dir / "rq3_ablation_change_examples.csv", index=False)
    write_tex(out, args.tables_dir / "rq3_ablation_change_examples.tex")
    write_md(out, args.results_dir / "phase2_change_examples.md")
    print(f"Wrote {len(out)} ablation examples")


if __name__ == "__main__":
    main()
