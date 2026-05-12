#!/usr/bin/env python3
"""
Generate all evaluation tables in plain text for easy copying.
Output: Dataset/metrics/reports/all_tables.txt
"""
import json
from pathlib import Path

METRICS_DIR = Path("Dataset/metrics")

def tier(score, thresholds=(0.30, 0.50)):
    if score is None:
        return "N/A"
    if score >= thresholds[1]:
        return "High (0.50+)"
    if score >= thresholds[0]:
        return "Moderate (0.30-0.49)"
    return "Low (<0.30)"

# BERTScore uses different thresholds (contextual, scores naturally higher)
def tier_bert(score):
    if score is None:
        return "N/A"
    if score >= 0.90:
        return "High (0.90+)"
    if score >= 0.85:
        return "Moderate (0.85-0.89)"
    return "Low (<0.85)"

# Load data
bleu = json.loads((METRICS_DIR / "llm_vs_human_bleu_summary.json").read_text())
sem  = json.loads((METRICS_DIR / "llm_vs_human_semantic_similarity.json").read_text())
bert = json.loads((METRICS_DIR / "llm_vs_human_bertscore.json").read_text())

FIELDS = ["root_cause", "factual_evidence", "conceptual_reasoning",
          "steps_of_reproduction", "input_test_case", "why_concurrent"]
FIELD_LABELS = {
    "root_cause":            "Root Cause",
    "factual_evidence":      "Factual Evidence",
    "conceptual_reasoning":  "Conceptual Reasoning",
    "steps_of_reproduction": "Steps of Reproduction",
    "input_test_case":       "Input Test Case",
    "why_concurrent":        "Why Concurrent",
}

# Build overall BLEU from top-level keys (BLEU JSON has no "overall" dict)
bleu_overall = {
    "valid_pairs":  bleu["pairs_scored"],
    "bleu_1": bleu["overall_bleu_1"],
    "bleu_2": bleu["overall_bleu_2"],
    "bleu_3": bleu["overall_bleu_3"],
    "bleu_4": bleu["overall_bleu_4"],
}

lines = []
def h(title):
    lines.append("")
    lines.append("=" * 80)
    lines.append(title)
    lines.append("=" * 80)

def section(title):
    lines.append("")
    lines.append("-" * 60)
    lines.append(title)
    lines.append("-" * 60)

h("ALL EVALUATION TABLES — BUG REPORT EXPLAINABILITY PROJECT")
lines.append("Dataset: 142 unique Red Hat Bugzilla bugs, 852 annotation pairs")
lines.append("Valid pairs: 363 / 852 = 42.6% (non-empty on both sides)")
lines.append("")
lines.append("Metrics:")
lines.append("  BLEU-1/2/3/4 : Corpus BLEU (Papineni et al., 2002) — NLTK corpus_bleu")
lines.append("  Semantic Sim  : Cosine similarity, all-MiniLM-L6-v2 (Reimers & Gurevych, 2019)")
lines.append("  BERTScore F1  : Contextual token matching, roberta-large (Zhang et al., 2020)")
lines.append("")
lines.append("Score Tiers:")
lines.append("  BLEU / Semantic:  High = >=0.50 | Moderate = 0.30-0.49 | Low = <0.30")
lines.append("  BERTScore:        High = >=0.90  | Moderate = 0.85-0.89  | Low = <0.85")

# ──────────────────────────────────────────────────────────────────────────────
# TABLE 1 — CORPUS BLEU STANDARD
# ──────────────────────────────────────────────────────────────────────────────
section("TABLE 1A — Corpus BLEU Scores (Standard, no tiers)")
header = f"{'Field':<24} {'Valid':>5} {'Cov%':>5}  {'BLEU-1':>6}  {'BLEU-2':>6}  {'BLEU-3':>6}  {'BLEU-4':>6}"
lines.append(header)
lines.append("-" * len(header))
for f in FIELDS:
    pf = bleu["per_field"][f]
    b1 = f"{pf['bleu_1']:.4f}" if pf['bleu_1'] is not None else "   N/A"
    b2 = f"{pf['bleu_2']:.4f}" if pf['bleu_2'] is not None else "   N/A"
    b3 = f"{pf['bleu_3']:.4f}" if pf['bleu_3'] is not None else "   N/A"
    b4 = f"{pf['bleu_4']:.4f}" if pf['bleu_4'] is not None else "   N/A"
    cov = pf['valid_pairs'] / 142 * 100
    lines.append(f"{FIELD_LABELS[f]:<24} {pf['valid_pairs']:>5} {cov:>5.1f}%  {b1:>6}  {b2:>6}  {b3:>6}  {b4:>6}")
