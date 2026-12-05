#!/usr/bin/env python3
"""Run LIME and SHAP explanations for the trained alignment model."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--predictions", type=Path, default=Path("outputs/codebert_results/model_predictions.csv"))
    parser.add_argument("--model-dir", type=Path, default=Path("outputs/codebert_model"))
    parser.add_argument("--out", type=Path, default=Path("outputs/explanations"))
    parser.add_argument("--methods", default="LIME,SHAP")
    parser.add_argument("--lime-samples", type=int, default=1000)
    parser.add_argument("--lime-features", type=int, default=0)
    parser.add_argument("--shap-max-evals", type=int, default=120)
    parser.add_argument("--split", default="all", choices=["train", "validation", "test", "all"])
    parser.add_argument("--device", default="auto")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--resume-lime", action="store_true")
    parser.add_argument("--num-shards", type=int, default=1)
    parser.add_argument("--shard-index", type=int, default=0)
    args = parser.parse_args()

    here = Path(__file__).resolve().parent
    cmd = [
        sys.executable, str(here / "explain_rq3_lime_shap.py"),
        "--predictions", str(args.predictions),
        "--model-dir", str(args.model_dir),
        "--out", str(args.out),
        "--methods", args.methods,
        "--lime-samples", str(args.lime_samples),
        "--lime-features", str(args.lime_features),
        "--shap-max-evals", str(args.shap_max_evals),
        "--split", args.split,
        "--device", args.device,
        "--batch-size", str(args.batch_size),
        "--num-shards", str(args.num_shards),
        "--shard-index", str(args.shard_index),
    ]
    if args.resume_lime:
        cmd.append("--resume-lime")
    print(" ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
