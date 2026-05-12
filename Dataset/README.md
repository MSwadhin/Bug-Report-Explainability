# Bug Report Annotation Dataset

This directory contains bug report data and LLM annotation scripts.

## Directory Structure

```
Dataset/
├── Human-Annotated/          # Original human-annotated files
│   ├── Masum.xlsx
│   ├── Mehreen.xlsx
│   ├── Split 3 - Subarna.xlsx
│   └── Split 4 - Suborno.xlsx
├── merged_annotations.xlsx    # Consolidated human annotations
├── llm_annotations.xlsx       # LLM-generated annotations (after running annotation script)
├── prompts/
│   └── annotation_prompt.md   # LLM annotation prompt
└── README.md                  # This file
```

## Quick Start

### Prerequisites

1. **Python 3.7+**
2. **Required packages:**
   ```bash
   pip install pandas openpyxl requests
   ```

3. **Ollama** - Install and run the Ollama server:
   ```bash
   # Install from https://ollama.ai
   
   # Start the Ollama server in a separate terminal
   ollama serve
   
   # Pull the model (optional, if not gpt-oss)
   ollama pull gpt-oss
   ```

### Step 1: Merge Annotation Files

Combine all human-annotated Excel files into a single file:

```bash
cd .. && python scripts/merge_annotations.py
# or
python scripts/merge.py
```

**Output:** `Dataset/merged_annotations.xlsx` (186 bug reports)

### Step 2: Run LLM Annotation

Annotate bug reports using Ollama:

```bash
cd .. && python scripts/collect_and_annotate.py
```

**Requirements:**
- Ollama server must be running (`ollama serve`)
- Model specified in script (default: `gpt-oss`)

**Output:** `Dataset/llm_annotations.xlsx`

### Step 3: Run Specific Bugs (Optional)

To annotate a subset of bugs:

```python
import pandas as pd
from scripts.collect_and_annotate import construct_bug_report, call_ollama

df = pd.read_excel('Dataset/merged_annotations.xlsx')
bug_row = df.iloc[0]
report = construct_bug_report(bug_row)
annotation = call_ollama(report, prompt_template)
print(annotation)
```

## Annotation Format

### Columns in Merged File

1. **Bug Id** - Unique bug identifier
2. **Bug Link** - Bug tracker link/ID
3. **What is the root cause??** - Root cause annotation
4. **Why with (factual evidence)?** - Evidence for the root cause
5. **Conceptual reasoning??** - Conceptual explanation
6. **Source code available?** - Whether source code is included (Yes/No)
7. **steps to reproduce available?** - Whether reproduction steps exist (Yes/No)
8. **What are the steps of reproduction?** - Detailed reproduction steps
9. **Input/test case?** - Test cases included
10. **Is this bug concurrent?** - Whether bug is concurrency-related (Yes/No)
11. **why is it concurrent?** - Explanation of concurrency aspect
12. **_source** - Source file (Masum, Mehreen, etc.)

### LLM Annotation Prompt

The LLM receives the annotation prompt (`Dataset/prompts/annotation_prompt.md`) which instructs it to:

- **Only use information explicitly in the bug report**
- **Not use external knowledge or source code lookups**
- **Distinguish between stated facts and inferences**
- **Respond with "Not specified in report" when information is absent**

## Troubleshooting

### Ollama Connection Error

```
ERROR: Cannot connect to Ollama at http://localhost:11434
```

**Solution:**
```bash
# Terminal 1: Start Ollama server
ollama serve

# Terminal 2: In project directory
python scripts/collect_and_annotate.py
```

### Model Not Found

```
ERROR: Model 'gpt-oss' not found
```

**Solution:**
```bash
# Pull the model
ollama pull gpt-oss

# Or modify the script to use a different model
# Available models: llama2, neural-chat, mistral, openchat, etc.
ollama list
```

### Memory Issues

If running out of memory with large batches, modify the script to:

1. Process bugs in smaller batches
2. Reduce batch size in the for loop
3. Add garbage collection:

```python
import gc
gc.collect()  # Add after each annotation
```

## Configuration

To use a different Ollama model, edit `scripts/collect_and_annotate.py`:

```python
OLLAMA_MODEL = "llama2"  # Change this to your preferred model
```

Available models and performance:
- `gpt-oss` - Fast, good for general tasks
- `llama2` - Larger, slower, better accuracy
- `neural-chat` - Optimized for chat
- `mistral` - Good balance of speed and quality

## Notes

- Each bug report annotation takes ~30-60 seconds depending on model
- Total annotation time for 186 bugs: ~3-6 hours
- Temperature is set to 0.1 for consistent, deterministic outputs
- Ollama runs locally on your machine (no cloud services needed)

## Output Format

The `llm_annotations.xlsx` file includes:
- All original columns from merged file
- `llm_annotation` - The LLM's response to the annotation prompt
- `annotation_timestamp` - When the annotation was generated

## References

- [Ollama Documentation](https://github.com/ollama/ollama)
- [Ollama Model Library](https://ollama.ai/library)
- [Dataset Collection Process](../README.md)
