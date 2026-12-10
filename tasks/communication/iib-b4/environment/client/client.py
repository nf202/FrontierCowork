"""Agent-facing CLI and newline-delimited MCP stdio bridge; no private assets."""
import json
import os
import sys
import urllib.request
import urllib.error


def request(path, payload):
    req = urllib.request.Request(os.environ.get('COWORK_URL', 'http://workbench:8765')+path,
        json.dumps(payload, ensure_ascii=False).encode(),
        {'Content-Type':'application/json', 'Authorization':'Bearer cowork-isolated-trial'})
    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            raw = response.read()
    except urllib.error.HTTPError as e:
        raw = e.read()
    return json.loads(raw) if raw else None


if __name__ == '__main__':
    if sys.argv[1:] == ['--stdio']:
        for line in sys.stdin:
            try:
                payload = json.loads(line)
                response = request('/mcp', payload)
                if response is not None:
                    print(json.dumps(response, ensure_ascii=False), flush=True)
            except Exception as e:
                print(str(e), file=sys.stderr, flush=True)
    else:
        args = sys.argv[1:]
        if not args:
            raise SystemExit('Usage: cowork tools | cowork context | cowork call TOOL JSON')
        if args == ['tools']:
            result = request('/mcp', {'jsonrpc':'2.0','id':1,'method':'tools/list'})['result']
        elif args == ['context']:
            result = request('/v1/call', {'name':'context','arguments':{}})
        elif len(args) in (2, 3) and args[0] == 'call':
            result = request('/v1/call', {'name':args[1], 'arguments':json.loads(args[2]) if len(args)==3 else {}})
        else:
            raise SystemExit('Usage: cowork tools | cowork context | cowork call TOOL JSON')
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if isinstance(result, dict) and 'error' in result:
            raise SystemExit(1)
