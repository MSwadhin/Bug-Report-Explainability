# Bug Report LLM Annotation Evaluation Pipeline

## Overview

This directory contains a complete, reproducible pipeline for evaluating LLM-generated bug report annotations against human expert annotations using BLEU (Bilingual Evaluation Understudy) semantic similarity scores.

## Quick Start

### Generate All Analysis (Visualizations, Tables, Report)

```bash
python3 run_analysis.py
```

This will:
1. Generate publication-quality visualizations (PNG charts)
2. Create publication-ready tables (CSV and LaTeX formats)
3. Generate comprehensive research report (Markdown and plaintext)

### Options

```bash
# Skip specific components
python3 run_analysis.py --skip-viz      # Skip visualization generation
python3 run_analysis.py --skip-tables   # Skip table generation
python3 run_analysis.py --skip-report   # Skip report generation
```

## Pipeline Architecture

### Core Evaluation Scripts (Dependencies)

These scripts should be run first if regenerating data from scratch:

| Script | Purpose | Output |
|--------|---------|--------|
| `download_bug_reports.py` | Fetch bug reports from Red Hat Bugzilla | `Dataset/bug_reports/` (JSON cache) |
| `annotate_downloaded_reports.py` | Send bug descriptions to LLM for annotation | `Dataset/llm_annotations.xlsx` |
| `build_bug_dataset_json.py` | Merge bug data with human annotations | `Dataset/bug_dataset_json/` |
| `normalize_annotation_values.py` | Standardize boolean fields (1/0) | Updated JSON files |
| `evaluate_llm_vs_human_bleu.py` | Compute BLEU similarity scores | `Dataset/metrics/{summary,detailed}` |

### Analysis & Reporting Scripts (Use Existing Results)

These scripts generate publication-ready outputs from pre-computed metrics:

| Script | Purpose | Output Location |
|--------|---------|-----------------|
| `generate_visualizations.py` | Create charts & graphs | `Dataset/metrics/visualizations/` |
| `generate_tables.py` | Create publication tables | `Dataset/metrics/tables/` |
| `generate_research_report.py` | Generate research report | `Dataset/metrics/reports/` |
| `run_analysis.py` | Orchestrate all analysis | (Runs all above scripts) |

## Output Structure

```
Dataset/
├── metrics/
│   ├── llm_vs_human_bleu_summary.json         # Aggregated metrics (JSON)
│   ├── llm_vs_human_bleu_detailed.csv         # Per-comparison data (CSV)
│   ├── visualizations/
│   │   ├── 01_per_field_comparison.png       # Bar chart: BLEU by field
│   │   ├── 02_bleu_distributions.png         # Violin plots
│   │   ├── 03_bleu1_vs_bleu4_scatter.png    # Scatter plot
│   │   ├── 04_field_statistics_heatmap.png  # Heatmap
│   │   ├── 05_cumulative_distributions.png  # CDF curves
│   │   └── 06_text_length_analysis.png      # Length vs scores
│   ├── tables/
│   │   ├── 01_per_field_summary.csv/.tex    # Summary table
│   │   ├── 02_bleu_interpretation_guide.csv/.tex
│   │   ├── 03_dataset_statistics.csv/.tex
│   │   ├── 04_top_10_best_matches.csv
│   │   ├── 05_top_10_worst_matches.csv
│   │   └── 06_percentile_analysis.csv/.tex
│   └── reports/
│       ├── evaluation_report.md              # Full research report (Markdown)
│       └── evaluation_report.txt             # Full research report (plaintext)
```

## Key Metrics

### Overall Performance

- **BLEU-1:** 0.3661 (unigram overlap)
- **BLEU-4:** 0.3445 (4-gram overlap) [PRIMARY METRIC]
- **Sample Count:** 852 field comparisons from 142 unique bugs

### Per-Field Breakdown (BLEU-4)

| Field | Score | Interpretation |
|-------|-------|-----------------|
| Why Concurrent | 0.7854 | Excellent - LLM aligns well with experts |
| Steps of Reproduction | 0.3471 | Fair - Moderate alignment |
| Factual Evidence | 0.2677 | Poor - Significant differences |
| Input Test Case | 0.2816 | Poor - Some variation |
| Root Cause | 0.2439 | Poor - Substantial divergence |
| Conceptual Reasoning | 0.1410 | Poor - Major differences in approach |

### Score Interpretation Guide

| BLEU Range | Interpretation | Example |
|------------|-----------------|---------|
| 0.75-1.00 | Excellent similarity | Near-paraphrase |
| 0.50-0.75 | Good similarity | Similar concepts, minor differences |
| 0.25-0.50 | Fair/moderate similarity | Partial overlap |
| 0.10-0.25 | Poor similarity | Structure differs, limited overlap |
| 0.00-0.10 | Minimal/no similarity | Completely different |

