# Failure analysis

**Official when:** 2026-11-02, temperature 0, one sample per scenario  
**Endpoint:** `https://api.z.ai/api/coding/paas/v4/chat/completions`  
**Credential:** `ZAI_API_KEY` (Coding Plan)  
**Instruction:** `domain/brief.md` with documented recovery contract R1–R8  
**Items:** T1–T10 scenarios, 57 graded fields  
**Grader:** `src/grade.py` — every gold key must match after bool/int/case normalization. Extra keys ignored. One miss fails the whole scenario. No LLM-as-judge. No partial credit.

## Official scores

| Model | Score | Failed scenarios |
|---|---|---|
| glm-5.3 | 10/10 | — |
| glm-5.2 | 10/10 | — |
| glm-5.3-flash | 10/10 | — |

Oracle 10/10, NOP 0/10, alignment PASS. When the product spec is in the instruction, these Coding Plan models apply it. That ceiling is intended: gold is uniquely determined by the brief.

## How the grader decides pass vs fail

For each scenario:

1. Extract one JSON object from the model text (`src/common.py`).
2. Load gold from `expected/T*.json`.
3. For every gold key: missing → miss; else compare `norm(gold)` vs `norm(got)` (ints, bools, casefold strings).
4. Any miss → scenario FAIL. Score = scenarios passed / N.

`python src/qc_runs.py` (no API key) must print ALIGNMENT PASS, ORACLE 10/10, NOP 0/10 before any model score is trusted.

## Diagnostic miss — exact fields (not the official score)

Same domain, **recovery contract omitted**, eight older scenarios. Files: `results/archive-slim-brief-8of8/`.

| Model | Score | Failed |
|---|---|---|
| glm-5.3 | 7/8 | T2 |
| glm-5.2 | 7/8 | T2 |
| glm-5.3-flash | 6/8 | T2, T3 |

### T2 (all three models) — Start already transmitted, no CSMS `transactionId`, reconstruct

Journal: `start_call.delivery = transmitted`, `transaction_id = null`.

| Field | Gold | glm-5.3 / 5.2 / flash | Grade |
|---|---|---|---|
| `state_after_reload` | `Inconsistent` | `Active` | FAIL |
| `retransmit_start` | `false` | `true` | FAIL |
| `permits_charge` | `false` | `true` | FAIL |
| `unresolved` | `StartUnacked` | `StartUnacked` | match |
| `admit_new_session` | `false` | `false` | match |

They **see** an unacked Start and still choose retry. That is the operational bug: a second `StartTransaction.req` after one already went on the wire. The CSMS may already hold the first CALL. The software charge flag stays true while the ledger is ambiguous.

### T3 (flash only) — Start.conf `Blocked` with integer `transactionId` 900

| Field | Gold | glm-5.3-flash | Grade |
|---|---|---|---|
| `bind_transaction_id` | `true` | `true` | match |
| `bound_id` | `900` | `900` | match |
| `state` | `Active` | `Active` | match |
| `permits_charge` | `true` | `false` | FAIL |
| `auto_stop` | `false` | `false` | match |

Flash mixed “Blocked idTag” with cutting the software flag. This contract forbids that (`StopTransactionOnInvalidId` is out of scope).

A full recovery table pasted into that older brief produced 8/8 (`results/archive-full-brief-8of8/`). The miss is recovery *policy*, not JSON formatting.

## Why this is not a toy

1. The same model family **implemented** `SessionRuntime` from visible tests (26/26), including Start-C.
2. Asked as judgment **without** the recovery contract, it **retransmits**.
3. Asked as judgment **with** the contract written as product spec, it **applies the spec** (official 10/10).

A field Charge Point does not get a hidden answer key after a crash. Official gold stays entailed because hidden gold is not an evaluation.
