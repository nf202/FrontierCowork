"""Private, per-trial workbench. Only delivered messages are exposed to agents."""
import argparse
import copy
import json
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from runtime import Box, definitions
from transport import MailboxError

PUBLIC_TOKEN = 'cowork-isolated-trial'


def make_server(task_dir, out, host='0.0.0.0', port=8765):
    box = Box(task_dir, out)
    box.token = PUBLIC_TOKEN
    admin = (task_dir / 'export_token.txt').read_text().strip()
    frozen = False
    trajectory = []
    box.save()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, status, value=None):
            body = b'' if value is None else json.dumps(value, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == '/health':
                return self.reply(200, {'ready': True})
            return self.reply(404, {'error': 'not_found'})

        def do_POST(self):
            nonlocal frozen
            token = self.headers.get('Authorization', '').removeprefix('Bearer ')
            if self.path == '/admin/export':
                if not secrets.compare_digest(token, admin):
                    return self.reply(403, {'error': 'forbidden'})
                with box.lock:
                    frozen = True
                    box.save()
                    return self.reply(200, dict(task_id=box.task['id'], records=copy.deepcopy(box.records),
                        snapshots=copy.deepcopy(box.snapshots), cycle=box.i+1, closed=box.closed,
                        calls=box.calls, trajectory=copy.deepcopy(trajectory)))
            if not box.authorized(token):
                return self.reply(403, {'error': 'forbidden'})
            if self.path not in ('/v1/call', '/mcp'):
                return self.reply(404, {'error': 'not_found'})
            try:
                size = int(self.headers.get('Content-Length', '0'))
                if not 0 < size <= 8 * 1024 * 1024:
                    raise ValueError('Invalid request size')
                payload = json.loads(self.rfile.read(size))
                if not isinstance(payload, dict):
                    raise ValueError('Request must be an object')
            except (ValueError, TypeError) as e:
                return self.reply(400, {'error': str(e)})
            mcp = self.path == '/mcp'
            method = payload.get('method')
            if mcp:
                if 'id' not in payload:
                    return self.reply(204)
                def result(value):
                    return self.reply(200, {'jsonrpc': '2.0', 'id': payload['id'], 'result': value})
                if method == 'initialize':
                    return result({'protocolVersion': '2025-03-26', 'capabilities': {'tools': {}},
                                   'serverInfo': {'name': 'cowork-dense50', 'version': '1.2.2-en'}})
                if method == 'ping':
                    return result({})
                if method == 'tools/list':
                    return result({'tools': definitions(box)})
                if method != 'tools/call':
                    return self.reply(200, {'jsonrpc':'2.0','id':payload['id'],
                        'error':{'code':-32601,'message':'Method not found'}})
                payload_args = payload.get('params', {})
            else:
                payload_args = payload
            with box.lock:
                entry = {'seq':len(trajectory)+1, 'cycle':box.i+1,
                         'name':payload_args.get('name'), 'arguments':payload_args.get('arguments', {})}
                failed = False
                try:
                    if frozen:
                        raise MailboxError('frozen', 'Verifier has frozen the trial')
                    if not isinstance(entry['arguments'], dict):
                        raise MailboxError('invalid_arguments', 'arguments must be an object')
                    value = box.call(entry['name'], entry['arguments'])
                    entry['result'] = copy.deepcopy(value)
                except (MailboxError, KeyError, TypeError, ValueError, IndexError) as e:
                    failed = True
                    value = {'error':getattr(e, 'code', 'invalid_arguments'), 'message':str(e)}
                    entry['error'] = value
                trajectory.append(entry)
                with (out / 'trajectory.jsonl').open('a') as f:
                    f.write(json.dumps(entry, ensure_ascii=False)+'\n')
                box.save()
            if mcp:
                return result({'content':[{'type':'text','text':json.dumps(value, ensure_ascii=False)}], 'isError':failed})
            return self.reply(400 if failed else 200, value)

    return ThreadingHTTPServer((host, port), Handler)


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('--task-dir', type=Path, default=Path('/opt/private'))
    a.add_argument('--out', type=Path, default=Path('/state'))
    args = a.parse_args()
    make_server(args.task_dir, args.out).serve_forever()
