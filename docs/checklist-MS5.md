# MS5 Acceptance Checklist: CM5 Verdict + End-to-End Dry Run (Week 4)

- [ ] poc-forge: poc.py minimized + human-readable + commented prerequisite steps
- [ ] All PoCs replay successfully on a **fresh rehost instance** (evidence in verify.md)
- [ ] judge-reporter: report.md with three-valued verdict + evidence chain + confidence level
- [ ] Every evidence file cited in report.md exists for affected cases
- [ ] Negative cases correctly judged as "not affected" (with compile-level evidence) or "undetermined"
- [ ] `python tools/run_batch.py` one-shot summary: no consistency warnings of the form "affected but missing verify.md"
- [ ] All 3–5 cases run through the full pipeline with zero human intervention (manual_count = 0)
- [ ] Output doubles as the demo: _catalog.yaml master table + per-case report.md

## End-to-end demo script (run on acceptance day)
```
python tools/case.py list
python tools/run_batch.py
# Show one by one: rehost/levitation.md -> targets.yaml -> findings.yaml -> poc/poc.py -> report.md
```
