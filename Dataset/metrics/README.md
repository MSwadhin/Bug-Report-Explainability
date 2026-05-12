# 📊 Research Publication Ready Results

## Navigate Your Research Outputs

This directory contains **publication-ready research results** from your LLM-based bug report annotation evaluation. Everything is organized, documented, and ready for submission.

---

## 🚀 Start Here

### 1. **Read the Summary** (2 min read)
📄 [`RESULTS_SUMMARY.md`](./RESULTS_SUMMARY.md)
- Quick overview of all generated files
- Key findings summary
- Paper submission checklist

### 2. **Read the Full Report** (15 min read)
📄 [`reports/evaluation_report.md`](./reports/evaluation_report.md)
- Complete methodology explanation
- Detailed results and analysis
- Conclusions and recommendations
- Ready to incorporate into your paper

### 3. **View Visualizations** (2 min browse)
📁 [`visualizations/`](./visualizations/)
- 6 publication-quality PNG charts (300 DPI)
- Each chart has clear title and legend
- All charts are colorblind-accessible

---

## 📊 Output by Type

### Visualizations (6 Charts)

**All 300 DPI, PNG format, publication-ready**

| Chart | Purpose | Use In |
|-------|---------|--------|
| [`01_per_field_comparison.png`](./visualizations/01_per_field_comparison.png) | BLEU scores by field (bar chart) | Results section |
| [`02_bleu_distributions.png`](./visualizations/02_bleu_distributions.png) | Score distribution by field (violin plots) | Statistical analysis |
| [`03_bleu1_vs_bleu4_scatter.png`](./visualizations/03_bleu1_vs_bleu4_scatter.png) | Metric correlation analysis | Methods/evaluation |
| [`04_field_statistics_heatmap.png`](./visualizations/04_field_statistics_heatmap.png) | Statistical summary heatmap | Quick reference |
| [`05_cumulative_distributions.png`](./visualizations/05_cumulative_distributions.png) | Percentile CDFs | Statistical discussion |
| [`06_text_length_analysis.png`](./visualizations/06_text_length_analysis.png) | Length bias investigation | Limitations section |

### Tables (10 Files)

**CSV + LaTeX formats** - Choose based on your workflow

| Table | Format | Contents | Use For |
|-------|--------|----------|---------|
| [`01_per_field_summary`](./tables/01_per_field_summary.csv) | CSV, LaTeX | Mean/StdDev by field | Main results table |
| [`02_bleu_interpretation_guide`](./tables/02_bleu_interpretation_guide.csv) | CSV, LaTeX | BLEU score ranges | Methodology/legend |
| [`03_dataset_statistics`](./tables/03_dataset_statistics.csv) | CSV, LaTeX | Dataset metadata | Methods section |
| [`04_top_10_best_matches.csv`](./tables/04_top_10_best_matches.csv) | CSV | Highest similarities | Success examples |
| [`05_top_10_worst_matches.csv`](./tables/05_top_10_worst_matches.csv) | CSV | Lowest similarities | Challenge examples |
| [`06_percentile_analysis`](./tables/06_percentile_analysis.csv) | CSV, LaTeX | Percentile breakdown | Statistical detail |

### Raw Data

| File | Format | Rows | Columns |
|------|--------|------|---------|
| [`llm_vs_human_bleu_summary.json`](./llm_vs_human_bleu_summary.json) | JSON | 1 | Key metrics (aggregated) |
| [`llm_vs_human_bleu_detailed.csv`](./llm_vs_human_bleu_detailed.csv) | CSV | 852 | Per-comparison breakdown |

### Reports

| Report | Format | Pages | Purpose |
|--------|--------|-------|---------|
| [`reports/evaluation_report.md`](./reports/evaluation_report.md) | Markdown | ~8 | Complete research report |
| [`reports/evaluation_report.txt`](./reports/evaluation_report.txt) | Plain Text | ~8 | Same content, no dependencies |

---

## 📝 Quick Copy-Paste Sections for Your Paper

### Methods Section
From `reports/evaluation_report.md`, copy the "Methodology" section which includes:
- BLEU metric explanation (with add-one smoothing details)
- LLM configuration (model, temperature, input scope)
- Evaluation scope (dataset size, fields, deduplication approach)

