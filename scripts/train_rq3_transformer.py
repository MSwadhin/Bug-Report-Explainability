#!/usr/bin/env python3
"""Fine-tune a configurable transformer for RQ3 divergence prediction."""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import accuracy_score, classification_report, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from torch.utils.data import DataLoader, Dataset
from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup


VALID_BINARY_ANSWERS = {"yes", "no"}


class TextDataset(Dataset):
    def __init__(self, texts: list[str], labels: list[int], tokenizer, max_length: int):
        self.texts = texts
        self.labels = labels
        self.tokenizer = tokenizer
        self.max_length = max_length

    def __len__(self) -> int:
        return len(self.texts)

    def __getitem__(self, idx: int) -> dict:
        encoded = self.tokenizer(
            self.texts[idx],
            truncation=True,
            padding="max_length",
            max_length=self.max_length,
            return_tensors="pt",
        )
        item = {k: v.squeeze(0) for k, v in encoded.items()}
        item["labels"] = torch.tensor(self.labels[idx], dtype=torch.long)
        return item


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def choose_device(requested: str) -> torch.device:
    if requested != "auto":
        return torch.device(requested)
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def evaluate(model, loader, device: torch.device) -> tuple[np.ndarray, np.ndarray, float]:
    model.eval()
    labels = []
    probs = []
    losses = []
    with torch.no_grad():
        for batch in loader:
            batch = {k: v.to(device) for k, v in batch.items()}
            out = model(**batch)
            losses.append(float(out.loss.detach().cpu()))
            p = torch.softmax(out.logits, dim=-1)[:, 1].detach().cpu().numpy()
            p = np.nan_to_num(p, nan=0.5, posinf=1.0, neginf=0.0)
            probs.extend(p.tolist())
            labels.extend(batch["labels"].detach().cpu().numpy().tolist())
    return np.array(labels), np.array(probs), float(np.mean(losses)) if losses else 0.0


def best_threshold(labels: np.ndarray, probs: np.ndarray) -> tuple[float, float]:
    best_t = 0.5
    best_f1 = -1.0
    for threshold in np.linspace(0.05, 0.95, 91):
        preds = (probs >= threshold).astype(int)
        score = f1_score(labels, preds, zero_division=0)
        if score > best_f1:
            best_f1 = score
            best_t = float(threshold)
    return best_t, float(best_f1)


def stratification_labels(df: pd.DataFrame) -> pd.Series:
    """Prefer question-by-class stratification when each stratum is large enough."""
    composite = df["field_label"].astype(str) + "::" + df["different"].astype(str)
    if composite.value_counts().min() >= 2:
        return composite
    return df["different"]


def normalized_answer(series: pd.Series) -> pd.Series:
    return series.astype(str).str.strip().str.lower()


