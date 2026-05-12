#!/usr/bin/env python3
"""
Compute BERTScore (Zhang et al., 2020) for LLM vs human annotations.

Methodology:
  - Model: roberta-large (default for English, recommended by Zhang et al.)
  - Metric: Precision, Recall, F1 of contextual embedding token matching
  - Evaluation scope: Only pairs where BOTH human AND LLM text are non-empty
  - Reports: F1 (primary), Precision, Recall per field

References:
  Zhang*, T., Kishore*, V., Wu*, F., Weinberger, K. Q., & Artzi, Y. (2020).
    BERTScore: Evaluating Text Generation with BERT. ICLR 2020.

Input:  Dataset/metrics/llm_vs_human_bleu_detailed.csv
Output: Dataset/metrics/llm_vs_human_bertscore.json
        Dataset/metrics/semantic_similarity/bertscore_detailed.csv
"""

import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

WORKSPACE  = Path(__file__).parent.parent
METRICS_DIR = WORKSPACE / "Dataset" / "metrics"
OUTPUT_DIR  = METRICS_DIR / "semantic_similarity"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

FIELDS_ORDER = [
    "root_cause", "factual_evidence", "conceptual_reasoning",
    "steps_of_reproduction", "input_test_case", "why_concurrent",
]


def main():
    detailed = pd.read_csv(METRICS_DIR / "llm_vs_human_bleu_detailed.csv")
    total_pairs = len(detailed)

    # Filter valid pairs (non-empty on both sides)
    valid_mask = (
        detailed["human_text"].fillna("").str.strip().ne("") &
        detailed["llm_text"].fillna("").str.strip().ne("")
    )
    valid_df = detailed[valid_mask].copy().reset_index(drop=True)

    print("=" * 60)
    print("BERTScore — valid (non-empty) pairs only")
    print("=" * 60)
    print(f"Total pairs: {total_pairs}  Valid pairs: {len(valid_df)}")
    print(f"Coverage: {100*len(valid_df)/total_pairs:.1f}%\n")

    from bert_score import score as bertscore_score

    candidates  = valid_df["llm_text"].tolist()
    references  = valid_df["human_text"].tolist()

    print("Computing BERTScore (roberta-large)... this may take a minute.")
    P, R, F1 = bertscore_score(
        candidates, references,
        model_type="roberta-large",
        lang="en",
        verbose=True,
        batch_size=32,
    )

    valid_df["bertscore_P"]  = P.numpy()
    valid_df["bertscore_R"]  = R.numpy()
    valid_df["bertscore_F1"] = F1.numpy()

    # Correlation with sent_bleu_4 and semantic_similarity (if present)
    corr_bleu4 = None
    corr_sem   = None
    if "sent_bleu_4" in valid_df.columns:
        corr_bleu4 = float(np.corrcoef(valid_df["sent_bleu_4"], valid_df["bertscore_F1"])[0, 1])

    # Merge semantic_similarity if available
    sem_csv = OUTPUT_DIR / "semantic_similarity_detailed.csv"
    if sem_csv.exists():
        sem_df = pd.read_csv(sem_csv)[["bug_id", "field", "semantic_similarity"]]
        valid_df = valid_df.merge(sem_df, on=["bug_id", "field"], how="left")
        if "semantic_similarity" in valid_df.columns:
            corr_sem = float(np.corrcoef(
                valid_df["semantic_similarity"].fillna(0),
                valid_df["bertscore_F1"]
            )[0, 1])

    # Per-field stats
    per_field = {}
    for field in FIELDS_ORDER:
        sub = valid_df[valid_df["field"] == field]
        total_in_field = len(detailed[detailed["field"] == field])
        f1  = sub["bertscore_F1"]
        p   = sub["bertscore_P"]
        r   = sub["bertscore_R"]
        per_field[field] = {
            "total_pairs":   int(total_in_field),
            "valid_pairs":   int(len(sub)),
            "coverage_pct":  round(100 * len(sub) / max(total_in_field, 1), 1),
            "f1_mean":       round(float(f1.mean()),   4) if len(sub) else None,
            "f1_std":        round(float(f1.std()),    4) if len(sub) > 1 else None,
            "f1_median":     round(float(f1.median()), 4) if len(sub) else None,
            "precision_mean":round(float(p.mean()),    4) if len(sub) else None,
            "recall_mean":   round(float(r.mean()),    4) if len(sub) else None,
        }

    f1_all = valid_df["bertscore_F1"]
    result = {
        "method": (
            "BERTScore F1/Precision/Recall using roberta-large "
            "(Zhang et al., 2020, ICLR). "
            "Only non-empty pairs evaluated."
        ),
        "model": "roberta-large",
        "overall": {
            "total_pairs":   int(total_pairs),
            "valid_pairs":   int(len(valid_df)),
            "coverage_pct":  round(100 * len(valid_df) / total_pairs, 1),
            "f1_mean":       round(float(f1_all.mean()),   4),
            "f1_std":        round(float(f1_all.std()),    4),
            "f1_median":     round(float(f1_all.median()), 4),
        },
        "per_field": per_field,
        "correlation_sent_bleu4_vs_bertscore_f1": corr_bleu4,
        "correlation_semantic_sim_vs_bertscore_f1": corr_sem,
    }

    out_json = METRICS_DIR / "llm_vs_human_bertscore.json"
    with open(out_json, "w") as f:
        json.dump(result, f, indent=2)

    out_csv = OUTPUT_DIR / "bertscore_detailed.csv"
    valid_df.to_csv(out_csv, index=False)

    print("\n" + "=" * 60)
    print("RESULTS")
    print("=" * 60)
    print(f"\nOVERALL BERTScore F1 : {result['overall']['f1_mean']:.4f} "
          f"(std={result['overall']['f1_std']:.4f}, median={result['overall']['f1_median']:.4f})")
    print(f"Valid pairs          : {result['overall']['valid_pairs']}/{total_pairs} "
          f"= {result['overall']['coverage_pct']}%")
    if corr_bleu4:
        print(f"Corr BLEU-4          : {corr_bleu4:.4f}")
    if corr_sem:
        print(f"Corr Semantic Sim    : {corr_sem:.4f}")
    print()
    print(f"{'Field':<28} {'Valid':>5} {'Cov%':>5}  {'F1':>6}  {'P':>6}  {'R':>6}  {'F1 Std':>7}")
    print("-" * 70)
    for field in FIELDS_ORDER:
        pf = per_field[field]
        f1   = f"{pf['f1_mean']:.4f}"        if pf["f1_mean"]        is not None else "N/A"
        p    = f"{pf['precision_mean']:.4f}"  if pf["precision_mean"] is not None else "N/A"
        r    = f"{pf['recall_mean']:.4f}"     if pf["recall_mean"]    is not None else "N/A"
        std  = f"{pf['f1_std']:.4f}"          if pf["f1_std"]         is not None else "N/A"
        print(f"  {field:<26} {pf['valid_pairs']:>5} {pf['coverage_pct']:>5.1f}%  "
              f"{f1:>6}  {p:>6}  {r:>6}  {std:>7}")
    print()
    print(f"✓ Saved: {out_json}")
    print(f"✓ Saved: {out_csv}")


if __name__ == "__main__":
    main()
