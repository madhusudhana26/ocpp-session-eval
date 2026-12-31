#!/usr/bin/env python3
"""Grade one results JSON (or all files under results/per_model/)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from common import EXPECTED_DIR, RESULTS, ROOT, compare_answer, load_json, task_ids


def grade_record(record: dict) -> dict:
    tid = record["task_id"]
    gold = load_json(EXPECTED_DIR / f"{tid}.json")["answer"]
    parsed = record.get("parsed")
    if not isinstance(parsed, dict):
        return {
            "task_id": tid,
            "pass": False,
            "misses": ["unparsed"],
            "raw_error": record.get("error"),
        }
    ok, misses = compare_answer(gold, parsed)
    return {"task_id": tid, "pass": ok, "misses": misses}


def grade_model_file(path: Path) -> dict:
    data = load_json(path)
    results = [grade_record(r) for r in data["tasks"]]
    n = len(results)
    p = sum(int(r["pass"]) for r in results)
    return {
        "model": data.get("model"),
        "path": path.resolve().relative_to(ROOT).as_posix(),
        "passed": p,
        "total": n,
        "score": f"{p}/{n}",
        "tasks": results,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, help="Single per-model JSON. Default: all results/per_model/*.json")
    args = ap.parse_args()
    files = [args.input] if args.input else sorted((RESULTS / "per_model").glob("*.json"))
    if not files:
        print("No result files. Run: python src/run_models.py", file=sys.stderr)
        return 2
    summary = []
    print("## Per-task")
    for f in files:
        g = grade_model_file(f)
        summary.append(g)
        print(f"\n### {g['model']}  {g['score']}")
        for t in g["tasks"]:
            mark = "PASS" if t["pass"] else "FAIL"
            extra = "" if t["pass"] else "  " + "; ".join(t["misses"])
            print(f"{mark}  {t['task_id']}{extra}")
    print("\n## Models")
    for g in summary:
        print(f"{g['score']}  {g['model']}")
    (RESULTS / "grade-summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    ids = task_ids()
    print(f"\nTask set: {', '.join(ids)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
