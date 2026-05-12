#!/usr/bin/env python3
"""
Normalize boolean-like human annotation values in Dataset/bug_dataset_json/*.json.

Rules:
- yes/true/1 -> 1
- no/false/0 -> 0
- prefix forms like "Yes, ..." / "No, ..." are also normalized
- Original value is preserved in <field>_original when a conversion is made

Target fields:
- source_code_available
- steps_to_reproduce_available
- is_bug_concurrent
"""

import json
from pathlib import Path

DATASET_DIR = Path("Dataset/bug_dataset_json")
TARGET_FIELDS = [
    "source_code_available",
    "steps_to_reproduce_available",
    "is_bug_concurrent",
]


def normalize_bool_like(value):
    if value is None:
        return None

    text = str(value).strip().lower()

    if text in {"1", "true", "yes", "y"}:
        return 1
    if text in {"0", "false", "no", "n"}:
        return 0

    if text.startswith("yes") or text.startswith("true"):
        return 1
    if text.startswith("no") or text.startswith("false"):
        return 0

    return None


def main():
    if not DATASET_DIR.exists():
        raise FileNotFoundError(f"Missing dataset dir: {DATASET_DIR}")

    json_files = sorted(DATASET_DIR.glob("*.json"))

    files_updated = 0
    values_changed = 0
    untouched_values = 0

    for jf in json_files:
        with open(jf, "r") as f:
            data = json.load(f)

        changed_this_file = False

        for ann in data.get("human_annotations", []):
            for field in TARGET_FIELDS:
                if field not in ann:
                    continue

                old_val = ann[field]
                normalized = normalize_bool_like(old_val)

                if normalized is None:
                    untouched_values += 1
                    continue

                current_val = ann[field]
                already_normalized_int = (
                    isinstance(current_val, int)
                    and not isinstance(current_val, bool)
                    and current_val in (0, 1)
                )

                # Preserve original before replacing.
                backup_key = f"{field}_original"
                if backup_key not in ann:
                    ann[backup_key] = old_val

                if not already_normalized_int:
                    ann[field] = normalized
                    values_changed += 1
                    changed_this_file = True

        if changed_this_file:
            with open(jf, "w") as f:
                json.dump(data, f, indent=2)
            files_updated += 1

    print("Normalization complete")
    print(f"JSON files scanned: {len(json_files)}")
    print(f"JSON files updated: {files_updated}")
    print(f"Values normalized: {values_changed}")
    print(f"Unparseable values left untouched: {untouched_values}")


if __name__ == "__main__":
    main()
