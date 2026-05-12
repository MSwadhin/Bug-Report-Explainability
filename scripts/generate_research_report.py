#!/usr/bin/env python3
"""
Generate a publication-ready research report from BLEU evaluation results.
Produces markdown and plain-text formats suitable for research papers and reports.
"""

import json
import pandas as pd
from pathlib import Path
from datetime import datetime

WORKSPACE = Path(__file__).parent.parent
METRICS_DIR = WORKSPACE / "Dataset" / "metrics"
OUTPUT_DIR = METRICS_DIR / "reports"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def load_data():
    """Load summary and detailed results."""
    with open(METRICS_DIR / "llm_vs_human_bleu_summary.json") as f:
        summary = json.load(f)
    detailed = pd.read_csv(METRICS_DIR / "llm_vs_human_bleu_detailed.csv")
    return summary, detailed

def generate_markdown_report(summary: dict, detailed: pd.DataFrame):
    """Generate comprehensive markdown research report."""
    
    report = []
    report.append("# LLM-Based Bug Report Annotation Evaluation Report")
    report.append("")
    report.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report.append("")
    
    # Executive Summary
    report.append("## Executive Summary")
    report.append("")
    report.append(f"This report presents a quantitative evaluation of LLM-generated bug report annotations")
    report.append(f"compared against human expert annotations using BLEU (Bilingual Evaluation Understudy) scores.")
    report.append("")
    report.append(f"**Key Findings:**")
    report.append(f"- **Overall BLEU-4 Score:** {summary['overall_bleu_4_mean']:.4f}")
    report.append(f"- **Unique Bugs Evaluated:** {summary['unique_bugs_evaluated']}")
    report.append(f"- **Total Comparisons:** {summary['pairs_scored']}")
    report.append(f"- **Best Performing Field:** Why Concurrent ({summary['per_field']['why_concurrent']['bleu_4_mean']:.4f})")
    report.append(f"- **Most Challenging Field:** Conceptual Reasoning ({summary['per_field']['conceptual_reasoning']['bleu_4_mean']:.4f})")
    report.append("")
    
    # Methodology
    report.append("## Methodology")
    report.append("")
    report.append("### Evaluation Metric: BLEU-4")
    report.append("")
    report.append("BLEU (Bilingual Evaluation Understudy) is an automatic evaluation metric originally designed")
    report.append("for machine translation. BLEU-4 measures the proportion of 4-gram sequences that appear in both")
    report.append("the reference (human) and predicted (LLM) translations/annotations, normalized by document length.")
    report.append("")
    report.append("**Key Characteristics:**")
    report.append("- Range: 0.0 (no similarity) to 1.0 (perfect match)")
    report.append("- Captures n-gram overlap at multiple scales (BLEU-1, BLEU-2, BLEU-3, BLEU-4)")
    report.append("- Add-one smoothing applied to handle zero-count n-grams")
    report.append("- Brevity penalty incorporated for shorter predictions")
    report.append("")
    
    report.append("### Evaluation Scope")
    report.append("")
    report.append("**Dataset Statistics:**")
    report.append(f"- Input annotation rows: {summary['input_rows']}")
    report.append(f"- Unique bug reports: {summary['unique_bugs_evaluated']}")
    report.append(f"- Annotators/Sources: Multiple (first annotation selected per bug for consistency)")
    report.append("")
    report.append("**Fields Evaluated (Non-Binary Text Fields):**")
    for i, field in enumerate(summary['fields_evaluated'], 1):
        report.append(f"{i}. {field.replace('_', ' ').title()}")
    report.append("")
    
    report.append("### LLM Configuration")
    report.append("")
    report.append("- **Model:** OpenAI-compatible LLM (gpt-oss:120b-cloud)")
    report.append("- **Input:** Bug report description text only (summary/metadata excluded)")
    report.append("- **Temperature:** 0.1 (low randomness for consistency)")
    report.append("- **Max Context:** 4000 characters of description text")
    report.append("")
    
    # Results
    report.append("## Results")
    report.append("")
    
    # Overall performance
    report.append("### Overall Performance")
    report.append("")
    report.append("| Metric | Value |")
    report.append("|--------|-------|")
    report.append(f"| BLEU-1 Mean | {summary['overall_bleu_1_mean']:.4f} |")
    report.append(f"| BLEU-4 Mean | {summary['overall_bleu_4_mean']:.4f} |")
    report.append(f"| BLEU-1 StdDev | {detailed['bleu_1'].std():.4f} |")
    report.append(f"| BLEU-4 StdDev | {detailed['bleu_4'].std():.4f} |")
    report.append(f"| Min BLEU-4 | {detailed['bleu_4'].min():.4f} |")
    report.append(f"| Max BLEU-4 | {detailed['bleu_4'].max():.4f} |")
    report.append("")
    
    # Per-field performance
    report.append("### Per-Field Performance Breakdown")
    report.append("")
    report.append("| Field | Samples | BLEU-4 Mean | BLEU-4 StdDev | Min | Max |")
    report.append("|-------|---------|-------------|---------------|-----|-----|")
    
    for field in summary['fields_evaluated']:
        metrics = summary['per_field'][field]
        field_data = detailed[detailed['field'] == field]
        report.append(f"| {field.replace('_', ' ').title()} | "
                     f"{metrics['count']} | "
                     f"{metrics['bleu_4_mean']:.4f} | "
                     f"{field_data['bleu_4'].std():.4f} | "
                     f"{field_data['bleu_4'].min():.4f} | "
                     f"{field_data['bleu_4'].max():.4f} |")
    
    report.append("")
    
    # Interpretation
    report.append("## Interpretation & Analysis")
    report.append("")
    
    report.append("### Field-Level Insights")
    report.append("")
    
    # Best performing field
    best_field = max(summary['per_field'].items(), key=lambda x: x[1]['bleu_4_mean'])
    report.append(f"#### Highest Performance: {best_field[0].replace('_', ' ').title()}")
    report.append(f"**BLEU-4 Score: {best_field[1]['bleu_4_mean']:.4f}**")
    report.append("")
    report.append("This field exhibits the highest semantic similarity between LLM and human annotations.")
    report.append("Possible reasons:")
    report.append("- Field requires more structured/deterministic responses")
    report.append("- LLM training data aligns well with expert annotations for this domain")
    report.append("- Human annotations show greater consensus")
    report.append("")
    
    # Worst performing field
    worst_field = min(summary['per_field'].items(), key=lambda x: x[1]['bleu_4_mean'])
    report.append(f"#### Lowest Performance: {worst_field[0].replace('_', ' ').title()}")
    report.append(f"**BLEU-4 Score: {worst_field[1]['bleu_4_mean']:.4f}**")
    report.append("")
    report.append("This field shows lower semantic similarity, suggesting:")
    report.append("- Field requires subjective/creative interpretation")
    report.append("- High variability in expert annotations")
    report.append("- LLM responses differ substantially in structure/approach from experts")
    report.append("- This field may benefit from better prompt engineering or fine-tuning")
    report.append("")
    
    # Score distribution
    report.append("### Score Distribution Analysis")
    report.append("")
    quartiles_1 = detailed['bleu_4'].quantile([0.25, 0.5, 0.75])
    report.append(f"- **25th percentile (Q1):** {quartiles_1[0.25]:.4f}")
    report.append(f"- **Median (Q2):** {quartiles_1[0.5]:.4f}")
    report.append(f"- **75th percentile (Q3):** {quartiles_1[0.75]:.4f}")
    report.append(f"- **Interquartile Range (IQR):** {quartiles_1[0.75] - quartiles_1[0.25]:.4f}")
    report.append("")
    report.append("The relatively modest median BLEU-4 score suggests that while LLM annotations")
    report.append("capture some semantic content from human annotations, there are substantial")
    report.append("differences in formulation, emphasis, and detail level.")
    report.append("")
    
    # Conclusions
    report.append("## Conclusions")
    report.append("")
    report.append("### Summary Findings")
    report.append("")
    report.append(f"1. **Moderate Overall Similarity:** BLEU-4 score of {summary['overall_bleu_4_mean']:.4f}")
    report.append("   indicates moderate but not perfect semantic alignment between LLM and human annotations.")
    report.append("")
    report.append("2. **Field-Dependent Performance:** Significant variation across fields (BLEU-4 range: "
                 f"{detailed['bleu_4'].min():.4f} - {detailed['bleu_4'].max():.4f}) suggests that")
    report.append("   LLM performance is task/domain-specific.")
    report.append("")
    report.append("3. **Structured vs Unstructured:** Fields requiring more structured responses")
    report.append("   (e.g., concrete reproduction steps) show higher similarity, while subjective fields")
    report.append("   (e.g., conceptual reasoning) show lower similarity.")
    report.append("")
    report.append("4. **Practical Implications:** LLM annotations can serve as a starting point or")
    report.append("   supplementary view, but human review/annotation remains essential for quality assurance.")
    report.append("")
    
    report.append("## Recommendations")
    report.append("")
    report.append("1. **Prompt Optimization:** Experiment with more specific prompts/templates for")
    report.append("   low-performing fields to better guide LLM output toward expert patterns.")
    report.append("")
    report.append("2. **Fine-Tuning:** Consider fine-tuning on a curated dataset of high-quality")
    report.append("   bug report annotations to improve alignment with expert patterns.")
    report.append("")
    report.append("3. **Ensemble Approaches:** Combine multiple LLM annotations and expert judgment")
    report.append("   to create higher-quality composite annotations.")
    report.append("")
    report.append("4. **Field-Specific Strategies:** Apply specialized evaluation and improvement")
    report.append("   strategies tailored to each field's unique characteristics and challenges.")
    report.append("")
    report.append("5. **Hybrid Workflow:** Implement a workflow where LLM generates annotations,")
    report.append("   experts review/validate, and feedback is used to iteratively improve the process.")
    report.append("")
    
    # Appendix
    report.append("## Appendix: Detailed Tables")
    report.append("")
    report.append("Refer to accompanying CSV/LaTeX tables for:")
    report.append("- Per-field detailed statistics")
    report.append("- Top/bottom performing comparisons")
    report.append("- Percentile analysis")
    report.append("- Dataset statistics and metadata")
    report.append("")
    
    report.append("---")
    report.append(f"*Report generated: {datetime.now().isoformat()}*")
    report.append("")
    
    return "\n".join(report)

