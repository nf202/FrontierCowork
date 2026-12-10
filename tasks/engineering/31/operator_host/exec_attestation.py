"""Task-local daemon-attested Docker exec; never infer native exit from CLI rc.

No SDK, candidate socket, replay, shell interpolation of caller input, or new
native container is introduced. The supplied main CID/image and fixed command
are owned by the private host operator.
"""
from __future__ import annotations
import datetime
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import socket
import struct
import subprocess
import time
import urllib.parse
import uuid

API_VERSION = "1.47"
TRANSPORT_REVISION = "task31-daemon-exec-attestation-r1"
MAX_JSON = 4 * 1024 * 1024
MAX_STREAM = 4 * 1024 * 1024
MAX_FRAME = 4 * 1024 * 1024
RESOURCE_FIELDS = ("Memory", "MemorySwap", "MemoryReservation", "NanoCpus",
                   "CpuPeriod", "CpuQuota", "CpuShares", "CpusetCpus",
                   "PidsLimit", "OomKillDisable", "Privileged", "CapDrop",
                   "CapAdd", "SecurityOpt", "NetworkMode")

class NativeInfrastructure(RuntimeError):
    pass

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()

def resolve_endpoint():
    if os.environ.get("DOCKER_HOST") and not os.environ.get("DOCKER_CONTEXT"):
        endpoint = os.environ["DOCKER_HOST"]
    else:
        cmd = ["docker", "context", "inspect"]
        if os.environ.get("DOCKER_CONTEXT"):
            cmd.append(os.environ["DOCKER_CONTEXT"])
        cmd += ["--format", "{{.Endpoints.docker.Host}}"]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        if proc.returncode:
            raise NativeInfrastructure("Trusted Docker context resolution failed")
        endpoint = proc.stdout.strip()
    url = urllib.parse.urlsplit(endpoint)
    path = urllib.parse.unquote(url.path)
    if url.scheme != "unix" or url.netloc or not path.startswith("/") or "\x00" in path:
        raise NativeInfrastructure("This frozen host transport requires its local Unix Docker endpoint")
    return path

class UnixHTTPConnection(http.client.HTTPConnection):
    def __init__(self, endpoint, timeout):
        super().__init__("localhost", timeout=timeout)
        self.endpoint = endpoint
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.endpoint)

class SocketReader:
    """Bounded HTTP header and raw multiplex stream reader, no hidden retry."""
    def __init__(self, sock, deadline, observer=None):
        self.sock, self.deadline, self.buffer = sock, deadline, bytearray()
        self.capture = None
        self.observer = observer
    def receive(self):
        while True:
            remaining = self.deadline-time.monotonic()
            if remaining <= 0:
                raise NativeInfrastructure("Internal transport safety timeout; not a published candidate time budget")
            if self.observer is not None:
                self.observer()
            self.sock.settimeout(min(remaining,.25) if self.observer is not None else remaining)
            try:
                return self.sock.recv(65536)
            except socket.timeout:
                if self.observer is None:
                    raise
    def headers(self):
        while b"\r\n\r\n" not in self.buffer:
            if len(self.buffer) > 65536:
                raise NativeInfrastructure("Docker attach HTTP headers exceed safety capacity")
            block = self.receive()
            if not block:
                raise NativeInfrastructure("Docker attach disconnected before response headers")
            self.buffer.extend(block)
        block, rest = bytes(self.buffer).split(b"\r\n\r\n", 1)
        if len(block) > 65536:
            raise NativeInfrastructure("Docker attach HTTP headers exceed safety capacity")
        self.buffer[:] = rest
        lines = block.split(b"\r\n")
        match = re.fullmatch(rb"HTTP/1\.[01] ([0-9]{3})(?: .*)?", lines[0])
        if not match:
            raise NativeInfrastructure("Malformed Docker attach HTTP status")
        headers = {}
        for line in lines[1:]:
            key, separator, value = line.partition(b":")
            if not separator:
                raise NativeInfrastructure("Malformed Docker attach HTTP header")
            key = key.decode("ascii").strip().lower()
            if key in headers:
                raise NativeInfrastructure("Duplicate Docker attach HTTP header")
            headers[key] = value.decode("latin1").strip()
        return int(match[1]), headers, hashlib.sha256(block+b"\r\n\r\n").hexdigest()
    def exact(self, count, clean_eof=False):
        result = bytearray()
        while len(result) < count:
            if not self.buffer:
                block = self.receive()
                if not block:
                    if clean_eof and not result:
                        return b""
                    raise NativeInfrastructure("Truncated Docker multiplex frame")
                self.buffer.extend(block)
            take = min(count-len(result), len(self.buffer))
            block = bytes(self.buffer[:take]);del self.buffer[:take]
            if self.capture is not None:
                self.capture(block)
            result.extend(block)
        return bytes(result)

