#!/usr/bin/env python3
"""
Push all 245 FrontierCowork images from this lossless V2 mirror directory into
any Docker Registry V2 / OCI registry (e.g. Alibaba ACR, Harbor, GHCR, private
registry) while preserving every exact original @sha256: digest.

Example:
  export REGISTRY_PASSWORD=<token_or_password>
  python3 push_to_registry.py \
      --registry registry.cn-hangzhou.aliyuncs.com \
      --namespace myorg/frontiercowork \
      --username myuser
"""

import argparse
import base64
import concurrent.futures
import hashlib
import http.client
import json
import os
import ssl
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request


def parse_www_auth(hdr):
    out = {}
    if not hdr:
        return out
    rest = hdr.split(" ", 1)[1] if " " in hdr else hdr
    for part in rest.split(","):
        if "=" in part:
            k, v = part.strip().split("=", 1)
            out[k.strip()] = v.strip().strip('"')
    return out


class RegistryClient:
    def __init__(self, registry, username=None, password=None, insecure=False):
        self.registry = registry
        self.scheme = "http" if insecure else "https"
        self.username = username
        self.password = password
        self.basic_b64 = (
            base64.b64encode(f"{username}:{password}".encode()).decode()
            if username is not None and password is not None
            else None
        )
        self.tok_lock = threading.Lock()
        self.tok_cache = {}
        self.realm_info = self._discover_auth()

    def _discover_auth(self):
        st, hdrs, _ = self.request("GET", f"{self.scheme}://{self.registry}/v2/", timeout=20)
        if st == 401:
            return parse_www_auth(hdrs.get("www-authenticate", ""))
        return {}

    def get_auth_header(self, dest_repo, actions="pull,push", force=False):
        if not self.realm_info.get("realm"):
            return f"Basic {self.basic_b64}" if self.basic_b64 else None
        key = (dest_repo, actions)
        now = time.time()
        with self.tok_lock:
            if not force and key in self.tok_cache:
                tok, ts = self.tok_cache[key]
                if now - ts < 240:
                    return f"Bearer {tok}"
        qs = urllib.parse.urlencode({
            "service": self.realm_info.get("service", self.registry),
            "scope": f"repository:{dest_repo}:{actions}",
        })
        url = f"{self.realm_info['realm']}?{qs}"
        hdrs = {"Authorization": f"Basic {self.basic_b64}"} if self.basic_b64 else {}
        req = urllib.request.Request(url, headers=hdrs)
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.loads(r.read().decode())
            tok = data.get("token") or data.get("access_token")
        with self.tok_lock:
            self.tok_cache[key] = (tok, time.time())
        return f"Bearer {tok}"

    def request(self, method, url, headers=None, body=None, timeout=180):
        parsed = urllib.parse.urlparse(url)
        proxy = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY") if parsed.scheme == "https" else None
        if parsed.scheme == "https":
            ctx = ssl.create_default_context()
            if proxy:
                p = urllib.parse.urlparse(proxy)
                conn = http.client.HTTPSConnection(p.hostname, p.port, timeout=timeout, context=ctx)
                conn.set_tunnel(parsed.hostname, parsed.port or 443)
            else:
                conn = http.client.HTTPSConnection(parsed.hostname, parsed.port or 443, timeout=timeout, context=ctx)
        else:
            conn = http.client.HTTPConnection(parsed.hostname, parsed.port or 80, timeout=timeout)
        path = parsed.path + (f"?{parsed.query}" if parsed.query else "")
        conn.request(method, path, body=body, headers=dict(headers or {}))
        resp = conn.getresponse()
        resp_body = resp.read()
        resp_headers = {k.lower(): v for k, v in resp.getheaders()}
        status = resp.status
        conn.close()
        return status, resp_headers, resp_body

    def blob_exists(self, dest_repo, digest_str):
        for attempt in range(3):
            auth = self.get_auth_header(dest_repo, "pull,push", force=(attempt > 0))
            hdrs = {"Authorization": auth} if auth else {}
            st, _, _ = self.request("HEAD", f"{self.scheme}://{self.registry}/v2/{dest_repo}/blobs/{digest_str}", headers=hdrs, timeout=30)
            if st == 200:
                return True
            if st == 404:
                return False
            time.sleep(1 + attempt)
        return False

    def upload_blob(self, dest_repo, digest_str, bpath, chunk_mb=32):
        if self.blob_exists(dest_repo, digest_str):
            return "exists"
        fsize = os.path.getsize(bpath)
        chunk_size = chunk_mb * 1024 * 1024
        for attempt in range(4):
            try:
                auth = self.get_auth_header(dest_repo, "pull,push", force=(attempt > 0))
                hdrs = {"Content-Length": "0"}
                if auth:
                    hdrs["Authorization"] = auth
                st, rh, body = self.request("POST", f"{self.scheme}://{self.registry}/v2/{dest_repo}/blobs/uploads/", headers=hdrs, body=b"", timeout=60)
                if st not in (202, 201):
                    raise RuntimeError(f"upload init HTTP {st}: {body[:200]}")
                loc = rh["location"]
                if loc.startswith("/"):
                    loc = f"{self.scheme}://{self.registry}{loc}"
                if fsize <= chunk_size:
                    data = open(bpath, "rb").read()
                    sep = "&" if "?" in loc else "?"
                    put_url = f"{loc}{sep}digest={urllib.parse.quote(digest_str, safe='')}"
                    ph = {"Content-Type": "application/octet-stream", "Content-Length": str(len(data))}
                    if auth:
                        ph["Authorization"] = auth
                    st2, _, b2 = self.request("PUT", put_url, headers=ph, body=data, timeout=300)
                    if st2 not in (200, 201):
                        raise RuntimeError(f"PUT blob HTTP {st2}: {b2[:200]}")
                    return "uploaded"
                offset = 0
                with open(bpath, "rb") as f:
                    while offset < fsize:
                        chunk = f.read(chunk_size)
                        end = offset + len(chunk) - 1
                        auth = self.get_auth_header(dest_repo, "pull,push")
                        ph = {
                            "Content-Type": "application/octet-stream",
                            "Content-Length": str(len(chunk)),
                            "Content-Range": f"{offset}-{end}",
                        }
                        if auth:
                            ph["Authorization"] = auth
                        stp, rhp, bp = self.request("PATCH", loc, headers=ph, body=chunk, timeout=300)
                        if stp not in (202, 204):
                            raise RuntimeError(f"PATCH {offset}-{end} HTTP {stp}: {bp[:200]}")
                        loc = rhp.get("location", loc)
                        if loc.startswith("/"):
                            loc = f"{self.scheme}://{self.registry}{loc}"
                        offset += len(chunk)
                auth = self.get_auth_header(dest_repo, "pull,push")
                sep = "&" if "?" in loc else "?"
                put_url = f"{loc}{sep}digest={urllib.parse.quote(digest_str, safe='')}"
                fh = {"Content-Length": "0"}
                if auth:
                    fh["Authorization"] = auth
                st2, _, b2 = self.request("PUT", put_url, headers=fh, body=b"", timeout=120)
                if st2 not in (200, 201):
                    raise RuntimeError(f"PUT finalize HTTP {st2}: {b2[:200]}")
                return "uploaded"
            except Exception as e:
                if attempt == 3:
                    raise
                print(f"  [retry {attempt+1}] {digest_str[:19]}: {e}", flush=True)
                time.sleep(2 * (attempt + 1))

    def put_manifest(self, dest_repo, digest_hex, mpath, media_type):
        raw = open(mpath, "rb").read()
        assert hashlib.sha256(raw).hexdigest() == digest_hex
        tag = "d-" + digest_hex[:12]
        for attempt in range(4):
            auth = self.get_auth_header(dest_repo, "pull,push", force=(attempt > 0))
            hdrs = {"Content-Type": media_type, "Content-Length": str(len(raw))}
            if auth:
                hdrs["Authorization"] = auth
            st, rh, body = self.request("PUT", f"{self.scheme}://{self.registry}/v2/{dest_repo}/manifests/{tag}", headers=hdrs, body=raw, timeout=60)
            if st in (200, 201):
                dcd = rh.get("docker-content-digest", "")
                if dcd and dcd != f"sha256:{digest_hex}":
                    raise RuntimeError(f"Digest mismatch after push: expected sha256:{digest_hex}, got {dcd}")
                return tag, dcd
            if attempt == 3:
                raise RuntimeError(f"PUT manifest HTTP {st}: {body[:300]}")
            time.sleep(2 * (attempt + 1))


