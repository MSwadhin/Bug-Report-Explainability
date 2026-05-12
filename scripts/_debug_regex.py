import pandas as pd, re

df = pd.read_excel("Dataset/llm_annotations.xlsx")
if "bug_id_parsed" not in df.columns:
    df['bug_id_parsed'] = df['Bug Id'].apply(lambda x: int(re.search(r'(\d{3,})', str(x)).group(1)) if re.search(r'(\d{3,})', str(x)) else None)

# Current extraction pattern
CURRENT = re.compile(r"(?m)^\s*\*{0,2}(\d)\.\s*[^:\n]+:\s*\*{0,2}\s*")

# Check a working case (226749) and a broken case (438076)
for bug_id in [226749, 438076, 235994, 155760]:
    row = df[df['bug_id_parsed'] == bug_id]
    if len(row) == 0:
        continue
    llm_text = str(row.iloc[0].get('llm_annotation', ''))
    matches = list(CURRENT.finditer(llm_text))
    print(f"\nbug {bug_id}: found {len(matches)} section headers")
    for m in matches:
        print(f"  Q{m.group(1)}: '{llm_text[m.start():m.end()].strip()[:60]}'")
    
    # Show section 9 specifically
    q9_text = [llm_text[m.start():m.start()+150] for m in matches if m.group(1)=='9']
    if q9_text:
        print(f"  >>> Q9 header text: '{q9_text[0]}'")
    
    # Find raw occurrence of "9." in text
    raw_9 = [m.start() for m in re.finditer(r'(?m)^\s*\*{0,2}9\.', llm_text)]
    print(f"  Raw '9.' occurrences: {len(raw_9)}")
    for pos in raw_9:
        print(f"    '{llm_text[pos:pos+80].strip()}'")
