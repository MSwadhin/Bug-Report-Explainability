#!/usr/bin/env python3
"""
Update tables to include semantic similarity comparisons.
Adds semantic similarity to existing analysis outputs.
"""

import json
import pandas as pd
from pathlib import Path

WORKSPACE = Path(__file__).parent.parent
METRICS_DIR = WORKSPACE / "Dataset" / "metrics"
TABLES_DIR = METRICS_DIR / "tables"

def load_data():
    """Load all evaluation data."""
    with open(METRICS_DIR / "llm_vs_human_bleu_summary.json") as f:
        bleu_summary = json.load(f)
    
    with open(METRICS_DIR / "llm_vs_human_semantic_similarity.json") as f:
        semantic_summary = json.load(f)
    
    return bleu_summary, semantic_summary

def create_bleu_vs_semantic_table(bleu_summary, semantic_summary):
    """Create comprehensive comparison table."""
    rows = []
    
    fields_order = [
        'root_cause', 'factual_evidence', 'conceptual_reasoning',
        'steps_of_reproduction', 'input_test_case', 'why_concurrent'
    ]
    
    for field in fields_order:
        bleu_m = bleu_summary['per_field'][field]
        sem_m = semantic_summary['per_field'][field]
        
        gap = sem_m['mean'] - bleu_m['bleu_4_mean']
        
        row = {
            'Field': field.replace('_', ' ').title(),
            'N': bleu_m['count'],
            'BLEU-4': f"{bleu_m['bleu_4_mean']:.4f}",
            'Semantic': f"{sem_m['mean']:.4f}",
            'Gap': f"{gap:.4f}",
            'Agreement': 'Perfect' if abs(gap) < 0.05
                        else 'High' if abs(gap) < 0.15
                        else 'Good' if abs(gap) < 0.25
                        else 'Moderate' if abs(gap) < 0.50
                        else 'Low'
        }
        rows.append(row)
    
    # Overall
    bleu_overall = bleu_summary['overall_bleu_4_mean']
    sem_overall = semantic_summary['overall']['mean']
    gap_overall = sem_overall - bleu_overall
    
    rows.append({
        'Field': 'Overall',
        'N': bleu_summary['pairs_scored'],
        'BLEU-4': f"{bleu_overall:.4f}",
        'Semantic': f"{sem_overall:.4f}",
        'Gap': f"{gap_overall:.4f}",
        'Agreement': 'Moderate'
    })
    
    df = pd.DataFrame(rows)
    
    # Save CSV
    csv_path = TABLES_DIR / "07_bleu_vs_semantic_comparison.csv"
    df.to_csv(csv_path, index=False)
    print(f"✓ Saved: 07_bleu_vs_semantic_comparison.csv")
    
    # Save LaTeX
    latex = df.to_latex(index=False, escape=False)
    tex_path = TABLES_DIR / "07_bleu_vs_semantic_comparison.tex"
    with open(tex_path, 'w') as f:
        f.write(latex)
    print(f"✓ Saved: 07_bleu_vs_semantic_comparison.tex")