## Using Results for Publications

### For Tables

1. **CSV Format:** Ready for import into Excel/spreadsheet software
   ```bash
   open Dataset/metrics/tables/01_per_field_summary.csv
   ```

2. **LaTeX Format:** Direct inclusion in LaTeX papers
   ```latex
   \input{path/to/01_per_field_summary.tex}
   ```

### For Visualizations

All charts are generated at 300 DPI in PNG format suitable for publication:
- **Recommended Usage:** Insert directly into research papers (professional quality)
- **File Size:** Optimized for web and print
- **Color Scheme:** Publication-friendly with colorblind accessibility

### For Reports

The Markdown report includes:
- Executive summary with key findings
- Detailed methodology
- Results breakdown
- Interpretation & analysis
- Conclusions & recommendations

**Convert Markdown to PDF:**
```bash
# Using pandoc
pandoc Dataset/metrics/reports/evaluation_report.md -o report.pdf

# Using VS Code
# Open file and use "Markdown Preview Enhanced" extension
```

## Reproducibility Guide

### Prerequisites

```bash
pip install pandas matplotlib seaborn
```

### Regenerating from Scratch

If you need to re-run the entire pipeline:

```bash
# 1. Download bugs from Bugzilla (requires network)
python3 download_bug_reports.py

# 2. Annotate with LLM (requires Ollama running)
python3 annotate_downloaded_reports.py

# 3. Build unified dataset
python3 build_bug_dataset_json.py

# 4. Normalize fields
python3 normalize_annotation_values.py

# 5. Evaluate with BLEU
python3 evaluate_llm_vs_human_bleu.py

# 6. Generate analysis
python3 run_analysis.py
```

### Regenerating Only Analysis (From Existing Metrics)

If you have pre-computed BLEU scores and just want new visualizations:

```bash
python3 run_analysis.py
```

This assumes `Dataset/metrics/llm_vs_human_bleu_summary.json` and `llm_vs_human_bleu_detailed.csv` exist.

## File Dependencies Graph

```
download_bug_reports.py
  └─→ bug_reports/ (JSON cache)
      └─→ annotate_downloaded_reports.py
          └─→ llm_annotations.xlsx
              └─→ build_bug_dataset_json.py
                  └─→ bug_dataset_json/ (merged data)
                      └─→ normalize_annotation_values.py
                          └─→ evaluate_llm_vs_human_bleu.py
                              └─→ llm_vs_human_bleu_summary.json
                              └─→ llm_vs_human_bleu_detailed.csv
                                  ├─→ generate_visualizations.py ────┐
                                  ├─→ generate_tables.py ────────────┼─→ run_analysis.py
                                  └─→ generate_research_report.py ────┘
```

## Configuration & Customization

### LLM Settings

In `annotate_downloaded_reports.py`:
- **Model:** `gpt-oss:120b-cloud` (adjust for your LLM)
- **Temperature:** `0.1` (lower = more deterministic)
- **Max chars:** `4000` (description length limit)

### BLEU Evaluation

In `evaluate_llm_vs_human_bleu.py`:
- **n-gram weight:** BLEU-4 (can modify for BLEU-1/2/3)
- **Smoothing:** Add-one smoothing applied
- **Deduplication:** Uses first annotation per bug when multiple exist

### Visualization Style

In `generate_visualizations.py`:
- **DPI:** 300 (publication quality)
- **Style:** Seaborn whitegrid
- **Palette:** HLS colormap (colorblind accessible)

## Troubleshooting

### "ModuleNotFoundError: No module named 'pandas'"

```bash
pip install pandas matplotlib seaborn numpy
```

### "FileNotFoundError: llm_vs_human_bleu_summary.json"

Ensure BLEU evaluation has been run:
```bash
python3 evaluate_llm_vs_human_bleu.py
```

### Charts not displaying

All scripts save PNG files. View them with:
```bash
open Dataset/metrics/visualizations/
```

## Citation

If using this evaluation framework in published research, cite the BLEU metric:

```bibtex
@inproceedings{papineni2002bleu,
  title={BLEU: a Method for Automatic Evaluation of Machine Translation},
  author={Papineni, Kishore and others},
  booktitle={Proceedings of the 40th Annual Meeting of the ACL},
  pages={311--318},
  year={2002}
}
```

## Support & Questions

For issues or questions about:
- **Data pipeline:** Check individual script documentation
- **BLEU metric:** See `evaluate_llm_vs_human_bleu.py` comments
- **Analysis outputs:** Check `run_analysis.py` and specific analysis scripts

## Version History

- **v1.0** (Current): Initial pipeline with BLEU-4 evaluation, visualizations, tables, and research report
