#!/usr/bin/env python3
"""Run both LLMs on RQ3 perturbed bug reports."""

from __future__ import annotations

import argparse
import json
import os
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path

import pandas as pd
import requests


PACKAGE_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROMPT = PACKAGE_ROOT / "data" / "annotation_prompt.md"

FIELD_BINARY_QUESTIONS = {
    "Source Code Available": (
        "Does the bug report include source code or code snippets? "
        "Answer Yes only when code is present in the report; otherwise answer No."
    ),
    "Steps to Reproduce Available": (
        "Does the bug report provide steps to reproduce the problem? "
        "Answer Yes only when reproducible steps are present in the report; otherwise answer No."
    ),
    "Input/Test Case Available": (
        "Does the bug report include an input, test case, command, dataset, configuration, or example needed to trigger or demonstrate the problem? "
        "Answer Yes only when such input or test evidence is present in the report; otherwise answer No."
    ),
    "Is Bug Concurrent": (
        "Is this a concurrency-related bug? "
        "Answer Yes only when the report explicitly indicates concurrency, parallel execution, race behavior, locking, deadlock, threads, processes, or simultaneous interactions; otherwise answer No."
    ),
}


def build_field_prompt(row: dict) -> str:
    question = FIELD_BINARY_QUESTIONS[row["field_label"]]
    return (
        "You are annotating a bug report for a software-engineering study. "
        "Use only the bug report content below and do not use external knowledge or assumptions.\n\n"
        f"Bug report:\n{row['perturbed_bug_report_text']}\n\n"
        f"Question: {question}\n\n"
        "Return exactly one word: Yes or No."
    )


def call_ollama(endpoint: str, model: str, prompt: str, temperature: float, timeout: int) -> str:
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": temperature},
    }
    response = requests.post(f"{endpoint.rstrip('/')}/api/generate", json=payload, timeout=timeout)
    response.raise_for_status()
    return response.json().get("response", "")


def write_records_atomic(records: list[dict], output: Path) -> None:
    tmp = output.with_name(f"{output.name}.tmp")
    pd.DataFrame(records).to_csv(tmp, index=False)
    os.replace(tmp, output)


def annotate_case(
    row: dict,
    prompt_template: str,
    binary_only: bool,
    endpoint: str,
    temperature: float,
    timeout: int,
    attempts: int,
    retry_sleep: float,
    available_models: set[str],
) -> dict:
    api_model = row["target_api_model"]
    if api_model not in available_models:
        annotation = f"ERROR: model {api_model} not available"
    else:
        prompt = build_field_prompt(row) if binary_only else prompt_template.format(bug_report_content=row["perturbed_bug_report_text"])
        annotation = ""
        for attempt in range(1, max(1, attempts) + 1):
            try:
                annotation = call_ollama(endpoint, api_model, prompt, temperature, timeout)
                break
            except Exception as exc:
                annotation = f"ERROR: {type(exc).__name__}: {exc}"
                if attempt < max(1, attempts):
                    time.sleep(retry_sleep)
    rec = dict(row)
    rec["perturbed_llm_annotation"] = annotation
    rec["phase2_timestamp"] = pd.Timestamp.now().isoformat()
    return rec


def main() -> None:
    parser = argparse.ArgumentParser(description="Run RQ3 phase-2 perturbed LLM annotations.")
    parser.add_argument("--cases", type=Path, default=Path("version2/RQ3/data/phase2_perturbation_cases.csv"))
    parser.add_argument("--prompt", type=Path, default=DEFAULT_PROMPT)
    parser.add_argument("--output", type=Path, default=Path("version2/RQ3/results/phase2_perturbed_annotations.csv"))
    parser.add_argument("--endpoint", default="http://localhost:11434")
    parser.add_argument("--temperature", type=float, default=0.1)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--attempts", type=int, default=2)
    parser.add_argument("--retry-sleep", type=float, default=2.0)
    parser.add_argument("--delay", type=float, default=0.3)
    parser.add_argument("--max-workers", type=int, default=4)
    parser.add_argument("--flush-every", type=int, default=1, help="Write the accumulated CSV after this many completed cases.")
    parser.add_argument("--full-annotation-prompt", action="store_true", help="Ask the original nine-question annotation prompt instead of the RQ3 binary field prompt.")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--retry-errors", action="store_true", help="When resuming, rerun cases whose previous output starts with ERROR:.")
    parser.add_argument("--quiet-submit", action="store_true", help="Suppress per-case submit/already-done logging.")
    args = parser.parse_args()

    tags_response = requests.get(f"{args.endpoint.rstrip('/')}/api/tags", timeout=5)
    tags_response.raise_for_status()
    available_models = {item.get("name") or item.get("model") for item in tags_response.json().get("models", [])}

    cases = pd.read_csv(args.cases)
    current_case_ids = set(cases["case_id"].astype(str).tolist())
    prompt_template = args.prompt.read_text()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    records = []
    completed = set()
    if args.resume and args.output.exists():
        old = pd.read_csv(args.output)
        old = old[old["case_id"].astype(str).isin(current_case_ids)].copy()
        if args.retry_errors and "perturbed_llm_annotation" in old:
            old_annotation = old["perturbed_llm_annotation"].fillna("").astype(str)
            error_mask = old_annotation.str.startswith("ERROR:") | (old_annotation.str.strip() == "")
            old = old[~error_mask].copy()
        records = old.to_dict("records")
        completed = set(old["case_id"].astype(str).tolist())

    pending = []
    for idx, row in cases.iterrows():
        case_id = str(row["case_id"])
        if case_id in completed:
            if not args.quiet_submit:
                print(f"[{idx + 1}/{len(cases)}] {case_id}: already done")
            continue
        pending.append((idx, row.to_dict()))

    print(f"Pending phase-2 cases: {len(pending)} / {len(cases)}; workers={args.max_workers}")
    completed_count = len(records)
    with ThreadPoolExecutor(max_workers=max(1, args.max_workers)) as executor:
        pending_iter = iter(pending)
        futures = {}

        def submit_next() -> bool:
            try:
                idx, row_dict = next(pending_iter)
            except StopIteration:
                return False
            if not args.quiet_submit:
                print(f"[submit {idx + 1}/{len(cases)}] {row_dict['case_id']}: {row_dict['target_api_model']}")
            fut = executor.submit(
                annotate_case,
                row_dict,
                prompt_template,
                not args.full_annotation_prompt,
                args.endpoint,
                args.temperature,
                args.timeout,
                args.attempts,
                args.retry_sleep,
                available_models,
            )
            futures[fut] = row_dict["case_id"]
            if args.delay:
                time.sleep(args.delay)
            return True

        for _ in range(min(max(1, args.max_workers), len(pending))):
            submit_next()

        finished_this_run = 0
        while futures:
            done, _ = wait(futures, return_when=FIRST_COMPLETED)
            for fut in done:
                case_id = futures.pop(fut)
                rec = fut.result()
                records.append(rec)
                completed_count += 1
                finished_this_run += 1
                if finished_this_run % max(1, args.flush_every) == 0:
                    write_records_atomic(records, args.output)
                if not args.quiet_submit:
                    print(f"[done {finished_this_run}/{len(pending)}] {case_id}")
                submit_next()

    write_records_atomic(records, args.output)
    print(f"Saved {len(records)} phase-2 annotations to {args.output}")


if __name__ == "__main__":
    main()