ov = bleu_overall
lines.append("-" * len(header))
lines.append(f"{'OVERALL':<24} {ov['valid_pairs']:>5} {ov['valid_pairs']/852*100:>5.1f}%  {ov['bleu_1']:>6.4f}  {ov['bleu_2']:>6.4f}  {ov['bleu_3']:>6.4f}  {ov['bleu_4']:>6.4f}")

section("TABLE 1B — Corpus BLEU Scores (with BLEU-4 Tier Labels)")
header = f"{'Field':<24} {'Valid':>5} {'BLEU-1':>6}  {'BLEU-2':>6}  {'BLEU-3':>6}  {'BLEU-4':>6}  {'BLEU-4 Tier':<22}"
lines.append(header)
lines.append("-" * len(header))
for f in FIELDS:
    pf = bleu["per_field"][f]
    b4v = pf['bleu_4']
    b1 = f"{pf['bleu_1']:.4f}" if pf['bleu_1'] is not None else "   N/A"
    b2 = f"{pf['bleu_2']:.4f}" if pf['bleu_2'] is not None else "   N/A"
    b3 = f"{pf['bleu_3']:.4f}" if pf['bleu_3'] is not None else "   N/A"
    b4 = f"{b4v:.4f}" if b4v is not None else "   N/A"
    t  = tier(b4v)
    lines.append(f"{FIELD_LABELS[f]:<24} {pf['valid_pairs']:>5} {b1:>6}  {b2:>6}  {b3:>6}  {b4:>6}  {t:<22}")
ov = bleu_overall
lines.append("-" * len(header))
lines.append(f"{'OVERALL':<24} {ov['valid_pairs']:>5} {ov['bleu_1']:>6.4f}  {ov['bleu_2']:>6.4f}  {ov['bleu_3']:>6.4f}  {ov['bleu_4']:>6.4f}  {tier(ov['bleu_4']):<22}")

# ──────────────────────────────────────────────────────────────────────────────
# TABLE 2 — SEMANTIC SIMILARITY
# ──────────────────────────────────────────────────────────────────────────────
section("TABLE 2A — Semantic Similarity Scores (Standard, no tiers)")
header = f"{'Field':<24} {'Valid':>5} {'Cov%':>5}  {'Mean':>6}  {'Std':>6}  {'Median':>7}"
lines.append(header)
lines.append("-" * len(header))
for f in FIELDS:
    pf = sem["per_field"][f]
    mean   = f"{pf['mean']:.4f}"   if pf['mean']   is not None else "   N/A"
    std    = f"{pf['std']:.4f}"    if pf['std']     is not None else "   N/A"
    median = f"{pf['median']:.4f}" if pf['median']  is not None else "    N/A"
    lines.append(f"{FIELD_LABELS[f]:<24} {pf['valid_pairs']:>5} {pf['coverage_pct']:>5.1f}%  {mean:>6}  {std:>6}  {median:>7}")
ov_s = sem["overall"]
lines.append("-" * len(header))
lines.append(f"{'OVERALL':<24} {ov_s['valid_pairs']:>5} {ov_s['coverage_pct']:>5.1f}%  {ov_s['mean']:>6.4f}  {ov_s['std']:>6.4f}  {ov_s['median']:>7.4f}")

section("TABLE 2B — Semantic Similarity Scores (with Tier Labels)")
header = f"{'Field':<24} {'Valid':>5} {'Mean':>6}  {'Std':>6}  {'Median':>7}  {'Tier':<22}"
lines.append(header)
lines.append("-" * len(header))
for f in FIELDS:
    pf = sem["per_field"][f]
    mean   = f"{pf['mean']:.4f}"   if pf['mean']   is not None else "   N/A"
    std    = f"{pf['std']:.4f}"    if pf['std']     is not None else "   N/A"
    median = f"{pf['median']:.4f}" if pf['median']  is not None else "    N/A"
    t = tier(pf['mean'])
    lines.append(f"{FIELD_LABELS[f]:<24} {pf['valid_pairs']:>5} {mean:>6}  {std:>6}  {median:>7}  {t:<22}")
ov_s = sem["overall"]
lines.append("-" * len(header))
lines.append(f"{'OVERALL':<24} {ov_s['valid_pairs']:>5} {ov_s['mean']:>6.4f}  {ov_s['std']:>6.4f}  {ov_s['median']:>7.4f}  {tier(ov_s['mean']):<22}")

