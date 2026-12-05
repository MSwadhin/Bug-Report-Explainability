#!/usr/bin/env python3
"""Generate LIME and SHAP token attributions for RQ3."""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from lime.lime_text import LimeTextExplainer
from transformers import AutoModelForSequenceClassification, AutoTokenizer


STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were", "has", "have",
    "not", "but", "you", "can", "will", "bug", "report", "model", "field", "research", "question",
    "is", "an", "in", "on", "of", "to", "as", "by", "or", "if", "it", "be", "being", "been",
    "one", "how", "each", "all", "up", "new", "does", "did", "do", "while", "when", "then",
    "gpt", "oss", "nemotron", "super", "root", "cause", "input", "test", "case", "available",
    "concurrent", "steps", "reproduce", "reproduction", "factual", "evidence", "conceptual",
    "reasoning", "different", "similar",
    "summary", "description", "comment", "comments", "additional", "info", "https", "http", "org",
    "id", "ids", "created", "reporter", "status", "version", "release", "component", "product",
}


def choose_device(requested: str) -> torch.device:
    if requested != "auto":
        return torch.device(requested)
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def normalize_token(token: str) -> str:
    token = re.sub(r"^[^A-Za-z0-9_]+|[^A-Za-z0-9_]+$", "", str(token).lower())
    return token


def keep_token(token: str) -> bool:
    token = normalize_token(token)
    return len(token) > 1 and token not in STOPWORDS and not token.isdigit()


def report_tokens(text: str) -> set[str]:
    return {normalize_token(t) for t in re.findall(r"[A-Za-z0-9_]+", str(text)) if keep_token(t)}


class Predictor:
    def __init__(self, model_dir: Path, max_length: int, device: torch.device, batch_size: int):
        self.tokenizer = AutoTokenizer.from_pretrained(model_dir)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_dir).to(device)
        self.model.eval()
        self.max_length = max_length
        self.device = device
        self.batch_size = batch_size

    def __call__(self, texts) -> np.ndarray:
        if isinstance(texts, str):
            texts = [texts]
        texts = [str(t) for t in texts]
        probs = []
        with torch.no_grad():
            for i in range(0, len(texts), self.batch_size):
                batch_texts = texts[i : i + self.batch_size]
                encoded = self.tokenizer(
                    batch_texts,
                    truncation=True,
                    padding=True,
                    max_length=self.max_length,
                    return_tensors="pt",
                )
                encoded = {k: v.to(self.device) for k, v in encoded.items()}
                logits = self.model(**encoded).logits
                p = torch.softmax(logits, dim=-1).detach().cpu().numpy()
                probs.append(p)
        return np.vstack(probs)


def sort_for_class(sub: pd.DataFrame, alignment_group: str) -> pd.DataFrame:
    if alignment_group == "different":
        return sub.sort_values("predicted_probability_different", ascending=False)
    return sub.sort_values("predicted_probability_different", ascending=True)


def select_instances(
    df: pd.DataFrame,
    max_per_group: int,
    max_per_cell: int,
    max_per_question_class: int,
    split: str,
) -> pd.DataFrame:
    if split != "all" and "split" in df.columns:
        df = df[df["split"] == split].copy()
    if max_per_group <= 0 and max_per_cell <= 0 and max_per_question_class <= 0:
        return df.copy()
    parts = []
    if max_per_question_class > 0:
        group_cols = ["field_label", "alignment_group"]
        limit = max_per_question_class
    elif max_per_cell > 0:
        group_cols = ["alignment_group", "task_type"]
        limit = max_per_cell
    else:
        group_cols = ["alignment_group"]
        limit = max_per_group
    for keys, sub in df.groupby(group_cols):
        key_tuple = keys if isinstance(keys, tuple) else (keys,)
        group = key_tuple[group_cols.index("alignment_group")]
        sub = sort_for_class(sub, group)
        parts.append(sub.head(limit))
    return pd.concat(parts, ignore_index=True)


def local_feature_count(text: str) -> int:
    return len({normalize_token(t) for t in re.findall(r"[A-Za-z0-9_]+", str(text)) if keep_token(t)})


KEY_COLS = ["model", "bug_id", "field_label"]


def instance_key(row: pd.Series | dict) -> tuple[str, int, str]:
    return (str(row["model"]), int(row["bug_id"]), str(row["field_label"]))


