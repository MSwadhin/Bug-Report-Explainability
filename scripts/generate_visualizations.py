#!/usr/bin/env python3
"""
Generate publication-ready visualizations for BLEU evaluation results.
Creates multiple chart types for research papers: bar charts, heatmaps, distribution plots.
"""

import json
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import numpy as np

# Set publication-quality style
sns.set_style("whitegrid")
sns.set_palette("husl")
plt.rcParams['figure.dpi'] = 300
plt.rcParams['savefig.dpi'] = 300
plt.rcParams['font.size'] = 11
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['axes.labelsize'] = 12
plt.rcParams['axes.titlesize'] = 14
plt.rcParams['xtick.labelsize'] = 10
plt.rcParams['ytick.labelsize'] = 10
plt.rcParams['legend.fontsize'] = 10

# Paths
WORKSPACE = Path(__file__).parent.parent
METRICS_DIR = WORKSPACE / "Dataset" / "metrics"
OUTPUT_DIR = METRICS_DIR / "visualizations"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def load_data():
    """Load summary and detailed results."""
    with open(METRICS_DIR / "llm_vs_human_bleu_summary.json") as f:
        summary = json.load(f)
    
    detailed = pd.read_csv(METRICS_DIR / "llm_vs_human_bleu_detailed.csv")
    return summary, detailed

def create_per_field_comparison(summary):
    """Create bar chart comparing BLEU-1 and BLEU-4 by field."""
    fields = []
    bleu1_scores = []
    bleu4_scores = []
    
    for field, metrics in summary['per_field'].items():
        fields.append(field.replace('_', ' ').title())
        bleu1_scores.append(metrics['bleu_1_mean'])
        bleu4_scores.append(metrics['bleu_4_mean'])
    
    x = np.arange(len(fields))
    width = 0.35
    
    fig, ax = plt.subplots(figsize=(12, 6))
    bars1 = ax.bar(x - width/2, bleu1_scores, width, label='BLEU-1', alpha=0.8)
    bars2 = ax.bar(x + width/2, bleu4_scores, width, label='BLEU-4', alpha=0.8)
    
    ax.set_xlabel('Field Type', fontweight='bold')
    ax.set_ylabel('BLEU Score', fontweight='bold')
    ax.set_title('LLM-Human Semantic Similarity by Field (BLEU Scores)', fontweight='bold', pad=20)
    ax.set_xticks(x)
    ax.set_xticklabels(fields, rotation=45, ha='right')
    ax.legend(loc='upper right')
    ax.set_ylim(0, 1.0)
    ax.grid(axis='y', alpha=0.3)
    
    # Add value labels on bars
    for bars in [bars1, bars2]:
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{height:.2f}',
                   ha='center', va='bottom', fontsize=9)
    
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "01_per_field_comparison.png", dpi=300, bbox_inches='tight')
    print(f"✓ Saved: 01_per_field_comparison.png")
    plt.close()

def create_bleu_distribution(detailed):
    """Create violin and box plots showing BLEU score distributions."""
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    
    # Violin plot for BLEU-1
    field_data = [detailed[detailed['field'] == f]['bleu_1'].values 
                  for f in sorted(detailed['field'].unique())]
    field_names = [f.replace('_', ' ').title() for f in sorted(detailed['field'].unique())]
    
    axes[0].violinplot(field_data, positions=range(len(field_names)), showmeans=True, showmedians=True)
    axes[0].set_xticks(range(len(field_names)))
    axes[0].set_xticklabels(field_names, rotation=45, ha='right')
    axes[0].set_ylabel('BLEU-1 Score', fontweight='bold')
    axes[0].set_title('Distribution of BLEU-1 Scores by Field', fontweight='bold')
    axes[0].grid(axis='y', alpha=0.3)
    axes[0].set_ylim(-0.05, 1.05)
    
    # Violin plot for BLEU-4
    field_data_4 = [detailed[detailed['field'] == f]['bleu_4'].values 
                    for f in sorted(detailed['field'].unique())]
    
    axes[1].violinplot(field_data_4, positions=range(len(field_names)), showmeans=True, showmedians=True)
    axes[1].set_xticks(range(len(field_names)))
    axes[1].set_xticklabels(field_names, rotation=45, ha='right')
    axes[1].set_ylabel('BLEU-4 Score', fontweight='bold')
    axes[1].set_title('Distribution of BLEU-4 Scores by Field', fontweight='bold')
    axes[1].grid(axis='y', alpha=0.3)
    axes[1].set_ylim(-0.05, 1.05)
    
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "02_bleu_distributions.png", dpi=300, bbox_inches='tight')
    print(f"✓ Saved: 02_bleu_distributions.png")
    plt.close()

