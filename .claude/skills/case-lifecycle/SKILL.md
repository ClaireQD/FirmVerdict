---
name: case-lifecycle
description: Operational specification for the FirmVerdict case state machine: who may invoke which command, state transition rules, and failure arbitration workflow. Binding for the orchestrator and all subagents.
---

# Case Lifecycle Specification

## State machine
```
new → acquiring → extracted → rehosting → analyzing → exploring → verifying → verdicted
      └──────fail──────┴──────────┴───────────┴───────────┴───────────┴──────→ failed
```

## Who does what
- **orchestrator**: the only role allowed to call `python tools/case.py set-state / set-verdict`.
  Subagents only produce files and return a "suggested next state"; the orchestrator performs the transition.
- **subagent**: reads case.yaml for context, writes to its own output directory, and never touches case.yaml.

## Transition rules (enforced by hook validation)
1. Only follow the transition graph; a retry must first land in `failed`
2. `failed` is not terminal: the orchestrator picks one of three options —
   - Retry in the same state (subject to attempt limits: acquiring/extracted/analyzing/exploring/verifying ≤2, rehosting ≤3)
   - Switch strategy (e.g., use a different repair-primitive combination in rehosting; record the strategy change via `case.py log` before transitioning)
   - `manual` (pause for a human; manual_count increments automatically — this is a paper metric)
3. `rehosting → verdicted` is only for `undetermined(env)` (3 failed levitation rounds)
4. Prerequisite for `affected`: poc/verify.md exists with a valid conclusion (case.py set-verdict enforces --poc)

## Minimum record per transition
`--reason` is mandatory (one sentence); append important context (strategy changes, budget decisions) via `case.py log`.

## Case closing checklist (orchestrator confirms each item before set-verdict)
1. [ ] report.md exists and contains the three-way verdict + evidence chain
2. [ ] affected: poc/verify.md shows a valid replay on a fresh instance (enforced by case.py)
3. [ ] not_affected: compile-level evidence on disk (compile_diff or the fix-point entries in targets.yaml) + cross-checked against the NVD fix boundary
       **+ sink coverage discipline (revised 2026-10-25, precedent = CVE-2020-14472@v1516 overturned by B0-4)**:
       compile-level fix evidence must cover **all reachable sinks** of the CVE class within the binary (enumerate the dispatch table / action list item by item),
       and fix evidence for a single sink must not be extrapolated to the whole CVE — "fixed the main one" ≠ "fixed all" (the ruequest_certificate omission precedent);
       both the sanitized-point count and the full-template scan must be recorded in targets.yaml
4. [ ] undetermined(env): environment-level root-cause diagnosis + escalation path written into report.md (missing diagnosis does not count as complete)
5. [ ] **rehost-engineer has run the consolidation workflow**: new failure modes added to the `rehost-primitives` library, and the provenance column of reused entries updated with this vendor (data source for paper table E7 migration)
6. [ ] orchestrator updates `_catalog.yaml` (status/verdict/note)

## Directory responsibilities
| Directory | Contents | git |
|---|---|---|
| advisory/ | NVD JSON, patch.diff, exploit references, spec.yaml | committed |
| firmware/ | images, extracted rootfs, manifest.yaml, component.yaml | large files ignored |
| rehost/ | levitation.md, FirmAE log excerpts | committed |
| exploration/ | trigger inputs, fuzz corpus, findings.yaml | large files ignored |
| poc/ | poc.py, verify.md | committed |
| report.md | verdict report | committed |
