#!/usr/bin/env python3
"""PreToolUse hook: enforces that case.yaml is only modified via tools/case.py.

Reads the Claude Code hook JSON from stdin and checks whether Edit/Write/Bash
attempts to bypass case.py and write cases/*/case.yaml directly; blocks if so (exit 2).
"""
import json
import re
import sys

FORBIDDEN_EDIT = re.compile(r'cases/[^/\'"]+/case\.yaml')
FORBIDDEN_BASH = re.compile(
    r'(>|>>|sed\s+-i|tee\s+|python[^|]*-c[^|]*open\()[^;|]*cases/[^/\'" ]+/case\.yaml'
    r'|case\.yaml[^;|]*(>|>>|sed\s+-i|tee\s+)'
)


def main():
    try:
        event = json.load(sys.stdin)
    except Exception:
        return 0  # do not block on parse failure; fall back to other mechanisms
    tool = event.get('tool_name', '')
    inp = event.get('tool_input', {}) or {}
    target = json.dumps(inp, ensure_ascii=False)
    blocked = None
    if tool in ('Edit', 'Write', 'NotebookEdit'):
        if FORBIDDEN_EDIT.search(target):
            blocked = ('Iron rule 1: case.yaml may only be modified via `python tools/case.py set-state|set-verdict|log`; '
                       'direct Edit/Write is forbidden.')
    elif tool == 'Bash':
        cmd = inp.get('command', '')
        if FORBIDDEN_BASH.search(cmd) and 'tools/case.py' not in cmd:
            blocked = ('Iron rule 1: detected an attempt to modify case.yaml by bypassing case.py with shell redirection/sed. '
                       'Use `python tools/case.py ...` instead.')
    if blocked:
        print(json.dumps({'decision': 'block', 'reason': blocked}, ensure_ascii=False))
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
