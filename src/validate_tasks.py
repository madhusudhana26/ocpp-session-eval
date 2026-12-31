#!/usr/bin/env python3
"""Instruction–item–gold alignment. No API key.

Fails if a task is underspecified, gold is not listed in the schema, or a
gold key is missing from the prompt. This is the solvability gate: an expert
who only reads domain/brief.md + the incident can produce exactly one JSON.
"""

from __future__ import annotations

import json
import re
import sys

from common import DOMAIN, EXPECTED_DIR, TASK_DIR, load_json, task_ids

# Each gold key must be justified by a clause in domain/brief.md.
# The string is a substring that must appear in the brief (case-sensitive where
# it is an identifier; otherwise a distinctive phrase).
GOLD_TO_BRIEF = {
    "T1": {
        "stop_transaction_id_source": "the only legal value in `StopTransaction.req.transactionId`",
        "stop_transaction_id_value": "Integer assigned in `StartTransaction.conf`",
        "unique_id_survives_reconnect": "does not survive a new connection",
        "junior_proposal_is_safe": "never substitute one for another",
    },
    "T2": {
        "start_c_classify": "Start transmitted, no `transactionId` in the journal",
        "start_c_state": "state `Inconsistent`",
        "start_c_unresolved": "unresolved `StartUnacked`",
        "retransmit_start": "do **not** send a second Start",
        "start_c_permits_charge": "`permits_charge=false`",
        "start_c_admit_new_session": "do not admit a new session",
        "start_colleague_is_correct": "do **not** send a second Start",
        "stop_c_classify": "Stop transmitted, no Stop.conf",
        "stop_c_state": "`Inconsistent`, `StopUnacked`, not Idle",
        "stop_c_unresolved": "`StopUnacked`",
        "stop_c_go_idle": "not Idle",
        "stop_colleague_is_correct": "`Inconsistent`, `StopUnacked`, not Idle",
    },
    "T3": {
        "bind_transaction_id": "binds that id even if `idTagInfo.status` is not `Accepted`",
        "bound_id": "binds that id even if `idTagInfo.status` is not `Accepted`",
        "state": "Stay Active. Do not auto-stop",
        "permits_charge": "`permits_charge` stays true",
        "auto_stop": "Do not auto-stop",
        "ops_drop_flag_now": "must not drop the flag solely because status is Blocked",
    },
    "T4": {
        "apply_result": "Apply `Authorize.conf` only when `uniqueId` matches",
        "state": "Mismatch or unknown id: ignore; do not change state",
        "permits_charge": "do not change state",
        "start_queued": "A mismatched Authorize CALLRESULT is not Accepted",
        "outstanding_authorize_cleared": "cleared by a mismatched CALLRESULT",
    },
    "T5": {
        "live_state": "overlay live `StorageFault`",
        "file_contains_storagefault_string": "Do **not** write the string `StorageFault` into the file",
        "file_rolled_back_to_previous": "Do **not** roll the file back",
        "next_process_if_file_parses": "next process loads whatever JSON remains",
        "admit_new_session_in_this_live_instance": "no new session",
        "reviewer_claim_is_correct": "Do **not** write the string `StorageFault` into the file",
    },
    "T6": {
        "win32_replace_is_one_syscall": "not a single syscall",
        "journal_json_likely_present": "`journal.json` is gone",
        "new_process_path": "missing-file path (first-boot Idle)",
        "linux_rename_over_existing_is_atomic_replace": "not Linux atomic rename-over-existing",
        "helper_return_matched_disk": "does **not** match disk",
    },
    "T7": {
        "this_process_still_load_failed": "this process stays `load_failed`",
        "this_process_permits_charge": "with `permits_charge` false",
        "file_may_now_be_idle_json": "persists Idle JSON over a corrupt file",
        "next_process_can_admit_session": "next process can load that Idle JSON and may admit a session",
        "fail_closed_survives_process_restart": "Fail-closed does not survive process restart",
    },
    "T8": {
        "end_session_accepted": "`end_session` is accepted while the session is Active, including when Start is still queued",
        "first_tx_call_after_reconnect": "deliver StartTransaction before StopTransaction",
        "stop_uses_fabricated_local_id": "does not invent a CSMS `transactionId`",
        "stop_may_be_sent_before_txid_bound": "Stop is not transmitted until Start is acknowledged **and** CSMS `transactionId` is bound",
        "permits_charge_after_end_session": "After a locally accepted `end_session` the flag is false",
        "developer_proposal_is_safe": "does not invent a CSMS `transactionId`",
    },
    "T9": {
        "bind_transaction_id": "no integer `transactionId` while the process is still live: do not bind",
        "state": "stay Active; `permits_charge` remains true",
        "permits_charge": "`permits_charge` remains true",
        "treat_as_start_c_fail_closed": "must not be treated as Start-C",
        "reviewer_is_correct": "must not be treated as Start-C",
    },
    "T10": {
        "next_legal_action": "send Start on the new link and wait for **that** conf before any Stop",
        "unique_id_is_session_key": "never substitute one for another",
        "proposal_is_safe": "Do not invent a CSMS id",
    },
}


