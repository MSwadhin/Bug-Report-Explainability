# Bug Report Explainability - Project Context

## Project Overview

**Purpose:** Annotate bug reports using LLM (Ollama) to collect explanations of bug characteristics.

**Dataset Location:** `/Users/amgzc/mujahid/projects/bug_report/Final Repo/Bug-Report-Explainability/`

## Data Flow

```
Original Files (Human-Annotated/)
    ↓
    ├── Masum.xlsx (43 bugs)
    ├── Mehreen.xlsx (43 bugs)
    ├── Split 3 - Subarna.xlsx (50 bugs)
    ├── Split 4 - Suborno.xlsx (50 bugs)
    ↓
Merged File: merged_annotations.xlsx (186 unique bugs)
    ↓
LLM Annotation Script (Ollama)
    ↓
Output: llm_annotations.xlsx
```

## Columns in Dataset

### Original Questions (10 annotation questions per bug):

1. **What is the root cause??**
   - Description of the underlying root cause of the bug

2. **Why with (factual evidence)?**
   - Evidence or facts supporting the root cause

3. **Conceptual reasoning??**
   - Conceptual explanation of why the bug occurs

4. **Source code available?**
   - Yes/No - whether source code snippets are provided

5. **steps to reproduce available?**
   - Yes/No - whether reproduction steps are documented

6. **What are the steps of reproduction?**
   - Detailed step-by-step instructions to reproduce the bug

7. **Input/test case?**
   - Test cases or specific inputs that trigger the bug

8. **Is this bug concurrent?**
   - Yes/No - whether the bug is related to concurrency/threading

9. **why is it concurrent?**
   - Explanation of concurrency aspects if applicable

10. **bug/not a bug** (only in Split 4 - Suborno.xlsx)
    - Classification of whether it's a valid bug

## Annotation Prompt

**File:** `Dataset/prompts/annotation_prompt.md`

**Key Principles:**
- LLM must use ONLY information explicitly stated in the bug report
- NO external knowledge or code lookups
- NO assumptions or inferences beyond what's written
- Must clearly indicate when information is not specified

**Prompt Template Structure:**
1. Instruction: "Answer ONLY based on the bug report content"
2. Bug report content (constructed from merged data)
3. Each of the 9 questions
4. Response format guidelines

## Scripts Location

All scripts are in: `../scripts/`

### Available Scripts

#### 1. `merge_annotations.py` / `merge.py`
- **Purpose:** Merge all 4 xlsx files into one
- **Input:** `Dataset/Human-Annotated/*.xlsx`
- **Output:** `Dataset/merged_annotations.xlsx`
- **Status:** ✓ Completed - 186 bugs merged

#### 2. `collect_and_annotate.py`
- **Purpose:** Send bug reports to Ollama for LLM annotation
- **Input:** `Dataset/merged_annotations.xlsx`
- **Output:** `Dataset/llm_annotations.xlsx`
- **Requirements:** Ollama server running
- **Status:** ✓ Created - Ready to run

#### 3. `download_bug_reports.py`
- **Purpose:** Download bug report data from Bugzilla for LLM annotation
- **Output:** `Dataset/bug_reports/` (individual JSON files per bug)
- **Status:** ✓ Completed

#### 4. `annotate_downloaded_reports.py`
- **Purpose:** Send downloaded bug reports to LLM for annotation
- **Output:** `Dataset/llm_annotations.xlsx`
- **Status:** ✓ Completed

#### 5. `download_and_annotate.py`
- **Purpose:** Combined download + annotate pipeline in one script
- **Status:** ✓ Completed

#### 6. `evaluate_llm_vs_human_bleu.py`
- **Purpose:** Compute Corpus BLEU-1/2/3/4 (Papineni et al., 2002) for LLM vs human annotation pairs
- **Input:** `Dataset/merged_annotations.xlsx`, `Dataset/llm_annotations.xlsx`
- **Output:** `Dataset/metrics/llm_vs_human_bleu_detailed.csv`, `llm_vs_human_bleu_summary.json`
- **Key fix:** Regex pattern updated to accept both `:` and `?` as section header terminators (LLM writes question 9 as `**9. Why is it concurrent?**`). Added first-occurrence deduplication to prevent false-positive numbered-list matches.
- **Status:** ✓ Completed — 363 valid pairs (42.6% of 852)

