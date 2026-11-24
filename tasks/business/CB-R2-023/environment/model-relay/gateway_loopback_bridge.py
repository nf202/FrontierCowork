"""Expose only a shared Unix model socket on the solver's loopback interface."""
import select
import socket
import socketserver


class Bridge(socketserver.BaseRequestHandler):
    def handle(self):
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as upstream:
                upstream.connect('/model-channel/gateway.sock')
                self.request.settimeout(120)
                upstream.settimeout(120)
                sockets = [self.request, upstream]
                while True:
                    ready, _, _ = select.select(sockets, [], [], 120)
                    if not ready:
                        return
                    for source in ready:
                        data = source.recv(65536)
                        if not data:
                            return
                        (upstream if source is self.request else self.request).sendall(data)
        except OSError:
            pass


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True
    def handle_error(self, request, client_address):
        pass


if __name__ == '__main__':
    with Server(('127.0.0.1', 18590), Bridge) as server:
        server.serve_forever()
