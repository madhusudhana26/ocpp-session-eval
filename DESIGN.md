# Design — OCPP Session-Consistency Expert Eval

## Contest fit

This is a **scenario evaluation** of Charge Point recovery judgment, not a coding-agent contest.

A prior C++ package asked models to *implement* `SessionRuntime`. GLM-5.3 passed that suite (26/26). Passing a test-driven implementation is not the same as applying a session-consistency contract to a messy Charge Point scenario.

This package keeps the **same domain** (OCPP 1.6J Charge Point, one connector, software `permits_charge`, CSMS `transactionId`, file journal) and uses a globally standard eval shape:

| Piece | Role |
|---|---|
| Instruction | `domain/brief.md` — protocol facts + a **documented recovery contract** (R1–R8) |
| Items | T1–T10 scenarios (each prompt is a station incident report) |
| Response format | Closed JSON; enums listed in the prompt |
| Grader | Exact-field match after bool/int/case normalization. No LLM-as-judge. No partial credit. |
| Solvability | Every gold field is a substring-cited application of the brief (`src/validate_tasks.py`) |
| Calibration | Oracle 10/10, NOP 0/10 (`src/qc_runs.py`) |
| Official score | Three Coding Plan models, temperature 0, one sample per task |

Gold is **not** a hidden trick. An EVSE middleware engineer who only reads the brief can produce exactly one JSON per scenario. Difficulty is classification under a live vs reconstruct vs OS-journal distinction, not missing spec.

## Difficulty

Each item is a station scenario an on-call engineer would actually be asked:

| ID | Scenario | Contract applied |
|---|---|---|
| T1 | Junior puts WebSocket `uniqueId` into StopTransaction | Identifiers table |
| T2 | Reconstruct Start-C **and** Stop-C | R2 + R3 fail-closed |
| T3 | Start.conf Blocked but integer transactionId present | Bind, stay Active, flag stays true |
| T4 | Authorize CALLRESULT with the wrong uniqueId | Ignore; do not clear outstanding |
| T5 | Parent-directory fsync failed after rename | Live StorageFault overlay; file is not rolled back |
| T6 | Win32 delete-then-rename crash window | Missing-file first-boot Idle; helper lied |
| T7 | Heartbeat persist after corrupt load | Fail-closed is this process only |
| T8 | Driver ends while Start is only queued | Accept end; still send Start first; never fabricate a CSMS id |
| T9 | Live Start.conf missing transactionId | **Not** Start-C; stay Active |
| T10 | Reconnect: copy old uniqueId into Stop | New link: send Start, wait for that conf |

T2 vs T9 is the expert distinction: reconstruction of a transmitted-unacked Start is fail-closed; a live CALLRESULT that merely omits the integer is not.

Coverage is complete against the instruction: identifiers, Authorize match, Start bind / non-Accepted, Start-C, live missing id, Stop gate, reconnect uniqueId, StorageFault, Win32 replace, heartbeat overwrite. There is no filler item.

## Solvability

`src/validate_tasks.py` refuses to ship unless:

1. Tasks are exactly T1–T10.
2. Each prompt is a scenario written as `Incident CP-…` and has a `Return JSON` schema.
3. Gold keys **equal** the schema keys, in order.
4. Enum gold values are members of the listed `one of […]`.
5. Every gold key has a justifying phrase that **occurs in** `domain/brief.md`.

If a field cannot be cited in the brief, it is not an item.

## Grader

`expected/T*.json` is the gold object. Extra keys in the model output are ignored. Missing or wrong keys fail the whole task. Score = tasks passed / 10.

## Models (authorized credential only)

Environment variable `ZAI_API_KEY` only. Endpoint `https://api.z.ai/api/coding/paas/v4`.

| Model ID | Role |
|---|---|
| `glm-5.3` | Strong Coding Plan model |
| `glm-5.3-flash` | Fast sibling |
| `glm-5.2` | Prior Coding Plan id |

Temperature 0. `n=1`. No other vendors.

## Evidence ladder (required before video)

1. **Alignment** — gold entailed by the brief (`src/validate_tasks.py`).
2. **NOP** — empty/wrong answers → 0/10 (no false pass).
3. **Oracle** — gold JSON → 10/10 (no false fail).
4. **Official** — three models, temperature 0, current brief + T1–T10 → **10/10, 10/10, 10/10**.

A previous 8-task slim-brief run (7/8, 7/8, 6/8, shared T2 retransmit) is archived as **calibration of underspecification**, not as the official score. Official scores are always from the current T1–T10 package. 10/10 on a uniquely solvable exam is a valid ceiling, not a reason to hide gold.

## Non-goals

- Not a charger product, ISO 15118, or MeterValues queue.
- Not a second blind C++ implementation contest.
- Not production durability certification.
- No video inside the ZIP.

## Package shape (eval-hackathon submission)

One ZIP, `README.md` at archive root, ≤ 50 MB, no secrets, no video, `.env.example` without values.