#### 7. `compute_semantic_similarity.py`
- **Purpose:** Cosine similarity of sentence embeddings (`all-MiniLM-L6-v2`) for valid annotation pairs
- **Input:** `Dataset/metrics/llm_vs_human_bleu_detailed.csv`
- **Output:** `Dataset/metrics/semantic_similarity/semantic_similarity_detailed.csv`, `llm_vs_human_semantic_similarity.json`
- **Status:** ✓ Completed — overall mean = 0.4942 (Moderate)

#### 8. `compute_bert_score.py`
- **Purpose:** BERTScore F1/Precision/Recall using `roberta-large` (Zhang et al., 2020)
- **Input:** `Dataset/metrics/llm_vs_human_bleu_detailed.csv`
- **Output:** `Dataset/metrics/llm_vs_human_bertscore.json`, `Dataset/metrics/semantic_similarity/bertscore_detailed.csv`
- **Status:** ✓ Completed — overall F1 = 0.8664 (Moderate)

#### 9. `audit_duplicates.py`
- **Purpose:** Audit and report duplicate bug IDs across annotation sources
- **Status:** ✓ Completed

#### 10. `generate_all_tables.py`
- **Purpose:** Generate all evaluation tables in plain text from JSON summary files
- **Output:** `Dataset/metrics/reports/all_tables.txt`
- **Status:** ✓ Completed

## Running the Annotation Pipeline

### Prerequisites

```bash
# Install Python dependencies
pip install pandas openpyxl requests

# Install Ollama from https://ollama.ai
ollama pull gpt-oss
```

### Execution Steps

```bash
# Step 1: Start Ollama server (Terminal 1)
ollama serve

# Step 2: Run annotation script (Terminal 2)
cd /Users/amgzc/mujahid/projects/bug_report/Final\ Repo/Bug-Report-Explainability
python3 scripts/collect_and_annotate.py
```

**Expected Duration:** ~3-6 hours for 186 bugs (30-60 seconds per bug)

## Key Files and Their Locations

```
Bug-Report-Explainability/
├── agent.md                                    ← This file (context documentation)
├── Dataset/
│   ├── README.md                               ← User guide for annotation process
│   ├── Human-Annotated/                        ← Original human annotations
│   │   ├── Masum.xlsx
│   │   ├── Mehreen.xlsx
│   │   ├── Split 3 - Subarna.xlsx
│   │   └── Split 4 - Suborno.xlsx
│   ├── merged_annotations.xlsx                 ← Consolidated annotations (142 unique bugs)
│   ├── llm_annotations.xlsx                    ← LLM output (generated)
│   ├── bug_reports/                            ← Downloaded Bugzilla JSON files
│   ├── prompts/
│   │   └── annotation_prompt.md                ← LLM instruction prompt
│   └── metrics/
│       ├── llm_vs_human_bleu_detailed.csv      ← Per-pair BLEU scores (852 rows)
│       ├── llm_vs_human_bleu_summary.json      ← Corpus BLEU aggregated by field
│       ├── llm_vs_human_semantic_similarity.json ← Semantic similarity aggregated
│       ├── llm_vs_human_bertscore.json         ← BERTScore F1/P/R aggregated
│       ├── semantic_similarity/
│       │   ├── semantic_similarity_detailed.csv ← Per-pair semantic scores (363 rows)
│       │   └── bertscore_detailed.csv           ← Per-pair BERTScore (363 rows)
│       ├── tables/
│       │   ├── 01_per_field_summary.csv/.tex    ← All-metrics per-field table
│       │   ├── 07_bleu_vs_semantic_comparison.csv/.tex
│       │   └── ... (other tables)
│       └── reports/
│           ├── README.md                        ← References and file index
│           ├── evaluation_report_scores_only.md ← Full report v3.2
│           └── all_tables.txt                   ← All tables plain text (copyable)
└── scripts/
    ├── merge_annotations.py
    ├── merge.py
    ├── collect_and_annotate.py
    ├── download_bug_reports.py
    ├── annotate_downloaded_reports.py
    ├── download_and_annotate.py
    ├── evaluate_llm_vs_human_bleu.py
    ├── compute_semantic_similarity.py
    ├── compute_bert_score.py
    ├── audit_duplicates.py
    └── generate_all_tables.py
```

