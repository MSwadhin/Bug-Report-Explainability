#!/usr/bin/env python3
"""
Evaluate LLM annotations vs human annotations using BLEU (NLTK standard).

Methodology:
  - Corpus-level BLEU-1/2/3/4 per field using nltk.translate.bleu_score.corpus_bleu
    (Papineni et al., 2002 — the standard definition used in NLP/SE research).
  - Sentence-level BLEU per pair using nltk.translate.bleu_score.sentence_bleu
    with Chen & Cherry (2014) smoothing Method 4 (geometric mean smoothing,
    recommended for sentence-level evaluation).
  - Tokenization: word-level, lowercase, alphanumeric tokens.
  - Two-score model: sentence-level scores stored in detailed CSV for
    per-instance analysis; corpus-level scores in summary JSON for reporting.

References:
  Papineni, K., Roukos, S., Ward, T., & Zhu, W-J. (2002). BLEU: a method for
    automatic evaluation of machine translation. ACL 2002.
  Chen, B., & Cherry, C. (2014). A systematic comparison of smoothing techniques
    for sentence-level BLEU. WMT 2014.

Rules:
  - Use first human annotation when multiple rows exist for same bug
  - Evaluate only non-binary / non-yes-no fields

Input:
  Dataset/llm_annotations.xlsx

Outputs:
  Dataset/metrics/llm_vs_human_bleu_detailed.csv
  Dataset/metrics/llm_vs_human_bleu_summary.json
"""

import json
import re
from pathlib import Path

import nltk
import pandas as pd
from nltk.translate.bleu_score import (
    SmoothingFunction,
    corpus_bleu,
    sentence_bleu,
)

# Note: punkt/punkt_tab not required — tokenization uses regex, not NLTK word_tokenize

INPUT_XLSX = Path("Dataset/llm_annotations.xlsx")
OUTPUT_DIR = Path("Dataset/metrics")
DETAIL_CSV = OUTPUT_DIR / "llm_vs_human_bleu_detailed.csv"
SUMMARY_JSON = OUTPUT_DIR / "llm_vs_human_bleu_summary.json"

# Non-binary fields only
FIELDS = {
    "root_cause": {
        "human_col": "What is the root cause??",
        "llm_question_num": "1",
    },
    "factual_evidence": {
        "human_col": "Why with (factual evidence)?",
        "llm_question_num": "2",
    },
    "conceptual_reasoning": {
        "human_col": " Conceptual reasoning??",
        "llm_question_num": "3",
    },
    "steps_of_reproduction": {
        "human_col": "What are the steps of reproduction?",
        "llm_question_num": "6",
    },
    "input_test_case": {
        "human_col": "Input/test case?",
        "llm_question_num": "7",
    },
    "why_concurrent": {
        "human_col": "why is it concurrent?\n",
        "llm_question_num": "9",
    },
}

# BLEU n-gram weights (standard definitions)
BLEU_WEIGHTS = {
    1: (1.0, 0, 0, 0),
    2: (0.5, 0.5, 0, 0),
    3: (1/3, 1/3, 1/3, 0),
    4: (0.25, 0.25, 0.25, 0.25),
}

# Chen & Cherry (2014) Method 4: geometric mean smoothing, standard for
# sentence-level BLEU in SE/NLP literature.
SMOOTHING = SmoothingFunction().method4


def parse_bug_id(raw_value):
    if pd.isna(raw_value):
        return None
    text = str(raw_value).strip()
    try:
        return int(float(text))
    except Exception:
        pass
    m = re.search(r"id=(\d+)", text)
    if m:
        return int(m.group(1))
    m = re.search(r"(\d{3,})", text)
    if m:
        return int(m.group(1))
    return None


def safe_text(v):
    if pd.isna(v):
        return ""
    return str(v).strip()


def tokenize(text):
    """Word-level lowercase tokenizer — alphanumeric tokens only."""
    return re.findall(r"[a-zA-Z0-9_]+", text.lower())


def sent_bleu(ref_tokens, hyp_tokens, n):
    """
    Sentence-level BLEU-N using NLTK sentence_bleu with Chen & Cherry (2014)
    Method 4 smoothing. Returns 0.0 for empty hypotheses.
    """
    if not hyp_tokens:
        return 0.0
    if not ref_tokens:
        return 0.0
    return float(
        sentence_bleu(
            [ref_tokens],
            hyp_tokens,
            weights=BLEU_WEIGHTS[n],
            smoothing_function=SMOOTHING,
        )
    )


