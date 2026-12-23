# MS4 Acceptance Checklist: CM4 Exploration MVP (Weeks 3–4)

- [ ] directed-fuzzer agent + session_client.py in place
- [ ] ≥2 CVEs produce trigger inputs automatically (spec-driven direct-write path)
- [ ] Trigger behavior matches the CVE description / spec.exploit_signals (echo / crash / page difference), recorded in findings.yaml
- [ ] Authentication obstacles resolved automatically with firmware-embedded default credentials (at least 1 case)
- [ ] AFL++ QEMU mode can run on seed inputs (no directed metrics required, just validating usability)
- [ ] Budget-exhaustion path: 1 case correctly enters verifying with a not_reached record
- [ ] exploration/trigger.md can be replayed step by step by a third party

Pass criteria: trigger inputs for ≥2 CVEs behave consistently with the manual baseline (MS0).