def lime_scores(
    instances: pd.DataFrame,
    predictor: Predictor,
    num_features: int,
    num_samples: int,
    seed: int,
    bow: bool,
    checkpoint_path: Path | None = None,
    resume: bool = False,
) -> pd.DataFrame:
    explainer = LimeTextExplainer(class_names=["similar", "different"], bow=bow, random_state=seed)
    rows = []
    completed = set()
    if resume and checkpoint_path is not None and checkpoint_path.exists():
        previous = pd.read_csv(checkpoint_path)
        rows = previous.to_dict("records")
        completed = {instance_key(r) for r in rows}
        print(f"LIME resume: loaded {len(previous)} rows from {checkpoint_path}; completed instances={len(completed)}", flush=True)
    total = len(instances)
    for i, (_, row) in enumerate(instances.iterrows(), start=1):
        key = instance_key(row)
        if key in completed:
            print(f"LIME {i}/{total}: already done {row['field_label']} / {row['alignment_group']} / bug {row['bug_id']}", flush=True)
            continue
        print(f"LIME {i}/{total}: {row['field_label']} / {row['alignment_group']} / bug {row['bug_id']}", flush=True)
        allowed_tokens = report_tokens(row.get("bug_report_text", ""))
        local_num_features = local_feature_count(row["input_text"]) if num_features <= 0 else num_features
        exp = explainer.explain_instance(
            row["input_text"],
            predictor,
            labels=[1],
            num_features=local_num_features,
            num_samples=num_samples,
        )
        for token, weight in exp.as_list(label=1):
            norm = normalize_token(token)
            if not keep_token(norm) or norm not in allowed_tokens:
                continue
            rows.append(
                {
                    "method": "LIME",
                    "model": row["model"],
                    "bug_id": int(row["bug_id"]),
                    "rq": row["rq"],
                    "field_label": row["field_label"],
                    "task_type": row["task_type"],
                    "alignment_group": row["alignment_group"],
                    "token": norm,
                    "score_for_different": float(weight),
                    "abs_score": abs(float(weight)),
                    "n_eligible_report_tokens": len(allowed_tokens),
                    "lime_num_features_requested": int(local_num_features),
                    "lime_num_samples": int(num_samples),
                    "lime_bow": bool(bow),
                }
            )
        completed.add(key)
        if checkpoint_path is not None:
            pd.DataFrame(rows).to_csv(checkpoint_path, index=False)
    return pd.DataFrame(rows)


def shap_scores(instances: pd.DataFrame, predictor: Predictor, max_evals: int, batch_size: int, instance_batch_size: int) -> pd.DataFrame:
    import shap

    print(f"SHAP explaining {len(instances)} instances", flush=True)
    masker = shap.maskers.Text(predictor.tokenizer)
    explainer = shap.Explainer(predictor, masker, output_names=["similar", "different"])
    rows = []
    chunk_size = max(1, int(instance_batch_size))
    total = len(instances)
    for start in range(0, total, chunk_size):
        chunk = instances.iloc[start : start + chunk_size].copy()
        print(f"SHAP {start + 1}-{start + len(chunk)}/{total}", flush=True)
        texts = chunk["input_text"].astype(str).tolist()
        values = explainer(texts, max_evals=max_evals, batch_size=batch_size)
        for i, (_, row) in enumerate(chunk.iterrows()):
            allowed_tokens = report_tokens(row.get("bug_report_text", ""))
            data = values.data[i]
            vals = values.values[i]
            if vals.ndim == 2:
                vals = vals[:, 1]
            for token, score in zip(data, vals):
                norm = normalize_token(token)
                if not keep_token(norm) or norm not in allowed_tokens:
                    continue
                rows.append(
                    {
                        "method": "SHAP",
                        "model": row["model"],
                        "bug_id": int(row["bug_id"]),
                        "rq": row["rq"],
                        "field_label": row["field_label"],
                        "task_type": row["task_type"],
                        "alignment_group": row["alignment_group"],
                        "token": norm,
                        "score_for_different": float(score),
                        "abs_score": abs(float(score)),
                    }
                )
    return pd.DataFrame(rows)


def aggregate(scores: pd.DataFrame, method: str) -> pd.DataFrame:
    if scores.empty:
        return pd.DataFrame()
    grouped = (
        scores.groupby(["alignment_group", "token"], dropna=False)
        .agg(
            mean_score_for_different=("score_for_different", "mean"),
            mean_abs_score=("abs_score", "mean"),
            n=("token", "size"),
        )
        .reset_index()
    )
    grouped.insert(0, "method", method)
    return grouped.sort_values(["alignment_group", "mean_abs_score", "n"], ascending=[True, False, False])


