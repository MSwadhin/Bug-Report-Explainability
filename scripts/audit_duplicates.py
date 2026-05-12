#!/usr/bin/env python3
import re
from pathlib import Path

import pandas as pd

p = Path("Dataset/merged_annotations.xlsx")
df = pd.read_excel(p)


def parse_id(v):
    if pd.isna(v):
        return None
    s = str(v).strip()
    try:
        return int(float(s))
    except Exception:
        pass
    m = re.search(r"id=(\d+)", s)
    if m:
        return int(m.group(1))
    m = re.search(r"(\d{3,})", s)
    if m:
        return int(m.group(1))
    return None


parsed = []
for _, row in df.iterrows():
    bid = parse_id(row.get("Bug Id"))
    if bid is None:
        bid = parse_id(row.get("Bug Link"))
    parsed.append(bid)

df["_parsed_bug_id"] = parsed

rows_total = len(df)
rows_parsed = int(df["_parsed_bug_id"].notna().sum())
unique_parsed = int(df["_parsed_bug_id"].nunique(dropna=True))
raw_unique = int(df["Bug Id"].nunique(dropna=True))

counts = df["_parsed_bug_id"].value_counts(dropna=True)
duplicate_bug_ids = counts[counts > 1]
rows_in_duplicate_groups = int(duplicate_bug_ids.sum())
extra_duplicate_rows = int((duplicate_bug_ids - 1).sum())

print(f"TOTAL_ROWS={rows_total}")
print(f"PARSEABLE_ROWS={rows_parsed}")
print(f"UNIQUE_PARSED_BUG_IDS={unique_parsed}")
print(f"RAW_BUG_ID_NUNIQUE={raw_unique}")
print(f"DUPLICATE_BUG_ID_GROUPS={int(len(duplicate_bug_ids))}")
print(f"ROWS_IN_DUPLICATE_GROUPS={rows_in_duplicate_groups}")
print(f"EXTRA_ROWS_BEYOND_UNIQUE={extra_duplicate_rows}")

print("TOP_DUPLICATES_START")
for bug_id, c in duplicate_bug_ids.sort_values(ascending=False).head(20).items():
    sub = df[df["_parsed_bug_id"] == bug_id]
    srcs = sorted(set(str(x) for x in sub.get("_source_file", pd.Series()).dropna().tolist()))
    print(f"{int(bug_id)}\tcount={int(c)}\tsources={srcs}")
print("TOP_DUPLICATES_END")
