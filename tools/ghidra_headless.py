#!/usr/bin/env python3
"""Ghidra headless wrapper: analyze / decompile / search / listfuncs.

See skill ghidra-batch for usage. Ghidra lives at /opt/ghidra (inside the container).
"""
import argparse
import os
import subprocess
import sys

GHIDRA = os.environ.get('GHIDRA_HOME', '/opt/ghidra')
HEADLESS = os.path.join(GHIDRA, 'support', 'analyzeHeadless')
PROJ_ROOT = os.environ.get('FV_GHIDRA_PROJ', '/raid5/file/ghidra_projects')
SCRIPTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ghidra_scripts')


def _run(binary, project, script, post_args, extra=None):
    os.makedirs(PROJ_ROOT, exist_ok=True)
    cmd = [HEADLESS, PROJ_ROOT, project, '-import', binary, '-scriptPath', SCRIPTS,
           '-postScript', script] + post_args + ['-deleteProject' if extra == 'delete' else '-noanalysis' if extra == 'noanalysis' else '-max-cpu', '4']
    if extra is None:
        cmd = [HEADLESS, PROJ_ROOT, project, '-import', binary, '-scriptPath', SCRIPTS,
               '-postScript', script] + post_args
    print(' '.join(cmd))
    return subprocess.run(cmd).returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['analyze', 'decompile', 'search', 'listfuncs'])
    ap.add_argument('--binary', required=True)
    ap.add_argument('--project', required=True)
    ap.add_argument('--function'); ap.add_argument('--string')
    ap.add_argument('--out')
    a = ap.parse_args()
    if a.cmd == 'analyze':
        rc = _run(a.binary, a.project, 'fv_analyze.py', [])
    elif a.cmd == 'decompile':
        if not a.function: sys.exit('--function is required')
        rc = _run(a.binary, a.project, 'fv_decompile.py', [a.function, a.out or 'decomp.c'])
    elif a.cmd == 'search':
        if not a.string: sys.exit('--string is required')
        rc = _run(a.binary, a.project, 'fv_search.py', [a.string])
    else:
        rc = _run(a.binary, a.project, 'fv_listfuncs.py', [a.out or 'funcs.txt'])
    sys.exit(rc)


if __name__ == '__main__':
    main()