def aggregate_by_question(scores: pd.DataFrame, method: str) -> pd.DataFrame:
    if scores.empty:
        return pd.DataFrame()
    grouped = (
        scores.groupby(["field_label", "alignment_group", "token"], dropna=False)
        .agg(
            mean_score_for_different=("score_for_different", "mean"),
            mean_abs_score=("abs_score", "mean"),
            n=("token", "size"),
        )
        .reset_index()
    )
    grouped.insert(0, "method", method)
    grouped["agreement_class"] = grouped["alignment_group"].map({"similar": "same", "different": "different"}).fillna(grouped["alignment_group"])
    return grouped.sort_values(
        ["field_label", "alignment_group", "mean_abs_score", "n"],
        ascending=[True, True, False, False],
    )


def write_summary(out_dir: Path, lime_df: pd.DataFrame, shap_df: pd.DataFrame, selected: pd.DataFrame) -> None:
    lines = [
        "# RQ3 Phase 1 Summary",
        "",
        f"Explained instances: {len(selected)}",
        "",
        "## Selected Instances",
        "",
        selected["alignment_group"].value_counts().to_frame("n").to_markdown(),
        "",
    ]
    for method, df in [("LIME", lime_df), ("SHAP", shap_df)]:
        lines.extend([f"## Top {method} Tokens", ""])
        if df.empty:
            lines.extend(["No scores generated.", ""])
            continue
        agg = aggregate(df, method)
        top = agg.groupby("alignment_group", group_keys=False).head(15)
        lines.extend([top.to_markdown(index=False), ""])
        lines.extend([f"## Top {method} Tokens by Question", ""])
        q_agg = aggregate_by_question(df, method)
        q_top = q_agg.groupby(["field_label", "alignment_group"], group_keys=False).head(8)
        lines.extend([q_top.to_markdown(index=False), ""])
    (out_dir / "phase1_summary.md").write_text("\n".join(lines) + "\n")


