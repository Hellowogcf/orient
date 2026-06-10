#!/usr/bin/env python3
"""Validate every OrientState in the example trajectory against the schema.

Usage:
    python scripts/validate_example.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "schemas" / "orient_state_schema.json"
EXAMPLE_PATH = ROOT / "examples" / "trajectory_sample.jsonl"


def main():
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)

    checked = 0
    errors = 0
    with EXAMPLE_PATH.open(encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            state = row.get("orient_after")
            if state is None:
                continue
            checked += 1
            for err in validator.iter_errors(state):
                errors += 1
                print(f"line {lineno}: {err.message}", file=sys.stderr)

    if errors:
        print(f"FAILED: {errors} schema violation(s) across {checked} state(s).")
        sys.exit(1)
    print(f"OK: {checked} OrientState object(s) valid against schema.")


if __name__ == "__main__":
    main()
