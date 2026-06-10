#!/usr/bin/env python3
"""Lightweight metrics for OrientState trajectories.

Reads a JSONL trajectory log and reports, per condition:
success rate, average steps, calibration (ECE, Brier), and repeated-error rate.

Usage:
    python scripts/eval_orient_metrics.py examples/trajectory_sample.jsonl
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict


def load_rows(path):
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def confidence(row):
    after = row.get("orient_after") or {}
    conf = after.get("confidence") or {}
    return conf.get("path")


def success(row):
    return 1.0 if row.get("final_success") else 0.0


def final_rows_per_condition(rows):
    """For each (condition, task_id), keep the row with the highest step_id."""
    by_task = defaultdict(list)
    for row in rows:
        by_task[(row.get("condition"), row.get("task_id"))].append(row)
    finals = []
    for task_rows in by_task.values():
        finals.append(max(task_rows, key=lambda r: int(r.get("step_id", 0))))
    return finals


def brier(rows):
    usable = [r for r in rows if confidence(r) is not None]
    if not usable:
        return None
    return sum((float(confidence(r)) - success(r)) ** 2 for r in usable) / len(usable)


def ece(rows, bins=10):
    usable = [r for r in rows if confidence(r) is not None]
    if not usable:
        return None
    total = float(len(usable))
    score = 0.0
    for i in range(bins):
        lo = i / bins
        hi = (i + 1) / bins
        bucket = []
        for r in usable:
            c = float(confidence(r))
            in_bin = (c >= lo and c <= hi) if i == bins - 1 else (c >= lo and c < hi)
            if in_bin:
                bucket.append(r)
        if not bucket:
            continue
        avg_conf = sum(float(confidence(r)) for r in bucket) / len(bucket)
        avg_acc = sum(success(r) for r in bucket) / len(bucket)
        score += (len(bucket) / total) * abs(avg_conf - avg_acc)
    return score


def repeated_error_rate(rows):
    grouped = defaultdict(list)
    for row in rows:
        grouped[(row.get("condition"), row.get("task_id"))].append(row)

    repeats = 0
    opportunities = 0
    for task_rows in grouped.values():
        seen_failures = {}
        for row in sorted(task_rows, key=lambda r: int(r.get("step_id", 0))):
            result = row.get("result") or {}
            if result.get("ok"):
                continue
            key = f"{row.get('action')}::{result.get('summary')}"
            if seen_failures.get(key):
                repeats += 1
            seen_failures[key] = True
            opportunities += 1

    if opportunities == 0:
        return None
    return repeats / opportunities


def fmt(value, digits):
    return f"{value:.{digits}f}" if value is not None else "NA"


def main():
    if len(sys.argv) < 2:
        sys.stderr.write(
            "Usage: python scripts/eval_orient_metrics.py path/to/trajectory.jsonl\n"
        )
        sys.exit(1)

    rows = load_rows(sys.argv[1])
    finals = final_rows_per_condition(rows)

    by_condition = defaultdict(list)
    for row in finals:
        by_condition[row.get("condition") or "unknown"].append(row)

    print("condition,task_count,success_rate,avg_steps,ece,brier,repeated_error_rate")
    for condition, condition_finals in by_condition.items():
        task_keys = {r.get("task_id") for r in condition_finals}
        all_rows = [
            r for r in rows
            if r.get("condition") == condition and r.get("task_id") in task_keys
        ]
        success_rate = sum(success(r) for r in condition_finals) / len(condition_finals)
        avg_steps = sum(int(r.get("step_id", 0)) for r in condition_finals) / len(condition_finals)
        print(
            ",".join([
                str(condition),
                str(len(condition_finals)),
                fmt(success_rate, 4),
                fmt(avg_steps, 2),
                fmt(ece(condition_finals), 4),
                fmt(brier(condition_finals), 4),
                fmt(repeated_error_rate(all_rows), 4),
            ])
        )


if __name__ == "__main__":
    main()