### Results Section
1. Insert Table: `01_per_field_summary.csv` → "Table 1: BLEU Scores by Field"
2. Insert Chart: `01_per_field_comparison.png` → "Figure 1: Per-Field Performance"
3. Include text: "The overall BLEU-4 score of 0.3445 indicates moderate semantic alignment..."

### Analysis Section
Copy "Interpretation & Analysis" from `reports/evaluation_report.md`:
- Explains why "Why Concurrent" field scored highest (0.7854)
- Explains why "Conceptual Reasoning" was most challenging (0.1410)
- Field-specific insights with confidence levels

### Discussion Section
Copy "Conclusions" and "Recommendations" from `reports/evaluation_report.md`:
- Summary findings
- Practical implications
- Suggestions for improvement

---

## 🎯 Use Cases

### "I need to insert tables into a LaTeX document"
```latex
% Use .tex files directly
\input{tables/01_per_field_summary.tex}  % Formats automatically
\input{tables/03_dataset_statistics.tex}
```

### "I need to edit a table to customize it"
```bash
# CSV format - open in Excel, Google Sheets, or Python
open tables/01_per_field_summary.csv
```

### "I need to create a PDF of the report"
```bash
# Using pandoc
pandoc reports/evaluation_report.md -o evaluation_report.pdf

# Or using VS Code Markdown Preview Enhanced extension
# Right-click file → "Markdown Preview Enhanced: Export as PDF"
```

### "I need to cite these results"
```bibtex
@dataset{bugreport_llm_eval_2026,
  title={LLM-Based Bug Report Annotation Evaluation},
  author={Your Name},
  year={2026},
  note={142 bugs, 852 field comparisons}
}

@inproceedings{papineni2002bleu,
  title={BLEU: a Method for Automatic Evaluation of Machine Translation},
  author={Papineni, Kishore and others},
  booktitle={Proceedings of the 40th Annual Meeting of the ACL},
  year={2002}
}
```

---

## 📋 Key Statistics

**At a Glance:**
- 🐛 **142 unique bugs** evaluated
- 🏷️ **6 annotation fields** analyzed
- 📊 **852 total comparisons** scored
- 👥 **186 input rows** (with deduplication)
- 📈 **Overall BLEU-4: 0.3445** (moderate similarity)
- 🎯 **Best field: 0.7854** (Why Concurrent - excellent)
- 📉 **Worst field: 0.1410** (Conceptual Reasoning - needs improvement)

---

## 🔄 Reproducibility

### Re-run Analysis to Update Visualizations/Tables
```bash
cd ../../scripts/
python3 run_analysis.py
```

### Re-run Full Evaluation Pipeline
```bash
cd ../../scripts/
python3 evaluate_llm_vs_human_bleu.py  # Regenerate metrics
python3 run_analysis.py                 # Regenerate outputs
```

See [`scripts/README.md`](../../scripts/README.md) for complete pipeline documentation.

---

## ✅ Pre-Submission Checklist

- [ ] Read `RESULTS_SUMMARY.md` for overview
- [ ] Read `reports/evaluation_report.md` for complete analysis
- [ ] Copy relevant sections to paper Methods/Results/Discussion
- [ ] Choose 2-3 most important visualizations for main paper
- [ ] Include summary table (`01_per_field_summary`) in results
- [ ] Add supporting tables as supplementary material
- [ ] Double-check all citations and references
- [ ] Verify image DPI is 300+ (all our PNGs are)
- [ ] Archive this entire `metrics/` directory with paper submission

---

## 📞 Need More Analysis?

Want to generate different metrics or additional analysis? See the scripts:
- `scripts/generate_visualizations.py` - Customize chart styles
- `scripts/generate_tables.py` - Add new table formats
- `scripts/generate_research_report.py` - Modify report sections

All scripts include detailed comments and are designed to be modified.

---

**Generated:** May 11, 2026
**Status:** ✓ All outputs generated successfully
**Ready for:** Paper submission, presentation, or further analysis

---

📚 **Next Step:** Open [`RESULTS_SUMMARY.md`](./RESULTS_SUMMARY.md) for a 2-minute overview of everything here.