def corpus_bleu_score(ref_list, hyp_list, n):
    """
    Corpus-level BLEU-N using NLTK corpus_bleu (Papineni et al., 2002).
    ref_list: list of token lists (one reference per hypothesis)
    hyp_list: list of token lists (one hypothesis per reference)
    """
    # corpus_bleu expects list_of_references as list[list[list[token]]]
    list_of_references = [[r] for r in ref_list]
    return float(corpus_bleu(list_of_references, hyp_list, weights=BLEU_WEIGHTS[n]))


def extract_llm_sections(llm_text):
    """
    Extract numbered answer sections from LLM markdown output.

    Handles all three observed header formats:
      **N. Label:**            (bold number, colon)
      N. **Label?:**           (bold label, colon after ?)
      **N. Label?**            (bold question-mark header, no trailing colon)
      N. **Label?** content    (inline content after ?**)

    The key fix vs. the old pattern: accept '?' as a valid header terminator
    in addition to ':'.  Old pattern used [^:\n]+: which required a colon and
    therefore silently dropped all ~30 why_concurrent answers whose headers end
    with '**9. Why is it concurrent?**'.
    """
    if not llm_text:
        return {}
    text = str(llm_text).replace("\r", "")
    # Match: optional **, digit, period, any non-newline chars (non-greedy),
    # terminated by ? or :, optional trailing **
    pattern = re.compile(r"(?m)^\s*\*{0,2}(\d)\.\s*[^\n]+?[:\?]\s*\*{0,2}\s*")
    matches = list(pattern.finditer(text))
    if not matches:
        return {}
    sections = {}
    for i, m in enumerate(matches):
        qnum = m.group(1)
        # Only keep the FIRST occurrence — later numbered lists inside a section
        # (e.g. "1. Run the command:") are false positives.
        if qnum in sections:
            continue
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        content = text[start:end].strip()
        # Edge case: inline content on the same header line (format 3)
        # m.end() lands right after the header on the same line, so content
        # is already correct (starts at the inline text, not a new line).
        sections[qnum] = content
    return sections