def read_frames(reader, raw_path, record):
    stdout, stderr = bytearray(), bytearray()
    digest = hashlib.sha256();total = 0;frames = 0
    def capture(block):
        nonlocal total
        if total+len(block) > MAX_STREAM:
            raise NativeInfrastructure("Native terminal stream exceeds transport safety capacity")
        raw.write(block);digest.update(block);total += len(block)
    try:
        with Path(raw_path).open("xb") as raw:
            reader.capture = capture
            while True:
                header = reader.exact(8, clean_eof=True)
                if not header:
                    break
                if header[0] not in (1, 2) or header[1:4] != b"\x00\x00\x00":
                    raise NativeInfrastructure("Malformed Docker multiplex stream header")
                size = struct.unpack(">I", header[4:])[0]
                if size > MAX_FRAME or frames >= 65536:
                    raise NativeInfrastructure("Docker multiplex frame exceeds transport safety capacity")
                payload = reader.exact(size)
                (stdout if header[0] == 1 else stderr).extend(payload)
                frames += 1
    finally:
        record.update(raw_frames_path=str(raw_path), raw_frames_sha256=digest.hexdigest(),
                      raw_frames_bytes=total, complete_frames=frames,
                      stdout_sha256=hashlib.sha256(stdout).hexdigest(),
                      stderr_sha256=hashlib.sha256(stderr).hexdigest())
    return bytes(stdout), bytes(stderr)

class DockerAPI:
    def __init__(self, endpoint):
        self.endpoint = endpoint
    def json(self, method, path, value=None, expected=(200,), timeout=20):
        payload = None if value is None else canonical(value)
        conn = UnixHTTPConnection(self.endpoint, timeout)
        try:
            conn.request(method, path, body=payload,
                         headers={"Content-Type": "application/json", "Connection": "close"})
            response = conn.getresponse();data=response.read(MAX_JSON+1)
            if response.status not in expected or len(data) > MAX_JSON:
                raise NativeInfrastructure("Docker API admission/inspection failed: HTTP "+str(response.status))
            return json.loads(data) if data else None
        finally:
            conn.close()
    def attach(self, path, raw_path, record, deadline, observer=None):
        conn = UnixHTTPConnection(self.endpoint, max(.001, deadline-time.monotonic()))
        try:
            conn.request("POST", path, body=canonical({"Detach":False,"Tty":False}),
                         headers={"Content-Type":"application/json","Connection":"Upgrade","Upgrade":"tcp"})
            reader = SocketReader(conn.sock, deadline, observer)
            status, headers, header_hash = reader.headers()
            record["attach_http"] = {"status":status,"headers":headers,"raw_header_sha256":header_hash}
            content = headers.get("content-type","").split(";",1)[0].strip()
            if status not in (101,200) or content not in ("application/vnd.docker.raw-stream","application/vnd.docker.multiplexed-stream"):
                raise NativeInfrastructure("Docker did not admit a raw multiplex attach stream")
            if headers.get("transfer-encoding"):
                raise NativeInfrastructure("Unexpected encoded Docker hijack stream")
            if status == 101 and (headers.get("upgrade","").lower()!="tcp" or "upgrade" not in headers.get("connection","").lower()):
                raise NativeInfrastructure("Malformed Docker attach upgrade")
            return read_frames(reader,raw_path,record)
        finally:
            conn.close()

