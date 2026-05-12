import pandas as pd

df = pd.read_csv("Dataset/metrics/semantic_similarity/semantic_similarity_detailed.csv")
print(f"Total rows: {len(df)}  Fields: {df['field'].nunique()}\n")

rows = []
for field in sorted(df['field'].unique()):
    sub = df[df['field'] == field].copy()
    h_empty = (sub['human_text'].isna() | (sub['human_text'].str.strip() == '')).sum()
    l_empty = (sub['llm_text'].isna()   | (sub['llm_text'].str.strip() == '')).sum()
    both    = ((sub['human_text'].isna() | (sub['human_text'].str.strip() == '')) &
               (sub['llm_text'].isna()   | (sub['llm_text'].str.strip() == ''))).sum()
    only_h  = h_empty - both
    only_l  = l_empty - both
    valid   = len(sub) - h_empty - only_l
    rows.append((field, len(sub), valid, both, only_h, only_l))

print(f"{'Field':<30} {'Total':>5} {'Valid':>5} {'Both empty':>10} {'Only human':>10} {'Only LLM':>8}")
print("-" * 75)
for r in rows:
    print(f"{r[0]:<30} {r[1]:>5} {r[2]:>5} {r[3]:>10} {r[4]:>10} {r[5]:>8}")

total_valid = sum(r[2] for r in rows)
total       = sum(r[1] for r in rows)
print("-" * 75)
print(f"{'TOTAL':<30} {total:>5} {total_valid:>5}   ({100*total_valid/total:.1f}% coverage)")
