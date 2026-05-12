#!/usr/bin/env python3
"""
Compute semantic similarity using sentence-transformers (cosine similarity).

Methodology:
  - Model: all-MiniLM-L6-v2 (Reimers & Gurevych, 2019; Wang et al., 2020)
  - Metric: Pairwise cosine similarity of sentence embeddings
  - Evaluation scope: Only pairs where BOTH human AND LLM text are non-empty
    (empty-empty pairs excluded — consistent with corpus BLEU methodology)
  - Coverage% reported per field to show annotation completeness

References:
  Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence embeddings using
    siamese BERT-networks. EMNLP 2019.
  Wang, W., et al. (2020). MiniLM: Deep self-attention distillation for task-agnostic
    compression of pre-trained transformers. NeurIPS 2020.

Outputs:
  Dataset/metrics/llm_vs_human_semantic_similarity.json
  Dataset/metrics/semantic_similarity/semantic_similarity_detailed.csv
"""

import json
import warnings

import numpy as np
import pandas as pd
from pathlib import Path

warnings.filterwarnings("ignore")

WORKSPACE = Path(__file__).parent.parent
METRICS_DIR = WORKSPACE / "Dataset" / "metrics"
OUTPUT_DIR = METRICS_DIR / "semantic_similarity"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

FIELDS_ORDER = [
    "root_cause", "factual_evidence", "conceptual_reasoning",
    "steps_of_reproduction", "input_test_case", "why_concurrent",
]


def load_data():
    detailed = pd.read_csv(METRICS_DIR / "llm_vs_human_bleu_detailed.csv")
    return detailed


def compute_embeddings(texts: list, batch_size: int = 64) -> np.ndarray:
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer("all-MiniLM-L6-v2")
    return model.encode(texts, batch_size=batch_size, show_progress_bar=True)


def cosine_sim(v1: np.ndarray, v2: np.ndarray) -> float:
    n1, n2 = np.linalg.norm(v1), np.linalg.norm(v2)
    if n1 == 0 or n2 == 0:
        return 0.0
    return float(np.dot(v1, v2) / (n1 * n2))


def main():
    detailed = load_data()
    total_pairs = len(detailed)

    # Filter to valid pairs only (consistent with corpus BLEU approach)
    valid_mask = (
        detailed["human_text"].fillna("").str.strip().ne("") &
        detailed["llm_text"].fillna("").str.strip().ne("")
    )
    valid_df = detailed[valid_mask].copy().reset_index(drop=True)

    print("=" * 60)
    print("Semantic Similarity — valid (non-empty) pairs only")
    print("=" * 60)
    print(f"Total pairs: {total_pairs}  Valid pairs: {len(valid_df)}")
    print(f"Coverage: {100*len(valid_df)/total_pairs:.1f}%\n")

    print("Computing embeddings (all-MiniLM-L6-v2)...")
    human_emb = compute_embeddings(valid_df["human_text"].tolist())
    llm_emb   = compute_embeddings(valid_df["llm_text"].tolist())

    print("Computing cosine similarities...")
    sims = [cosine_sim(human_emb[i], llm_emb[i]) for i in range(len(valid_df))]
    valid_df["semantic_similarity"] = sims

    # Correlation with corpus sent_bleu_4 (per-pair)
    if "sent_bleu_4" in valid_df.columns:
        corr_bleu4 = float(
            np.corrcoef(valid_df["sent_bleu_4"], valid_df["semantic_similarity"])[0, 1]
        )
    else:
        corr_bleu4 = None

    # ── Per-field statistics ─────────────────────────────────────────────────
    per_field = {}
    for field in FIELDS_ORDER:
        sub = valid_df[valid_df["field"] == field]["semantic_similarity"]
        total_in_field = len(detailed[detailed["field"] == field])
        per_field[field] = {
            "total_pairs": int(total_in_field),
            "valid_pairs": int(len(sub)),
            "coverage_pct": round(100 * len(sub) / max(total_in_field, 1), 1),
            "mean":   round(float(sub.mean()),              4) if len(sub) else None,
            "std":    round(float(sub.std()),               4) if len(sub) > 1 else None,
            "median": round(float(sub.median()),            4) if len(sub) else None,
            "min":    round(float(sub.min()),               4) if len(sub) else None,
            "max":    round(float(sub.max()),               4) if len(sub) else None,
        }

    overall_sims = valid_df["semantic_similarity"]
    result = {
        "method": (
            "Cosine similarity of sentence embeddings using all-MiniLM-L6-v2 "
            "(Reimers & Gurevych, 2019; Wang et al., 2020). "
            "Only non-empty pairs evaluated for methodological consistency with corpus BLEU."
        ),
        "overall": {
            "total_pairs": int(total_pairs),
            "valid_pairs": int(len(valid_df)),
            "coverage_pct": round(100 * len(valid_df) / total_pairs, 1),
            "mean":   round(float(overall_sims.mean()),   4),
            "std":    round(float(overall_sims.std()),    4),
            "median": round(float(overall_sims.median()), 4),
            "min":    round(float(overall_sims.min()),    4),
            "max":    round(float(overall_sims.max()),    4),
        },
        "per_field": per_field,
        "correlation_sent_bleu4_vs_semantic": corr_bleu4,
    }

    # Save
    with open(METRICS_DIR / "llm_vs_human_semantic_similarity.json", "w") as f:
        json.dump(result, f, indent=2)
    valid_df.to_csv(OUTPUT_DIR / "semantic_similarity_detailed.csv", index=False)

    print("\n" + "=" * 60)
    print("RESULTS")
    print("=" * 60)
    print(f"\nOVERALL Semantic Similarity : {result['overall']['mean']:.4f} "
          f"(std={result['overall']['std']:.4f}, median={result['overall']['median']:.4f})")
    print(f"Valid pairs / Coverage      : {result['overall']['valid_pairs']}/{total_pairs} "
          f"= {result['overall']['coverage_pct']}%")
    if corr_bleu4:
        print(f"Correlation with sent_BLEU-4 : {corr_bleu4:.4f}")
    print()
    print(f"{'Field':<28} {'Valid':>5} {'Cov%':>5}  {'Mean':>6}  {'Std':>6}  {'Median':>7}")
    print("-" * 65)
    for field in FIELDS_ORDER:
        pf = per_field[field]
        mean   = f"{pf['mean']:.4f}"   if pf["mean"]   is not None else "N/A"
        std    = f"{pf['std']:.4f}"    if pf["std"]    is not None else "N/A"
        median = f"{pf['median']:.4f}" if pf["median"] is not None else "N/A"
        print(f"  {field:<26} {pf['valid_pairs']:>5} {pf['coverage_pct']:>5.1f}%  "
              f"{mean:>6}  {std:>6}  {median:>7}")
    print()
    print(f"✓ Saved: {METRICS_DIR/'llm_vs_human_semantic_similarity.json'}")
    print(f"✓ Saved: {OUTPUT_DIR/'semantic_similarity_detailed.csv'}")


if __name__ == "__main__":
    main()
