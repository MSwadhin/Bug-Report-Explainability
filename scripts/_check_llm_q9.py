import pandas as pd, re

df = pd.read_excel("Dataset/llm_annotations.xlsx")
if "bug_id_parsed" not in df.columns:
    df['bug_id_parsed'] = df['Bug Id'].apply(lambda x: int(re.search(r'(\d{3,})', str(x)).group(1)) if re.search(r'(\d{3,})', str(x)) else None)

# Concurrent bugs (human has why_concurrent text)
human_df = pd.read_excel("Dataset/merged_annotations.xlsx")
concurrent_bugs = human_df[~(human_df['why is it concurrent?\n'].isna() | (human_df['why is it concurrent?\n'].str.strip() == ''))]['Bug Id'].tolist()

# Parse bug IDs
def parse_id(v):
    m = re.search(r'(\d{4,})', str(v))
    return int(m.group(1)) if m else None

concurrent_ids = [parse_id(b) for b in concurrent_bugs if parse_id(b)]
print(f"Concurrent bugs (human annotated): {len(concurrent_ids)} — {concurrent_ids[:5]}")

# Look at LLM raw output for first few
for bug_id in concurrent_ids[:3]:
    row = df[df['bug_id_parsed'] == bug_id]
    if len(row) == 0:
        print(f"\nbug {bug_id}: NOT FOUND in LLM file")
        continue
    llm_text = str(row.iloc[0].get('llm_annotation', ''))
    print(f"\n=== bug {bug_id} LLM annotation (last 600 chars) ===")
    print(llm_text[-600:])