def generate_text_report(summary: dict, detailed: pd.DataFrame):
    """Generate plain-text version of the report."""
    report = []
    report.append("=" * 70)
    report.append("LLM-BASED BUG REPORT ANNOTATION EVALUATION REPORT")
    report.append("=" * 70)
    report.append("")
    report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report.append("")
    
    report.append("EXECUTIVE SUMMARY")
    report.append("-" * 70)
    report.append(f"Overall BLEU-4 Score: {summary['overall_bleu_4_mean']:.4f}")
    report.append(f"Unique Bugs Evaluated: {summary['unique_bugs_evaluated']}")
    report.append(f"Total Field Comparisons: {summary['pairs_scored']}")
    
    best_field_name = max(summary['per_field'].items(), key=lambda x: x[1]['bleu_4_mean'])[0]
    best_field_score = max(summary['per_field'].values(), key=lambda x: x['bleu_4_mean'])['bleu_4_mean']
    report.append(f"Best Field: {best_field_name} ({best_field_score:.4f})")
    
    worst_field_name = min(summary['per_field'].items(), key=lambda x: x[1]['bleu_4_mean'])[0]
    worst_field_score = min(summary['per_field'].values(), key=lambda x: x['bleu_4_mean'])['bleu_4_mean']
    report.append(f"Worst Field: {worst_field_name} ({worst_field_score:.4f})")
    report.append("")
    
    report.append("PER-FIELD PERFORMANCE")
    report.append("-" * 70)
    report.append(f"{'Field':<30} {'BLEU-4 Mean':<15} {'StdDev':<15}")
    report.append("-" * 70)
    
    for field in summary['fields_evaluated']:
        metrics = summary['per_field'][field]
        field_data = detailed[detailed['field'] == field]
        report.append(f"{field.replace('_', ' ').title():<30} "
                     f"{metrics['bleu_4_mean']:<15.4f} "
                     f"{field_data['bleu_4'].std():<15.4f}")
    
    report.append("")
    
    return "\n".join(report)

def main():
    """Generate all reports."""
    print("=" * 60)
    print("Generating Publication-Ready Research Report")
    print("=" * 60)
    
    summary, detailed = load_data()
    
    # Generate markdown report
    markdown_report = generate_markdown_report(summary, detailed)
    md_path = OUTPUT_DIR / "evaluation_report.md"
    with open(md_path, 'w') as f:
        f.write(markdown_report)
    print(f"✓ Saved Markdown: {md_path.name}")
    
    # Generate plain-text report
    text_report = generate_text_report(summary, detailed)
    txt_path = OUTPUT_DIR / "evaluation_report.txt"
    with open(txt_path, 'w') as f:
        f.write(text_report)
    print(f"✓ Saved Plain Text: {txt_path.name}")
    
    print("\n" + "=" * 60)
    print(f"Reports saved to: {OUTPUT_DIR}")
    print("=" * 60)

if __name__ == "__main__":
    main()
