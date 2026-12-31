#!/usr/bin/env python3
"""Run the eval against Z.AI Coding Plan. Uses ZAI_API_KEY only."""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from common import (
    RESULTS,
    SYSTEM,
    TASK_DIR,
    build_user_prompt,
    extract_json_object,
    load_json,
    task_ids,
)

DEFAULT_ENDPOINT = "https://api.z.ai/api/coding/paas/v4/chat/completions"


def coding_plan_endpoint() -> str:
    raw = os.environ.get("ZAI_BASE_URL", "").strip()
    if raw.startswith("https://api.z.ai/"):
        if raw.endswith("/chat/completions"):
            return raw
        return raw.rstrip("/") + "/chat/completions"
    # Ignore any leftover LiteLLM / other proxy in the environment.
    return DEFAULT_ENDPOINT


ENDPOINT = coding_plan_endpoint()
MODELS = [
    m.strip()
    for m in os.environ.get("EVAL_MODELS", "glm-5.3,glm-5.3-flash,glm-5.2").split(",")
    if m.strip()
]
TEMPERATURE = 0.0


def chat(model: str, user: str, api_key: str) -> str:
    body = json.dumps(
        {
            "model": model,
            "temperature": TEMPERATURE,
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": user},
            ],
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        ENDPOINT,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"HTTP {exc.code}: {detail}") from exc
    return payload["choices"][0]["message"]["content"]


def run_model(model: str, api_key: str) -> dict:
    tasks_out = []
    for tid in task_ids():
        task = load_json(TASK_DIR / f"{tid}.json")
        prompt = build_user_prompt(task)
        rec = {
            "task_id": tid,
            "title": task["title"],
            "raw": None,
            "parsed": None,
            "error": None,
        }
        try:
            raw = chat(model, prompt, api_key)
            rec["raw"] = raw
            rec["parsed"] = extract_json_object(raw)
        except Exception as exc:  # noqa: BLE001 — record and continue
            rec["error"] = str(exc)[:400]
        tasks_out.append(rec)
        time.sleep(0.4)
    return {
        "model": model,
        "provider": "zai-coding-plan",
        "endpoint": ENDPOINT,
        "temperature": TEMPERATURE,
        "utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tasks": tasks_out,
    }


def main() -> int:
    api_key = os.environ.get("ZAI_API_KEY", "").strip()
    if not api_key:
        print("ZAI_API_KEY is not set. Refusing to use any other key.", file=sys.stderr)
        return 2
    out_dir = RESULTS / "per_model"
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for model in MODELS:
        print(f"Running {model} ...", flush=True)
        data = run_model(model, api_key)
        safe = model.replace("/", "_")
        path = out_dir / f"{safe}.json"
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        written.append(path)
        print(f"  wrote {path}")
    print("Done. Grade with: python src/grade.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