def main():
    if not INPUT_XLSX.exists():
        raise FileNotFoundError(f"Missing input file: {INPUT_XLSX}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_excel(INPUT_XLSX)

    if "bug_id_parsed" not in df.columns:
        df["bug_id_parsed"] = df["Bug Id"].apply(parse_bug_id)

    df = df.reset_index().rename(columns={"index": "original_row_index"})
    df_first = (
        df.sort_values("original_row_index")
        .dropna(subset=["bug_id_parsed"])
        .drop_duplicates(subset=["bug_id_parsed"], keep="first")
        .copy()
    )

    detailed_rows = []

    for _, row in df_first.iterrows():
        bug_id = int(row["bug_id_parsed"])
        llm_text = safe_text(row.get("llm_annotation", ""))
        llm_sections = extract_llm_sections(llm_text)

        for field_name, spec in FIELDS.items():
            human_text = safe_text(row.get(spec["human_col"], ""))
            llm_field_text = safe_text(llm_sections.get(spec["llm_question_num"], ""))

            ref_tok = tokenize(human_text)
            hyp_tok = tokenize(llm_field_text)

            # Sentence-level BLEU (Chen & Cherry 2014, Method 4 smoothing)
            # Stored per-pair in detailed CSV for individual analysis
            s_bleu_1 = sent_bleu(ref_tok, hyp_tok, 1)
            s_bleu_2 = sent_bleu(ref_tok, hyp_tok, 2)
            s_bleu_3 = sent_bleu(ref_tok, hyp_tok, 3)
            s_bleu_4 = sent_bleu(ref_tok, hyp_tok, 4)

            detailed_rows.append({
                "bug_id": bug_id,
                "field": field_name,
                "human_text": human_text,
                "llm_text": llm_field_text,
                "human_len_tokens": len(ref_tok),
                "llm_len_tokens": len(hyp_tok),
                "sent_bleu_1": s_bleu_1,
                "sent_bleu_2": s_bleu_2,
                "sent_bleu_3": s_bleu_3,
                "sent_bleu_4": s_bleu_4,
            })

    detailed_df = pd.DataFrame(detailed_rows)
    detailed_df.to_csv(DETAIL_CSV, index=False)

    # ── Corpus-level BLEU (Papineni et al., 2002) per field ──────────────────
    # This is the standard BLEU reported in research papers. Aggregates n-gram
    # counts across all pairs in the corpus before computing precision.
    summary = {
        "method": (
            "Corpus BLEU per field/overall: Papineni et al. (2002) via "
            "NLTK corpus_bleu. Per-pair sentence BLEU: Chen & Cherry (2014) "
            "Method 4 smoothing via NLTK sentence_bleu."
        ),
        "input_rows": int(len(df)),
        "unique_bugs_evaluated": int(df_first["bug_id_parsed"].nunique()),
        "fields_evaluated": list(FIELDS.keys()),
        "pairs_scored": int(len(detailed_df)),
        "per_field": {},
    }

    all_refs, all_hyps = [], []

    for field_name in FIELDS.keys():
        sub = detailed_df[detailed_df["field"] == field_name]
        refs = [tokenize(t) for t in sub["human_text"].tolist()]
        hyps = [tokenize(t) for t in sub["llm_text"].tolist()]

        all_refs.extend(refs)
        all_hyps.extend(hyps)

        # Filter empty pairs for corpus BLEU (empty ref/hyp distort corpus stats)
        valid = [(r, h) for r, h in zip(refs, hyps) if r and h]
        if valid:
            v_refs, v_hyps = zip(*valid)
        else:
            v_refs, v_hyps = [], []

        cb_1 = corpus_bleu_score(list(v_refs), list(v_hyps), 1) if v_refs else 0.0
        cb_2 = corpus_bleu_score(list(v_refs), list(v_hyps), 2) if v_refs else 0.0
        cb_3 = corpus_bleu_score(list(v_refs), list(v_hyps), 3) if v_refs else 0.0
        cb_4 = corpus_bleu_score(list(v_refs), list(v_hyps), 4) if v_refs else 0.0

        summary["per_field"][field_name] = {
            "count": int(len(sub)),
            "valid_pairs": len(valid),
            # Corpus BLEU (primary — use these in papers)
            "bleu_1": round(cb_1, 4),
            "bleu_2": round(cb_2, 4),
            "bleu_3": round(cb_3, 4),
            "bleu_4": round(cb_4, 4),
            # Sentence BLEU mean/std (secondary — per-pair statistics)
            "sent_bleu_4_mean": round(float(sub["sent_bleu_4"].mean()), 4),
            "sent_bleu_4_std":  round(float(sub["sent_bleu_4"].std()),  4),
        }

    # Overall corpus BLEU across all fields
    valid_all = [(r, h) for r, h in zip(all_refs, all_hyps) if r and h]
    if valid_all:
        va_refs, va_hyps = zip(*valid_all)
    else:
        va_refs, va_hyps = [], []

    summary["overall_bleu_1"] = round(corpus_bleu_score(list(va_refs), list(va_hyps), 1), 4)
    summary["overall_bleu_2"] = round(corpus_bleu_score(list(va_refs), list(va_hyps), 2), 4)
    summary["overall_bleu_3"] = round(corpus_bleu_score(list(va_refs), list(va_hyps), 3), 4)
    summary["overall_bleu_4"] = round(corpus_bleu_score(list(va_refs), list(va_hyps), 4), 4)

    with open(SUMMARY_JSON, "w") as f:
        json.dump(summary, f, indent=2)

    print("=" * 60)
    print("BLEU Evaluation Complete (NLTK — Papineni et al. 2002)")
    print("=" * 60)
    print(f"Unique bugs evaluated : {summary['unique_bugs_evaluated']}")
    print(f"Total pairs scored    : {summary['pairs_scored']}")
    print(f"Valid non-empty pairs : {len(valid_all)}")
    print()
    print("Corpus BLEU (primary, per-field):")
    for field_name in FIELDS.keys():
        pf = summary["per_field"][field_name]
        print(f"  {field_name:25s}  B1={pf['bleu_1']:.4f}  B2={pf['bleu_2']:.4f}  "
              f"B3={pf['bleu_3']:.4f}  B4={pf['bleu_4']:.4f}")
    print()
    print(f"  {'Overall':25s}  B1={summary['overall_bleu_1']:.4f}  "
          f"B2={summary['overall_bleu_2']:.4f}  B3={summary['overall_bleu_3']:.4f}  "
          f"B4={summary['overall_bleu_4']:.4f}")
    print()
    print(f"Detailed CSV : {DETAIL_CSV}")
    print(f"Summary JSON : {SUMMARY_JSON}")


if __name__ == "__main__":
    main()
