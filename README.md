# FirmVerdict

A multi-agent system for automated, CVE-driven verification of firmware N-days: given a CVE
advisory and a firmware image, it automatically performs firmware acquisition →
rehosting environment setup (L0–L4 levitation) → semantic extraction and vulnerability
location → directed exploration → PoC generation and verification → a three-valued
verdict report (affected / not affected / undetermined).

## Quick Start (Linux server)

```bash
# 0. Requirements: Ubuntu 22.04, Docker, access to an LLM API (configure HTTPS_PROXY first if needed)
# 1. Install dependencies and FirmAE (see docs/checklist-MS0.md)
./bootstrap.sh
# 2. Activate the environment
source .venv/bin/activate
# 3. Start Claude Code (orchestrator)
claude
```

## Architecture Overview

| Module | Scope | Responsible Agent |
|---|---|---|
| CM1 | Firmware acquisition and extraction | firmware-acquirer |
| CM2 | Service-level rehosting (L0–L4 levitation + LLM repair loop) | rehost-engineer |
| CM3 | Advisory semantic extraction + vulnerability function location | advisory-analyst + binary-locator |
| CM4 | Directed exploration (spec-driven direct-write first, AFL++ as second line) | directed-fuzzer |
| CM5 | PoC minimization and verification + three-valued verdict report | poc-forge + judge-reporter |

Seven subagents are orchestrated by the orchestrator (Claude Code) and communicate only through
schema-validated artifact files; all state transitions go through the `tools/case.py`
state-machine bus (enforced by a PreToolUse hook).

## Repository Layout

- `CLAUDE.md` — orchestrator contract (three iron rules + case state machine)
- `.claude/agents/` — definitions of the 7 subagents
- `.claude/skills/` — operation manuals: FirmAE ops / state machine / Ghidra batch analysis / NVD queries / FortiGate rehost / repair-primitive library (40 entries, with provenance)
- `tools/` — in-house CLI (`case.py` is the sole state-write channel; the rest cover CPE matching, Ghidra headless, NVD client, PoC minimization, service probing, etc.)
- `schema/` — three JSON Schemas: case / targets / verdict
- `advisory/` — spec format for advisory semantic extraction
- `docker/`, `docker-compose.yml` — runtime container environment
- `docs/` — milestone acceptance checklists (MS0–MS5), architecture decision records, case selection criteria

## State Machine Operations

```bash
python tools/case.py init cases/CVE-2020-9054__zyxel_nas210 --cve CVE-2020-9054 --device "Zyxel NAS210"
python tools/case.py status cases/CVE-2020-9054__zyxel_nas210
python tools/case.py set-state cases/CVE-2020-9054__zyxel_nas210 acquiring --reason "starting firmware download"
python tools/case.py log cases/CVE-2020-9054__zyxel_nas210 "FirmAE instance created successfully"
python tools/case.py list
```

## Case State Machine

```
new → acquiring → extracted → rehosting → analyzing → exploring → verifying → verdicted
      └──────fail──────┴──────────┴───────────┴───────────┴───────────┴──────→ failed
```

- Only `tools/case.py set-state` can transition states (validated by a PreToolUse hook).
- failed is not terminal: the retry / change-strategy / manual branches are arbitrated by the orchestrator.
- The convergence condition for rehosting is L4 (the target service is interactive), not boot.

## Notes

- This repository currently contains only the system code and operation manuals; the case dataset
  (`cases/`, 35 CVE-firmware pairs with their evidence packages) and firmware images are released separately.
- All firmware analysis and vulnerability reproduction must be performed in an isolated lab rehosting
  environment; never touch any third-party infrastructure.
