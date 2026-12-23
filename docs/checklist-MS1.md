# MS1 Acceptance Checklist: Case Library + State Machine in Place (End of Week 1)

- [ ] The three schemas in schema/ match the actual behavior of tools/case.py
- [ ] `cases/_catalog.yaml` is created with 3 cases registered (including 1 "matches but compiled-out" negative)
- [ ] 3 case skeletons created by `python tools/case.py init`
- [ ] PreToolUse hook is effective: intentionally editing case.yaml with Edit is blocked (test once in a Claude Code session)
- [ ] Illegal state transitions are blocked: e.g. `new → exploring` errors out
- [ ] Attempt cap is effective: repeated set-state on the same state beyond the limit errors and requires going through failed
- [ ] The firmware-acquirer agent completes `new → acquiring → extracted` automatically for the 2nd CVE (zero human effort)
- [ ] `case.py list` outputs a status overview of all 3 cases

Pass criteria: the orchestrator runs the 2nd CVE from new to extracted with zero human intervention.