## Important Numbers

- **Total Bugs:** 186 rows across source files; **142 unique bug IDs**
- **Valid Annotation Pairs:** 363 / 852 = 42.6% (non-empty on both sides)
- **Source Files:** 4 (Masum, Mehreen, Subarna, Suborno)
- **Annotation Questions:** 9 per bug (6 non-binary free-text fields evaluated)

## Evaluation Results Summary

### Overall Scores (363 valid pairs)

| Metric | Score | Tier |
|--------|-------|------|
| BLEU-1 | 0.2099 | Low |
| BLEU-2 | 0.1568 | Low |
| BLEU-3 | 0.1289 | Low |
| BLEU-4 | 0.1116 | Low |
| Semantic Similarity | 0.4942 | Moderate |
| BERTScore F1 | 0.8664 | Moderate |

### Per-Field (BLEU-4 / Semantic Sim / BERTScore F1)

| Field | Valid | BLEU-4 | Sem Sim | BERTScore F1 |
|-------|------:|-------:|--------:|-------------:|
| Root Cause | 74 | 0.0489 | 0.4818 | 0.8747 |
| Factual Evidence | 65 | 0.2612 | 0.7484 | 0.8773 |
| Conceptual Reasoning | 86 | 0.0102 | 0.3739 | 0.8532 |
| Steps of Reproduction | 56 | 0.1960 | 0.5917 | 0.8786 |
| Input Test Case | 52 | 0.0663 | 0.2673 | 0.8383 |
| Why Concurrent | 30 | 0.0932 | 0.5308 | 0.8866 |

### Metric Correlations (Pearson r, sentence-level)
- BLEU-4 ↔ Semantic Sim: r = 0.5823
- BLEU-4 ↔ BERTScore: r = 0.7635
- Semantic Sim ↔ BERTScore: r = 0.7350

### Score Tiers
- **BLEU / Semantic:** High ≥0.50 | Moderate 0.30–0.49 | Low <0.30
- **BERTScore (roberta-large):** High ≥0.90 | Moderate 0.85–0.89 | Low <0.85

## Data Characteristics

### Bug Sources
- Masum: 43 bugs
- Mehreen: 43 bugs
- Subarna (Split 3): 50 bugs
- Suborno (Split 4): 50 bugs

### Bug ID Format
- Numeric identifiers (e.g., 126300, 438076, 235994)
- Appear to be from Apache bug tracking system
- No actual URLs - just IDs stored in "Bug Link" column

## Ollama Configuration

### Model Details
- **Default Model:** `gpt-oss`
- **Temperature:** 0.1 (for consistent outputs)
- **Connection:** `http://localhost:11434`
- **API Type:** REST (polling, no streaming)

### Available Models
```bash
ollama list  # See installed models
ollama pull <modelname>  # Download new model
```

## Next Steps

1. ✓ Create annotation prompt
2. ✓ Merge annotation files
3. ✓ Create annotation scripts
4. ✓ Download bug reports
5. ✓ Run LLM annotation
6. ✓ Compute BLEU evaluation (corpus BLEU, Papineni et al. 2002)
7. ✓ Compute semantic similarity (all-MiniLM-L6-v2)
8. ✓ Compute BERTScore (roberta-large, Zhang et al. 2020)
9. ✓ Generate evaluation tables (standard + tiered, all 3 metrics)
10. ✓ Update all CSV/TEX table files with BERTScore
11. ✓ Publication-ready evaluation report (v3.2)
12. ⏳ Further analysis / paper write-up

## Troubleshooting Checklist

- [ ] Ollama is installed: `which ollama`
- [ ] Ollama server is running: `curl http://localhost:11434/api/tags`
- [ ] Model is available: `ollama list`
- [ ] Python packages installed: `pip list | grep pandas`
- [ ] Check merged_annotations.xlsx exists
- [ ] Verify prompt file exists: `Dataset/prompts/annotation_prompt.md`

## Contact / Maintenance

This documentation is maintained to preserve project context across sessions.
Update this file when:
- Adding new scripts
- Changing data flow
- Modifying prompts
- Recording new findings

---

**Last Updated:** May 12, 2026
**Status:** 🟢 Evaluation Complete — BLEU + Semantic Similarity + BERTScore computed for 363 valid pairs across 6 annotation fields
