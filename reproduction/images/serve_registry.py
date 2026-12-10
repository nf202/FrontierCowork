#!/usr/bin/env python3
"""
Minimal, zero-dependency read-only Docker Registry V2 server for FrontierCowork.

Serves the lossless V2 mirror layout (manifests/<repo>/sha256/<hex>.json +
blobs/sha256/<hex>) on localhost so Docker / Harbor can pull every image by its
exact original @sha256: digest without re-encoding or docker load bloat.

Example:
  python3 serve_registry.py --dir /path/to/frontier-images-complete --port 5000
  docker pull 127.0.0.1:5000/frontiercowork/cowork-bench-business46/runtime@sha256:205577ad...
"""

import argparse
import hashlib
import http.server
import json
import os
import re
import socketserver
import sys

MANIFEST_RE = re.compile(r"^/v2/(.+)/manifests/sha256:([0-9a-f]{64})$")
BLOB_RE = re.compile(r"^/v2/(.+)/blobs/sha256:([0-9a-f]{64})$")
TAG_RE = re.compile(r"^/v2/(.+)/manifests/d-([0-9a-f]{12})$")


def build_index(root_dir):
    idx_path = os.path.join(root_dir, "index.json")
    data = json.load(open(idx_path, "r", encoding="utf-8"))
    by_repo_digest = {}
    by_repo_short = {}
    for item in data["images"]:
        repo = item["repo"]
        dhex = item["digest"].split(":", 1)[1]
        mt = item.get("mediaType") or "application/vnd.docker.distribution.manifest.v2+json"
        mpath = os.path.join(root_dir, "manifests", repo, "sha256", dhex + ".json")
        for key in (repo, f"frontiercowork/{repo}", f"deliver/{repo}"):
            by_repo_digest[(key, dhex)] = (mpath, mt, dhex)
            by_repo_short[(key, dhex[:12])] = (mpath, mt, dhex)
    return by_repo_digest, by_repo_short


class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def make_handler(root_dir, by_repo_digest, by_repo_short):
    blobs_dir = os.path.join(root_dir, "blobs", "sha256")

    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def _send_common(self):
            self.send_header("Docker-Distribution-Api-Version", "registry/2.0")

        def _handle(self, head_only=False):
            path = self.path.split("?", 1)[0]
            if path in ("/v2", "/v2/"):
                body = b"{}"
                self.send_response(200)
                self._send_common()
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if not head_only:
                    self.wfile.write(body)
                return

            m = MANIFEST_RE.match(path)
            entry = None
            if m:
                entry = by_repo_digest.get((m.group(1), m.group(2)))
            else:
                mt_tag = TAG_RE.match(path)
                if mt_tag:
                    entry = by_repo_short.get((mt_tag.group(1), mt_tag.group(2)))

            if entry is not None:
                mpath, media_type, dhex = entry
                if not os.path.isfile(mpath):
                    self.send_error(404, "Manifest file missing")
                    return
                raw = open(mpath, "rb").read()
                self.send_response(200)
                self._send_common()
                self.send_header("Content-Type", media_type)
                self.send_header("Docker-Content-Digest", f"sha256:{dhex}")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                if not head_only:
                    self.wfile.write(raw)
                return

            b = BLOB_RE.match(path)
            if b:
                bhex = b.group(2)
                bpath = os.path.join(blobs_dir, bhex)
                if not os.path.isfile(bpath):
                    self.send_error(404, "Blob not found")
                    return
                total = os.path.getsize(bpath)
                rng = self.headers.get("Range")
                start, end = 0, total - 1
                status = 200
                if rng and rng.startswith("bytes="):
                    spec = rng[6:].split(",", 1)[0].strip()
                    s_part, e_part = spec.split("-", 1)
                    if s_part:
                        start = int(s_part)
                    if e_part:
                        end = min(int(e_part), total - 1)
                    if start > end or start >= total:
                        self.send_error(416, "Range Not Satisfiable")
                        return
                    status = 206
                length = end - start + 1
                self.send_response(status)
                self._send_common()
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Docker-Content-Digest", f"sha256:{bhex}")
                self.send_header("Accept-Ranges", "bytes")
                if status == 206:
                    self.send_header("Content-Range", f"bytes {start}-{end}/{total}")
                self.send_header("Content-Length", str(length))
                self.end_headers()
                if not head_only:
                    with open(bpath, "rb") as f:
                        f.seek(start)
                        rem = length
                        while rem > 0:
                            chunk = f.read(min(1024 * 1024, rem))
                            if not chunk:
                                break
                            self.wfile.write(chunk)
                            rem -= len(chunk)
                return

            body = json.dumps({"errors": [{"code": "NAME_UNKNOWN", "message": path}]}).encode()
            self.send_response(404)
            self._send_common()
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if not head_only:
                self.wfile.write(body)

        def do_HEAD(self):
            self._handle(head_only=True)

        def do_GET(self):
            self._handle(head_only=False)

        def log_message(self, fmt, *args):
            sys.stderr.write(f"[registry] {self.address_string()} - {fmt % args}\n")

    return Handler


def main():
    ap = argparse.ArgumentParser(description="Read-only Docker Registry V2 server for FrontierCowork images")
    ap.add_argument("--dir", default=os.path.dirname(os.path.abspath(__file__)), help="Mirror root directory")
    ap.add_argument("--host", default="127.0.0.1", help="Bind address (default: 127.0.0.1)")
    ap.add_argument("--port", type=int, default=5000, help="Listen port (default: 5000)")
    args = ap.parse_args()

    by_rd, by_rs = build_index(args.dir)
    srv = ThreadingHTTPServer((args.host, args.port), make_handler(args.dir, by_rd, by_rs))
    print(f"Serving {len(by_rd)//3} FrontierCowork images from {args.dir} on http://{args.host}:{args.port}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