def create_scatter_plot(detailed):
    """Create scatter plot: BLEU-1 vs BLEU-4 with field coloring."""
    fig, ax = plt.subplots(figsize=(10, 8))
    
    fields = detailed['field'].unique()
    colors = sns.color_palette("husl", len(fields))
    
    for field, color in zip(sorted(fields), colors):
        data = detailed[detailed['field'] == field]
        ax.scatter(data['bleu_1'], data['bleu_4'], 
                  label=field.replace('_', ' ').title(),
                  alpha=0.6, s=50, color=color)
    
    ax.set_xlabel('BLEU-1 Score', fontweight='bold', fontsize=12)
    ax.set_ylabel('BLEU-4 Score', fontweight='bold', fontsize=12)
    ax.set_title('BLEU-1 vs BLEU-4 Scores by Field', fontweight='bold', fontsize=14, pad=20)
    ax.legend(loc='lower right', framealpha=0.9)
    ax.grid(True, alpha=0.3)
    ax.set_xlim(-0.05, 1.05)
    ax.set_ylim(-0.05, 1.05)
    
    # Add diagonal reference line
    ax.plot([0, 1], [0, 1], 'k--', alpha=0.2, linewidth=1, label='y=x')
    
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "03_bleu1_vs_bleu4_scatter.png", dpi=300, bbox_inches='tight')
    print(f"✓ Saved: 03_bleu1_vs_bleu4_scatter.png")
    plt.close()

def create_heatmap(detailed):
    """Create heatmap of correlation between fields and metrics."""
    # Prepare data for heatmap
    pivot_data = detailed.pivot_table(
        index='field',
        columns=['bleu_1', 'bleu_4'],
        values='bug_id',
        aggfunc='count'
    )
    
    # Create simpler version: per-field statistics
    field_stats = detailed.groupby('field')[['bleu_1', 'bleu_4', 'human_len_chars', 'llm_len_chars']].agg(['mean', 'std'])
    
    fig, ax = plt.subplots(figsize=(10, 6))
    
    heatmap_data = detailed.pivot_table(
        index=detailed['field'].str.replace('_', ' ').str.title(),
        columns='bug_id',
        values='bleu_4',
        aggfunc='first'
    )
    
    # Alternative: Create a matrix showing score quartiles
    score_matrix = []
    field_names = []
    
    for field in sorted(detailed['field'].unique()):
        field_names.append(field.replace('_', ' ').title())
        field_data = detailed[detailed['field'] == field]['bleu_4'].values
        score_matrix.append([
            np.mean(field_data),
            np.std(field_data),
            np.min(field_data),
            np.max(field_data)
        ])
    
    score_df = pd.DataFrame(score_matrix, 
                           index=field_names,
                           columns=['Mean', 'Std Dev', 'Min', 'Max'])
    
    sns.heatmap(score_df, annot=True, fmt='.3f', cmap='RdYlGn', 
                vmin=0, vmax=1, ax=ax, cbar_kws={'label': 'BLEU-4 Score'})
    ax.set_title('BLEU-4 Score Statistics by Field', fontweight='bold', pad=20)
    
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "04_field_statistics_heatmap.png", dpi=300, bbox_inches='tight')
    print(f"✓ Saved: 04_field_statistics_heatmap.png")
    plt.close()

