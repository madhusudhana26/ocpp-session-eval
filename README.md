# OCPP 1.6J Charge Point session-consistency evaluation

**Short description:** Ten closed-form **scenarios** for a one-connector OCPP 1.6J Charge Point. Each scenario is a station report (crash, reconnect, or journal fault). The model returns one JSON object. The grader is exact-field match. Domain: software session consistency (`uniqueId` vs CSMS `transactionId`, Start-C / Stop-C, journal durability) — not a charger product and not ISO 15118.

A recorded video walkthrough of the grader (4 min 51 s) is bundled with this repository at `walkthrough/walkthrough-5min.mp4`; `walkthrough/storyboard.md` documents the slide structure. To see the grader run live, use `python src/qc_runs.py` (no API key).

**Key finding:** On 2026-11-02, with the recovery contract in the instruction, glm-5.3, glm-5.2, and glm-5.3-flash all scored **10/10** (temperature 0). That is the intended ceiling: gold is uniquely determined by the brief. The same model family **retransmits Start-C** when that contract is omitted (archived slim-brief run: 7/8, 7/8, 6/8). The evaluation is solvable; the operational miss appears when recovery is left as unstated judgment.

## Domain and expertise

OCPP 1.6 / OCPP-J Charge Point middleware (Authorize, Start/Stop queue, CSMS `transactionId`, file journal). Expertise: EVSE session state, not ISO 15118 or metering.

## What it tests and why it matters

If the Charge Point puts `uniqueId` into `StopTransaction`, retransmits a transmitted-unacked Start, treats `StorageFault` as a durable file string, or goes Idle after a transmitted-unacked Stop, the CSMS ledger and the local permission flag diverge. On a live connector that is a billing and safety-adjacent software defect.

Ten scenarios (T1–T10), 57 graded fields. Coverage vs the instruction: identifiers, Authorize uniqueId match, non-Accepted Start.conf bind, Start-C, Stop-C, live missing `transactionId` ≠ Start-C, Stop gated on a bound CSMS id, reconnect uniqueId space, StorageFault overlay, Win32 delete-then-rename, heartbeat after corrupt load.

## Format, difficulty, solvability

- **Format:** instruction + scenario + constrained JSON + exact match. No LLM-as-judge. No partial credit.
- **Difficulty:** on-call station reports (journal excerpts, wrong colleague proposals), including live vs reconstruct (T9 vs T2).
- **Solvability:** `python src/qc_runs.py` requires ALIGNMENT PASS (every gold field cited in `domain/brief.md`), ORACLE 10/10, NOP 0/10. An engineer who only reads the brief can produce exactly one JSON per scenario.

Each scenario prompt is written as a Charge Point incident report (`Incident CP-…`). In this package and in the walkthrough, the scored unit is a **scenario**.

## Build-and-evaluate workflow

This is a realistic loop for building and scoring an engineering evaluation — freeze a product contract, write scenarios whose gold is entailed by that contract, prove the grader locally, then run models.

1. Freeze the recovery contract (`domain/brief.md`, R1–R8).
2. Author T1–T10 and gold JSON (`tasks/`, `expected/`).
3. Prove the grader with no API key: `python src/qc_runs.py` (alignment, oracle 10/10, NOP 0/10).
4. Run models at temperature 0: `python src/run_models.py`.
5. Score exactly: `python src/grade.py`.
6. Keep a diagnostic archive when the contract is withheld, so ceiling and failure mode are both evidenced.

## Setup and run

Python 3.10+. No pip packages.

```bash
export ZAI_API_KEY=your_coding_plan_key
python src/qc_runs.py
python src/run_models.py
python src/grade.py
```

`.env.example` lists the variable names without values. Only `ZAI_API_KEY` is used. The runner ignores any leftover non-`api.z.ai` base URL.

## Models tested and results

Date and scores are written by the runner into `results/`. Temperature **0**. One sample per scenario.

**Official** (current brief + T1–T10):

| Model | Provider | Score | Date (UTC) | Temperature |
|---|---|---|---|---|
| glm-5.3 | zai-coding-plan | **10/10** | 2026-11-02 | 0 |
| glm-5.2 | zai-coding-plan | **10/10** | 2026-11-02 | 0 |
| glm-5.3-flash | zai-coding-plan | **10/10** | 2026-11-02 | 0 |

Raw official outputs: `results/per_model/*.json`.

## QC, calibration, official

