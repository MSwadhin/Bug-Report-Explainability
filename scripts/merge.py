#!/usr/bin/env python3
import pandas as pd
import glob
from pathlib import Path

base_path = "Dataset/Human-Annotated"
output_path = "Dataset/merged_annotations.xlsx"

xlsx_files = sorted(glob.glob(f"{base_path}/*.xlsx"))
print(f"Found {len(xlsx_files)} files")

dfs = []
for filepath in xlsx_files:
    df = pd.read_excel(filepath, sheet_name=0, header=1)
    # Normalize first column: Split 3/4 have 'Unnamed: 0' instead of 'Bug Id'
    if 'Unnamed: 0' in df.columns and 'Bug Id' not in df.columns:
        df.rename(columns={'Unnamed: 0': 'Bug Id'}, inplace=True)
    df = df.dropna(subset=['Bug Id'], how='all')
    df['_source_file'] = Path(filepath).stem
    dfs.append(df)
    print(f"{Path(filepath).name}: {len(df)} rows")

merged_df = pd.concat(dfs, ignore_index=True)
print(f"Total rows: {merged_df.shape[0]}")

merged_df.to_excel(output_path, index=False, engine='openpyxl')
print(f"Saved to {output_path}")
