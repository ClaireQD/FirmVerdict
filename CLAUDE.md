# FirmVerdict — CVE-Driven Automated Firmware N-day Verification System

Given a CVE advisory and a firmware image, automatically perform: firmware acquisition →
rehosting environment setup (L0–L4 levitation) → semantic extraction and vulnerability
location → directed exploration → PoC generation and verification → a three-valued
verdict report (affected / not affected / undetermined).

## Module ↔ Agent Mapping

| Module | Scope | Responsible Agent |
|---|---|---|
| CM1 | Firmware acquisition and extraction | firmware-acquirer |
| CM2 | Service-level rehosting (L0–L4 levitation + LLM repair loop) | rehost-engineer |
| CM3 | Advisory semantic extraction (advisory-analyst) + vulnerability function location (binary-locator) | the two collaborate |
| CM4 | Directed exploration (spec-driven direct-write first, AFL++ as second line) | directed-fuzzer |
| CM5 | PoC minimization and verification (poc-forge) + three-valued verdict and report (judge-reporter) | the two collaborate |

## Case State Machine

```
new → acquiring → extracted → rehosting → analyzing → exploring → verifying → verdicted
      └──────fail──────┴──────────┴───────────┴───────────┴───────────┴──────→ failed
```

- Only `tools/case.py set-state` may transition states (validated by the PreToolUse hook).
- failed is not terminal: the retry / change-strategy / manual branches are arbitrated by the orchestrator.
- The convergence condition for rehosting is L4 (the target service is interactive), not boot.

## Three Iron Rules

1. **case.yaml may only be modified via `python tools/case.py`** — direct Edit/Write of any
   `cases/*/case.yaml` is forbidden.
2. **An "affected" verdict must be backed by a PoC that replayed successfully on a fresh rehost
   instance** (poc/verify.md); verifying in the same session that produced the trigger input is forbidden.
3. **Subagent return format is fixed**: result file path + suggested next state. Subagents must not
   transition the state machine themselves.

## Runtime Environment Conventions

- Baseline comparison uses FirmAE (standalone Docker deployment + separate postgres, see skill `firmae-ops`)
- The project runs inside a container (tools like qemu-img exist only there); operate via `docker exec firmverdict ...`
- The FortiGate rehost recipe is in skill `forti-rehost`
- Repair primitive library: `.claude/skills/rehost-primitives/SKILL.md` — **on any rehost failure, consult the library first**; case closure must run the provenance-distillation flow (new failure modes go into the library + reused entries are annotated with their source vendor)
- Port conventions: when multiple cases run in parallel, each case uses its own port range; check for occupancy before starting
- Long-running tasks go in tmux sessions or background jobs; never block the foreground

## Working Notes

- Advance each case one state at a time; before advancing, read the current state and attempt counters in `cases/<id>/case.yaml`
- Acceptance checklists for each milestone are in `docs/checklist-MS*.md`; tick items off as they are completed
- Human-intervention events (triggers of the manual state) must be recorded in case.yaml notes — they are a core paper metric
- Case selection criteria are in `docs/selection-criteria.md`
