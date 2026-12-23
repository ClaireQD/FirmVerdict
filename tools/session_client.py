#!/usr/bin/env python3
"""HTTP session client: login flows, session persistence, request replay and response logging.

Usage (called by directed-fuzzer / poc-forge, also importable as a library):
  python tools/session_client.py replay --file req.json --host 192.168.0.1 --log resp.json
req.json format:
  {"steps": [
     {"name":"login","method":"POST","path":"/login.cgi","data":{"user":"admin","pass":"..."}},
     {"name":"trigger","method":"POST","path":"/goform/x","data":{"cmd":"id`...`"},
      "headers":{"X-Extra":"1"}}
  ]}
data supports {"$raw": "..."} for raw bodies; responses are logged one by one to --log.
"""
import argparse
import base64
import json


def send(host, port, ssl, method, path, headers=None, data=None, raw=None, timeout=10, session=None):
    import urllib.request
    import urllib.parse
    import ssl as ssl_mod
    url = f"{'https' if ssl else 'http'}://{host}:{port}{path}"
    body = None
    if raw is not None:
        body = raw.encode() if isinstance(raw, str) else raw
    elif data is not None:
        body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=body, method=method.upper())
    for k, v in (headers or {}).items():
        req.add_header(k, v.replace('{{b64}}', '') if isinstance(v, str) else v)
    if session:
        for k, v in session.get('headers', {}).items():
            req.add_header(k, v)
    ctx = ssl_mod._create_unverified_context() if ssl else None
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        resp_body = r.read(65536)
        return r.status, dict(r.headers), resp_body


def run_steps(host, port, ssl, steps, log_path=None, session=None):
    """Run steps sequentially, returning [records]; supports {"set_session_header": {k:v}} steps."""
    records = []
    for st in steps:
        if 'set_session_header' in st:
            session = session or {'headers': {}}
            session['headers'].update(st['set_session_header'])
            records.append({'name': st.get('name', 'set_session'), 'event': 'session updated'})
            continue
        status, headers, body = send(host, port, ssl, st['method'], st['path'],
                                     st.get('headers'), st.get('data'), st.get('$raw') or st.get('raw'))
        rec = {'name': st.get('name', ''), 'status': status, 'body_head': body[:2000].decode('utf-8', 'replace')}
        records.append(rec)
        print(f"[{st.get('name','')}] {st['method']} {st['path']} -> {status}")
        # Auto-capture Set-Cookie into the session
        for h, v in headers.items():
            if h.lower() == 'set-cookie':
                session = session or {'headers': {}}
                session['headers']['Cookie'] = v.split(';')[0]
    if log_path:
        with open(log_path, 'w', encoding='utf-8') as f:
            json.dump(records, f, ensure_ascii=False, indent=2)
        print(f'responses logged: {log_path}')
    return records


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['replay'])
    ap.add_argument('--file', required=True, help='steps JSON file')
    ap.add_argument('--host', required=True); ap.add_argument('--port', required=True)
    ap.add_argument('--ssl', action='store_true')
    ap.add_argument('--log')
    a = ap.parse_args()
    with open(a.file, encoding='utf-8') as f:
        spec = json.load(f)
    run_steps(a.host, int(a.port), a.ssl, spec['steps'], a.log)


if __name__ == '__main__':
    main()
