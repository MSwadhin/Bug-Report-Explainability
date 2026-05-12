import pandas as pd

df = pd.read_csv("Dataset/metrics/llm_vs_human_bleu_detailed.csv")
print(f"BLEU detailed CSV: {len(df)} rows\n")

FIELDS = ['root_cause', 'factual_evidence', 'conceptual_reasoning',
          'steps_of_reproduction', 'input_test_case', 'why_concurrent']

print(f"{'Field':<28} {'Total':>5} {'Valid':>5} {'BothEmpty':>9} {'OnlyHuman':>9} {'OnlyLLM':>7}")
print("-" * 68)
for field in FIELDS:
    sub = df[df['field'] == field].copy()
    h_empty = (sub['human_text'].isna() | (sub['human_text'].str.strip() == '')).sum()
    l_empty = (sub['llm_text'].isna()   | (sub['llm_text'].str.strip() == '')).sum()
    both    = ((sub['human_text'].isna() | (sub['human_text'].str.strip() == '')) &
               (sub['llm_text'].isna()   | (sub['llm_text'].str.strip() == ''))).sum()
    only_h  = h_empty - both
    only_l  = l_empty - both
    valid_mask = (~(sub['human_text'].isna() | (sub['human_text'].str.strip() == '')) &
                  ~(sub['llm_text'].isna()   | (sub['llm_text'].str.strip() == '')))
    valid = valid_mask.sum()
    print(f"{field:<28} {len(sub):>5} {valid:>5} {both:>9} {only_h:>9} {only_l:>7}")

# Also show token-length distributions for "invalid" (zero-token) pairs
print()
print("Token length distributions (human_len_tokens vs llm_len_tokens):")
for field in FIELDS:
    sub = df[df['field'] == field].copy()
    print(f"\n  {field}:")
    print(f"    human tokens=0: {(sub['human_len_tokens']==0).sum()}")
    print(f"    llm   tokens=0: {(sub['llm_len_tokens']==0).sum()}")
    print(f"    human median token len: {sub['human_len_tokens'].median():.0f}")
    print(f"    llm   median token len: {sub['llm_len_tokens'].median():.0f}")
