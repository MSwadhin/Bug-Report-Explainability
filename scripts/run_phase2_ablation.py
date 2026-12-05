#!/usr/bin/env python3
"""Run the RQ3 explanation-word ablation pipeline end to end."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str]) -> None:
    print(" ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run RQ3 phase-2 ablation from LIME/SHAP explanations.")
    parser.add_argument("--rq3", type=Path, default=Path("version2/RQ3"))
    parser.add_argument("--results-dir", type=Path, default=Path("version2/RQ3/results_bert"))
    parser.add_argument("--tables-dir", type=Path, default=Path("version2/RQ3/tables_bert"))
    parser.add_argument("--figures-dir", type=Path, default=Path("version2/RQ3/figures_bert"))
    parser.add_argument("--methods", default="LIME,SHAP")
    parser.add_argument("--top-pcts", default="1,5,10,20")
    parser.add_argument("--primary-pct", type=float, default=5.0)
    parser.add_argument("--endpoint", default="http://localhost:11434")
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--attempts", type=int, default=2)
    parser.add_argument("--retry-sleep", type=float, default=2.0)
    parser.add_argument("--delay", type=float, default=0.0)
    parser.add_argument("--max-workers", type=int, default=6)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--retry-errors", action="store_true")
    parser.add_argument("--quiet-submit", action="store_true")
    parser.add_argument("--skip-llm", action="store_true", help="Build cases and analyze existing annotations without making Ollama requests.")
    args = parser.parse_args()

    here = Path(__file__).resolve().parent
    cases = args.rq3 / "data" / "phase2_ablation_cases_bert.csv"
    annotations = args.results_dir / "phase2_ablation_annotations.csv"

    run(
        [
            sys.executable,
            str(here / "build_phase2_perturbations.py"),
            "--instances",
            str(args.results_dir / "explained_instances.csv"),
            "--lime",
            str(args.results_dir / "lime_token_scores.csv"),
            "--shap",
            str(args.results_dir / "shap_token_scores.csv"),
            "--out",
            str(cases),
            "--methods",
            args.methods,
            "--top-pcts",
            args.top_pcts,
            "--primary-pct",
            str(args.primary_pct),
        ]
    )
    if not args.skip_llm:
        cmd = [
            sys.executable,
            str(here / "run_phase2_llm_perturbations.py"),
            "--cases",
            str(cases),
            "--output",
            str(annotations),
            "--endpoint",
            args.endpoint,
            "--timeout",
            str(args.timeout),
            "--attempts",
            str(args.attempts),
            "--retry-sleep",
            str(args.retry_sleep),
            "--delay",
            str(args.delay),
            "--max-workers",
            str(args.max_workers),
        ]
        if args.resume:
            cmd.append("--resume")
        if args.retry_errors:
            cmd.append("--retry-errors")
        if args.quiet_submit:
            cmd.append("--quiet-submit")
        run(cmd)
    run(
        [
            sys.executable,
            str(here / "analyze_phase2_results.py"),
            "--annotations",
            str(annotations),
            "--out-dir",
            str(args.results_dir),
        ]
    )
    run(
        [
            sys.executable,
            str(here / "generate_rq3_tables.py"),
            "--results-dir",
            str(args.results_dir),
            "--tables-dir",
            str(args.tables_dir),
        ]
    )
    run(
        [
            sys.executable,
            str(here / "generate_phase2_figures.py"),
            "--detail",
            str(args.results_dir / "phase2_results_detailed.csv"),
            "--out-dir",
            str(args.figures_dir),
        ]
    )
    run(
        [
            sys.executable,
            str(here / "generate_ablation_examples.py"),
            "--detail",
            str(args.results_dir / "phase2_results_detailed.csv"),
            "--tables-dir",
            str(args.tables_dir),
            "--results-dir",
            str(args.results_dir),
        ]
    )


if __name__ == "__main__":
    main()