def snapshot(info, cid, image, user, cwd, memory, cpus):
    config, state, host = info["Config"],info["State"],info["HostConfig"]
    if (info["Id"] != cid or info["Image"] != image or config["User"] != user
            or config["WorkingDir"] != cwd or state["Running"] is not True
            or state.get("Paused") is not False or state.get("OOMKilled") is not False):
        raise NativeInfrastructure("Bound main CID/image/user/workdir/running state differs")
    if host["Memory"] != memory:
        raise NativeInfrastructure("Main memory allocation differs from the frozen task")
    nano=host.get("NanoCpus",0)
    quota,period=host.get("CpuQuota",0),host.get("CpuPeriod",0)
    if nano != round(cpus*1_000_000_000) and not (period and quota > 0 and abs(quota/period-cpus)<1e-9):
        raise NativeInfrastructure("Main CPU allocation differs from the frozen task")
    return {"Id":info["Id"],"Image":info["Image"],"State":state,
            "Config":{key:config.get(key) for key in ("User","WorkingDir","Entrypoint","Cmd","Labels")},
            "resources":{key:host.get(key) for key in RESOURCE_FIELDS}}

def inspect_exec(value, exec_id, cid, user, argv):
    config=value["ProcessConfig"]
    if (value["ID"]!=exec_id or value["ContainerID"]!=cid
            or config["user"]!=user or config["entrypoint"]!=argv[0]
            or config.get("arguments")!=argv[1:] or config["privileged"] is not False
            or config["tty"] is not False or value["OpenStdin"] is not False
            or value["OpenStdout"] is not True or value["OpenStderr"] is not True):
        raise NativeInfrastructure("Actual exec ID/container/user/argv/stdio identity differs")
    return value

