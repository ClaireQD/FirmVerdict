#!/usr/bin/env python3
"""FirmVerdict case state-machine bus -- the only entry point allowed to modify case.yaml.

Usage:
  python tools/case.py init <case_dir> --cve CVE-XXXX-YYYY --device "Model"
  python tools/case.py status <case_dir>
  python tools/case.py set-state <case_dir> <new_state> --reason "..."
  python tools/case.py set-verdict <case_dir> affected|not_affected|undetermined --reason "..."
  python tools/case.py log <case_dir> "message"
  python tools/case.py list
"""
import argparse
import datetime
import json
import os
import sys

import yaml

# States and legal transition graph (consistent with CLAUDE.md §state machine)
STATES = ['new', 'acquiring', 'extracted', 'rehosting', 'analyzing',
          'exploring', 'verifying', 'verdicted', 'failed', 'manual']
TRANSITIONS = {
    'new':        {'acquiring'},
    'acquiring':  {'extracted', 'failed'},
    'extracted':  {'rehosting', 'failed'},
    'rehosting':  {'analyzing', 'verdicted', 'failed'},
    'analyzing':  {'exploring', 'failed'},
    'exploring':  {'verifying', 'failed'},
    'verifying':  {'verdicted', 'exploring', 'failed'},
    'failed':     {'manual', 'acquiring', 'extracted', 'rehosting',
                   'analyzing', 'exploring', 'verifying'},
    'manual':     {'acquiring', 'extracted', 'rehosting', 'analyzing',
                   'exploring', 'verifying', 'failed'},
    'verdicted':  set(),
}
TERMINAL = {'verdicted'}
# Max entries allowed per state (rejected when attempts exceeded; force failed/manual arbitration)
MAX_ATTEMPTS = {'acquiring': 2, 'extracted': 2, 'rehosting': 3,
                'analyzing': 2, 'exploring': 2, 'verifying': 2}
VERDICTS = {'affected', 'not_affected', 'undetermined'}

CASE_FILE = 'case.yaml'


def _load(case_dir):
    path = os.path.join(case_dir, CASE_FILE)
    if not os.path.isfile(path):
        sys.exit(f'ERROR: {path} does not exist (run init first)')
    with open(path, encoding='utf-8') as f:
        return path, yaml.safe_load(f) or {}


def _save(path, data):
    with open(path, 'w', encoding='utf-8') as f:
        yaml.safe_dump(data, f, allow_unicode=True, sort_keys=False)


def _now():
    return datetime.datetime.now().isoformat(timespec='seconds')


def cmd_init(args):
    case_dir = args.case_dir.rstrip('/\\')
    os.makedirs(case_dir, exist_ok=True)
    path = os.path.join(case_dir, CASE_FILE)
    if os.path.exists(path):
        sys.exit(f'ERROR: {path} already exists')
    for sub in ('advisory', 'firmware', 'rehost', 'exploration', 'poc'):
        os.makedirs(os.path.join(case_dir, sub), exist_ok=True)
        open(os.path.join(case_dir, sub, '.gitkeep'), 'a').close()
    data = {
        'case_id': os.path.basename(case_dir),
        'cve': args.cve,
        'device': args.device,
        'state': 'new',
        'attempts': {},
        'budget': {'exploring_minutes': 60, 'rehost_rounds': 3},
        'verdict': None,
        'manual_count': 0,
        'history': [{'at': _now(), 'from': None, 'to': 'new',
                     'reason': 'init'}],
        'notes': [],
    }
    _save(path, data)
    print(f'OK: case skeleton created {case_dir} (state=new)')


def cmd_status(args):
    _, data = _load(args.case_dir)
    print(json.dumps(data, ensure_ascii=False, indent=2))


