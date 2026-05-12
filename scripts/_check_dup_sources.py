import re
import pandas as pd

files = {
    "Masum":   "Dataset/Human-Annotated/Masum.xlsx",
    "Mehreen": "Dataset/Human-Annotated/Mehreen.xlsx",
    "Subarna": "Dataset/Human-Annotated/Split 3 - Subarna.xlsx",
    "Suborno": "Dataset/Human-Annotated/Split 4 - Suborno.xlsx",
}

def parse_id(v):
    if pd.isna(v): return None
    s = str(v).strip()
    try: return int(float(s))
    except: pass
    m = re.search(r"id=(\d+)", s)
    if m: return int(m.group(1))
    m = re.search(r"(\d{3,})", s)
    if m: return int(m.group(1))
    return None

# ── per-file stats ────────────────────────────────────────────────────────────
print("PER-ANNOTATOR FILE STATS")
print(f"{'Annotator':<10} {'Rows':>5}  {'Unique IDs':>10}  {'Duplicates within file':>22}")
print("-" * 55)

def load_file(path):
    df = pd.read_excel(path)
    # Masum & Mehreen have real headers in row 0 of the data, not as Excel headers
    if "Bug Id" not in df.columns and df.iloc[0].astype(str).str.contains("Bug Id|Bug Link", case=False).any():
        df.columns = df.iloc[0]
        df = df.iloc[1:].reset_index(drop=True)
    return df

dfs = {}
for name, path in files.items():
    df = load_file(path)
    df["_parsed_id"] = df.apply(
        lambda r: parse_id(r.get("Bug Id")) or parse_id(r.get("Bug Link")), axis=1
    )
    dfs[name] = df
    n = len(df)
    uniq = int(df["_parsed_id"].nunique(dropna=True))
    vc = df["_parsed_id"].value_counts(dropna=True)
    intra_dups = int((vc[vc > 1] - 1).sum())
    print(f"{name:<10} {n:>5}  {uniq:>10}  {intra_dups:>22}")

# ── cross-annotator duplicates ────────────────────────────────────────────────
all_ids = {}
for name, df in dfs.items():
    for bid in df["_parsed_id"].dropna().astype(int):
        all_ids.setdefault(bid, []).append(name)

cross_dups = {k: v for k, v in all_ids.items() if len(v) > 1}

# intra-file dups (same annotator, same bug twice)
intra = {k: v for k, v in cross_dups.items() if len(set(v)) == 1}
# cross-file dups (two different annotators annotated the same bug)
cross = {k: v for k, v in cross_dups.items() if len(set(v)) > 1}

print()
print(f"TOTAL UNIQUE BUG IDs ACROSS ALL FILES : {len(all_ids)}")
print(f"IDs annotated more than once (total)  : {len(cross_dups)}")
print(f"  -> Same annotator twice (intra-file): {len(intra)}")
print(f"  -> Different annotators (cross-file): {len(cross)}")

if intra:
    print()
    print("INTRA-FILE DUPLICATES (same annotator, same bug ID appears twice):")
    print(f"  {'Bug ID':>8}  Annotator")
    print("  " + "-" * 30)
    for bid, anns in sorted(intra.items()):
        print(f"  {bid:>8}  {anns[0]}  (x{len(anns)})")

if cross:
    print()
    print("CROSS-FILE DUPLICATES (same bug ID annotated by multiple annotators):")
    print(f"  {'Bug ID':>8}  Annotators")
    print("  " + "-" * 40)
    for bid, anns in sorted(cross.items()):
        print(f"  {bid:>8}  {', '.join(anns)}")
