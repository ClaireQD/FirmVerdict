#!/usr/bin/env python3
"""Function-level diff between pre- and post-patch versions (BinDiff-style thin implementation).

Usage:
  python tools/diff_funcs.py --old <vuln_bin> --new <fixed_bin> [--project diff_x]
Output: list of functions that disappeared or changed significantly in the new version
(candidates = functions touched by the patch).
"""
import argparse
import subprocess
import sys

from ghidra_headless import _run, PROJ_ROOT


def list_funcs(binary, project):
    import os, hashlib
    out = os.path.join('/tmp', f'funcs_{hashlib.md5(binary.encode()).hexdigest()[:8]}.txt')
    rc = _run(binary, project, 'fv_listfuncs.py', [out])
    if rc != 0:
        sys.exit(f'ERROR: listfuncs failed for {binary}')
    funcs = {}
    with open(out, encoding='utf-8') as f:
        for line in f:
            parts = line.strip().split('\t')
            if len(parts) >= 2:
                funcs.setdefault(parts[0], set()).add(parts[1])  # name -> {sizes/addr}
    return funcs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--old', required=True); ap.add_argument('--new', required=True)
    ap.add_argument('--project', default='fv_diff')
    a = ap.parse_args()
    old = list_funcs(a.old, a.project + '_old')
    new = list_funcs(a.new, a.project + '_new')
    removed = sorted(set(old) - set(new))
    added = sorted(set(new) - set(old))
    print('== Functions present only in the vulnerable version (patch may have deleted/renamed them) ==')
    for f in removed: print('  -', f)
    print('== Functions present only in the fixed version (patch may have added checks) ==')
    for f in added: print('  +', f)
    print('== Hint ==\nRenames/refactors cause false positives; for each removed function, use ghidra_headless decompile to compare against the same logic in the new version.')


if __name__ == '__main__':
    main()