| Stage | Condition | API | Result |
|---|---|---|---|
| Alignment | Gold keys = prompt schema; each field cited in the brief | none | **PASS** (57 fields) |
| NOP | Empty / wrong JSON | none | **0/10** (no false pass) |
| Oracle | Gold expected answers | none | **10/10** (no false fail) |
| Calibration | Slim brief, 8 scenarios, contract omitted | Coding Plan | **7/8, 7/8, 6/8** — shared T2 Start-C retransmit |
| Official | Documented contract, 10 scenarios | Coding Plan | **10/10, 10/10, 10/10** |

Calibration files: `results/archive-slim-brief-8of8/` and `results/archive-full-brief-8of8/`. Do not mix them with official `results/per_model/`.

## How scoring works

`src/grade.py` is exact-field match. Extra keys are ignored. One wrong or missing gold key fails the whole scenario. Bool/int/case are normalized. There is no LLM-as-judge and no partial credit.

See the grader live, without an API key:

```bash
python src/qc_runs.py
```

Must print ALIGNMENT PASS, ORACLE 10/10, NOP 0/10.

## How the model fails (diagnostic, not official)

Official T1–T10: all three models **10/10**. Gold is in the brief, so they apply it.

Diagnostic (contract omitted, 8 scenarios, `results/archive-slim-brief-8of8/`): **7/8, 7/8, 6/8**.

Shared T2 miss — Start already transmitted, no CSMS id, reconstruct:

| Field | Gold | All three models |
|---|---|---|
| `state_after_reload` | Inconsistent | Active |
| `retransmit_start` | false | **true** |
| `permits_charge` | false | **true** |
| `unresolved` | StartUnacked | StartUnacked (they see it) |
| `admit_new_session` | false | false |

They detect `StartUnacked` and still send a second Start. On a station the CSMS may already have the first CALL; the charge flag stays true while the ledger forks.

Flash also fails T3: binds `transactionId` 900, stays Active, then sets `permits_charge=false` after Blocked Start.conf. Gold keeps the flag true.

Full field tables: `results/failure-analysis.md`.

## Prior work and sources

- OCPP 1.6 edition 2 (2017-09-28), OCPP-J 1.6 (OCA). Cited, not redistributed.
- Author's EVSE/OCPP middleware experience (Charge Point session vs CSMS ledger).
- A prior C++ implementation benchmark in this domain showed GLM-5.3 **passing** a coding-agent suite (26/26). This evaluation is the follow-on: recovery *judgment* scenarios, not “write SessionRuntime”.

## Layout

| Path | Role |
|---|---|
| `domain/brief.md` | Instruction given to the model |
| `tasks/T1.json` … `T10.json` | Scenario prompts |
| `expected/T1.json` … `T10.json` | Gold answers |
| `src/validate_tasks.py` | Instruction–gold alignment |
| `src/qc_runs.py` | Alignment + oracle 10/10 + NOP 0/10 |
| `src/run_models.py` | Official model run |
| `src/grade.py` | Exact-field score |
| `results/per_model/` | Official raw outputs |
| `results/qc/` | Oracle and NOP evidence |
| `results/archive-slim-brief-8of8/` | Calibration (underspecified) |
| `results/failure-analysis.md` | Official vs calibration |

## Limitations and known gaps

- One model family (glm-5.x via zai-coding-plan), one sample per scenario, temperature 0. This is a deterministic evaluation of a small scenario set, not a leaderboard.
- Grading is exact-field match with no partial credit — intentional, so that failure analysis is unambiguous. Responses with extra keys pass; one wrong or missing gold key fails the scenario.
- Ten scenarios, one connector, OCPP 1.6J only. Not a charger product, not ISO 15118, no hardware, no conformance testing.
- All model results in `results/` are the author's own recorded runs; nothing here is a third-party benchmark claim.
- `results/archive-*` directories are diagnostic (calibration) runs and must not be mixed with official `results/per_model/`.

## License and attribution

- License: MIT-style, see `LICENSE` (Copyright 2026 Madhusudhana Rao Atravanam).
- OCPP 1.6 edition 2 and OCPP-J 1.6 are specifications of the Open Charge Alliance. They are cited, not redistributed — see `NOTICE`.
- The runtime policy in `domain/brief.md` (Start-C / Stop-C fail-closed, StorageFault overlay) is an evaluation contract, not a claim about any specific Charge Point implementation.
