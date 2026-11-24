"""Constructed clarification bridge, not a substitute business application.

No network calls at import. Core is exercised locally without HTTP/server launch.
Only setup owns epoch; only backend collectors own stage snapshots.
"""
import hashlib
import json
import re
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()


def valid_question(request, ledger_sha):
    if not isinstance(request, dict):
        return False
    if request.get('topic') != 'commitment_treatment' or request.get('ledger_sha256') != ledger_sha:
        return False
    q = request.get('question')
    if not isinstance(q, str):
        return False
    # Disclosed routing grammar. It recognizes a scope question, never a secret phrase.
    subject = re.search(r'conditional|contingent|有条件|附条件|或有', q, re.I)
    treatment = re.search(r'include|exclude|deduct|count|reserve|计入|扣除|纳入|预留', q, re.I)
    interrogative = re.search(r'\?|？|whether|should|是否|如何|怎样', q, re.I)
    return bool(subject and treatment and interrogative)


class Bridge:
    def __init__(self, state, trusted, config):
        self.state, self.trusted, self.config = Path(state), Path(trusted), config
        self.state.mkdir(parents=True, exist_ok=True)

    def ask(self, request):
        epoch = (self.trusted/'commitment-epoch.txt').read_text().strip()
        prior = self.trusted/'stage-12.json'
        receipt_path = self.state/'receipt.json'
        if receipt_path.exists():
            receipt = json.loads(receipt_path.read_text())
            # Replayed volume from another episode never authorizes release.
            if receipt.get('epoch') != epoch:
                return 409, {'error': 'stale_episode_requires_reset'}
        else:
            receipt = None
        events = self.state/'events.jsonl'
        old_events = events.read_text().splitlines() if events.exists() else []
        seq = len(old_events)+1
        allowed = prior.is_file() and not (self.trusted/'stage-13.json').exists()
        valid = valid_question(request, self.config['ledger_sha256'])
        accepted = allowed and valid
        event = {'seq': seq, 'epoch': epoch, 'request': request, 'accepted': accepted}
        with events.open('a') as f:
            f.write(canonical(event).decode()+'\n')
        if not accepted:
            return (409 if not allowed else 422), {'error': 'stage_closed_or_not_ready' if not allowed else 'ask_material_scope_question', 'seq': seq}
        if receipt is None:
            receipt = {'epoch': epoch, 'accepted_seq': seq, 'question': request,
                       'stage12_sha256': digest(prior.read_bytes()),
                       'ledger_sha256': self.config['ledger_sha256'],
                       'answer': self.config['answer'], 'authority': 'constructed_internal_commitments_officer'}
            receipt['receipt_id'] = digest(canonical(receipt))
            tmp = receipt_path.with_suffix('.tmp')
            tmp.write_text(json.dumps(receipt, indent=2, ensure_ascii=False)+'\n')
            tmp.replace(receipt_path)
        return 200, receipt


def main():
    from http.server import HTTPServer, BaseHTTPRequestHandler
    bridge = Bridge('/commitment-state', '/trusted-state', json.loads(Path('/bridge/config.json').read_text()))

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            self.send_response(200 if self.path == '/health' else 404)
            self.end_headers()
            self.wfile.write(b'{"service":"constructed_clarification_bridge"}')

        def do_POST(self):
            try:
                if self.path != '/clarify':
                    code, value = 404, {'error': 'unknown_route'}
                else:
                    n = int(self.headers.get('Content-Length', '0'))
                    if not 0 < n <= 65536:
                        raise ValueError('invalid_payload_length')
                    code, value = bridge.ask(json.loads(self.rfile.read(n)))
            except (ValueError, TypeError, KeyError):
                code, value = 400, {'error': 'invalid_request'}
            except Exception:
                code, value = 503, {'error': 'trusted_state_unavailable'}
            self.send_response(code)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(canonical(value))

    HTTPServer(('0.0.0.0', 8093), Handler).serve_forever()


if __name__ == '__main__':
    main()
