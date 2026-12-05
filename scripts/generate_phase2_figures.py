#!/usr/bin/env python3
"""Generate RQ3 phase-2 perturbation figures."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def savefig(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(path, dpi=300, bbox_inches="tight")
    plt.close()


def line_by_pct(detail: pd.DataFrame, out_dir: Path) -> None:
    if "requested_top_pct" not in detail.columns:
        return
    grouped = (
        detail.groupby(["target_model", "alignment_group", "requested_top_pct"], dropna=False)["answer_changed"]
        .mean()
        .reset_index(name="answer_change_rate")
    )
    plt.figure(figsize=(7.2, 4.2))
    for (model, group), sub in grouped.groupby(["target_model", "alignment_group"]):
        sub = sub.sort_values("requested_top_pct")
        plt.plot(sub["requested_top_pct"], sub["answer_change_rate"], marker="o", linewidth=2, label=f"{model}, {group}")
    plt.xlabel("Local top percentage of words removed")
    plt.ylabel("Answer-change rate")
    plt.ylim(0, max(0.05, min(1.0, grouped["answer_change_rate"].max() + 0.1)))
    plt.grid(axis="y", alpha=0.25)
    plt.legend(frameon=False, fontsize=8)
    savefig(out_dir / "rq3_phase2_change_rate_by_pct.png")


def bar_by_field(detail: pd.DataFrame, out_dir: Path) -> None:
    grouped = (
        detail.groupby(["target_model", "field_label"], dropna=False)["answer_changed"]
        .mean()
        .reset_index(name="answer_change_rate")
    )
    fields = grouped["field_label"].drop_duplicates().tolist()
    models = grouped["target_model"].drop_duplicates().tolist()
    x = range(len(fields))
    width = 0.8 / max(len(models), 1)
    plt.figure(figsize=(7.6, 4.4))
    for i, model in enumerate(models):
        vals = []
        sub = grouped[grouped["target_model"] == model].set_index("field_label")
        for field in fields:
            vals.append(float(sub.loc[field, "answer_change_rate"]) if field in sub.index else 0.0)
        offsets = [v - 0.4 + width / 2 + i * width for v in x]
        plt.bar(offsets, vals, width=width, label=model)
    plt.xticks(list(x), fields, rotation=18, ha="right")
    plt.ylabel("Answer-change rate")
    plt.ylim(0, max(0.05, min(1.0, grouped["answer_change_rate"].max() + 0.1)))
    plt.grid(axis="y", alpha=0.25)
    plt.legend(frameon=False, fontsize=8)
    savefig(out_dir / "rq3_phase2_change_rate_by_field.png")


def heatmap_by_pct_field(detail: pd.DataFrame, out_dir: Path) -> None:
    if "requested_top_pct" not in detail.columns:
        return
    grouped = (
        detail.groupby(["field_label", "requested_top_pct"], dropna=False)["answer_changed"]
        .mean()
        .reset_index(name="answer_change_rate")
    )
    pivot = grouped.pivot(index="field_label", columns="requested_top_pct", values="answer_change_rate").fillna(0.0)
    plt.figure(figsize=(6.4, 3.6))
    plt.imshow(pivot.values, aspect="auto", cmap="YlOrRd", vmin=0, vmax=max(0.01, min(1.0, pivot.values.max())))
    plt.colorbar(label="Answer-change rate")
    plt.yticks(range(len(pivot.index)), pivot.index)
    plt.xticks(range(len(pivot.columns)), pivot.columns)
    plt.xlabel("Local top percentage of words removed")
    plt.ylabel("Binary field")
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            plt.text(j, i, f"{pivot.values[i, j]:.2f}", ha="center", va="center", fontsize=8)
    savefig(out_dir / "rq3_phase2_change_rate_heatmap_pct_field.png")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate RQ3 phase-2 figures.")
    parser.add_argument("--detail", type=Path, default=Path("version2/RQ3/results/phase2_results_detailed.csv"))
    parser.add_argument("--out-dir", type=Path, default=Path("version2/RQ3/figures"))
    args = parser.parse_args()

    detail = pd.read_csv(args.detail)
    detail = detail[detail["task_type"] == "binary"].copy()
    if detail.empty:
        raise SystemExit("No binary phase-2 rows found.")
    if "requested_top_pct" not in detail.columns or "perturbation_scope" not in detail.columns:
        raise SystemExit(
            "Phase-2 detailed results are from the superseded fixed-k run. "
            "Rerun the local percentage-sweep annotations and analyze_phase2_results.py before generating figures."
        )
    detail["answer_changed"] = detail["answer_changed"].astype(bool)
    line_by_pct(detail, args.out_dir)
    bar_by_field(detail, args.out_dir)
    heatmap_by_pct_field(detail, args.out_dir)


if __name__ == "__main__":
    main()
