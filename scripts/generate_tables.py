#!/usr/bin/env python3
"""
Generate publication-ready tables for BLEU evaluation results.
Outputs LaTeX and CSV tables suitable for research papers.
"""

import json
import pandas as pd
from pathlib import Path
from typing import Dict, List

WORKSPACE = Path(__file__).parent.parent
METRICS_DIR = WORKSPACE / "Dataset" / "metrics"
OUTPUT_DIR = METRICS_DIR / "tables"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def load_data():
    """Load summary and detailed results."""
    with open(METRICS_DIR / "llm_vs_human_bleu_summary.json") as f:
        summary = json.load(f)
    detailed = pd.read_csv(METRICS_DIR / "llm_vs_human_bleu_detailed.csv")
    return summary, detailed

def create_per_field_summary_table(summary: Dict, detailed: pd.DataFrame):
    """Create comprehensive per-field summary table."""
    rows = []
    
    fields_order = [
        'root_cause', 'factual_evidence', 'conceptual_reasoning',
        'steps_of_reproduction', 'input_test_case', 'why_concurrent'
    ]
    
    for field in fields_order:
        metrics = summary['per_field'][field]
        field_data = detailed[detailed['field'] == field]
        
        row = {
            'Field': field.replace('_', ' ').title(),
            'Samples': metrics['count'],
            'BLEU-1': f"{metrics['bleu_1_mean']:.4f}",
            'BLEU-2': f"{metrics.get('bleu_2_mean', float('nan')):.4f}",
            'BLEU-3': f"{metrics.get('bleu_3_mean', float('nan')):.4f}",
            'BLEU-4': f"{metrics['bleu_4_mean']:.4f}",
            'BLEU-4 Std': f"{field_data['bleu_4'].std():.4f}",
        }
        rows.append(row)
    
    # Add overall row
    rows.append({
        'Field': 'Overall',
        'Samples': summary['pairs_scored'],
        'BLEU-1': f"{summary['overall_bleu_1_mean']:.4f}",
        'BLEU-2': f"{summary.get('overall_bleu_2_mean', float('nan')):.4f}",
        'BLEU-3': f"{summary.get('overall_bleu_3_mean', float('nan')):.4f}",
        'BLEU-4': f"{summary['overall_bleu_4_mean']:.4f}",
        'BLEU-4 Std': f"{detailed['bleu_4'].std():.4f}",
    })
    
    df = pd.DataFrame(rows)
    
    # Save as CSV
    csv_path = OUTPUT_DIR / "01_per_field_summary.csv"
    df.to_csv(csv_path, index=False)
    print(f"✓ Saved CSV: {csv_path.name}")
    
    # Save as LaTeX
    latex_content = df.to_latex(index=False, escape=False)
    latex_path = OUTPUT_DIR / "01_per_field_summary.tex"
    with open(latex_path, 'w') as f:
        f.write(latex_content)
    print(f"✓ Saved LaTeX: {latex_path.name}")
    
    return df

def create_confusion_interpretation_table():
    """Create table interpreting BLEU score ranges."""
    interpretation = {
        'BLEU Range': ['0.00 - 0.10', '0.10 - 0.25', '0.25 - 0.50', '0.50 - 0.75', '0.75 - 1.00'],
        'Interpretation': [
            'Minimal/No semantic similarity',
            'Poor semantic similarity',
            'Fair/Moderate semantic similarity',
            'Good semantic similarity',
            'Excellent/Very high semantic similarity'
        ],
        'Example': [
            'Completely different meaning',
            'Some token overlap, different structure',
            'Partial concept overlap',
            'Similar concepts, minor differences',
            'Near paraphrase/equivalent meaning'
        ]
    }
    
    df = pd.DataFrame(interpretation)
    
    csv_path = OUTPUT_DIR / "02_bleu_interpretation_guide.csv"
    df.to_csv(csv_path, index=False)
    print(f"✓ Saved CSV: {csv_path.name}")
    
    latex_content = df.to_latex(index=False, escape=False)
    latex_path = OUTPUT_DIR / "02_bleu_interpretation_guide.tex"
    with open(latex_path, 'w') as f:
        f.write(latex_content)
    print(f"✓ Saved LaTeX: {latex_path.name}")