def cmd_set_state(args):
    path, data = _load(args.case_dir)
    cur, new = data['state'], args.new_state
    if new not in STATES:
        sys.exit(f'ERROR: unknown state {new} (valid: {STATES})')
    if new not in TRANSITIONS.get(cur, set()):
        sys.exit(f'ERROR: illegal transition {cur} -> {new}.\n'
                 f'  Legal exits from {cur}: {sorted(TRANSITIONS[cur])}\n'
                 f'  For retry/strategy change, go through failed first; the orchestrator arbitrates.')
    if cur in TERMINAL:
        sys.exit(f'ERROR: {cur} is a terminal state, cannot transition')
    if new in MAX_ATTEMPTS:
        done = data['attempts'].get(new, 0) + 1
        if done > MAX_ATTEMPTS[new]:
            sys.exit(f'ERROR: {new} has reached max attempts {MAX_ATTEMPTS[new]}, '
                     f'switch to failed/manual and let the orchestrator change strategy')
        data['attempts'][new] = done
    if new == 'manual':
        data['manual_count'] = data.get('manual_count', 0) + 1
    data['history'].append({'at': _now(), 'from': cur, 'to': new,
                            'reason': args.reason or ''})
    data['state'] = new
    _save(path, data)
    print(f'OK: {data["case_id"]}: {cur} -> {new}'
          + (f' (attempt {data["attempts"].get(new)})' if new in MAX_ATTEMPTS else ''))


def cmd_set_verdict(args):
    path, data = _load(args.case_dir)
    if data['state'] != 'verdicted':
        sys.exit('ERROR: only cases with state=verdicted can record a final verdict (set-state verdicted first)')
    if args.verdict not in VERDICTS:
        sys.exit(f'ERROR: verdict must be one of {sorted(VERDICTS)}')
    if args.verdict == 'affected' and not args.poc:
        sys.exit('ERROR: verdicting affected requires --poc <path to poc/verify.md> (iron rule 2)')
    data['verdict'] = {'value': args.verdict, 'poc': args.poc or '',
                       'reason': args.reason or '', 'at': _now()}
    data['notes'].append(f'[{_now()}] verdict={args.verdict}: {args.reason or ""}')
    _save(path, data)
    print(f'OK: {data["case_id"]} final verdict = {args.verdict}')


def cmd_log(args):
    path, data = _load(args.case_dir)
    data['notes'].append(f'[{_now()}] {args.message}')
    _save(path, data)
    print(f'OK: logged')


def cmd_list(args):
    root = args.cases_root or 'cases'
    if not os.path.isdir(root):
        print('(no cases directory)'); return
    for name in sorted(os.listdir(root)):
        p = os.path.join(root, name, CASE_FILE)
        if os.path.isfile(p):
            with open(p, encoding='utf-8') as f:
                d = yaml.safe_load(f) or {}
            v = (d.get('verdict') or {}).get('value', '-')
            print(f'{name}\tstate={d.get("state")}\tverdict={v}\t'
                  f'manual={d.get("manual_count", 0)}')


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)

    p = sub.add_parser('init'); p.add_argument('case_dir')
    p.add_argument('--cve', required=True); p.add_argument('--device', required=True)
    p.set_defaults(fn=cmd_init)

    p = sub.add_parser('status'); p.add_argument('case_dir'); p.set_defaults(fn=cmd_status)

    p = sub.add_parser('set-state'); p.add_argument('case_dir')
    p.add_argument('new_state'); p.add_argument('--reason', default='')
    p.set_defaults(fn=cmd_set_state)

    p = sub.add_parser('set-verdict'); p.add_argument('case_dir')
    p.add_argument('verdict'); p.add_argument('--poc', default='')
    p.add_argument('--reason', default='')
    p.set_defaults(fn=cmd_set_verdict)

    p = sub.add_parser('log'); p.add_argument('case_dir')
    p.add_argument('message'); p.set_defaults(fn=cmd_log)

    p = sub.add_parser('list'); p.add_argument('--cases-root', default='cases')
    p.set_defaults(fn=cmd_list)

    args = ap.parse_args()
    args.fn(args)


if __name__ == '__main__':
    main()
