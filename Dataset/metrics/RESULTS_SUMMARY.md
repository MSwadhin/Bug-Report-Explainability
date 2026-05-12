# Publication-Ready Research Results Summary

**Generated:** May 11, 2026

## Overview

Your bug report LLM annotation evaluation pipeline has completed successfully! The analysis includes publication-ready visualizations, tables, statistical reports, and a comprehensive research document—everything needed for your paper.

---

## 📊 Quick Results Summary

### Key Metrics
- **Overall BLEU-4 Score:** 0.3445 (moderate semantic similarity)
- **Unique Bugs Evaluated:** 142
- **Total Field Comparisons:** 852 (6 fields × 142 bugs)
- **Best Performing Field:** Why Concurrent (0.7854)
- **Most Challenging Field:** Conceptual Reasoning (0.1410)

### Dataset Composition
- Input annotation rows: 186 (from human annotators)
- Unique bug IDs: 142 (from Red Hat Bugzilla)
- Duplicate rows: 44 (representing multi-annotator consensus)
- Evaluated fields: 6 (non-binary text fields)

---

## 📁 Output Structure

```
Dataset/metrics/
├── llm_vs_human_bleu_summary.json      # JSON aggregated results
├── llm_vs_human_bleu_detailed.csv      # Detailed per-comparison data
│
├── visualizations/                      # 6 publication-quality PNG charts
│   ├── 01_per_field_comparison.png     # Bar chart: BLEU by field
│   ├── 02_bleu_distributions.png       # Violin plots (distributions)
│   ├── 03_bleu1_vs_bleu4_scatter.png   # Scatter analysis
│   ├── 04_field_statistics_heatmap.png # Heatmap of statistics
│   ├── 05_cumulative_distributions.png # CDF curves
│   └── 06_text_length_analysis.png     # Text length vs score analysis
│
├── tables/                              # 10 publication-ready tables
│   ├── 01_per_field_summary.csv        # Summary statistics (CSV + LaTeX)
│   ├── 02_bleu_interpretation_guide.csv # BLEU score interpretation
│   ├── 03_dataset_statistics.csv       # Dataset metadata
│   ├── 04_top_10_best_matches.csv      # Highest BLEU-4 examples
│   ├── 05_top_10_worst_matches.csv     # Lowest BLEU-4 examples
│   ├── 06_percentile_analysis.csv      # Percentile breakdown
│   └── [.tex versions of above]        # LaTeX-formatted tables
│
└── reports/                             # Complete research documents
    ├── evaluation_report.md            # Full report (Markdown)
    └── evaluation_report.txt           # Full report (plaintext)
```

---

## 📈 Visualizations (6 Charts)

All visualizations are created at **300 DPI** for publication-quality printing and are colorblind-accessible.

### 1. Per-Field Comparison Bar Chart
**File:** `01_per_field_comparison.png`
- Compares BLEU-1 and BLEU-4 scores across 6 annotation fields
- Shows relative performance of each field type
- **Use in paper:** Demonstrates which annotation categories align better with LLM

### 2. BLEU Distributions (Violin Plots)
**File:** `02_bleu_distributions.png`
- Separate plots for BLEU-1 and BLEU-4
- Shows data spread and concentration for each field
- **Use in paper:** Illustrates variability and consensus patterns

### 3. BLEU-1 vs BLEU-4 Scatter Plot
**File:** `03_bleu1_vs_bleu4_scatter.png`
- Correlation between unigram (BLEU-1) and 4-gram (BLEU-4) scores
- Color-coded by field type
- **Use in paper:** Examines metric consistency across n-gram sizes

### 4. Field Statistics Heatmap
**File:** `04_field_statistics_heatmap.png`
- Mean, standard deviation, min, and max BLEU-4 by field
- Color gradient shows relative performance
- **Use in paper:** Quick visual summary of field-level statistics

### 5. Cumulative Distribution Functions
**File:** `05_cumulative_distributions.png`
- CDFs for both BLEU-1 and BLEU-4 by field
- Shows percentile performance
- **Use in paper:** Visualizes how many comparisons fall below thresholds

### 6. Text Length Analysis
**File:** `06_text_length_analysis.png`
- 4-panel plot examining relationship between response length and BLEU scores
- Human vs LLM response lengths
- **Use in paper:** Investigates bias based on verbosity

---

## 📋 Tables (10 Files)

### CSV Tables (Ready for Excel/Google Sheets)
1. **01_per_field_summary.csv** - Mean/StdDev BLEU scores by field
2. **02_bleu_interpretation_guide.csv** - BLEU range interpretation
3. **03_dataset_statistics.csv** - Dataset metadata and properties
4. **04_top_10_best_matches.csv** - Highest similarity examples
5. **05_top_10_worst_matches.csv** - Lowest similarity examples
6. **06_percentile_analysis.csv** - 10th/25th/50th/75th/90th percentiles

### LaTeX Tables (Ready for Paper)
- `.tex` versions of all above tables
- **Usage:** `\input{path/to/table.tex}` in your LaTeX source
- Automatically formatted with professional styling

---

## 📄 Research Report