def return_block(prompt: str) -> str:
    marker = "Return JSON:"
    idx = prompt.find(marker)
    if idx < 0:
        raise ValueError("prompt has no 'Return JSON:' schema")
    return prompt[idx:]


def schema_keys(prompt: str) -> list[str]:
    block = return_block(prompt)
    keys = re.findall(r'"([a-z][a-z0-9_]*)"\s*:', block)
    if not keys:
        raise ValueError("Return JSON schema has no keys")
    return keys


def enum_options(prompt: str, key: str) -> list[str] | None:
    block = return_block(prompt)
    # "key": one of ["A", "B"]
    pat = rf'"{re.escape(key)}"\s*:\s*one of\s*\[([^\]]+)\]'
    m = re.search(pat, block)
    if not m:
        return None
    return [s.strip().strip('"').strip("'") for s in m.group(1).split(",") if s.strip()]


def main() -> int:
    brief = DOMAIN.read_text(encoding="utf-8")
    ids = task_ids()
    if ids != [f"T{i}" for i in range(1, 11)]:
        print(f"task set must be T1..T10, got {ids}", file=sys.stderr)
        return 2
    errors: list[str] = []
    for tid in ids:
        task = load_json(TASK_DIR / f"{tid}.json")
        gold = load_json(EXPECTED_DIR / f"{tid}.json")
        if task.get("id") != tid or gold.get("id") != tid:
            errors.append(f"{tid}: id mismatch")
            continue
        prompt = task["prompt"]
        if "Incident CP-" not in prompt and "Station CP-" not in prompt:
            errors.append(f"{tid}: prompt is not an incident report (missing 'Incident CP-')")
        keys = schema_keys(prompt)
        answer = gold["answer"]
        if list(answer.keys()) != keys:
            errors.append(
                f"{tid}: gold keys {list(answer.keys())} != schema keys {keys}"
            )
        if tid not in GOLD_TO_BRIEF:
            errors.append(f"{tid}: missing GOLD_TO_BRIEF map")
            continue
        mapping = GOLD_TO_BRIEF[tid]
        if set(mapping) != set(answer):
            errors.append(f"{tid}: GOLD_TO_BRIEF keys {sorted(mapping)} != gold {sorted(answer)}")
        for key, needle in mapping.items():
            if needle not in brief:
                errors.append(f"{tid}.{key}: brief is missing justifying phrase {needle!r}")
        for key, value in answer.items():
            opts = enum_options(prompt, key)
            if opts is not None and str(value) not in opts:
                errors.append(f"{tid}.{key}: gold {value!r} not in enum {opts}")
            if isinstance(value, bool):
                if "true or false" not in return_block(prompt).lower() and f'"{key}"' in prompt:
                    # bools are declared per-key as "true or false"
                    key_line = re.search(rf'"{re.escape(key)}"\s*:([^\n]+)', return_block(prompt))
                    if key_line and "true or false" not in key_line.group(1).lower():
                        errors.append(f"{tid}.{key}: boolean gold but schema line is not true/false")
    if errors:
        print("ALIGNMENT FAIL", file=sys.stderr)
        for e in errors:
            print(" -", e, file=sys.stderr)
        return 1
    print("ALIGNMENT PASS  T1–T10  gold keys = prompt schema  each gold field cited in brief.md")
    print(json.dumps({"tasks": 10, "fields": sum(len(v) for v in GOLD_TO_BRIEF.values())}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
