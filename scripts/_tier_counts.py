import pandas as pd

# sem CSV already contains sent_bleu_4 for valid pairs only (363 rows)
sem  = pd.read_csv("Dataset/metrics/semantic_similarity/semantic_similarity_detailed.csv")
bert = pd.read_csv("Dataset/metrics/semantic_similarity/bertscore_detailed.csv")

FIELDS = ["root_cause","factual_evidence","conceptual_reasoning","steps_of_reproduction","input_test_case","why_concurrent"]
LABELS = {
    "root_cause": "Root Cause",
    "factual_evidence": "Factual Evidence",
    "conceptual_reasoning": "Conceptual Reasoning",
    "steps_of_reproduction": "Steps of Reproduction",
    "input_test_case": "Input Test Case",
    "why_concurrent": "Why Concurrent",
}

sep = "-" * 72

# ── BLEU-4 ──────────────────────────────────────────────────────────────────
print("=" * 72)
print("TIER COUNTS — BLEU-4  (363 valid pairs; tiers: <0.30 / 0.30-0.49 / 0.50+)")
print("=" * 72)
hdr = f"{'Field':<24} {'Valid':>5}   {'Low <0.30':>9}   {'Mod 0.30-0.49':>13}   {'High 0.50+':>10}"
print(hdr)
print(sep)
all_b4 = []
for f in FIELDS:
    sub = sem[sem["field"] == f]["sent_bleu_4"].dropna()
    all_b4 += sub.tolist()
    lo = int((sub < 0.30).sum())
    mo = int(((sub >= 0.30) & (sub < 0.50)).sum())
    hi = int((sub >= 0.50).sum())
    plo = f"{lo} ({lo/len(sub)*100:.0f}%)" if len(sub) else "-"
    pmo = f"{mo} ({mo/len(sub)*100:.0f}%)" if len(sub) else "-"
    phi = f"{hi} ({hi/len(sub)*100:.0f}%)" if len(sub) else "-"
    print(f"{LABELS[f]:<24} {len(sub):>5}   {plo:>9}   {pmo:>13}   {phi:>10}")
print(sep)
arr = pd.Series(all_b4)
lo, mo, hi = int((arr < 0.30).sum()), int(((arr >= 0.30) & (arr < 0.50)).sum()), int((arr >= 0.50).sum())
n = len(arr)
print(f"{'OVERALL':<24} {n:>5}   {lo} ({lo/n*100:.0f}%)        {mo} ({mo/n*100:.0f}%)            {hi} ({hi/n*100:.0f}%)")

# ── Semantic Similarity ─────────────────────────────────────────────────────
print()
print("=" * 72)
print("TIER COUNTS — Semantic Similarity  (tiers: <0.30 / 0.30-0.49 / 0.50+)")
print("=" * 72)
print(hdr)
print(sep)
all_s = []
for f in FIELDS:
    sub = sem[sem["field"] == f]["semantic_similarity"].dropna()
    all_s += sub.tolist()
    lo = int((sub < 0.30).sum())
    mo = int(((sub >= 0.30) & (sub < 0.50)).sum())
    hi = int((sub >= 0.50).sum())
    plo = f"{lo} ({lo/len(sub)*100:.0f}%)"
    pmo = f"{mo} ({mo/len(sub)*100:.0f}%)"
    phi = f"{hi} ({hi/len(sub)*100:.0f}%)"
    print(f"{LABELS[f]:<24} {len(sub):>5}   {plo:>9}   {pmo:>13}   {phi:>10}")
print(sep)
arr = pd.Series(all_s)
lo, mo, hi = int((arr < 0.30).sum()), int(((arr >= 0.30) & (arr < 0.50)).sum()), int((arr >= 0.50).sum())
n = len(arr)
print(f"{'OVERALL':<24} {n:>5}   {lo} ({lo/n*100:.0f}%)        {mo} ({mo/n*100:.0f}%)            {hi} ({hi/n*100:.0f}%)")

# ── BERTScore ────────────────────────────────────────────────────────────────
print()
print("=" * 72)
print("TIER COUNTS — BERTScore F1  (tiers: <0.85 / 0.85-0.89 / 0.90+)")
print("=" * 72)
hdr2 = f"{'Field':<24} {'Valid':>5}   {'Low <0.85':>9}   {'Mod 0.85-0.89':>13}   {'High 0.90+':>10}"
print(hdr2)
print(sep)
all_bs = []
for f in FIELDS:
    sub = bert[bert["field"] == f]["bertscore_F1"].dropna()
    all_bs += sub.tolist()
    lo = int((sub < 0.85).sum())
    mo = int(((sub >= 0.85) & (sub < 0.90)).sum())
    hi = int((sub >= 0.90).sum())
    plo = f"{lo} ({lo/len(sub)*100:.0f}%)"
    pmo = f"{mo} ({mo/len(sub)*100:.0f}%)"
    phi = f"{hi} ({hi/len(sub)*100:.0f}%)"
    print(f"{LABELS[f]:<24} {len(sub):>5}   {plo:>9}   {pmo:>13}   {phi:>10}")
print(sep)
arr = pd.Series(all_bs)
lo, mo, hi = int((arr < 0.85).sum()), int(((arr >= 0.85) & (arr < 0.90)).sum()), int((arr >= 0.90).sum())
n = len(arr)
print(f"{'OVERALL':<24} {n:>5}   {lo} ({lo/n*100:.0f}%)        {mo} ({mo/n*100:.0f}%)            {hi} ({hi/n*100:.0f}%)")
