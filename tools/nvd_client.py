#!/usr/bin/env python3
"""NVD API 2.0 client with sqlite cache (24h) and rate limiting.

Usage:
  python tools/nvd_client.py fetch CVE-2020-9054 [--out nvd.json]
  python tools/nvd_client.py show  CVE-2020-9054
  python tools/nvd_client.py refs  CVE-2020-9054
"""
import argparse
import json
import os
import sqlite3
import sys
import time
import urllib.request

API = 'https://services.nvd.nist.gov/rest/json/cves/2.0?cveId={}'
CACHE = os.path.join(os.path.dirname(__file__), 'nvd_cache.sqlite')
TTL = 24 * 3600
MIN_INTERVAL = 6.5  # rate limit without API key: 5 req/30s


def _db():
    conn = sqlite3.connect(CACHE)
    conn.execute('CREATE TABLE IF NOT EXISTS cache(cve TEXT PRIMARY KEY, ts REAL, body TEXT)')
    return conn


def fetch(cve_id, api_key=None):
    conn = _db()
    row = conn.execute('SELECT ts, body FROM cache WHERE cve=?', (cve_id,)).fetchone()
    if row and time.time() - row[0] < TTL:
        return json.loads(row[1])
    time.sleep(MIN_INTERVAL)  # rate limit
    req = urllib.request.Request(API.format(cve_id), headers={'User-Agent': 'firmverdict/0.1'})
    if api_key or os.environ.get('NVD_API_KEY'):
        req.add_header('apiKey', api_key or os.environ['NVD_API_KEY'])
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    conn.execute('INSERT OR REPLACE INTO cache VALUES(?,?,?)', (cve_id, time.time(), json.dumps(body)))
    conn.commit()
    return body


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['fetch', 'show', 'refs'])
    ap.add_argument('cve')
    ap.add_argument('--out')
    a = ap.parse_args()
    try:
        data = fetch(a.cve)
    except Exception as e:
        sys.exit(f'ERROR: NVD query failed: {e} (see skill nvd-query for the fallback path)')
    vulns = data.get('vulnerabilities', [])
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f'OK: saved {a.out}')
        return
    if not vulns:
        print('(no NVD record for this CVE)'); return
    c = vulns[0]['cve']
    if a.cmd == 'show':
        descs = [d['value'] for d in c['descriptions'] if d['lang'] == 'en']
        print(c['id'], '\n', descs[0] if descs else '')
        for ref in c.get('references', []):
            tags = ','.join(ref.get('tags', []))
            print(f'  REF [{"tags" and tags}] {ref["url"]}')
    else:  # refs
        for ref in c.get('references', []):
            print(f'{",".join(ref.get("tags", [])) or "untagged"}\t{ref["url"]}')


if __name__ == '__main__':
    main()
