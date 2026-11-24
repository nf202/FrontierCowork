"""Restricted HTTP proxy for Harbor model gateways; no general Internet relay.

No credentials, prompts, headers, bodies, or upstream responses are logged.
Only literal platform-node IPs at port 18590 may be reached.
"""
import ipaddress
import json
import os
from pathlib import Path
import select
import socket
import socketserver
from urllib.parse import urlsplit

ALLOWED = frozenset(json.loads(Path(__file__).with_name('allowed-hosts.json').read_text()))
PORT = 18590
HEADER_LIMIT = 65536


def destination(method, target):
    if method == 'CONNECT':
        host, port = target.rsplit(':', 1)
        path = None
    else:
        parsed = urlsplit(target)
        if parsed.scheme != 'http' or parsed.username or parsed.password or parsed.fragment:
            raise ValueError('Unsupported proxy target')
        host, port = parsed.hostname, parsed.port or 80
        path = parsed.path or '/'
        if parsed.query:
            path += '?' + parsed.query
    if str(ipaddress.ip_address(host)) not in ALLOWED or int(port) != PORT:
        raise ValueError('Destination forbidden')
    return host, int(port), path


class Relay(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.settimeout(30)
        raw = b''
        try:
            while b'\r\n\r\n' not in raw:
                data = self.request.recv(4096)
                if not data:
                    return
                raw += data
                if len(raw) > HEADER_LIMIT:
                    raise ValueError('Header too large')
            header, body = raw.split(b'\r\n\r\n', 1)
            lines = header.split(b'\r\n')
            method, target, version = lines[0].decode('ascii').split(' ')
            if target.startswith('/'):
                upstream_headers = [line.split(b':', 1)[1].strip().decode('ascii')
                                    for line in lines[1:] if line.split(b':', 1)[0].lower()
                                    == b'x-cowork-model-upstream']
                if len(upstream_headers) != 1 or not target.startswith('/v1/'):
                    raise ValueError('Missing upstream binding')
                parsed = urlsplit(upstream_headers[0])
                if parsed.scheme != 'http' or parsed.username or parsed.password or parsed.path.rstrip('/') != '/v1':
                    raise ValueError('Invalid upstream binding')
                target = 'http://' + parsed.netloc + target
            host, port, path = destination(method, target)
        except (ValueError, UnicodeError, OSError) as error:
            print(json.dumps({'event': 'relay_rejected', 'reason': type(error).__name__}), flush=True)
            self.request.sendall(b'HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n')
            return
        try:
            with socket.create_connection((host, port), timeout=15) as upstream:
                print(json.dumps({'event': 'gateway_connected', 'host': host, 'port': port,
                                  'reverse_mode': target.startswith('http://') and bool(upstream_headers)
                                  if 'upstream_headers' in locals() else False}), flush=True)
                if method == 'CONNECT':
                    self.request.sendall(b'HTTP/1.1 200 Connection Established\r\n\r\n')
                    if body:
                        upstream.sendall(body)
                else:
                    retained = [line for line in lines[1:] if
                                line.split(b':', 1)[0].lower() not in
                                (b'proxy-authorization', b'proxy-connection', b'connection',
                                 b'x-cowork-model-upstream', b'host')]
                    upstream.sendall((method+' '+path+' '+version+'\r\n').encode()
                                     + b'\r\n'.join(retained)
                                     + ('\r\nHost: '+host+':'+str(port)).encode()
                                     + b'\r\nConnection: close\r\n\r\n' + body)
                self.request.settimeout(120)
                upstream.settimeout(120)
                sockets = [self.request, upstream]
                while sockets:
                    ready, _, _ = select.select(sockets, [], [], 120)
                    if not ready:
                        return
                    for source in ready:
                        data = source.recv(65536)
                        if not data:
                            return
                        (upstream if source is self.request else self.request).sendall(data)
        except OSError as error:
            print(json.dumps({'event': 'gateway_transport_error', 'type': type(error).__name__,
                              'errno': error.errno}), flush=True)
            # The client already receives a closed stream if an upstream fails.
            return


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True
    def handle_error(self, request, client_address):
        print(json.dumps({'event': 'relay_handler_error'}), flush=True)


class UnixServer(socketserver.ThreadingUnixStreamServer):
    daemon_threads = True
    handle_error = Server.handle_error


if __name__ == '__main__':
    socket_path = os.environ.get('RELAY_UNIX_SOCKET')
    if socket_path:
        Path(socket_path).unlink(missing_ok=True)
        server = UnixServer(socket_path, Relay)
        os.chmod(socket_path, 0o666)
    else:
        server = Server(('0.0.0.0', PORT), Relay)
    with server:
        print(json.dumps({'relay_ready': True, 'allowed_hosts': len(ALLOWED),
                          'only_port': PORT}), flush=True)
        server.serve_forever()
