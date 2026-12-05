#!/usr/bin/env python3
"""Compute binary F1, BLEU-1..4, and optional BERTScore."""

from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter
from pathlib import Path

import pandas as pd
from sklearn.metrics import f1_score, precision_score, recall_score


BINARY_FIELDS = [
    ("source_code_available", "human_source_code_available", "Source Code Available"),
    ("steps_available", "human_steps_available", "Steps to Reproduce Available"),
    ("input_test_available", "human_input_test_available", "Input/Test Case Available"),
    ("is_concurrent", "human_is_concurrent", "Is Bug Concurrent"),
]

TEXT_FIELDS = [
    ("root_cause", "human_root_cause", "Root Cause"),
    ("factual_evidence", "human_factual_evidence", "Factual Evidence"),
    ("conceptual_reasoning", "human_conceptual_reasoning", "Conceptual Reasoning"),
    ("steps_of_reproduction", "human_steps_of_reproduction", "Steps of Reproduction"),
    ("why_concurrent", "human_why_concurrent", "Why Concurrent"),
]

MODELS = {"GPT-OSS-120b": "gpt", "Nemotron-3-Super": "nemotron"}


def clean(value: object) -> str:
    if pd.isna(value):
        return ""
    text = str(value).strip()
    return "" if text.lower() == "nan" else text


def normalize_binary(value: object, field: str) -> str:
    text = clean(value).lower()
    if not text:
        return "Unknown"
    if text.startswith(("yes", "true", "1")):
        return "Yes"
    if text.startswith(("no", "false", "0")):
        return "No"
    if "answer: yes" in text or "-> yes" in text or "→ yes" in text:
        return "Yes"
    if "answer: no" in text or "-> no" in text or "→ no" in text:
        return "No"
    if "not specified" in text:
        return "No" if field == "is_concurrent" else "Unknown"
    if "not provided" in text or "not available" in text:
        return "No"
    if field == "input_test_available":
        return "Yes"
    return "Unknown"


def has_text(value: object) -> bool:
    text = clean(value)
    if not text:
        return False
    low = " ".join(text.lower().split())
    return low not in {
        "n/a",
        "na",
        "none",
        "no",
        "not specified",
        "not specified in report",
        "not specified in the report",
        "not provided",
        "not provided in report",
    }


def tokenize(text: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9_]+", clean(text).lower())


def ngrams(tokens: list[str], n: int) -> Counter[tuple[str, ...]]:
    return Counter(tuple(tokens[i : i + n]) for i in range(max(0, len(tokens) - n + 1)))


def sentence_bleu(candidate: str, reference: str, max_n: int) -> float:
    cand = tokenize(candidate)
    ref = tokenize(reference)
    if not cand or not ref:
        return 0.0
    precisions = []
    for n in range(1, max_n + 1):
        cand_counts = ngrams(cand, n)
        ref_counts = ngrams(ref, n)
        if not cand_counts:
            precisions.append(1e-9)
            continue
        overlap = sum(min(count, ref_counts[gram]) for gram, count in cand_counts.items())
        precisions.append((overlap + 1) / (sum(cand_counts.values()) + 1))
    geo_mean = math.exp(sum(math.log(p) for p in precisions) / max_n)
    bp = 1.0 if len(cand) > len(ref) else math.exp(1 - len(ref) / len(cand))
    return float(bp * geo_mean)