# ──────────────────────────────────────────────────────────────────────────────
# TABLE 3 — BERTSCORE
# ──────────────────────────────────────────────────────────────────────────────
section("TABLE 3A — BERTScore (Standard, no tiers)")
header = f"{'Field':<24} {'Valid':>5} {'Cov%':>5}  {'F1':>6}  {'Prec':>6}  {'Recall':>7}  {'F1 Std':>7}"
lines.append(header)
lines.append("-" * len(header))
for f in FIELDS:
    pf = bert["per_field"][f]
    f1  = f"{pf['f1_mean']:.4f}"       if pf.get('f1_mean')        is not None else "   N/A"
    p   = f"{pf['precision_mean']:.4f}" if pf.get('precision_mean') is not None else "   N/A"
    r   = f"{pf['recall_mean']:.4f}"    if pf.get('recall_mean')    is not None else "    N/A"
    std = f"{pf['f1_std']:.4f}"         if pf.get('f1_std')         is not None else "    N/A"
    lines.append(f"{FIELD_LABELS[f]:<24} {pf['valid_pairs']:>5} {pf['coverage_pct']:>5.1f}%  {f1:>6}  {p:>6}  {r:>7}  {std:>7}")
ov_t = bert["overall"]
lines.append("-" * len(header))
lines.append(f"{'OVERALL':<24} {ov_t['valid_pairs']:>5} {ov_t['coverage_pct']:>5.1f}%  {ov_t['f1_mean']:>6.4f}  {'---':>6}  {'---':>7}  {ov_t['f1_std']:>7.4f}")

section("TABLE 3B — BERTScore (with F1 Tier Labels)")
header = f"{'Field':<24} {'Valid':>5} {'F1':>6}  {'Prec':>6}  {'Recall':>7}  {'F1 Tier':<22}"
lines.append(header)
lines.append("-" * len(header))
for f in FIELDS:
    pf = bert["per_field"][f]
    f1  = f"{pf['f1_mean']:.4f}"       if pf.get('f1_mean')        is not None else "   N/A"
    p   = f"{pf['precision_mean']:.4f}" if pf.get('precision_mean') is not None else "   N/A"
    r   = f"{pf['recall_mean']:.4f}"    if pf.get('recall_mean')    is not None else "    N/A"
    t   = tier_bert(pf.get('f1_mean'))
    lines.append(f"{FIELD_LABELS[f]:<24} {pf['valid_pairs']:>5} {f1:>6}  {p:>6}  {r:>7}  {t:<22}")
ov_t = bert["overall"]
lines.append("-" * len(header))
lines.append(f"{'OVERALL':<24} {ov_t['valid_pairs']:>5} {ov_t['f1_mean']:>6.4f}  {'---':>6}  {'---':>7}  {tier_bert(ov_t['f1_mean']):<22}")

# ──────────────────────────────────────────────────────────────────────────────
# TABLE 4 — ALL METRICS COMBINED
# ──────────────────────────────────────────────────────────────────────────────
ov = bleu_overall
section("TABLE 4A — All Metrics Combined (Standard)")
header = f"{'Field':<24} {'Valid':>5} {'B-1':>6} {'B-2':>6} {'B-3':>6} {'B-4':>6}  {'SemSim':>7}  {'BS-F1':>7}"
lines.append(header)
lines.append("-" * len(header))
for f in FIELDS:
    pb = bleu["per_field"][f]
    ps = sem["per_field"][f]
    pt = bert["per_field"][f]
    b1 = f"{pb['bleu_1']:.4f}" if pb['bleu_1'] is not None else "  N/A "
    b2 = f"{pb['bleu_2']:.4f}" if pb['bleu_2'] is not None else "  N/A "
    b3 = f"{pb['bleu_3']:.4f}" if pb['bleu_3'] is not None else "  N/A "
    b4 = f"{pb['bleu_4']:.4f}" if pb['bleu_4'] is not None else "  N/A "
    ss = f"{ps['mean']:.4f}"   if ps.get('mean') is not None else "   N/A "
    bs = f"{pt['f1_mean']:.4f}" if pt.get('f1_mean') is not None else "   N/A "
    lines.append(f"{FIELD_LABELS[f]:<24} {pb['valid_pairs']:>5} {b1:>6} {b2:>6} {b3:>6} {b4:>6}  {ss:>7}  {bs:>7}")
