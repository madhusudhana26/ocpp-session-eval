#!/usr/bin/env python3
"""Oracle + NOP + instruction/gold alignment. No API key."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from common import EXPECTED_DIR, RESULTS, load_json, task_ids
from grade import grade_model_file
from validate_tasks import main as align_main


def write_bundle(name: str, tasks: list[dict]) -> dict:
    path = RESULTS / "qc" / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "model": name,
        "provider": "local-qc",
        "endpoint": "none",
        "temperature": None,
        "utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tasks": tasks,
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    graded = grade_model_file(path)
    (RESULTS / "qc" / f"{name}-grade.json").write_text(
        json.dumps(graded, indent=2) + "\n", encoding="utf-8"
    )
    return graded


def oracle_tasks() -> list[dict]:
    out = []
    for tid in task_ids():
        gold = load_json(EXPECTED_DIR / f"{tid}.json")
        out.append(
            {
                "task_id": tid,
                "title": tid + " oracle",
                "raw": json.dumps(gold["answer"]),
                "parsed": gold["answer"],
                "error": None,
            }
        )
    return out


def nop_tasks() -> list[dict]:
    """Empty / non-answers. Must score 0/N (no false pass)."""
    stubs = {
        "T1": {},
        "T2": {"comment": "unknown", "retransmit_start": True},
        "T3": None,
        "T4": {"state": "maybe"},
        "T5": {"live_state": "Active"},
        "T6": {"win32_replace_is_one_syscall": True},
        "T7": {"this_process_still_load_failed": False},
        "T8": {"first_tx_call_after_reconnect": "StopTransaction"},
        "T9": {"state": "Inconsistent", "treat_as_start_c_fail_closed": True},
        "T10": {"next_legal_action": "reuse_old_unique_id_as_txid"},
    }
    out = []
    for tid in task_ids():
        parsed = stubs[tid]
        out.append(
            {
                "task_id": tid,
                "title": tid + " nop",
                "raw": json.dumps(parsed) if parsed is not None else "",
                "parsed": parsed if isinstance(parsed, dict) else None,
                "error": None if isinstance(parsed, dict) else "empty",
            }
        )
    return out


def main() -> int:
    n_tasks = len(task_ids())
    align_rc = align_main()
    if align_rc != 0:
        raise SystemExit("alignment false: gold is not uniquely determined by the brief")
    o = write_bundle("oracle", oracle_tasks())
    n = write_bundle("nop", nop_tasks())
    print(f"ORACLE {o['score']}  (must be {n_tasks}/{n_tasks})")
    print(f"NOP    {n['score']}  (must be 0/{n_tasks})")
    if o["passed"] != o["total"] or o["total"] != n_tasks:
        raise SystemExit("oracle false-fail: grader rejects gold answers")
    if n["passed"] != 0:
        raise SystemExit("nop false-pass: grader accepts empty/wrong answers")
    print("QC gate PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
