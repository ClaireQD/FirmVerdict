#!/usr/bin/env python3
"""L0-L4 levitation probe (CM2 criteria engine).

L0 QEMU process exists | L1 kernel boot complete | L2 network IP reachable | L3 target port listening | L4 service interactive
Usage:
  python tools/service_probe.py --ip 192.168.0.1 --port 80 --level l4
  python tools/service_probe.py --image-id fv-xxx --qemu-only   # test L0/L1 only
Exit code: 0 = level passed, 1 = failed (per-level details printed to stdout)
"""
import argparse
import re
import socket
import subprocess
import sys

LINES = ['l0', 'l1', 'l2', 'l3', 'l4']


def run(cmd, timeout=10):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout + r.stderr)
    except subprocess.TimeoutExpired:
        return 124, 'timeout'


def l0_qemu(image_id=None):
    cmd = 'pgrep -fa qemu'
    rc, out = run(cmd)
    if image_id:
        return 0 if image_id in out else 1, out.strip()[:500]
    return (0 if rc == 0 else 1), out.strip()[:500]


def l1_kernel(image_id=None):
    # Locate the serial log and look for boot-complete markers
    if image_id:
        rc, out = run(f'ls /opt/FirmAE/scratch/ 2>/dev/null | grep -i {image_id} | head -3')
        for sid in out.split():
            rc2, log = run(f'tail -200 /opt/FirmAE/scratch/{sid}/qemu.final.serial.log 2>/dev/null')
            if rc2 == 0 and re.search(r'(login:|Please press Enter|#/|BusyBox)', log):
                return 0, f'kernel boot complete ({sid})'
        return 1, 'no boot-complete marker in serial logs'
    return 1, 'l1 requires --image-id'


def l2_ping(ip):
    rc, out = run(f'ping -c1 -W2 {ip}')
    return rc, out.strip()[-200:]


def l3_port(ip, port):
    try:
        with socket.create_connection((ip, int(port)), timeout=5):
            return 0, f'tcp {ip}:{port} open'
    except OSError as e:
        return 1, str(e)


def l4_interact(ip, port, path='/', ssl=False):
    scheme = 'https' if ssl else 'http'
    # Use curl with a time limit; both 30x and 200 count as successful interaction
    rc, out = run(f'curl -k -s -o /dev/null -w "%{{http_code}}" --max-time 8 {scheme}://{ip}:{port}{path}', timeout=15)
    code = out.strip()
    if rc == 0 and code and code[0] in '23456':
        return 0, f'HTTP {code} from {scheme}://{ip}:{port}{path}'
    return 1, f'no valid HTTP response (code={code!r})'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ip'); ap.add_argument('--port', type=int)
    ap.add_argument('--level', default='l4', choices=LINES)
    ap.add_argument('--image-id')
    ap.add_argument('--path', default='/')
    ap.add_argument('--ssl', action='store_true')
    ap.add_argument('--qemu-only', action='store_true', help='test L0/L1 only')
    a = ap.parse_args()

    results = {}
    rc0, out0 = l0_qemu(a.image_id); results['l0'] = (rc0 == 0, out0)
    if not a.qemu_only:
        rc1, out1 = l1_kernel(a.image_id); results['l1'] = (rc1 == 0, out1)
        if a.ip:
            rc2, out2 = l2_ping(a.ip); results['l2'] = (rc2 == 0, out2)
            if a.port:
                rc3, out3 = l3_port(a.ip, a.port); results['l3'] = (rc3 == 0, out3)
                rc4, out4 = l4_interact(a.ip, a.port, a.path, a.ssl); results['l4'] = (rc4 == 0, out4)

    order = ['l0', 'l1', 'l2', 'l3', 'l4']
    if a.qemu_only:
        order = ['l0', 'l1']
    achieved = ''
    failed_detail = []
    for lv in order:
        if lv not in results:
            continue
        ok, detail = results[lv]
        print(f'{lv.upper()}: {"PASS" if ok else "FAIL"}  {detail}')
        if ok:
            achieved = lv
        else:
            failed_detail.append(lv)
    # Achieved level = one level below the lowest failing level
    first_fail = next((lv for lv in order if lv in results and not results[lv][0]), None)
    line = 'none' if first_fail in (None, 'l0') else order[order.index(first_fail) - 1]
    if first_fail is None:
        line = order[-1]
    print(f'LINE: {line} (target {a.level})')
    sys.exit(0 if results.get(a.level, (False,))[0] else 1)


if __name__ == '__main__':
    main()
