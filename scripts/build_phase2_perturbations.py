#!/usr/bin/env python3
"""Build local phase-2 perturbation cases from RQ3 LIME/SHAP attributions."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd


TARGET_MODELS = {
    "GPT-OSS-120b": "gpt-oss:120b-cloud",
    "Nemotron-3-Super": "nemotron-3-super:cloud",
}


def remove_tokens(text: str, tokens: list[str]) -> str:
    out = str(text)
    for token in sorted(set(tokens), key=len, reverse=True):
        if not token:
            continue
        pattern = re.compile(rf"\b{re.escape(token)}\b", flags=re.IGNORECASE)
        out = pattern.sub(" ", out)
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()


def report_tokens(text: str) -> set[str]:
    return {
        t.lower()
        for t in re.findall(r"[A-Za-z0-9_]+", str(text))
        if len(t) > 1 and not t.isdigit()
    }


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(text).lower()).strip("_")


def build_score_index(scores: pd.DataFrame) -> dict[tuple[str, str, int, str], pd.DataFrame]:
    scores = scores.copy()
    scores["method_key"] = scores["method"].astype(str).str.lower()
    scores["bug_id_key"] = scores["bug_id"].astype(int)
    index = {}
    for key, sub in scores.groupby(["method_key", "model", "bug_id_key", "field_label"], sort=False):
        ranked = sub.sort_values("abs_score", ascending=False)
        ranked = ranked.drop_duplicates("token", keep="first").reset_index(drop=True)
        ranked["local_rank"] = range(1, len(ranked) + 1)
        index[key] = ranked
    return index


def select_ranked_tokens(score_index: dict[tuple[str, str, int, str], pd.DataFrame], row: pd.Series, method: str) -> pd.DataFrame:
    sub = score_index.get((method.lower(), row["model"], int(row["bug_id"]), row["field_label"]))
    if sub is None:
        return pd.DataFrame()
    if sub.empty:
        return sub
    return sub


def main() -> None:
    parser = argparse.ArgumentParser(description="Build RQ3 phase-2 perturbation cases.")
    parser.add_argument("--instances", type=Path, default=Path("version2/RQ3/results/explained_instances.csv"))
    parser.add_argument("--lime", type=Path, default=Path("version2/RQ3/results/lime_token_scores.csv"))
    parser.add_argument("--shap", type=Path, default=Path("version2/RQ3/results/shap_token_scores.csv"))
    parser.add_argument("--out", type=Path, default=Path("version2/RQ3/data/phase2_perturbation_cases.csv"))
    parser.add_argument("--methods", default="LIME,SHAP", help="Comma-separated attribution methods to perturb.")
    parser.add_argument("--top-pcts", default="1,5,10,20", help="Comma-separated local top percentage values to perturb.")
    parser.add_argument("--primary-pct", type=float, default=5.0)
    parser.add_argument("--include-cross-model-targets", action="store_true", help="Also rerun the other LLM for each local explanation case.")
    args = parser.parse_args()

    instances = pd.read_csv(args.instances)
    scores = pd.concat([pd.read_csv(args.lime), pd.read_csv(args.shap)], ignore_index=True)
    score_index = build_score_index(scores)
    methods = [m.strip().upper() for m in str(args.methods).split(",") if m.strip()]
    top_pcts = sorted({float(p.strip()) for p in str(args.top_pcts).split(",") if p.strip()})
    rows = []
    for idx, row in instances.reset_index(drop=True).iterrows():
        original_text = str(row["bug_report_text"])
        n_eligible_tokens = len(report_tokens(original_text))
        target_models = TARGET_MODELS if args.include_cross_model_targets else {row["model"]: TARGET_MODELS[row["model"]]}
        for method in methods:
            ranked = select_ranked_tokens(score_index, row, method)
            if ranked.empty:
                continue
            for top_pct in top_pcts:
                requested_top_k = max(1, int(round(n_eligible_tokens * top_pct / 100.0)))
                local_tokens = ranked.head(requested_top_k)
                tokens = local_tokens["token"].dropna().astype(str).tolist()
                if not tokens:
                    continue
                perturbed_text = remove_tokens(original_text, tokens)
                for target_model, api_model in target_models.items():
                    rows.append(
                        {
                            "case_id": f"p2_{idx:03d}_{slug(method)}_p{str(top_pct).replace('.', '_')}_{slug(target_model)}",
                            "source_case_index": idx,
                            "source_model": row["model"],
                            "target_model": target_model,
                            "target_api_model": api_model,
                            "bug_id": int(row["bug_id"]),
                            "rq": row["rq"],
                            "field": row["field"],
                            "field_label": row["field_label"],
                            "task_type": row["task_type"],
                            "alignment_group": row["alignment_group"],
                            "human_text": row["human_text"],
                            "original_llm_text": row["llm_text"],
                            "original_similarity_score": row["similarity_score"],
                            "tokens_removed": ", ".join(tokens),
                            "token_ranks_removed": ", ".join(local_tokens["local_rank"].astype(str).tolist()),
                            "token_scores_removed": ", ".join(local_tokens["score_for_different"].round(6).astype(str).tolist()),
                            "n_eligible_tokens": n_eligible_tokens,
                            "n_ranked_tokens_available": int(len(ranked)),
                            "n_tokens_removed": len(tokens),
                            "requested_top_k": requested_top_k,
                            "requested_top_pct": top_pct,
                            "is_primary_pct": abs(top_pct - args.primary_pct) < 1e-9,
                            "ranked_tokens_capped": len(tokens) < requested_top_k,
                            "perturbation_method": method,
                            "perturbation_scope": "local_annotation_instance_percentage",
                            "bug_report_text": original_text,
                            "perturbed_bug_report_text": perturbed_text,
                        }
                    )

    out = pd.DataFrame(rows)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.out, index=False)
    config = {
        "methods": methods,
        "top_pct_values": top_pcts,
        "primary_pct": args.primary_pct,
        "perturbation_scope": "local_annotation_instance_percentage",
        "include_cross_model_targets": args.include_cross_model_targets,
        "source_instances": int(len(instances)),
        "phase2_cases": int(len(out)),
        "target_models": TARGET_MODELS,
    }
    args.out.with_suffix(".json").write_text(json.dumps(config, indent=2) + "\n")
    print(json.dumps(config, indent=2))


if __name__ == "__main__":
    main()
