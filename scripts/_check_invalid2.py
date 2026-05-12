import pandas as pd

FIELDS = ['root_cause', 'factual_evidence', 'conceptual_reasoning',
          'steps_of_reproduction', 'input_test_case', 'why_concurrent']

df = pd.read_excel("Dataset/merged_annotations.xlsx")
print("merged_annotations shape:", df.shape)
print("Columns:", df.columns.tolist())
print()

# Check emptiness per field for both human and LLM columns
for field in FIELDS:
    human_col = field  # guess – show what cols exist
    # find matching columns
    matching = [c for c in df.columns if field in c.lower()]
    print(f"{field}: {matching}")
