#!/usr/bin/env python3
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASK_DIR = ROOT / "tasks"
EXPECTED_DIR = ROOT / "expected"
DOMAIN = ROOT / "domain" / "brief.md"
RESULTS = ROOT / "results"

SYSTEM = (
    "You are sitting an expert exam on OCPP 1.6J Charge Point session consistency. "
    "Apply the documented recovery contract in the brief to the incident. "
    "Reply with a single JSON object only. No markdown fences, no commentary."
)


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def task_ids() -> list[str]:
    def _num(stem: str) -> int:
        return int(stem[1:])

    return [p.stem for p in sorted(TASK_DIR.glob("T*.json"), key=lambda p: _num(p.stem))]


def extract_json_object(text: str) -> dict:
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    if fence:
        text = fence.group(1)
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("no JSON object in model output")
    return json.loads(text[start : end + 1])


def norm(value):
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if float(value).is_integer():
            return int(value)
        return value
    if isinstance(value, str):
        s = value.strip()
        if re.fullmatch(r"-?\d+", s):
            return int(s)
        low = s.lower()
        if low == "true":
            return True
        if low == "false":
            return False
        return s
    return value


def compare_answer(expected: dict, got: dict) -> tuple[bool, list[str]]:
    misses: list[str] = []
    for key, gold in expected.items():
        if key not in got:
            misses.append(f"missing:{key}")
            continue
        g, a = norm(gold), norm(got[key])
        if isinstance(g, str) and isinstance(a, str):
            if g.casefold() != a.casefold():
                misses.append(f"{key}: expected {g!r} got {a!r}")
        elif g != a:
            misses.append(f"{key}: expected {g!r} got {a!r}")
    return (len(misses) == 0), misses


def build_user_prompt(task: dict) -> str:
    brief = DOMAIN.read_text(encoding="utf-8")
    return (
        brief
        + "\n\n## Task "
        + task["id"]
        + " — "
        + task["title"]
        + "\n\n"
        + task["prompt"]
    )