### evaluation_report.md
**Format:** Markdown (use with pandoc, Jupyter, or VS Code preview)

**Sections Include:**
1. Executive Summary - Key findings
2. Methodology - BLEU metric explanation
3. Evaluation Scope - Dataset details
4. Results - Overall and per-field performance
5. Interpretation & Analysis - Field-level insights
6. Conclusions - Summary findings
7. Recommendations - Improvement suggestions
8. Appendix - References to tables

**Convert to PDF:**
```bash
pandoc evaluation_report.md -o report.pdf
```

### evaluation_report.txt
**Format:** Plain-text (universal compatibility)
- Same content as Markdown version
- No formatting dependencies
- Ready for email/printing

---

## 📊 Key Findings Summary

### Per-Field Breakdown (BLEU-4 Scores)

| Field | Score | Performance |
|-------|-------|-------------|
| **Why Concurrent** | 0.7854 | ⭐⭐⭐⭐⭐ Excellent |
| Steps of Reproduction | 0.3471 | ⭐⭐ Fair |
| Input Test Case | 0.2816 | ⭐⭐ Fair |
| Factual Evidence | 0.2677 | ⭐⭐ Fair |
| Root Cause | 0.2439 | ⭐ Poor |
| Conceptual Reasoning | 0.1410 | ⭐ Poor |

### Interpretation

**High Performers (BLEU > 0.5):**
- "Why Concurrent" field shows exceptional alignment (0.79)
- Suggests this annotation type has more standardized expert patterns
- LLM training captures domain knowledge for this specific category

**Fair Performers (0.2 < BLEU < 0.5):**
- Procedural/factual fields show moderate alignment
- Experts and LLM use different terminology but cover similar concepts
- Could benefit from prompt engineering

**Low Performers (BLEU < 0.2):**
- Abstract reasoning fields show large expert-LLM divergence
- Experts use diverse writing styles for subjective analysis
- LLM takes different logical approach to reasoning tasks

---

## 🔄 Reproducibility

### Quick Re-run (Analysis Only)
```bash
cd scripts/
python3 run_analysis.py
```

### Full Pipeline (Regenerate Everything)
```bash
cd scripts/
python3 download_bug_reports.py
python3 annotate_downloaded_reports.py
python3 build_bug_dataset_json.py
python3 normalize_annotation_values.py
python3 evaluate_llm_vs_human_bleu.py
python3 run_analysis.py
```

See `scripts/README.md` for full documentation.

---

## 🎯 Using Results in Your Paper

### For Methods Section
- Reference the BLEU metric implementation with smoothing details
- Include dataset statistics (142 bugs, 6 fields, 852 comparisons)
- Describe LLM configuration (model, temperature, input format)

### For Results Section
- Insert Table 1: `01_per_field_summary.csv` (overall statistics)
- Insert Figure 1: `01_per_field_comparison.png` (bar chart)
- Insert Table 2: `04_top_10_best_matches.csv` (example successes)
- Insert Table 3: `05_top_10_worst_matches.csv` (example failures)

### For Analysis Section
- Use findings from `evaluation_report.md` sections
- Reference `05_cumulative_distributions.png` for percentile discussion
- Include `06_text_length_analysis.png` if discussing length bias

### For Discussion Section
- Explain why "Why Concurrent" field scored high (0.79)
- Discuss challenges with "Conceptual Reasoning" (0.14)
- Use recommendations section from report

---

## 📝 Citation

If you use BLEU metric in your paper, cite:

```bibtex
@inproceedings{papineni2002bleu,
  title={BLEU: a Method for Automatic Evaluation of Machine Translation},
  author={Papineni, Kishore and others},
  booktitle={Proceedings of the 40th Annual Meeting of the ACL},
  pages={311--318},
  year={2002}
}
```

---

## ✅ Checklist for Paper Submission

- [ ] Copy visualizations to `paper/figures/`
- [ ] Import tables into `paper/tables.tex`
- [ ] Copy sections from `evaluation_report.md` to Methods/Results/Discussion
- [ ] Create supplementary material document with full tables
- [ ] Include complete `llm_vs_human_bleu_detailed.csv` as supplementary data

---

## 🔧 Troubleshooting

**Q: How do I edit a visualization?**
- Charts are not meant to be edited; they're generated from data
- Re-run `scripts/generate_visualizations.py` after any data changes

**Q: Can I add more fields to evaluation?**
- Edit `evaluate_llm_vs_human_bleu.py` to add field names
- Regenerate: `python3 scripts/run_analysis.py`

**Q: How do I convert tables to different format?**
- CSV tables can be imported to Excel, Google Sheets, or R/Python
- LaTeX tables are ready for direct `\input{}`
- Use `pandas.read_csv()` to transform to any format

---

## 📞 Next Steps

1. **Review the report** (`evaluation_report.md`) for complete analysis
2. **Choose visualizations** for your paper based on narrative flow
3. **Copy tables** using CSV or LaTeX format as needed
4. **Update scripts README** if creating custom analysis
5. **Archive outputs** for reproducibility in supplementary materials

---

**All outputs are reproducible. Every script includes detailed comments and can be re-run to verify results.**

Generated: May 11, 2026
