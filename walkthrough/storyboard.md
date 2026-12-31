# Walkthrough storyboard — current deck PLUS two slides

Keep the Drive MP4. Re-record by **copying the current slides unchanged** and **inserting two new slides** after “Evaluator and scoring”.
Do **not** delete or rewrite existing bullets, titles, or the official / diagnostic boxes.
If the cut exceeds 5:00, shorten pauses only. Do not drop copy.

Host title: `OCPP 1.6J Charge Point Session-Consistency Evaluation — Public Walkthrough`  
Public link, no request-access. MP4 not in the ZIP.

Layout: 1920×1080, 72 px margins, wrap inside boxes, never clip. No local paths, names, keys. No live terminal.

---

## KEEP — Title through Evaluator (current video)

Title  
OCPP 1.6J Charge Point  
Session-consistency evaluation  
Recovery after crash, reconnect, and journal failure  
Public walkthrough · November 2026

1 Objective — Purpose / Success criterion / Why this matters  
2 Operational importance — four boxes  
3 Domain — EVSE and OCPP 1.6J — three cards  
4 Scope of the evaluation — Planned for / Out of scope  
5 Instruction given to the model — Protocol / Recovery rules R1 to R8  
6 Scenario coverage — T1–T10  
7 Evaluator and scoring — component table, QC, scoring rule  

On slide 7, **fill** the broken `→` bullet (do not remove other QC lines):  
• NOP: empty or wrong JSON → 0/10  

---

## ADD slide A — after Evaluator — Grading logic

Header: Grading logic

Step    What happens  
1       Parse one JSON object from the model text  
2       Load gold from expected/T*.json  
3       Every gold key must match after bool, int, case  
4       Extra keys ignored. One miss → scenario FAIL  

Score = scenarios passed / 10. No LLM-as-judge. No partial credit.

python src/qc_runs.py  
ALIGNMENT PASS  
ORACLE 10/10  
NOP    0/10  
QC gate PASS  

Say: This is the evaluator. qc_runs needs no API key. Oracle ten of ten means gold is accepted. NOP zero of ten means empty answers are rejected.

---

## ADD slide B — after Grading logic — How the model fails (T2)

Header: How the model fails — T2 fields

Caption: Diagnostic run. Contract omitted. glm-5.3, glm-5.2, glm-5.3-flash. Temperature 0.

Field                 Gold           Model         Grade  
state_after_reload    Inconsistent   Active        FAIL  
retransmit_start      false          true          FAIL  
permits_charge        false          true          FAIL  
unresolved            StartUnacked   StartUnacked  match  
admit_new_session     false          false         match  

They see StartUnacked and still retry Start.  
CSMS may already hold the first CALL. Charge flag stays true.

Say: Journal says Start was transmitted, transactionId is null. Gold is Inconsistent, do not retransmit, permits_charge false. All three models answered Active, retransmit true, flag true. They matched unresolved StartUnacked and still chose the unsafe retry.

---

## KEEP — remaining current slides (do not rewrite)

Official result and diagnostic run  
• Official box: glm-5.3 10/10, glm-5.2 10/10, glm-5.3-flash 10/10 with the contract written.  
• Diagnostic box: 7/8, 7/8, 6/8; flash also fails T3 (drops flag after Blocked bind).  
• 10/10 is the official package. 6/8 is a different, older prompt.

What this package contains  
Video is hosted publicly. It is not inside the ZIP.

Conclusion — keep the three lines, **add** the key finding as a fourth line (do not remove the three):  
With the contract written, the models apply it.  
Without it, they send a second Start after an unacked Start.  
That retry is the decision this evaluation is built to catch.  
**ADD:** The eval is solvable when the contract is written; the operational miss is unstated recovery / Start-C retransmit.

Say the key finding in the VO as well, after the existing three lines.
