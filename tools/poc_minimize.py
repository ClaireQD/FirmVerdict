#!/usr/bin/env python3
"""ddmin minimization: field-deletion reduction of structured trigger requests while keeping the "signal" unchanged.

Usage:
  python tools/poc_minimize.py --steps req.json --host 1.2.3.4 --port 80 \
      --signal-regex "uid=0\\(root\\)" --out minimized.json
Signal = last step's response matches --signal-regex; after deleting a field, all steps are re-run to verify.
"""
import argparse
import copy
import json
import re

from session_client import run_steps


def test(steps, host, port, ssl, sig_re):
    try:
        recs = run_steps(host, port, ssl, steps)
        body = recs[-1].get('body_head', '') + str(recs[-1].get('status', ''))
        return bool(re.search(sig_re, body))
    except Exception:
        return False


def minimize(steps, host, port, ssl, sig_re):
    """Two-level ddmin: first remove steps, then remove data fields/headers within each step."""
    cur = copy.deepcopy(steps)
    assert test(cur, host, port, ssl, sig_re), 'initial steps do not reproduce the signal; fix the trigger before minimizing'

    def try_remove_step(s):
        cand = [x for x in cur if x is not s]
        if len(cand) >= 1 and test(cand, host, port, ssl, sig_re):
            cur[:] = cand; return True
        return False

    changed = True
    while changed:
        changed = False
        for s in list(cur):
            if try_remove_step(s):
                changed = True; break
        # Field level
        for s in list(cur):
            for key in ('headers', 'data'):
                d = s.get(key)
                if not isinstance(d, dict): continue
                for k in list(d):
                    saved = d.pop(k)
                    if not test(cur, host, port, ssl, sig_re):
                        d[k] = saved
                    else:
                        changed = True
    return cur


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--steps', required=True); ap.add_argument('--host', required=True)
    ap.add_argument('--port', required=True); ap.add_argument('--ssl', action='store_true')
    ap.add_argument('--signal-regex', required=True); ap.add_argument('--out', default='minimized.json')
    a = ap.parse_args()
    with open(a.steps, encoding='utf-8') as f:
        spec = json.load(f)
    steps = spec['steps'] if isinstance(spec, dict) else spec
    out = minimize(steps, a.host, int(a.port), a.ssl, a.signal_regex)
    with open(a.out, 'w', encoding='utf-8') as f:
        json.dump({'steps': out}, f, ensure_ascii=False, indent=2)
    print(f'OK: {len(steps)} steps -> {len(out)} steps, saved {a.out}')


if __name__ == '__main__':
    main()
