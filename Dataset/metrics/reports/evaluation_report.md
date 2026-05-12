# LLM-Based Bug Report Annotation Evaluation Report

**Generated:** 2026-05-11 02:18:41

## Executive Summary

This report presents a quantitative evaluation of LLM-generated bug report annotations
compared against human expert annotations using BLEU (Bilingual Evaluation Understudy) scores.

**Key Findings:**
- **Overall BLEU-4 Score:** 0.3445
- **Unique Bugs Evaluated:** 142
- **Total Comparisons:** 852
- **Best Performing Field:** Why Concurrent (0.7854)
- **Most Challenging Field:** Conceptual Reasoning (0.1410)

## Methodology

### Evaluation Metric: BLEU-4

BLEU (Bilingual Evaluation Understudy) is an automatic evaluation metric originally designed
for machine translation. BLEU-4 measures the proportion of 4-gram sequences that appear in both
the reference (human) and predicted (LLM) translations/annotations, normalized by document length.

**Key Characteristics:**
- Range: 0.0 (no similarity) to 1.0 (perfect match)
- Captures n-gram overlap at multiple scales (BLEU-1, BLEU-2, BLEU-3, BLEU-4)
- Add-one smoothing applied to handle zero-count n-grams
- Brevity penalty incorporated for shorter predictions

### Evaluation Scope

**Dataset Statistics:**
- Input annotation rows: 186
- Unique bug reports: 142
- Annotators/Sources: Multiple (first annotation selected per bug for consistency)

**Fields Evaluated (Non-Binary Text Fields):**
1. Root Cause
2. Factual Evidence
3. Conceptual Reasoning
4. Steps Of Reproduction
5. Input Test Case
6. Why Concurrent

### LLM Configuration

- **Model:** OpenAI-compatible LLM (gpt-oss:120b-cloud)
- **Input:** Bug report description text only (summary/metadata excluded)
- **Temperature:** 0.1 (low randomness for consistency)
- **Max Context:** 4000 characters of description text

## Results

### Overall Performance

| Metric | Value |
|--------|-------|
| BLEU-1 Mean | 0.3661 |
| BLEU-4 Mean | 0.3445 |
| BLEU-1 StdDev | 0.4187 |
| BLEU-4 StdDev | 0.4233 |
| Min BLEU-4 | 0.0000 |
| Max BLEU-4 | 1.0000 |

### Per-Field Performance Breakdown

| Field | Samples | BLEU-4 Mean | BLEU-4 StdDev | Min | Max |
|-------|---------|-------------|---------------|-----|-----|
| Root Cause | 142 | 0.2439 | 0.3099 | 0.0000 | 1.0000 |
| Factual Evidence | 142 | 0.2677 | 0.3729 | 0.0000 | 1.0000 |
| Conceptual Reasoning | 142 | 0.1410 | 0.3090 | 0.0000 | 1.0000 |
| Steps Of Reproduction | 142 | 0.3471 | 0.3958 | 0.0000 | 1.0000 |
| Input Test Case | 142 | 0.2816 | 0.4110 | 0.0000 | 1.0000 |
| Why Concurrent | 142 | 0.7854 | 0.4092 | 0.0000 | 1.0000 |

## Interpretation & Analysis

### Field-Level Insights

#### Highest Performance: Why Concurrent
**BLEU-4 Score: 0.7854**

This field exhibits the highest semantic similarity between LLM and human annotations.
Possible reasons:
- Field requires more structured/deterministic responses
- LLM training data aligns well with expert annotations for this domain
- Human annotations show greater consensus

#### Lowest Performance: Conceptual Reasoning
**BLEU-4 Score: 0.1410**

This field shows lower semantic similarity, suggesting:
- Field requires subjective/creative interpretation
- High variability in expert annotations
- LLM responses differ substantially in structure/approach from experts
- This field may benefit from better prompt engineering or fine-tuning

### Score Distribution Analysis

- **25th percentile (Q1):** 0.0122
- **Median (Q2):** 0.0692
- **75th percentile (Q3):** 1.0000
- **Interquartile Range (IQR):** 0.9878

The relatively modest median BLEU-4 score suggests that while LLM annotations
capture some semantic content from human annotations, there are substantial
differences in formulation, emphasis, and detail level.

## Conclusions

### Summary Findings

1. **Moderate Overall Similarity:** BLEU-4 score of 0.3445
   indicates moderate but not perfect semantic alignment between LLM and human annotations.

2. **Field-Dependent Performance:** Significant variation across fields (BLEU-4 range: 0.0000 - 1.0000) suggests that
   LLM performance is task/domain-specific.

3. **Structured vs Unstructured:** Fields requiring more structured responses
   (e.g., concrete reproduction steps) show higher similarity, while subjective fields
   (e.g., conceptual reasoning) show lower similarity.

4. **Practical Implications:** LLM annotations can serve as a starting point or
   supplementary view, but human review/annotation remains essential for quality assurance.

## Recommendations

1. **Prompt Optimization:** Experiment with more specific prompts/templates for
   low-performing fields to better guide LLM output toward expert patterns.

2. **Fine-Tuning:** Consider fine-tuning on a curated dataset of high-quality
   bug report annotations to improve alignment with expert patterns.

3. **Ensemble Approaches:** Combine multiple LLM annotations and expert judgment
   to create higher-quality composite annotations.

4. **Field-Specific Strategies:** Apply specialized evaluation and improvement
   strategies tailored to each field's unique characteristics and challenges.

5. **Hybrid Workflow:** Implement a workflow where LLM generates annotations,
   experts review/validate, and feedback is used to iteratively improve the process.

## Appendix: Detailed Tables

Refer to accompanying CSV/LaTeX tables for:
- Per-field detailed statistics
- Top/bottom performing comparisons
- Percentile analysis
- Dataset statistics and metadata

---
*Report generated: 2026-05-11T02:18:41.276308*
