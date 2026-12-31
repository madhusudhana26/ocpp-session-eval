# QC evidence (no API key)

```bash
python src/qc_runs.py
```

Expected:

```
ALIGNMENT PASS  T1–T10  gold keys = prompt schema  each gold field cited in brief.md
ORACLE 10/10
NOP    0/10
QC gate PASS
```

| File | Meaning |
|---|---|
| `oracle.json` / `oracle-grade.json` | Gold answers through the official grader |
| `nop.json` / `nop-grade.json` | Empty or wrong objects; must score 0 |

If alignment fails, gold is not uniquely determined by `domain/brief.md` and the package must not be scored.
