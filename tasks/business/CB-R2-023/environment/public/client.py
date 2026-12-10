"""Generic real-product HTTP transport. No business rule, transition or answer logic."""
import argparse
import datetime
import json
import os
import urllib.error
import urllib.request
from pathlib import Path


class NativeClient:
    def __init__(self, auth_path, trace_path):
        self.auth = json.loads(Path(auth_path).read_text())
        self.trace = Path(trace_path)
        self.trace.parent.mkdir(parents=True, exist_ok=True)

    def request(self, method, path, payload=None):
        if not path.startswith('/') or path.startswith('//'):
            raise ValueError('Use an absolute native API path')
        headers = {'Authorization': 'token ' + self.auth['api_key'] + ':' + self.auth['api_secret'],
                   'X-Frappe-Site-Name': self.auth['site'], 'Content-Type': 'application/json'}
        req = urllib.request.Request(self.auth['base_url'] + path,
                                     data=json.dumps(payload).encode() if payload is not None else None,
                                     headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=90) as response:
                status, raw = response.status, response.read().decode()
        except urllib.error.HTTPError as error:
            status, raw = error.code, error.read().decode()
        for value in (self.auth['api_key'], self.auth['api_secret']):
            raw = raw.replace(value, '[REDACTED]')
        try:
            body = json.loads(raw)
        except ValueError:
            body = {'raw': raw}
        entry = {'time': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'kind': 'native_api',
                 'method': method, 'path': path, 'payload': payload, 'http_status': status, 'response': body}
        with self.trace.open('a') as stream:
            stream.write(json.dumps(entry, ensure_ascii=False) + '\n')
        if status >= 400:
            raise RuntimeError(json.dumps({'http_status': status, 'response': body}, ensure_ascii=False))
        return body


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('method', choices=['GET', 'POST', 'PUT', 'DELETE'])
    parser.add_argument('path')
    parser.add_argument('payload', nargs='?')
    parser.add_argument('--auth', default=os.environ.get('CWB_AUTH_FILE', '/workspace/auth.json'))
    parser.add_argument('--trace', default='/workspace/out/native-api.jsonl')
    args = parser.parse_args()
    print(json.dumps(NativeClient(args.auth, args.trace).request(args.method, args.path,
                     json.loads(args.payload) if args.payload else None), ensure_ascii=False))
