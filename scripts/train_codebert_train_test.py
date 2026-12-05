#!/usr/bin/env python3
"""Train/test CodeBERT for LLM-human alignment prediction."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path("data/rq3_alignment_instances.csv"))
    parser.add_argument("--out", type=Path, default=Path("outputs/codebert_model"))
    parser.add_argument("--results", type=Path, default=Path("outputs/codebert_results"))
    parser.add_argument("--model-name", default="mrm8488/codebert-base-finetuned-detect-insecure-code")
    parser.add_argument("--model-revision", default="78b753c76bd0334482d9db595af64421c20da6df")
    parser.add_argument("--test-size", type=float, default=0.25)
    parser.add_argument("--validation-size", type=float, default=0.0)
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--max-length", type=int, default=256)
    parser.add_argument("--learning-rate", type=float, default=2e-5)
    parser.add_argument("--weight-decay", type=float, default=0.01)
    parser.add_argument("--fixed-threshold", type=float, default=0.5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--device", default="auto")
    args = parser.parse_args()

    here = Path(__file__).resolve().parent
    cmd = [
        sys.executable, str(here / "train_rq3_transformer.py"),
        "--data", str(args.data),
        "--out", str(args.out),
        "--results", str(args.results),
        "--model-name", args.model_name,
        "--model-revision", args.model_revision,
        "--test-size", str(args.test_size),
        "--validation-size", str(args.validation_size),
        "--epochs", str(args.epochs),
        "--batch-size", str(args.batch_size),
        "--max-length", str(args.max_length),
        "--learning-rate", str(args.learning_rate),
        "--weight-decay", str(args.weight_decay),
        "--fixed-threshold", str(args.fixed_threshold),
        "--seed", str(args.seed),
        "--device", args.device,
    ]
    print(" ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