def keep_binary_rows(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    before = len(df)
    mask = df["different"].isin([0, 1])
    for column in ["human_text", "llm_text"]:
        if column in df.columns:
            mask &= normalized_answer(df[column]).isin(VALID_BINARY_ANSWERS)
    filtered = df[mask].copy().reset_index(drop=True)
    return filtered, {
        "rows_before_binary_filter": int(before),
        "rows_after_binary_filter": int(len(filtered)),
        "rows_removed_by_binary_filter": int(before - len(filtered)),
    }


def split_by_bug_id(df: pd.DataFrame, test_size: float, seed: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    if "bug_id" not in df.columns:
        raise ValueError("Grouped splitting requires a bug_id column.")
    if not 0 < test_size < 1:
        raise ValueError("--test-size and --validation-size must be between 0 and 1 when splitting.")

    y = stratification_labels(df)
    groups = df["bug_id"].astype(str)
    n_splits = max(2, int(round(1 / test_size)))
    splitter = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)

    best_split = None
    best_score = None
    for train_idx, test_idx in splitter.split(df, y, groups):
        observed_size = len(test_idx) / len(df)
        size_penalty = abs(observed_size - test_size)
        train_labels = y.iloc[train_idx].value_counts(normalize=True)
        test_labels = y.iloc[test_idx].value_counts(normalize=True)
        all_labels = train_labels.index.union(test_labels.index)
        balance_penalty = sum(abs(train_labels.get(label, 0.0) - test_labels.get(label, 0.0)) for label in all_labels)
        score = size_penalty + balance_penalty
        if best_score is None or score < best_score:
            best_score = score
            best_split = (train_idx, test_idx)

    if best_split is None:
        raise RuntimeError("Could not create a grouped train/test split.")
    train_idx, test_idx = best_split
    return df.iloc[train_idx].copy().reset_index(drop=True), df.iloc[test_idx].copy().reset_index(drop=True)


def assert_group_disjoint(*frames: pd.DataFrame) -> None:
    seen: dict[str, set[str]] = {}
    for i, frame in enumerate(frames):
        groups = set(frame["bug_id"].astype(str))
        for name, previous in seen.items():
            overlap = groups & previous
            if overlap:
                sample = ", ".join(sorted(overlap)[:5])
                raise ValueError(f"bug_id leakage between split_{name} and split_{i}: {sample}")
        seen[str(i)] = groups


def split_summary(train_df: pd.DataFrame, val_df: pd.DataFrame, test_df: pd.DataFrame) -> dict:
    frames = {"train": train_df, "validation": val_df, "test": test_df}
    return {
        split: {
            "rows": int(len(frame)),
            "unique_bug_ids": int(frame["bug_id"].nunique()) if "bug_id" in frame.columns else None,
            "alignment_counts": {str(k): int(v) for k, v in frame["different"].value_counts().sort_index().items()},
            "field_counts": {str(k): int(v) for k, v in frame["field_label"].value_counts().sort_index().items()},
        }
        for split, frame in frames.items()
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Train RQ3 transformer classifier.")
    parser.add_argument("--data", type=Path, default=Path("version2/RQ3/data/rq3_alignment_instances.csv"))
    parser.add_argument("--out", type=Path, default=Path("version2/RQ3/models/bert_base"))
    parser.add_argument("--results", type=Path, default=Path("version2/RQ3/results_bert"))
    parser.add_argument("--model-name", default="mrm8488/codebert-base-finetuned-detect-insecure-code")
    parser.add_argument("--model-revision", default="78b753c76bd0334482d9db595af64421c20da6df")
    parser.add_argument("--max-length", type=int, default=256)
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--learning-rate", type=float, default=2e-5)
    parser.add_argument("--weight-decay", type=float, default=0.01)
    parser.add_argument("--test-size", type=float, default=0.25)
    parser.add_argument("--validation-size", type=float, default=0.0)
    parser.add_argument("--fixed-threshold", type=float, default=0.5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--freeze-encoder", action="store_true")
    parser.add_argument("--ignore-mismatched-sizes", action="store_true")
    args = parser.parse_args()

    set_seed(args.seed)
    args.out.mkdir(parents=True, exist_ok=True)
    args.results.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(args.data)
    df, binary_filter_summary = keep_binary_rows(df)
    train_full_df, test_df = split_by_bug_id(df, args.test_size, args.seed)
    if args.validation_size > 0:
        train_df, val_df = split_by_bug_id(train_full_df, args.validation_size, args.seed)
    else:
        train_df = train_full_df.copy()
        val_df = train_full_df.iloc[0:0].copy()
    assert_group_disjoint(train_df, val_df, test_df)

    tokenizer = AutoTokenizer.from_pretrained(args.model_name, revision=args.model_revision)
    model = AutoModelForSequenceClassification.from_pretrained(
        args.model_name,
        revision=args.model_revision,
        num_labels=2,
        ignore_mismatched_sizes=args.ignore_mismatched_sizes,
    )
    model = model.float()
    if args.freeze_encoder:
        for name, param in model.named_parameters():
            if not name.startswith("classifier") and "pooler" not in name:
                param.requires_grad = False
    device = choose_device(args.device)
    model.to(device)

    train_ds = TextDataset(train_df["input_text"].tolist(), train_df["different"].astype(int).tolist(), tokenizer, args.max_length)
    test_ds = TextDataset(test_df["input_text"].tolist(), test_df["different"].astype(int).tolist(), tokenizer, args.max_length)
    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True)
    val_loader = None
    if len(val_df):
        val_ds = TextDataset(val_df["input_text"].tolist(), val_df["different"].astype(int).tolist(), tokenizer, args.max_length)
        val_loader = DataLoader(val_ds, batch_size=args.batch_size)
    test_loader = DataLoader(test_ds, batch_size=args.batch_size)

    optimizer = torch.optim.AdamW((p for p in model.parameters() if p.requires_grad), lr=args.learning_rate, weight_decay=args.weight_decay)
    steps = len(train_loader) * args.epochs
    scheduler = get_linear_schedule_with_warmup(optimizer, num_warmup_steps=max(1, int(steps * 0.1)), num_training_steps=steps)

    counts = train_df["different"].value_counts().to_dict()
    class_weights = torch.tensor(
        [
            len(train_df) / (2 * max(counts.get(0, 1), 1)),
            len(train_df) / (2 * max(counts.get(1, 1), 1)),
        ],
        dtype=torch.float,
        device=device,
    )
    criterion = torch.nn.CrossEntropyLoss(weight=class_weights)

    history = []
    for epoch in range(args.epochs):
        model.train()
        total_loss = 0.0
        for batch in train_loader:
            batch = {k: v.to(device) for k, v in batch.items()}
            labels_batch = batch.pop("labels")
            optimizer.zero_grad()
            out = model(**batch)
            if class_weights.dtype != out.logits.dtype:
                criterion = torch.nn.CrossEntropyLoss(weight=class_weights.to(dtype=out.logits.dtype))
            loss = criterion(out.logits, labels_batch)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            scheduler.step()
            total_loss += float(loss.detach().cpu())
        if val_loader is not None:
            labels, probs, eval_loss = evaluate(model, val_loader, device)
            threshold, val_f1 = best_threshold(labels, probs)
            preds = (probs >= threshold).astype(int)
            val_accuracy = accuracy_score(labels, preds)
        else:
            eval_loss = 0.0
            threshold = float(args.fixed_threshold)
            val_f1 = None
            val_accuracy = None
        history.append(
            {
                "epoch": epoch + 1,
                "train_loss": total_loss / max(len(train_loader), 1),
                "validation_loss": eval_loss,
                "validation_threshold": threshold,
                "validation_accuracy": val_accuracy,
                "validation_f1": val_f1,
            }
        )
        print(history[-1])

    if val_loader is not None:
        val_labels, val_probs, _ = evaluate(model, val_loader, device)
        threshold, validation_f1_at_threshold = best_threshold(val_labels, val_probs)
    else:
        val_labels = np.array([])
        val_probs = np.array([])
        threshold = float(args.fixed_threshold)
        validation_f1_at_threshold = None
    labels, probs, _ = evaluate(model, test_loader, device)
    preds = (probs >= threshold).astype(int)
    metrics = {
        "model_name": args.model_name,
        "model_revision": args.model_revision,
        "device": str(device),
        "n_train": int(len(train_df)),
        "n_validation": int(len(val_df)),
        "n_test": int(len(test_df)),
        "positive_class": "different",
        "decision_threshold": round(float(threshold), 4),
        "threshold_selection": "validation_f1_maximization" if val_loader is not None else "fixed_threshold_no_validation_split",
        "split_protocol": "stratified_group_split_by_bug_id",
        "binary_filter": binary_filter_summary,
        "split_summary": split_summary(train_df, val_df, test_df),
        "validation_f1_at_threshold": round(float(validation_f1_at_threshold), 4) if validation_f1_at_threshold is not None else None,
        "accuracy": round(float(accuracy_score(labels, preds)), 4),
        "precision": round(float(precision_score(labels, preds, zero_division=0)), 4),
        "recall": round(float(recall_score(labels, preds, zero_division=0)), 4),
        "f1": round(float(f1_score(labels, preds, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(labels, probs)), 4) if len(set(labels.tolist())) > 1 else None,
        "freeze_encoder": args.freeze_encoder,
        "history": history,
        "classification_report": classification_report(labels, preds, target_names=["similar", "different"], zero_division=0, output_dict=True),
    }

    pred_df = test_df.copy()
    pred_df["split"] = "test"
    pred_df["predicted_probability_different"] = probs
    pred_df["predicted_different"] = preds
    val_pred_df = val_df.copy()
    if len(val_pred_df):
        val_pred_df["split"] = "validation"
        val_pred_df["predicted_probability_different"] = val_probs
        val_pred_df["predicted_different"] = (val_probs >= threshold).astype(int)
    else:
        val_pred_df["split"] = []
        val_pred_df["predicted_probability_different"] = []
        val_pred_df["predicted_different"] = []
    train_labels, train_probs, _ = evaluate(model, DataLoader(train_ds, batch_size=args.batch_size), device)
    train_pred_df = train_df.copy()
    train_pred_df["split"] = "train"
    train_pred_df["predicted_probability_different"] = train_probs
    train_pred_df["predicted_different"] = (train_probs >= threshold).astype(int)
    pd.concat([train_pred_df, val_pred_df, pred_df], ignore_index=True).to_csv(args.results / "model_predictions.csv", index=False)

    model.save_pretrained(args.out)
    tokenizer.save_pretrained(args.out)
    (args.out / "training_config.json").write_text(json.dumps(vars(args), indent=2, default=str) + "\n")
    (args.results / "model_metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