def main():
    ap = argparse.ArgumentParser(description="Push FrontierCowork images preserving exact @sha256: digests")
    ap.add_argument("--dir", default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--registry", required=True, help="Target registry host (e.g. ghcr.io, 127.0.0.1:5000)")
    ap.add_argument("--namespace", required=True, help="Target namespace prefix (e.g. myorg/frontiercowork)")
    ap.add_argument("--username", default=None)
    ap.add_argument("--insecure", action="store_true", help="Use HTTP instead of HTTPS")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    password = os.environ.get("REGISTRY_PASSWORD")
    client = RegistryClient(args.registry, args.username, password, insecure=args.insecure)
    idx = json.load(open(os.path.join(args.dir, "index.json"), "r", encoding="utf-8"))

    by_repo = {}
    for img in idx["images"]:
        by_repo.setdefault(img["repo"], []).append(img)

    for repo_suffix, imgs in sorted(by_repo.items()):
        dest_repo = f"{args.namespace}/{repo_suffix}".strip("/").lower()
        print(f"\n=== Pushing {len(imgs)} images -> {args.registry}/{dest_repo} ===", flush=True)
        needed = {}
        for img in imgs:
            dhex = img["digest"].split(":", 1)[1]
            m = json.load(open(os.path.join(args.dir, "manifests", repo_suffix, "sha256", dhex + ".json")))
            for b in [m["config"]] + m["layers"]:
                needed[b["digest"]] = b["size"]
        items = sorted(needed.items(), key=lambda x: -x[1])
        print(f"  Unique blobs: {len(items)} ({sum(s for _, s in items)/(1024**3):.2f} GiB)", flush=True)

        lock = threading.Lock()
        done = uploaded = exists = 0
        errs = []

        def worker(it):
            nonlocal done, uploaded, exists
            bstr, _ = it
            bpath = os.path.join(args.dir, "blobs", "sha256", bstr.split(":", 1)[1])
            try:
                res = client.upload_blob(dest_repo, bstr, bpath)
                with lock:
                    done += 1
                    uploaded += (res == "uploaded")
                    exists += (res == "exists")
                    if done % 20 == 0 or done == len(items):
                        print(f"  blobs: {done}/{len(items)} (uploaded={uploaded}, exists={exists})", flush=True)
            except Exception as e:
                with lock:
                    errs.append((bstr, str(e)))

        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
            list(ex.map(worker, items))
        if errs:
            print(f"ERROR: {len(errs)} blobs failed:", errs[:5])
            sys.exit(2)

        for i, img in enumerate(imgs, 1):
            dhex = img["digest"].split(":", 1)[1]
            mpath = os.path.join(args.dir, "manifests", repo_suffix, "sha256", dhex + ".json")
            tag, dcd = client.put_manifest(dest_repo, dhex, mpath, img["mediaType"])
            if i % 25 == 0 or i == len(imgs):
                print(f"  manifests: {i}/{len(imgs)} pushed (last={tag} {dcd[:20]}...)", flush=True)

    print("\nAll 245 images pushed with exact @sha256: digests preserved.")


if __name__ == "__main__":
    main()