def create_cumulative_distribution(detailed):
    """Create cumulative distribution function plots."""
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    
    fields = sorted(detailed['field'].unique())
    colors = sns.color_palette("husl", len(fields))
    
    # BLEU-1 CDF
    for field, color in zip(fields, colors):
        data = sorted(detailed[detailed['field'] == field]['bleu_1'].values)
        y = np.arange(1, len(data) + 1) / len(data)
        axes[0].plot(data, y, label=field.replace('_', ' ').title(), 
                    linewidth=2, color=color, alpha=0.7)
    
    axes[0].set_xlabel('BLEU-1 Score', fontweight='bold')
    axes[0].set_ylabel('Cumulative Probability', fontweight='bold')
    axes[0].set_title('Cumulative Distribution: BLEU-1 Scores', fontweight='bold')
    axes[0].legend(loc='lower right', fontsize=9)
    axes[0].grid(True, alpha=0.3)
    
    # BLEU-4 CDF
    for field, color in zip(fields, colors):
        data = sorted(detailed[detailed['field'] == field]['bleu_4'].values)
        y = np.arange(1, len(data) + 1) / len(data)
        axes[1].plot(data, y, label=field.replace('_', ' ').title(), 
                    linewidth=2, color=color, alpha=0.7)
    
    axes[1].set_xlabel('BLEU-4 Score', fontweight='bold')
    axes[1].set_ylabel('Cumulative Probability', fontweight='bold')
    axes[1].set_title('Cumulative Distribution: BLEU-4 Scores', fontweight='bold')
    axes[1].legend(loc='lower right', fontsize=9)
    axes[1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "05_cumulative_distributions.png", dpi=300, bbox_inches='tight')
    print(f"✓ Saved: 05_cumulative_distributions.png")
    plt.close()

def create_text_length_analysis(detailed):
    """Analyze relationship between text length and BLEU scores."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    
    # Human length vs BLEU-1
    axes[0, 0].scatter(detailed['human_len_chars'], detailed['bleu_1'], 
                      alpha=0.4, s=30, color='blue')
    axes[0, 0].set_xlabel('Human Response Length (chars)', fontweight='bold')
    axes[0, 0].set_ylabel('BLEU-1 Score', fontweight='bold')
    axes[0, 0].set_title('Human Text Length vs BLEU-1', fontweight='bold')
    axes[0, 0].grid(True, alpha=0.3)
    
    # LLM length vs BLEU-1
    axes[0, 1].scatter(detailed['llm_len_chars'], detailed['bleu_1'], 
                      alpha=0.4, s=30, color='green')
    axes[0, 1].set_xlabel('LLM Response Length (chars)', fontweight='bold')
    axes[0, 1].set_ylabel('BLEU-1 Score', fontweight='bold')
    axes[0, 1].set_title('LLM Text Length vs BLEU-1', fontweight='bold')
    axes[0, 1].grid(True, alpha=0.3)
    
    # Human length vs BLEU-4
    axes[1, 0].scatter(detailed['human_len_chars'], detailed['bleu_4'], 
                      alpha=0.4, s=30, color='blue')
    axes[1, 0].set_xlabel('Human Response Length (chars)', fontweight='bold')
    axes[1, 0].set_ylabel('BLEU-4 Score', fontweight='bold')
    axes[1, 0].set_title('Human Text Length vs BLEU-4', fontweight='bold')
    axes[1, 0].grid(True, alpha=0.3)
    
    # LLM length vs BLEU-4
    axes[1, 1].scatter(detailed['llm_len_chars'], detailed['bleu_4'], 
                      alpha=0.4, s=30, color='green')
    axes[1, 1].set_xlabel('LLM Response Length (chars)', fontweight='bold')
    axes[1, 1].set_ylabel('BLEU-4 Score', fontweight='bold')
    axes[1, 1].set_title('LLM Text Length vs BLEU-4', fontweight='bold')
    axes[1, 1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "06_text_length_analysis.png", dpi=300, bbox_inches='tight')
    print(f"✓ Saved: 06_text_length_analysis.png")
    plt.close()

def main():
    """Generate all visualizations."""
    print("=" * 60)
    print("Generating Publication-Ready Visualizations")
    print("=" * 60)
    
    summary, detailed = load_data()
    
    create_per_field_comparison(summary)
    create_bleu_distribution(detailed)
    create_scatter_plot(detailed)
    create_heatmap(detailed)
    create_cumulative_distribution(detailed)
    create_text_length_analysis(detailed)
    
    print("\n" + "=" * 60)
    print(f"All visualizations saved to: {OUTPUT_DIR}")
    print("=" * 60)

if __name__ == "__main__":
    main()
