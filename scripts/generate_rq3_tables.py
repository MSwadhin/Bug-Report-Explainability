#!/usr/bin/env python3
"""Generate paper-facing RQ3 tables from binary-only outputs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd


METRIC_COLUMNS = {"accuracy", "precision", "recall", "f1", "roc_auc", "decision_threshold", "different_rate", "answer_change_rate"}
PAPER_STOPWORDS = {
    "about", "again", "after", "already", "another", "any", "at", "below", "both", "due", "find",
    "follow", "here", "include", "later", "make", "may", "mention", "more", "only", "please",
    "relevant", "referenced", "response", "says", "see", "should", "specific", "than", "therefore",
    "think", "use", "which", "where", "work", "would", "your",
}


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


def fmt_value(value: object) -> str:
    if pd.isna(value):
        return ""
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value)


def color_cell(value: object, scale: str = "green") -> str:
    if pd.isna(value):
        return ""
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return escape_tex(fmt_value(value))
    intensity = max(10, min(80, int(round(numeric * 80))))
    return rf"\cellcolor{{{scale}!{intensity}}}{numeric:.4f}"


def write_latex(df: pd.DataFrame, path: Path, caption: str, label: str, color_columns: dict[str, str] | None = None) -> None:
    color_columns = color_columns or {}
    columns = list(df.columns)
    align = "l" * len(columns)
    lines = [
        r"\begin{table}[t]",
        r"\centering",
        r"\small",
        rf"\caption{{{escape_tex(caption)}}}",
        rf"\label{{{label}}}",
        rf"\begin{{tabular}}{{{align}}}",
        r"\toprule",
        " & ".join(escape_tex(c.replace("_", " ").title()) for c in columns) + r" \\",
        r"\midrule",
    ]
    for _, row in df.iterrows():
        cells = []
        for col in columns:
            if col in color_columns:
                cells.append(color_cell(row[col], color_columns[col]))
            else:
                cells.append(escape_tex(fmt_value(row[col])))
        lines.append(" & ".join(cells) + r" \\")
    lines.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}", ""])
    path.write_text("\n".join(lines))


def write_table(df: pd.DataFrame, base: Path, caption: str, label: str, color_columns: dict[str, str] | None = None) -> None:
    base.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(base.with_suffix(".csv"), index=False)
    write_latex(df, base.with_suffix(".tex"), caption, label)
    if color_columns:
        write_latex(df, base.with_name(base.name + "_colored").with_suffix(".tex"), caption, label + "_colored", color_columns)


def classifier_table(metrics_path: Path) -> pd.DataFrame:
    metrics = json.loads(metrics_path.read_text())
    return pd.DataFrame(
        [
            {
                "model": metrics["model_name"],
                "n_train": metrics["n_train"],
                "n_validation": metrics["n_validation"],
                "n_test": metrics["n_test"],
                "decision_threshold": metrics["decision_threshold"],
                "accuracy": metrics["accuracy"],
                "precision": metrics["precision"],
                "recall": metrics["recall"],
                "f1": metrics["f1"],
                "roc_auc": metrics["roc_auc"],
            }
        ]
    )


def label_table(labels_path: Path) -> pd.DataFrame:
    labels = pd.read_csv(labels_path)
    pivot = (
        labels.pivot_table(
            index=["model", "field_label"],
            columns="alignment_group",
            values="n",
            aggfunc="sum",
            fill_value=0,
        )
        .reset_index()
        .rename_axis(None, axis=1)
    )
    for col in ["similar", "different"]:
        if col not in pivot:
            pivot[col] = 0
    pivot["total"] = pivot["similar"] + pivot["different"]
    pivot["different_rate"] = (pivot["different"] / pivot["total"]).round(4)
    return pivot[["model", "field_label", "similar", "different", "total", "different_rate"]]


def top_words(path: Path, method: str, top_n: int) -> pd.DataFrame:
    data = pd.read_csv(path)
    data = data.groupby("alignment_group", group_keys=False).head(top_n).copy()
    data["mean_score_for_different"] = data["mean_score_for_different"].round(4)
    data["mean_abs_score"] = data["mean_abs_score"].round(4)
    return data[["method", "alignment_group", "token", "mean_score_for_different", "mean_abs_score", "n"]]


def top_words_by_question(path: Path, top_n: int, min_support: int) -> pd.DataFrame:
    data = pd.read_csv(path)
    parts = []
    for _, sub in data.groupby(["field_label", "alignment_group"], dropna=False):
        sub = sub[~sub["token"].astype(str).str.lower().isin(PAPER_STOPWORDS)].copy()
        filtered = sub[sub["n"] >= min_support].copy()
        if filtered.empty:
            filtered = sub.copy()
        parts.append(filtered.head(top_n))
    data = pd.concat(parts, ignore_index=True) if parts else data.head(0)
    data["mean_score_for_different"] = data["mean_score_for_different"].round(4)
    data["mean_abs_score"] = data["mean_abs_score"].round(4)
    return data[
        [
            "method",
            "field_label",
            "agreement_class",
            "alignment_group",
            "token",
            "mean_score_for_different",
            "mean_abs_score",
            "n",
        ]
    ]


def phase2_summary(path: Path) -> pd.DataFrame:
    detail = pd.read_csv(path)
    if "requested_top_pct" not in detail.columns or "perturbation_scope" not in detail.columns:
        raise ValueError(
            "Phase-2 detailed results are from the superseded fixed-k run. "
            "Rerun the local percentage-sweep annotations and analyze_phase2_results.py before regenerating phase-2 tables."
        )
    group_cols = ["target_model", "alignment_group"]
    if "requested_top_pct" in detail.columns:
        group_cols.insert(1, "requested_top_pct")
    if "perturbation_method" in detail.columns:
        group_cols.insert(1, "perturbation_method")
    out = (
        detail.groupby(group_cols, dropna=False)
        .agg(
            n=("answer_changed", "size"),
            changed=("answer_changed", "sum"),
            answer_change_rate=("answer_changed", "mean"),
            mean_human_alignment_delta=("human_alignment_delta", "mean"),
            mean_requested_top_k=("requested_top_k", "mean"),
            mean_tokens_removed=("n_tokens_removed", "mean"),
            capped_cases=("ranked_tokens_capped", "sum"),
        )
        .reset_index()
    )
    out["changed"] = out["changed"].astype(int)
    out["answer_change_rate"] = out["answer_change_rate"].round(4)
    out["mean_human_alignment_delta"] = out["mean_human_alignment_delta"].round(4)
    out["mean_requested_top_k"] = out["mean_requested_top_k"].round(2)
    out["mean_tokens_removed"] = out["mean_tokens_removed"].round(2)
    out["capped_cases"] = out["capped_cases"].astype(int)
    return out


def phase2_field_summary(path: Path) -> pd.DataFrame:
    detail = pd.read_csv(path)
    if "requested_top_pct" not in detail.columns or "perturbation_scope" not in detail.columns:
        raise ValueError(
            "Phase-2 detailed results are from the superseded fixed-k run. "
            "Rerun the local percentage-sweep annotations and analyze_phase2_results.py before regenerating phase-2 tables."
        )
    group_cols = ["target_model", "field_label", "alignment_group"]
    if "requested_top_pct" in detail.columns:
        group_cols.insert(1, "requested_top_pct")
    if "perturbation_method" in detail.columns:
        group_cols.insert(1, "perturbation_method")
    out = (
        detail.groupby(group_cols, dropna=False)
        .agg(
            n=("answer_changed", "size"),
            changed=("answer_changed", "sum"),
            answer_change_rate=("answer_changed", "mean"),
        )
        .reset_index()
    )
    out["changed"] = out["changed"].astype(int)
    out["answer_change_rate"] = out["answer_change_rate"].round(4)
    return out


def phase2_primary_summary(path: Path) -> pd.DataFrame:
    detail = pd.read_csv(path)
    if "is_primary_pct" not in detail.columns:
        raise ValueError("Phase-2 detailed results do not include primary-percentage markers.")
    primary = detail[detail["is_primary_pct"].astype(str).str.lower().isin({"true", "1"})].copy()
    if primary.empty:
        return primary
    out = (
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
    out["changed"] = out["changed"].astype(int)
    out["answer_change_rate"] = out["answer_change_rate"].round(4)
    out["mean_human_alignment_delta"] = out["mean_human_alignment_delta"].round(4)
    out["mean_tokens_removed"] = out["mean_tokens_removed"].round(2)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate RQ3 paper tables.")
    parser.add_argument("--rq3", type=Path, default=Path("version2/RQ3"))
    parser.add_argument("--results-dir", type=Path, default=None)
    parser.add_argument("--tables-dir", type=Path, default=None)
    parser.add_argument("--top-n", type=int, default=10)
    parser.add_argument("--question-min-support", type=int, default=2)
    args = parser.parse_args()

    tables = args.tables_dir or (args.rq3 / "tables")
    results = args.results_dir or (args.rq3 / "results")
    data = args.rq3 / "data"

    metrics_df = classifier_table(results / "model_metrics.json")
    write_table(
        metrics_df,
        tables / "rq3_transformer_metrics",
        "Transformer performance for predicting LLM-human divergence on binary fields.",
        "tab:rq3_transformer_metrics",
        {"accuracy": "green", "precision": "green", "recall": "green", "f1": "green", "roc_auc": "green"},
    )
    write_table(
        label_table(data / "rq3_label_summary.csv"),
        tables / "rq3_binary_label_distribution",
        "Binary-field LLM-human alignment labels used for RQ3.",
        "tab:rq3_binary_label_distribution",
        {"different_rate": "orange"},
    )
    write_table(
        top_words(results / "important_words_lime.csv", "LIME", args.top_n),
        tables / "rq3_top_lime_words",
        "Top LIME words associated with transformer divergence predictions.",
        "tab:rq3_top_lime_words",
        {"mean_abs_score": "blue"},
    )
    write_table(
        top_words(results / "important_words_shap.csv", "SHAP", args.top_n),
        tables / "rq3_top_shap_words",
        "Top SHAP words associated with transformer divergence predictions.",
        "tab:rq3_top_shap_words",
        {"mean_abs_score": "blue"},
    )
    write_table(
        top_words_by_question(results / "important_words_lime_by_question.csv", args.top_n, args.question_min_support),
        tables / "rq3_top_lime_words_by_question",
        "Top LIME words by binary annotation question.",
        "tab:rq3_top_lime_words_by_question",
        {"mean_abs_score": "blue"},
    )
    write_table(
        top_words_by_question(results / "important_words_shap_by_question.csv", args.top_n, args.question_min_support),
        tables / "rq3_top_shap_words_by_question",
        "Top SHAP words by binary annotation question.",
        "tab:rq3_top_shap_words_by_question",
        {"mean_abs_score": "blue"},
    )
    try:
        write_table(
            phase2_summary(results / "phase2_results_detailed.csv"),
            tables / "rq3_phase2_summary",
            "Effect of removing local top-percentage explanation words on binary LLM answers.",
            "tab:rq3_phase2_summary",
            {"answer_change_rate": "orange"},
        )
        write_table(
            phase2_field_summary(results / "phase2_results_detailed.csv"),
            tables / "rq3_phase2_field_summary",
            "Field-level effect of removing local top-percentage explanation words on binary LLM answers.",
            "tab:rq3_phase2_field_summary",
            {"answer_change_rate": "orange"},
        )
        write_table(
            phase2_primary_summary(results / "phase2_results_detailed.csv"),
            tables / "rq3_phase2_primary_5pct_field_summary",
            "Primary 5 percent local explanation-word ablation by field.",
            "tab:rq3_phase2_primary_5pct_field_summary",
            {"answer_change_rate": "orange"},
        )
    except (ValueError, FileNotFoundError) as exc:
        print(f"Skipping phase-2 tables: {exc}")


if __name__ == "__main__":
    main()
