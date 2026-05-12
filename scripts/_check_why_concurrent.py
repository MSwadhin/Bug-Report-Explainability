import pandas as pd

df = pd.read_csv("Dataset/metrics/llm_vs_human_bleu_detailed.csv")
sub = df[df['field'] == 'why_concurrent'].copy()

print(f"Total why_concurrent rows: {len(sub)}")
print()

# Show all rows where either side is non-empty
non_trivial = sub[~((sub['human_text'].isna() | (sub['human_text'].str.strip() == '')) &
                    (sub['llm_text'].isna()   | (sub['llm_text'].str.strip() == '')))]

print(f"Rows where at least one side is non-empty: {len(non_trivial)}")
print()

# Show rows where human is non-empty
human_nonempty = sub[~(sub['human_text'].isna() | (sub['human_text'].str.strip() == ''))]
print(f"Human non-empty: {len(human_nonempty)}")
for _, r in human_nonempty.iterrows():
    print(f"  bug {r['bug_id']}: human='{str(r['human_text'])[:80]}'  llm='{str(r['llm_text'])[:80]}'")

print()
# Show rows where LLM is non-empty
llm_nonempty = sub[~(sub['llm_text'].isna() | (sub['llm_text'].str.strip() == ''))]
print(f"LLM non-empty: {len(llm_nonempty)}")
for _, r in llm_nonempty.head(10).iterrows():
    print(f"  bug {r['bug_id']}: llm='{str(r['llm_text'])[:100]}'")
