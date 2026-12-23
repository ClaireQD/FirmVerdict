#!/usr/bin/env python3
"""Firmware download source adapters: unified UA/retries/SHA256 recording.

Usage:
  python tools/firmware_sources.py fetch --url <url> --to cases/<id>/firmware/ [--name img.zip]
  python tools/firmware_sources.py extract --image <img> --to cases/<id>/firmware/   # binwalk -Me
"""
import argparse
import hashlib
import os
import subprocess
import sys
import time

UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 firmwareverdict/0.1'


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def fetch(url, to, name=None):
    os.makedirs(to, exist_ok=True)
    dest = os.path.join(to, name or os.path.basename(url.split('?')[0]) or 'firmware.bin')
    for attempt in range(3):
        rc = subprocess.run(
            ['curl', '-L', '-A', UA, '--max-time', '600', '--retry', '2', '-o', dest, url],
            capture_output=True).returncode
        if rc == 0 and os.path.getsize(dest) > 1024:
            digest = sha256(dest)
            with open(os.path.join(to, 'manifest.yaml'), 'a', encoding='utf-8') as f:
                f.write(f'- file: {os.path.basename(dest)}\n  url: {url}\n'
                        f'  sha256: {digest}\n  size: {os.path.getsize(dest)}\n'
                        f'  fetched_at: {time.strftime("%Y-%m-%dT%H:%M:%S")}\n')
            print(f'OK: {dest} sha256={digest}')
            return dest
        time.sleep(5)
    sys.exit(f'ERROR: download failed after 3 attempts {url}')


def extract(image, to):
    rc = subprocess.run(['binwalk', '-Me', '--directory', to, image]).returncode
    # Locate the extracted rootfs
    rootfs = None
    for root, dirs, _ in os.walk(to):
        for d in dirs:
            if d.endswith(('squashfs-root', 'rootfs', '_extracted')) or \
               os.path.isdir(os.path.join(root, d, 'bin')):
                if os.path.isdir(os.path.join(root, d, 'bin')) or d == 'squashfs-root':
                    rootfs = os.path.join(root, d)
                    break
    print(('OK: ' if rc == 0 else 'WARN: ') + f'binwalk exit code {rc}, rootfs~{rootfs}')
    return rc, rootfs


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('fetch'); p.add_argument('--url', required=True)
    p.add_argument('--to', required=True); p.add_argument('--name')
    p = sub.add_parser('extract'); p.add_argument('--image', required=True)
    p.add_argument('--to', required=True)
    a = ap.parse_args()
    if a.cmd == 'fetch':
        fetch(a.url, a.to, a.name)
    else:
        extract(a.image, a.to)


if __name__ == '__main__':
    main()