def create_semantic_similarity_table(semantic_summary):
    """Create standalone semantic similarity statistics table."""
    rows = []
    
    fields_order = [
        'root_cause', 'factual_evidence', 'conceptual_reasoning',
        'steps_of_reproduction', 'input_test_case', 'why_concurrent'
    ]
    
    for field in fields_order:
        m = semantic_summary['per_field'][field]
        row = {
            'Field': field.replace('_', ' ').title(),
            'Mean': f"{m['mean']:.4f}",
            'StdDev': f"{m['std']:.4f}",
            'Min': f"{m['min']:.4f}",
            'Max': f"{m['max']:.4f}",
            'Median': f"{m['median']:.4f}",
            'Q1': f"{m['q25']:.4f}",
            'Q3': f"{m['q75']:.4f}"
        }
        rows.append(row)
    
    # Overall
    overall = semantic_summary['overall']
    rows.append({
        'Field': 'Overall',
        'Mean': f"{overall['mean']:.4f}",
        'StdDev': f"{overall['std']:.4f}",
        'Min': f"{overall['min']:.4f}",
        'Max': f"{overall['max']:.4f}",
        'Median': f"{overall['median']:.4f}",
        'Q1': f"{overall['q25']:.4f}",
        'Q3': f"{overall['q75']:.4f}"
    })
    
    df = pd.DataFrame(rows)
    
    # Save CSV
    csv_path = TABLES_DIR / "08_semantic_similarity_statistics.csv"
    df.to_csv(csv_path, index=False)
    print(f"✓ Saved: 08_semantic_similarity_statistics.csv")
    
    # Save LaTeX
    latex = df.to_latex(index=False, escape=False)
    tex_path = TABLES_DIR / "08_semantic_similarity_statistics.tex"
    with open(tex_path, 'w') as f:
        f.write(latex)
    print(f"✓ Saved: 08_semantic_similarity_statistics.tex")

def create_interpretation_table():
    """Create score interpretation standard table."""
    rows = []
    
    interpretations = {
        'BLEU-4': [
            ('0.75-1.00', '⭐⭐⭐⭐⭐', 'Excellent', 'Near-perfect n-gram match'),
            ('0.50-0.75', '⭐⭐⭐⭐', 'Good', 'Most 4-gram sequences match'),
            ('0.25-0.50', '⭐⭐⭐', 'Moderate', 'Some sequence overlap'),
            ('0.10-0.25', '⭐⭐', 'Fair/Poor', 'Minimal n-gram overlap'),
            ('0.00-0.10', '⭐', 'Very Poor', 'No n-gram match')
        ]
    }
    
    for range_str, stars, interp, example in interpretations['BLEU-4']:
        rows.append({
            'Metric': 'BLEU-4',
            'Score Range': range_str,
            'Stars': stars,
            'Quality': interp,
            'Meaning': example
        })
    
    rows.append({'Metric': '', 'Score Range': '', 'Stars': '', 'Quality': '', 'Meaning': ''})
    
    interpretations_sem = [
        ('0.70-1.00', '⭐⭐⭐⭐⭐', 'Excellent', 'Near-complete semantic equivalence'),
        ('0.50-0.70', '⭐⭐⭐⭐', 'Good', 'Strong semantic alignment (paraphrasing)'),
        ('0.30-0.50', '⭐⭐⭐', 'Moderate', 'Related semantic content, different approach'),
        ('0.10-0.30', '⭐⭐', 'Fair/Poor', 'Weak semantic connection'),
        ('−0.10-0.10', '⭐', 'Very Poor', 'No semantic alignment')
    ]
    
    for range_str, stars, interp, example in interpretations_sem:
        rows.append({
            'Metric': 'Semantic Similarity',
            'Score Range': range_str,
            'Stars': stars,
            'Quality': interp,
            'Meaning': example
        })
    
    df = pd.DataFrame(rows)
    
    # Save CSV
    csv_path = TABLES_DIR / "09_score_interpretation_standards.csv"
    df.to_csv(csv_path, index=False)
    print(f"✓ Saved: 09_score_interpretation_standards.csv")
    
    # Save LaTeX
    latex = df.to_latex(index=False, escape=False)
    tex_path = TABLES_DIR / "09_score_interpretation_standards.tex"
    with open(tex_path, 'w') as f:
        f.write(latex)
    print(f"✓ Saved: 09_score_interpretation_standards.tex")

def main():
    """Generate all new tables."""
    print("=" * 60)
    print("Updating Tables with Semantic Similarity")
    print("=" * 60)
    
    bleu_summary, semantic_summary = load_data()
    
    create_bleu_vs_semantic_table(bleu_summary, semantic_summary)
    create_semantic_similarity_table(semantic_summary)
    create_interpretation_table()
    
    print("\n" + "=" * 60)
    print("✓ All tables updated!")
    print("=" * 60)

if __name__ == "__main__":
    main()
