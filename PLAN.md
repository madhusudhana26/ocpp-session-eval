# Execution plan

1. Freeze the recovery contract in `domain/brief.md` (R1–R8 + live vs reconstruct).
2. Freeze T1–T10 scenarios and gold JSON.
3. Gate: `python src/qc_runs.py` must print ALIGNMENT PASS, ORACLE 10/10, NOP 0/10.
4. Official: `python src/run_models.py` then `python src/grade.py` with `ZAI_API_KEY` only.
5. Write `results/summary.md` and `results/failure-analysis.md` from that run (not from archived 8-task scores).
6. Fill contest `README.md` (description, models, scores, how to run, video URL placeholder).
7. Pack `dist/ocpp-session-eval.zip`. Verify size, root README, no `.env`, no video.

Stop if `ZAI_API_KEY` is unset. Do not use any other key.
Do not treat archived slim-brief 8-task scores as official after the prompt set changes.
