import pandas as pd

HUMAN_COLS = {
    'root_cause': 'What is the root cause??',
    'factual_evidence': 'Why with (factual evidence)?',
    'conceptual_reasoning': ' Conceptual reasoning??',
    'steps_of_reproduction': 'What are the steps of reproduction?',
    'input_test_case': 'Input/test case?',
    'why_concurrent': 'why is it concurrent?\n',
}

# Load human annotations (186 rows, 142 unique bugs after dedup)
human_df = pd.read_excel("Dataset/merged_annotations.xlsx")
# Keep only unique bugs (take first occurrence per Bug Id)
human_df = human_df.drop_duplicates(subset='Bug Id', keep='first')
print(f"Unique bugs (human): {len(human_df)}")

# Load LLM annotations
llm_df = pd.read_excel("Dataset/llm_annotations.xlsx")
print(f"LLM rows: {len(llm_df)}")
print("LLM columns:", llm_df.columns.tolist())