def write_lime_coverage(out_dir: Path, selected: pd.DataFrame, lime_df: pd.DataFrame) -> None:
    if lime_df.empty:
        pd.DataFrame().to_csv(out_dir / "lime_coverage.csv", index=False)
        return
    expected = selected[
        ["model", "bug_id", "field_label", "alignment_group", "bug_report_text", "input_text"]
    ].copy()
    expected["n_eligible_report_tokens"] = expected["bug_report_text"].map(lambda t: len(report_tokens(t)))
    expected["n_lime_input_features_requested"] = expected["input_text"].map(local_feature_count)
    observed = (
        lime_df.groupby(["model", "bug_id", "field_label"], dropna=False)
        .agg(n_lime_report_tokens_scored=("token", "nunique"))
        .reset_index()
    )
    coverage = expected.merge(observed, on=["model", "bug_id", "field_label"], how="left")
    coverage["n_lime_report_tokens_scored"] = coverage["n_lime_report_tokens_scored"].fillna(0).astype(int)
    coverage["lime_report_token_coverage"] = (
        coverage["n_lime_report_tokens_scored"] / coverage["n_eligible_report_tokens"].replace(0, pd.NA)
    ).fillna(0).round(4)
    coverage[
        [
            "model",
            "bug_id",
            "field_label",
            "alignment_group",
            "n_eligible_report_tokens",
            "n_lime_input_features_requested",
            "n_lime_report_tokens_scored",
            "lime_report_token_coverage",
        ]
    ].to_csv(out_dir / "lime_coverage.csv", index=False)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate RQ3 LIME and SHAP explanations.")
    parser.add_argument("--predictions", type=Path, default=Path("version2/RQ3/results_bert/model_predictions.csv"))
    parser.add_argument("--model-dir", type=Path, default=Path("version2/RQ3/models/bert_base"))
    parser.add_argument("--out", type=Path, default=Path("version2/RQ3/results_bert"))
    parser.add_argument("--max-length", type=int, default=512)
    parser.add_argument("--max-per-group", type=int, default=0, help="0 means disabled when a more specific cap is set.")
    parser.add_argument("--max-per-cell", type=int, default=0, help="Limit per alignment_group/task_type cell; 0 disables cell balancing.")
    parser.add_argument("--max-per-question-class", type=int, default=0, help="Limit per binary question and same/different class; 0 explains all rows.")
    parser.add_argument("--split", default="all", choices=["train", "validation", "test", "all"])
    parser.add_argument("--methods", default="LIME,SHAP", help="Comma-separated methods to run: LIME, SHAP, or both.")
    parser.add_argument("--lime-features", type=int, default=0, help="0 means request all local interpretable features for each instance.")
    parser.add_argument("--lime-samples", type=int, default=5000)
    parser.add_argument("--lime-position-features", action="store_true", help="Use position-sensitive LIME features instead of standard bag-of-words features.")
    parser.add_argument("--shap-max-evals", type=int, default=120)
    parser.add_argument("--shap-instance-batch-size", type=int, default=32)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--torch-threads", type=int, default=0, help="Set PyTorch CPU threads for this process; 0 keeps the library default.")
    parser.add_argument("--resume-lime", action="store_true")
    parser.add_argument("--num-shards", type=int, default=1)
    parser.add_argument("--shard-index", type=int, default=0)
    args = parser.parse_args()
    if args.torch_threads > 0:
        torch.set_num_threads(args.torch_threads)

    args.out.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(args.predictions)
    selected = select_instances(df, args.max_per_group, args.max_per_cell, args.max_per_question_class, args.split)
    if args.num_shards < 1:
        raise SystemExit("--num-shards must be >= 1")
    if args.shard_index < 0 or args.shard_index >= args.num_shards:
        raise SystemExit("--shard-index must satisfy 0 <= shard-index < num-shards")
    if args.num_shards > 1:
        selected = selected.reset_index(drop=True)
        selected = selected[selected.index % args.num_shards == args.shard_index].copy()
        selected.to_csv(args.out / f"explained_instances_shard{args.shard_index:02d}_of_{args.num_shards:02d}.csv", index=False)
    else:
        selected.to_csv(args.out / "explained_instances.csv", index=False)

    methods = {m.strip().upper() for m in str(args.methods).split(",") if m.strip()}
    predictor = Predictor(args.model_dir, args.max_length, choose_device(args.device), args.batch_size)
    lime_path = args.out / "lime_token_scores.csv"
    shap_path = args.out / "shap_token_scores.csv"

    if "LIME" in methods:
        if args.num_shards > 1:
            lime_path = args.out / f"lime_token_scores_shard{args.shard_index:02d}_of_{args.num_shards:02d}.csv"
        lime_df = lime_scores(
            selected,
            predictor,
            args.lime_features,
            args.lime_samples,
            args.seed,
            not args.lime_position_features,
            lime_path,
            args.resume_lime,
        )
        lime_df.to_csv(lime_path, index=False)
        if args.num_shards == 1:
            aggregate(lime_df, "LIME").to_csv(args.out / "important_words_lime.csv", index=False)
            aggregate_by_question(lime_df, "LIME").to_csv(args.out / "important_words_lime_by_question.csv", index=False)
            write_lime_coverage(args.out, selected, lime_df)
    elif lime_path.exists():
        lime_df = pd.read_csv(lime_path)
    else:
        lime_df = pd.DataFrame()

    if "SHAP" in methods:
        shap_df = shap_scores(selected, predictor, args.shap_max_evals, args.batch_size, args.shap_instance_batch_size)
        shap_df.to_csv(shap_path, index=False)
        aggregate(shap_df, "SHAP").to_csv(args.out / "important_words_shap.csv", index=False)
        aggregate_by_question(shap_df, "SHAP").to_csv(args.out / "important_words_shap_by_question.csv", index=False)
    elif shap_path.exists():
        shap_df = pd.read_csv(shap_path)
    else:
        shap_df = pd.DataFrame()

    config = {
        "explained_instances": int(len(selected)),
        "max_per_group": args.max_per_group,
        "max_per_cell": args.max_per_cell,
        "max_per_question_class": args.max_per_question_class,
        "split": args.split,
        "lime_samples": args.lime_samples,
        "lime_features": args.lime_features,
        "lime_bow": not args.lime_position_features,
        "methods": sorted(methods),
        "shap_max_evals": args.shap_max_evals,
        "shap_instance_batch_size": args.shap_instance_batch_size,
        "model_dir": str(args.model_dir),
        "predictions": str(args.predictions),
    }
    (args.out / "explanation_config.json").write_text(json.dumps(config, indent=2) + "\n")
    write_summary(args.out, lime_df, shap_df, selected)
    print(json.dumps(config, indent=2))


if __name__ == "__main__":
    main()