def execute(*, binding, argv, user, cwd, environment, memory, cpus,
            authority, timeout, api=None, observer=None):
    environment=dict(environment or {})
    authority=Path(authority);authority.mkdir(parents=True,exist_ok=True,mode=0o700)
    token=uuid.uuid4().hex;path=authority/("native-exec-"+token+".json")
    raw_path=authority/("native-exec-"+token+".frames")
    cid,image=binding["container_id"],binding["image_id"]
    if (not re.fullmatch(r"[0-9a-f]{64}",cid)
            or not re.fullmatch(r"sha256:[0-9a-f]{64}",image)
            or user != '65534:65534' or cwd != '/work' or memory != 1073741824 or cpus != 1 or timeout != 90
            or not cwd.startswith("/") or "\x00" in cwd
            or not re.fullmatch(r'[0-9a-f]{32}',str(binding.get('run_id','')))
            or binding.get('container_name') != 'r3-t31-native-'+binding['run_id']
            or type(argv) is not list or len(argv)!=4 or argv[:3]!=['/usr/bin/python3','-I','-B']
            or argv[-1] not in ('/verifier/native_verify.py','/verifier/recalc_verify.py')
            or any(not isinstance(value,str) or "\x00" in value for value in argv)):
        raise NativeInfrastructure("Fixed baseline exec contract is malformed")
    record={"schema":"task31-daemon-attested-native-exec/v1","revision":TRANSPORT_REVISION,"binding":binding,"nonce":token,
            "argv":argv,"user":user,"working_dir":cwd,"internal_safety_timeout_sec":timeout,
            "timeout_is_published_candidate_budget":False,"same_exec_retried":False,
            "started_at_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "disposition":"pending","api_version":API_VERSION}
    path.write_text(json.dumps(record,indent=2)+"\n")
    deadline=time.monotonic()+timeout;exec_id=None;started=False
    prefix="/v"+API_VERSION
    try:
        api=api or DockerAPI(resolve_endpoint())
        version=api.json("GET","/version")
        record["daemon_version"]=version
        parse=lambda value:tuple(map(int,value.split(".")))
        if not parse(version.get("MinAPIVersion","1.0"))<=parse(API_VERSION)<=parse(version["ApiVersion"]):
            raise NativeInfrastructure("Frozen Docker API version unsupported by the active daemon")
        before=api.json("GET",prefix+"/containers/"+cid+"/json")
        if (before.get('Config',{}).get('Labels',{}).get('cowork.native.nonce') != binding['run_id']
            or before.get('Name') != '/'+binding['container_name']):
            raise NativeInfrastructure('Task31 capsule nonce/name differs before exec')
        record["main_before"]=snapshot(before,cid,image,user,cwd,memory,cpus)
        body={"AttachStdin":False,"AttachStdout":True,"AttachStderr":True,"Tty":False,
              "Privileged":False,"User":user,"WorkingDir":cwd,"Cmd":argv}
        if environment:
            body["Env"]=[str(key)+"="+str(value) for key,value in sorted(environment.items())]
        record["create_body_sha256"]=hashlib.sha256(canonical(body)).hexdigest()
        record["create_request"]={key:value for key,value in body.items() if key!="Env"}
        record["environment_keys"]=sorted(environment)
        record["environment_sha256"]=hashlib.sha256(canonical(body.get("Env",[]))).hexdigest()
        created=api.json("POST",prefix+"/containers/"+cid+"/exec",body,expected=(201,))
        exec_id=created["Id"]
        if not re.fullmatch(r"[0-9a-f]{64}",exec_id):
            raise NativeInfrastructure("Docker returned no exact exec ID")
        record["exec_id"]=exec_id
        inspected=api.json("GET",prefix+"/exec/"+exec_id+"/json")
        record["exec_before"]=inspect_exec(inspected,exec_id,cid,user,argv)
        if inspected["Running"] is not False:
            raise NativeInfrastructure("New exec was already running before its one start")
        path.write_text(json.dumps(record,indent=2)+"\n")
        started=True
        stdout,stderr=api.attach(prefix+"/exec/"+exec_id+"/start",raw_path,record,deadline,observer=observer)
        inspected=api.json("GET",prefix+"/exec/"+exec_id+"/json")
        record["exec_after"]=inspect_exec(inspected,exec_id,cid,user,argv)
        if (inspected["Running"] is not False or type(inspected["ExitCode"]) is not int
                or not 0<=inspected["ExitCode"]<=255):
            raise NativeInfrastructure("No daemon-attested completed native exec")
        after=api.json("GET",prefix+"/containers/"+cid+"/json")
        if (after.get('Config',{}).get('Labels',{}).get('cowork.native.nonce') != binding['run_id']
            or after.get('Name') != '/'+binding['container_name']):
            raise NativeInfrastructure('Task31 capsule nonce/name differs after exec')
        record["main_after"]=snapshot(after,cid,image,user,cwd,memory,cpus)
        if record["main_before"]["resources"]!=record["main_after"]["resources"]:
            raise NativeInfrastructure("Main resources changed during baseline execution")
        record.update(disposition="verified_native_exit",native_exit_code=inspected["ExitCode"],
                      attach_stream_complete=True,
                      workdir_evidence="Exact daemon create WorkingDir and bound main Config.WorkingDir; actual exec kernel cwd is not separately exposed by ExecInspect.")
        return {"returncode":inspected["ExitCode"],"stdout":stdout.decode(errors="replace"),
                "stderr":stderr.decode(errors="replace"),"receipt":str(path),"exec_id":exec_id}
    except BaseException as error:
        record.update(disposition="infrastructure",error=type(error).__name__+": "+str(error))
        if started and exec_id is not None:
            try:
                current=api.json("GET",prefix+"/exec/"+exec_id+"/json",timeout=5)
                inspect_exec(current,exec_id,cid,user,argv)
                record["exec_during_infra_cleanup"]=current
                if current["Running"] is True:
                    info=api.json("GET",prefix+"/containers/"+cid+"/json",timeout=5)
                    snapshot(info,cid,image,user,cwd,memory,cpus)
                    api.json("POST",prefix+"/containers/"+cid+"/kill?signal=KILL",expected=(204,),timeout=5)
                    record["own_main_killed_for_unfinished_invalid_exec"]=True
            except Exception as cleanup_error:
                record["cleanup_error"]=type(cleanup_error).__name__+": "+str(cleanup_error)
        raise NativeInfrastructure("Task31 native exec infrastructure invalid; private receipt: "+str(path)) from error
    finally:
        record["finished_at_utc"]=datetime.datetime.now(datetime.timezone.utc).isoformat()
        path.write_text(json.dumps(record,indent=2)+"\n")


