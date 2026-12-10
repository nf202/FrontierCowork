#!/usr/bin/env python3
"""Trusted Harbor collect hook: settle and bind exact declared source states."""
import hashlib
import json
import os
from pathlib import Path
import signal
import stat
import time

ARTIFACTS=("rtl/capture_bridge.sv","host/decode_capture.py","tests/regression.py","release.md")
if os.geteuid()!=0:
    raise RuntimeError("collector must run as root")
if Path("/capture26-seal").exists() or Path("/capture26-seal").is_symlink():
    raise RuntimeError("collector seal already exists; refusing to overwrite authority")
# Collect runs after the agent phase. PID1 is root by environment definition.
deadline=time.monotonic()+5
while True:
    alive=[]
    for path in Path("/proc").iterdir():
        if not path.name.isdecimal(): continue
        try:
            fields=dict(line.split(":",1) for line in (path/"status").read_text().splitlines() if ":" in line)
            if 65534 in map(int,fields.get("Uid","").split()) and fields.get("State","").strip()[:1] not in ("Z","X"):
                if path.name=="1": raise RuntimeError("candidate UID owns PID1; collector lifecycle invalid")
                alive.append(int(path.name))
        except (FileNotFoundError,ProcessLookupError): pass
    if not alive: break
    for pid in alive:
        try: os.kill(pid,signal.SIGKILL)
        except ProcessLookupError: pass
    if time.monotonic()>deadline: raise RuntimeError("candidate did not quiesce")
    time.sleep(0.02)
os.umask(0o077)
seal=Path("/capture26-seal")
seal.mkdir(mode=0o700)
(seal/"candidate").mkdir(mode=0o700)
receipt={"schema":1,"task_id":"26","source_root":"/work","candidate_uid":65534,
         "candidate_processes_quiescent":True,"artifacts":{}}
for rel in ARTIFACTS:
    source=Path("/work")/rel
    try:
        if any(part.is_symlink() for part in (source,*source.parents)):
            raise ValueError("symbolic-link artifact path")
        info=source.lstat()
        if not stat.S_ISREG(info.st_mode) or not 0<info.st_size<=1024*1024:
            raise ValueError("nonregular, empty or oversized artifact")
        with os.fdopen(os.open(source,os.O_RDONLY|os.O_NOFOLLOW),"rb") as stream:
            content=stream.read(1024*1024+1)
        if len(content)>1024*1024: raise ValueError("artifact grew past limit")
        target=seal/"candidate"/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(content)
        receipt["artifacts"][rel]={"status":"present","size":len(content),"sha256":hashlib.sha256(content).hexdigest()}
    except FileNotFoundError:
        receipt["artifacts"][rel]={"status":"missing"}
    except NotADirectoryError:
        receipt["artifacts"][rel]={"status":"rejected","reason":"artifact parent component is not a directory"}
    except ValueError as error:
        receipt["artifacts"][rel]={"status":"rejected","reason":str(error)}
# Permission/I/O faults deliberately abort without receipt, hence invalid/null.
(seal/"receipt.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
print(json.dumps({"collector":"completed","artifacts":receipt["artifacts"]},sort_keys=True))