lines.append("-" * len(header))
lines.append(f"{'OVERALL':<24} {ov['valid_pairs']:>5} {ov['bleu_1']:>6.4f} {ov['bleu_2']:>6.4f} {ov['bleu_3']:>6.4f} {ov['bleu_4']:>6.4f}  {ov_s['mean']:>7.4f}  {ov_t['f1_mean']:>7.4f}")

section("TABLE 4B — All Metrics with Tier Labels")
header = f"{'Field':<24} {'Valid':>5} {'BLEU-4':>6}  {'B4 Tier':<22}  {'SemSim':>7}  {'Sem Tier':<22}  {'BScore F1':>9}  {'BS Tier':<22}"
lines.append(header)
lines.append("-" * len(header))
for f in FIELDS:
    pb = bleu["per_field"][f]
    ps = sem["per_field"][f]
    pt = bert["per_field"][f]
    b4v = pb['bleu_4']
    ssv = ps.get('mean')
    bsv = pt.get('f1_mean')
    b4  = f"{b4v:.4f}"  if b4v is not None else "   N/A"
    ss  = f"{ssv:.4f}"  if ssv is not None else "    N/A"
    bs  = f"{bsv:.4f}"  if bsv is not None else "      N/A"
    lines.append(f"{FIELD_LABELS[f]:<24} {pb['valid_pairs']:>5} {b4:>6}  {tier(b4v):<22}  {ss:>7}  {tier(ssv):<22}  {bs:>9}  {tier_bert(bsv):<22}")
lines.append("-" * len(header))
lines.append(f"{'OVERALL':<24} {ov['valid_pairs']:>5} {ov['bleu_4']:>6.4f}  {tier(ov['bleu_4']):<22}  {ov_s['mean']:>7.4f}  {tier(ov_s['mean']):<22}  {ov_t['f1_mean']:>9.4f}  {tier_bert(ov_t['f1_mean']):<22}")

# ──────────────────────────────────────────────────────────────────────────────
# TABLE 5 — CORRELATIONS
# ──────────────────────────────────────────────────────────────────────────────
section("TABLE 5 — Metric Correlations (sentence-level, Pearson r)")
corr_b4_sem  = sem.get('correlation_sent_bleu4_vs_semantic', 'N/A')
corr_b4_bert = bert.get('correlation_sent_bleu4_vs_bertscore_f1', 'N/A')
corr_sem_bert= bert.get('correlation_semantic_sim_vs_bertscore_f1', 'N/A')
fmt_r = lambda v: f"{v:.4f}" if isinstance(v, float) else str(v)
lines.append(f"  BLEU-4 vs Semantic Similarity : {fmt_r(corr_b4_sem)}")
lines.append(f"  BLEU-4 vs BERTScore F1        : {fmt_r(corr_b4_bert)}")
lines.append(f"  Semantic Sim vs BERTScore F1  : {fmt_r(corr_sem_bert)}")

# ──────────────────────────────────────────────────────────────────────────────
# TABLE 6 — OVERALL SUMMARY
# ──────────────────────────────────────────────────────────────────────────────
section("TABLE 6 — Overall Summary (one row per metric)")
lines.append(f"{'Metric':<20} {'Score':>7}  {'Tier':<22}  Notes")
lines.append("-" * 75)
lines.append(f"{'BLEU-1':<20} {ov['bleu_1']:>7.4f}  {tier(ov['bleu_1']):<22}  Unigram overlap")
lines.append(f"{'BLEU-2':<20} {ov['bleu_2']:>7.4f}  {tier(ov['bleu_2']):<22}  Bigram overlap")
lines.append(f"{'BLEU-3':<20} {ov['bleu_3']:>7.4f}  {tier(ov['bleu_3']):<22}  Trigram overlap")
lines.append(f"{'BLEU-4':<20} {ov['bleu_4']:>7.4f}  {tier(ov['bleu_4']):<22}  4-gram (primary NLG metric)")
lines.append(f"{'Semantic Sim':<20} {ov_s['mean']:>7.4f}  {tier(ov_s['mean']):<22}  Embedding cosine (MiniLM-L6-v2)")
lines.append(f"{'BERTScore F1':<20} {ov_t['f1_mean']:>7.4f}  {tier_bert(ov_t['f1_mean']):<22}  Contextual token matching (RoBERTa-L)")

lines.append("")
lines.append("=" * 80)
lines.append("END OF TABLES")
lines.append("=" * 80)

out = Path("Dataset/metrics/reports/all_tables.txt")
out.write_text("\n".join(lines))
print(f"Written: {out}")
print(f"Lines: {len(lines)}")
