#!/usr/bin/env python3
"""Run explanation-guided perturbation and ablation."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rq3-dir", type=Path, default=Path("."))
    parser.add_argument("--results-dir", type=Path, default=Path("outputs/explanations"))
    parser.add_argument("--tables-dir", type=Path, default=Path("outputs/ablation_tables"))
    parser.add_argument("--figures-dir", type=Path, default=Path("outputs/ablation_figures"))
    parser.add_argument("--methods", default="LIME,SHAP")
    parser.add_argument("--top-pcts", default="1,5,10,20")
    parser.add_argument("--primary-pct", type=float, default=5.0)
    parser.add_argument("--endpoint", default="http://localhost:11434")
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--attempts", type=int, default=2)
    parser.add_argument("--max-workers", type=int, default=6)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--retry-errors", action="store_true")
    parser.add_argument("--skip-llm", action="store_true")
    args = parser.parse_args()

    here = Path(__file__).resolve().parent
    cmd = [
        sys.executable, str(here / "run_phase2_ablation.py"),
        "--rq3", str(args.rq3_dir),
        "--results-dir", str(args.results_dir),
        "--tables-dir", str(args.tables_dir),
        "--figures-dir", str(args.figures_dir),
        "--methods", args.methods,
        "--top-pcts", args.top_pcts,
        "--primary-pct", str(args.primary_pct),
        "--endpoint", args.endpoint,
        "--timeout", str(args.timeout),
        "--attempts", str(args.attempts),
        "--max-workers", str(args.max_workers),
    ]
    if args.resume:
        cmd.append("--resume")
    if args.retry_errors:
        cmd.append("--retry-errors")
    if args.skip_llm:
        cmd.append("--skip-llm")
    print(" ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
