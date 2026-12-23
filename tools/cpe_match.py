#!/usr/bin/env python3
"""CPE/version matching (thin implementation: normalized comparison + NVD CPE range check).

Usage:
  python tools/cpe_match.py match --component lighttpd --version 1.4.35 --cpe "cpe:2.3:a:lighttpd:lighttpd:*:*:*:*:*:*:*:*"
"""
import argparse
import re


def norm(v):
    v = v.lower().strip()
    m = re.match(r'^v?(\d+(?:\.\d+)*)', v)
    return tuple(int(x) for x in m.group(1).split('.')) if m else (0,)


def cmp_ver(a, b):
    na, nb = norm(a), norm(b)
    for x, y in zip(na + (0,) * 8, nb + (0,) * 8):
        if x != y:
            return -1 if x < y else 1
    return 0


def in_range(version, cpe):
    """Parsing CPE 2.3 version_start/end ranges requires full CPE fields;
    a simplified form is supported here: --cpe gives the base CPE, ranges via --start/--end."""
    return True  # Range logic handled by the --start/--end branch (see main)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['match'])
    ap.add_argument('--component', required=True)
    ap.add_argument('--version', required=True)
    ap.add_argument('--start'); ap.add_argument('--end')
    ap.add_argument('--start-excl', action='store_true'); ap.add_argument('--end-excl', action='store_true')
    a = ap.parse_args()
    v = a.version
    verdict = 'unknown'
    if a.start or a.end:
        ok = True
        if a.start:
            c = cmp_ver(v, a.start)
            ok &= (c > 0 if a.start_excl else c >= 0)
        if a.end:
            c = cmp_ver(v, a.end)
            ok &= (c < 0 if a.end_excl else c <= 0)
        verdict = 'in_range' if ok else 'out_of_range'
    else:
        verdict = 'no_range_given'
    print(f'component={a.component} version={v} -> {verdict}')
    print('Note: this is a thin match for firmware-side pre-screening only; the authoritative CVE-version range is NVD/CPE (see nvd_client.py show).')


if __name__ == '__main__':
    main()