def compute_binary(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    details, summaries = [], []
    for model_name, prefix in MODELS.items():
        for field, human_col, label in BINARY_FIELDS:
            llm_col = f"{prefix}_{field}"
            rows = []
            for _, row in df.iterrows():
                human = normalize_binary(row.get(human_col), field)
                llm = normalize_binary(row.get(llm_col), field)
                if human == "Unknown" or llm == "Unknown":
                    continue
                rows.append((row["bug_id"], human, llm))
                details.append(
                    {
                        "bug_id": row["bug_id"],
                        "model": model_name,
                        "field": field,
                        "field_label": label,
                        "human_label": human,
                        "llm_label": llm,
                        "exact_match": human == llm,
                    }
                )
            if rows:
                y_true = [1 if human == "Yes" else 0 for _, human, _ in rows]
                y_pred = [1 if llm == "Yes" else 0 for _, _, llm in rows]
                summaries.append(
                    {
                        "model": model_name,
                        "field": field,
                        "field_label": label,
                        "n": len(rows),
                        "exact_match_count": sum(h == l for _, h, l in rows),
                        "exact_match_rate": sum(h == l for _, h, l in rows) / len(rows),
                        "precision_yes": precision_score(y_true, y_pred, zero_division=0),
                        "recall_yes": recall_score(y_true, y_pred, zero_division=0),
                        "f1_yes": f1_score(y_true, y_pred, zero_division=0),
                    }
                )
    return pd.DataFrame(details), pd.DataFrame(summaries)


def compute_text(df: pd.DataFrame, run_bertscore: bool, bert_model: str, batch_size: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    pairs = []
    for model_name, prefix in MODELS.items():
        for field, human_col, label in TEXT_FIELDS:
            llm_col = f"{prefix}_{field}"
            for _, row in df.iterrows():
                human = clean(row.get(human_col))
                llm = clean(row.get(llm_col))
                if not has_text(human) or not has_text(llm):
                    continue
                rec = {
                    "bug_id": row["bug_id"],
                    "model": model_name,
                    "field": field,
                    "field_label": label,
                    "human_text": human,
                    "llm_text": llm,
                }
                for n in [1, 2, 3, 4]:
                    rec[f"bleu_{n}"] = sentence_bleu(llm, human, n)
                pairs.append(rec)
    pair_df = pd.DataFrame(pairs)
    if run_bertscore and not pair_df.empty:
        try:
            from bert_score import score as bertscore_score
        except ModuleNotFoundError as exc:
            raise SystemExit("Missing dependency for BERTScore: pip install bert-score") from exc
        p, r, f1 = bertscore_score(
            pair_df["llm_text"].tolist(),
            pair_df["human_text"].tolist(),
            model_type=bert_model,
            lang="en",
            verbose=True,
            batch_size=batch_size,
        )
        pair_df["bertscore_precision"] = p.numpy()
        pair_df["bertscore_recall"] = r.numpy()
        pair_df["bertscore_f1"] = f1.numpy()
    metric_cols = [c for c in pair_df.columns if c.startswith("bleu_") or c.startswith("bertscore_")]
    if metric_cols:
        summary = pair_df.groupby(["model", "field", "field_label"], dropna=False)[metric_cols].mean().reset_index()
        counts = pair_df.groupby(["model", "field", "field_label"]).size().reset_index(name="n")
        summary = counts.merge(summary, on=["model", "field", "field_label"], how="left")
    else:
        summary = pd.DataFrame()
    return pair_df, summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, default=Path("data/study_dataset.csv"))
    parser.add_argument("--out-dir", type=Path, default=Path("outputs/metrics"))
    parser.add_argument("--run-bertscore", action="store_true")
    parser.add_argument("--bert-model", default="roberta-large")
    parser.add_argument("--batch-size", type=int, default=16)
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(args.dataset, dtype={"bug_id": str})
    binary_details, binary_summary = compute_binary(df)
    text_pairs, text_summary = compute_text(df, args.run_bertscore, args.bert_model, args.batch_size)
    binary_details.to_csv(args.out_dir / "binary_f1_details.csv", index=False)
    binary_summary.to_csv(args.out_dir / "binary_f1_summary.csv", index=False)
    text_pairs.to_csv(args.out_dir / "text_bleu_bertscore_pairs.csv", index=False)
    text_summary.to_csv(args.out_dir / "text_bleu_bertscore_summary.csv", index=False)
    print(json.dumps({"n_reports": len(df), "binary_rows": len(binary_details), "text_pairs": len(text_pairs)}, indent=2))


if __name__ == "__main__":
    main()