def create_dataset_statistics_table(summary: Dict, detailed: pd.DataFrame):
    """Create dataset statistics table."""
    stats = {
        'Metric': [
            'Total Annotation Rows (Input)',
            'Unique Bug Reports',
            'Total Field Comparisons',
            'Evaluation Scope',
            'Fields Evaluated',
            'Average Chars (Human)',
            'Average Chars (LLM)',
            'BLEU-1 Range',
            'BLEU-4 Range'
        ],
        'Value': [
            f"{summary['input_rows']}",
            f"{summary['unique_bugs_evaluated']}",
            f"{summary['pairs_scored']}",
            'Non-binary text fields only',
            f"{len(summary['fields_evaluated'])} fields",
            f"{detailed['human_len_chars'].mean():.1f}",
            f"{detailed['llm_len_chars'].mean():.1f}",
            f"{detailed['bleu_1'].min():.4f} - {detailed['bleu_1'].max():.4f}",
            f"{detailed['bleu_4'].min():.4f} - {detailed['bleu_4'].max():.4f}"
        ]
    }
    
    df = pd.DataFrame(stats)
    
    csv_path = OUTPUT_DIR / "03_dataset_statistics.csv"
    df.to_csv(csv_path, index=False)
    print(f"✓ Saved CSV: {csv_path.name}")
    
    latex_content = df.to_latex(index=False, escape=False)
    latex_path = OUTPUT_DIR / "03_dataset_statistics.tex"
    with open(latex_path, 'w') as f:
        f.write(latex_content)
    print(f"✓ Saved LaTeX: {latex_path.name}")

def create_top_bottom_performers_table(detailed: pd.DataFrame):
    """Create table of top and bottom performing field-bug combinations."""
    # Top 10 highest BLEU-4 scores
    top_10 = detailed.nlargest(10, 'bleu_4')[['bug_id', 'field', 'bleu_1', 'bleu_4', 'human_len_chars', 'llm_len_chars']]
    top_10['field'] = top_10['field'].str.replace('_', ' ').str.title()
    top_10['bleu_1'] = top_10['bleu_1'].apply(lambda x: f"{x:.4f}")
    top_10['bleu_4'] = top_10['bleu_4'].apply(lambda x: f"{x:.4f}")
    top_10.columns = ['Bug ID', 'Field', 'BLEU-1', 'BLEU-4', 'Human Len', 'LLM Len']
    
    csv_path = OUTPUT_DIR / "04_top_10_best_matches.csv"
    top_10.to_csv(csv_path, index=False)
    print(f"✓ Saved CSV: {csv_path.name}")
    
    # Bottom 10 lowest BLEU-4 scores
    bottom_10 = detailed.nsmallest(10, 'bleu_4')[['bug_id', 'field', 'bleu_1', 'bleu_4', 'human_len_chars', 'llm_len_chars']]
    bottom_10['field'] = bottom_10['field'].str.replace('_', ' ').str.title()
    bottom_10['bleu_1'] = bottom_10['bleu_1'].apply(lambda x: f"{x:.4f}")
    bottom_10['bleu_4'] = bottom_10['bleu_4'].apply(lambda x: f"{x:.4f}")
    bottom_10.columns = ['Bug ID', 'Field', 'BLEU-1', 'BLEU-4', 'Human Len', 'LLM Len']
    
    csv_path = OUTPUT_DIR / "05_top_10_worst_matches.csv"
    bottom_10.to_csv(csv_path, index=False)
    print(f"✓ Saved CSV: {csv_path.name}")

def create_field_percentile_table(detailed: pd.DataFrame):
    """Create table with percentile analysis by field."""
    percentiles = [10, 25, 50, 75, 90]
    rows = []
    
    for field in sorted(detailed['field'].unique()):
        field_data = detailed[detailed['field'] == field]['bleu_4']
        row = {'Field': field.replace('_', ' ').title()}
        
        for p in percentiles:
            row[f'{p}th %ile'] = f"{field_data.quantile(p/100):.4f}"
        
        rows.append(row)
    
    df = pd.DataFrame(rows)
    
    csv_path = OUTPUT_DIR / "06_percentile_analysis.csv"
    df.to_csv(csv_path, index=False)
    print(f"✓ Saved CSV: {csv_path.name}")
    
    latex_content = df.to_latex(index=False, escape=False)
    latex_path = OUTPUT_DIR / "06_percentile_analysis.tex"
    with open(latex_path, 'w') as f:
        f.write(latex_content)
    print(f"✓ Saved LaTeX: {latex_path.name}")

def main():
    """Generate all tables."""
    print("=" * 60)
    print("Generating Publication-Ready Tables")
    print("=" * 60)
    
    summary, detailed = load_data()
    
    create_per_field_summary_table(summary, detailed)
    create_confusion_interpretation_table()
    create_dataset_statistics_table(summary, detailed)
    create_top_bottom_performers_table(detailed)
    create_field_percentile_table(detailed)
    
    print("\n" + "=" * 60)
    print(f"All tables saved to: {OUTPUT_DIR}")
    print("=" * 60)

if __name__ == "__main__":
    main()
