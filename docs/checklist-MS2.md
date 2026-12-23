# MS2 Acceptance Checklist: CM2 Levitation Loop (Week 2)

- [ ] `tools/service_probe.py` five-level liveness probe runs standalone (outputs LINE for the MS0 instance)
- [ ] rehost-engineer agent + firmae-ops skill in place
- [ ] 3–5 firmwares levitate automatically: at least 2 reach L4 (target service interactive), evidence in `rehost/levitation.md`
- [ ] 1 difficult firmware, after exhausting 3 rounds of repair primitives, correctly lands on `verdicted: undetermined(env)` with a complete diagnostic report
- [ ] Every repair round appends a record to levitation.md (check the timestamp sequence)
- [ ] Number of manual-state triggers = 0

Pass criteria: ≥2 firmwares reach L4 with no human intervention; failure-path behavior matches expectations.
