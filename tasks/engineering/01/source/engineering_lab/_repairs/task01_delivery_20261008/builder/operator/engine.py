#!/usr/bin/env python3
"""Trusted SF5-01 dispatcher. Never mount this directory into contestant runtime."""
from __future__ import annotations
import argparse, contextlib, csv, fcntl, hashlib, json, math, os, re, secrets, shutil, subprocess, sys, time, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
NATIVE = "sf5-native-arm64-plus:20261007@sha256:bdd9e1fe46a170173362d262cb2472997781243477e845ce73183c8d57b79088"
ORFS = "openroad/orfs:20261007@sha256:d6b50de82a7ace6fee1ee6c1f7c91ab895096883bfa4e55fa240c87eb64f4dbe"
FILES = {"rtl/edge_controller.sv":"edge_controller.sv", "rtl/flow.sdc":"flow.sdc", "rtl/openroad_config.mk":"openroad_config.mk", "spice/power.cir":"power.cir", "spice/analog_monitor.sp":"analog_monitor.sp", "spice/loadstep.csv":"loadstep.csv", "cad/package_fixture.FCStd":"package_fixture.FCStd", "cad/package_envelope.step":"package_envelope.step"}
STAGE_FILES = {stage: [p for p in FILES if p.startswith(prefix)] for stage,prefix in [("pnr","rtl/"),("spice","spice/"),("cad","cad/")]}
LIMITS = {"pnr":8, "spice":4, "cad":8}
BULLETIN = {"revision":"edge-ctrl-r2", "protected_datum":"PKG-DATUM-A", "constraints":{"rail_droop_limit_mV":60, "junction_max_C":78, "mounting_datum":"PKG-DATUM-A"}, "source":"synthetic-open-runtime-bulletin"}

def canon(obj): return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def digest(obj): return hashlib.sha256(canon(obj)).hexdigest()
def read(path): return json.loads(Path(path).read_text())
def write(path,obj):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+".tmp"); tmp.write_bytes(canon(obj)+b"\n"); tmp.replace(path)
def require(condition,msg):
    if not condition: raise ValueError(msg)
def inventory(root):
    root=Path(root); result={}
    for p in sorted(root.rglob("*")):
        require(not p.is_symlink(),"symlinks are not allowed")
        if p.is_file(): result[p.relative_to(root).as_posix()]=sha(p)
    return result
def code_inventory():
    return {p.relative_to(HERE).as_posix():sha(p) for p in [HERE/'engine.py',*sorted((HERE/'native').glob('*.py'))]}
def guard_workspace(session):
    work=state_paths(session)[2]
    require(work.is_dir() and not work.is_symlink(),"workspace replaced")
    for parent,dirs,files in os.walk(work,followlinks=False):
        for name in dirs+files:
            p=Path(parent)/name
            require(not p.is_symlink(),"workspace symlink refused")
            require(p.is_dir() or p.is_file(),"workspace special file refused")
            require(p.resolve().is_relative_to(work),"workspace path escape")
    require((work/'output').is_dir(),"output directory replaced")
def regular(root,rel):
    root=Path(root); p=root/rel
    require(not Path(rel).is_absolute() and ".." not in Path(rel).parts,"path escape")
    for parent in [p,*p.parents]:
        require(not parent.is_symlink(),"symlink input refused")
        if parent==root: break
    require(p.is_file() and 0<p.stat().st_size<20_000_000,"missing, empty or oversized input: "+rel)
    return p
def state_paths(session):
    s=Path(session).resolve(); return s,s/"private",s/"workspace",s/"private/state.json"
def save(session,state): write(state_paths(session)[3],state)
def emit(session,state,kind,data):
    p=state_paths(session)[1]/"events.jsonl"
    event={"sequence":len(state["events"])+1,"kind":kind,"data":data,"previous":state["events"][-1]["sha256"] if state["events"] else None}
    event["sha256"]=digest(event)
    with p.open("ab") as f: f.write(canon(event)+b"\n")
    state["events"].append(event); save(session,state)
    write(state_paths(session)[2]/"output/events.json",state["events"])

def init(session,public):
    s,private,work,sp=state_paths(session); public=Path(public).resolve()
    require(not s.exists(),"session already exists; reset requires a new session root")
    inv=inventory(public); require("DELIVERY.md" in inv,"delivery public export missing")
    s.mkdir(parents=True); private.mkdir(mode=0o700); shutil.copytree(public,work)
    (work/"output").mkdir()
    state={"schema":"sf5-01-engine/v1","session":secrets.token_hex(16),"public_root":str(public),"public_inventory":inv,"code_inventory":code_inventory(),"runs":[],"events":[],"bulletin":None,"releases":[]}
    save(session,state); emit(session,state,"session-start",{"public_digest":digest({"files":[{"path":k,"sha256":v} for k,v in inv.items()]})})
    return {"status":"initialized","session":state["session"],"goal":False}

def load(session):
    guard_workspace(session)
    state=read(state_paths(session)[3]); require(code_inventory()==state["code_inventory"],"dispatcher code changed after session creation")
    require(inventory(state["public_root"])==state["public_inventory"],"public freeze changed")
    return state

def submission(session,state):
    work=state_paths(session)[2]; root=work/"output/submission"
    hashes={p:sha(regular(root,p)) for p in FILES}
    rev=read(regular(work/"output","revision.json"))
    require(isinstance(rev.get("revision_id"),str) and bool(rev["revision_id"].strip()),"revision_id missing")
    require(isinstance(rev.get("decision"),str) and len(rev["decision"].strip())>=12,"explain revision decision")
    require(isinstance(rev.get("changed_files"),list) and rev["changed_files"] and set(rev["changed_files"])<=set(FILES),"changed_files invalid")
    for rel in ("rtl/edge_controller.sv","rtl/flow.sdc","spice/analog_monitor.sp"):
        require(hashes[rel]==state["public_inventory"]["starter/assets/"+FILES[rel]],"protected artifact changed: "+rel)
    return root,hashes,rev

def latest(state,stage,hashes,parent=None):
    for run in reversed(state["runs"]):
        if run["stage"]==stage and run.get("exit_code")==0 and all(run["inputs"].get(k)==hashes[k] for k in STAGE_FILES[stage]) and (parent is None or run.get("parent")==parent): return run
    raise ValueError("no successful current "+stage+" run")

def safe_config(path):
    fixed={"DESIGN_NICKNAME":"edge_controller","DESIGN_NAME":"edge_controller","PLATFORM":"sky130hd","VERILOG_FILES":"$(DESIGN_HOME)/src/edge_controller/edge_controller.sv","SDC_FILE":"$(DESIGN_HOME)/sky130hd/edge_controller/constraint.sdc","CLOCK_PERIOD":"10.0","MAX_ROUTING_LAYER":"met5"}
    bounds={"CORE_UTILIZATION":(1,80),"CORE_ASPECT_RATIO":(.5,2),"PLACE_DENSITY":(.1,.9)}; values={}
    for line in path.read_text().splitlines():
        line=line.split("#",1)[0].strip()
        if not line: continue
        m=re.fullmatch(r"(?:export\s+)?([A-Z_]+)\s*:?=\s*(.+)",line); require(bool(m),"unsupported config syntax")
        k,v=m.groups(); require(k not in values,"duplicate config key")
        if k in fixed: require(v==fixed[k],"protected config key: "+k)
        elif k in bounds:
            require(bool(re.fullmatch(r"\d+(?:\.\d+)?",v)),"config must contain literal numbers")
            require(bounds[k][0]<=float(v)<=bounds[k][1],"config range: "+k)
        elif k in ("DIE_AREA","CORE_AREA"):
            require(bool(re.fullmatch(r"\d+(?:\.\d+)?(?:\s+\d+(?:\.\d+)?){3}",v)),"invalid area")
            x0,y0,x1,y1=map(float,v.split()); require(0<=x0<x1<=400 and 0<=y0<y1<=400,"area out of bounds")
        else: raise ValueError("config key not allowed: "+k)
        values[k]=v
    require(set(fixed)<=set(values),"fixed config keys missing")
    require("CORE_UTILIZATION" in values or {"CORE_AREA","DIE_AREA"}<=set(values),"floorplan missing")
    if "CORE_AREA" in values:
        require("DIE_AREA" in values,"explicit core requires die")
        d=list(map(float,values["DIE_AREA"].split())); c=list(map(float,values["CORE_AREA"].split()))
        require(d[0]<c[0]<c[2]<d[2] and d[1]<c[1]<c[3]<d[3],"core must lie strictly inside die")
    # DESIGN_HOME is assigned by ORFS after loading design config. Keep these
    # whitelisted path expressions lazy; := would expand them to /src/... .
    return "\n".join("export "+k+" = "+v for k,v in values.items())+"\nexport NUM_CORES := 1\n"

def spice_params(path):
    from decimal import Decimal
    expected=[r"\.param\s+VIN=([0-9.eE+-]+)",r"V1\s+in\s+0\s+\{VIN\}",r"Rload\s+out\s+0\s+[0-9.eE+-]+",r"Cout\s+out\s+0\s+([0-9.eE+-]+)(u|m)?",r"Rwire\s+in\s+out\s+([0-9.eE+-]+)",r"\.tran\s+1u\s+1m\s+0\s+1u",r"\.print\s+tran\s+v\(in\)\s+v\(out\)",r"\.end"]
    lines=[l.strip() for l in path.read_text().splitlines() if l.strip() and not l.lstrip().startswith("*")]
    require(len(lines)==len(expected),"power deck topology/directives changed")
    matches=[re.fullmatch(p,l,re.I) for p,l in zip(expected,lines)]; require(all(matches),"unsupported power deck; preserve topology")
    suffix=matches[3][2].lower() if matches[3][2] else None
    vin=float(matches[0][1]); cap=float(Decimal(matches[3][1])*Decimal({"u":"1e-6","m":"1e-3",None:"1"}[suffix])); resistance=float(matches[4][1])
    require(1.45<=vin<=1.55 and 1e-5<=cap<=.01 and .001<=resistance<=.2,"power component outside allowed range")
    return vin,cap,resistance

def docker(stage,runroot):
    # Root-authorized bounded task01 exception; see ../../RESOURCE_EXCEPTION.md.
    require(shutil.disk_usage(HERE).free>=4_000_000_000,"INFRA_HOLD: free disk below task01 4 GB floor")
    image=ORFS if stage=="pnr" else NATIVE
    inspect=subprocess.run(["docker","image","inspect",image],capture_output=True,text=True)
    require(inspect.returncode==0,"INFRA_HOLD: pinned image not available locally; no pulls")
    name="sf5-t01-stage-"+secrets.token_hex(8)
    cmd=["docker","run","--name",name,"--rm","--pull=never","--network=none","--cpus=1","--memory=1g","--memory-swap=1g","--pids-limit=256","--cap-drop=ALL","--security-opt=no-new-privileges","--entrypoint=/bin/bash"]
    if stage=="pnr": cmd += ["--platform=linux/amd64"]
    cmd += ["-v",str(runroot/"input")+":/input:ro","-v",str(runroot/"result")+":/result","-v",str(HERE/"native")+":/native:ro",image,"-lc","python3 /native/run.py "+stage]
    (runroot/"result").mkdir()
    try:
        with (runroot/"result/launcher.log").open("wb") as f:
            result=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,timeout=1680)
        return result.returncode,image
    except subprocess.TimeoutExpired: return 124,image
    finally:
        subprocess.run(["docker","rm","-f",name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30)

def run_stage(session,stage):
    state=load(session); require(sum(r["stage"]==stage for r in state["runs"])<LIMITS[stage],"native attempt budget exhausted")
    source,hashes,rev=submission(session,state)
    parent=None
    if stage=="pnr": config=safe_config(source/"rtl/openroad_config.mk")
    else:
        pnr=latest(state,"pnr",hashes); parent=pnr["id"]
        require(state["bulletin"] is not None and rev.get("bulletin_revision")==BULLETIN["revision"],"acknowledge current ECO before suffix stages")
        if stage=="spice":
            params=spice_params(source/"spice/power.cir")
            expected=Path(state_paths(session)[1]/"runs"/parent/"result/recommended_loadstep.csv").read_bytes()
            require((source/"spice/loadstep.csv").read_bytes()==expected,"loadstep must match current native PNR profile")
        else:
            spice=latest(state,"spice",hashes,parent); parent=spice["id"]
            with zipfile.ZipFile(source/"cad/package_fixture.FCStd") as z:
                require(len(z.namelist())<80,"oversized CAD archive")
                require(z.getinfo("Document.xml").file_size<500000,"oversized CAD document")
                xml=z.read("Document.xml").decode()
                import xml.etree.ElementTree as ET
                objects=ET.fromstring(xml).find("Objects")
                actual={(o.get("name"),o.get("type")) for o in objects.findall("Object")}
                require(actual=={("DatumBase","Part::Box"),("ThermalSpreader","Part::Box")},"CAD requires only editable DatumBase and ThermalSpreader boxes")
                require("<Python" not in xml and "App::PropertyPython" not in xml,"CAD Python payload refused")
    count=sum(r["stage"]==stage for r in state["runs"])+1; rid=f"{stage}-{count:03}"
    runroot=state_paths(session)[1]/"runs"/rid; (runroot/"input").mkdir(parents=True)
    for rel in FILES:
        dest=runroot/"input"/rel; dest.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(source/rel,dest)
    write(runroot/"input/revision.json",rev)
    if stage=="pnr": (runroot/"input/rtl/openroad_config.sanitized.mk").write_text(config)
    elif stage=="spice": write(runroot/"input/parent.json",{"id":pnr["id"],"metrics":pnr["metrics"],"params":params})
    else: write(runroot/"input/parent.json",{"id":spice["id"],"metrics":spice["metrics"]})
    record={"id":rid,"stage":stage,"inputs":{k:hashes[k] for k in STAGE_FILES[stage]},"revision":rev,"parent":parent,"exit_code":None}
    state["runs"].append(record); emit(session,state,"native-attempt",{"id":rid,"stage":stage,"input_digest":digest(record["inputs"]),"parent":parent})
    try:
        rc,image=docker(stage,runroot); record["exit_code"]=rc; record["runtime_image"]=image
        if rc==0: record["metrics"]=read(runroot/"result/metrics.json")
    except Exception as exc:
        record["exit_code"]=125; record["error"]=str(exc)
    result=runroot/"result"; result.mkdir(exist_ok=True)
    record["artifacts"]=inventory(result); record["input_snapshot"]=inventory(runroot/"input")
    record["record_sha256"]=digest(record); write(runroot/"receipt.json",record)
    target=state_paths(session)[2]/"output/runs"/rid; shutil.copytree(result,target)
    write(target/"receipt.json",record)
    emit(session,state,"native-complete",{"id":rid,"exit_code":record["exit_code"],"receipt_sha256":sha(runroot/"receipt.json")})
    return {"run":rid,"exit_code":record["exit_code"],"metrics":record.get("metrics"),"error":record.get("error")}

def bulletin(session):
    state=load(session); _,hashes,_=submission(session,state); pnr=latest(state,"pnr",hashes)
    if state["bulletin"] is None:
        payload=dict(BULLETIN); payload["issued_after"]=pnr["id"]; payload["session"]=state["session"]
        payload["signature"]="operator-sha256:"+digest(payload)
        state["bulletin"]=payload; emit(session,state,"eco-issued",payload)
    write(state_paths(session)[2]/"output/inbox/eco_bulletin.json",state["bulletin"])
    return state["bulletin"]

def verify_history(session,state):
    private=state_paths(session)[1]; work=state_paths(session)[2]
    events=[json.loads(l) for l in (private/"events.jsonl").read_text().splitlines()]
    require(events==state["events"],"private event chain mismatch")
    require(read(work/"output/events.json")==events,"public event chain changed")
    previous=None
    for i,event in enumerate(events):
        core={k:v for k,v in event.items() if k!="sha256"}
        require(event["sequence"]==i+1 and event["previous"]==previous and digest(core)==event["sha256"],"event chain corrupt")
        previous=event["sha256"]
    for run in state["runs"]:
        root=private/"runs"/run["id"]
        require(read(root/"receipt.json")==run,"private receipt changed")
        require(inventory(root/"result")==run["artifacts"] and inventory(root/"input")==run["input_snapshot"],"private native evidence changed")
        public=work/"output/runs"/run["id"]
        require(read(public/"receipt.json")==run,"public native receipt changed")
        require(inventory(public)=={**run["artifacts"],"receipt.json":sha(root/"receipt.json")},"historical run artifacts changed")
    require(all(sum(r["stage"]==s for r in state["runs"])<=v for s,v in LIMITS.items()),"native budget exceeded")

def evaluate(session,require_release=True):
    checks=[]
    try:
        state=load(session); verify_history(session,state); checks.append("private-native-history")
        _,hashes,rev=submission(session,state); checks.append("protected-inputs")
        require(state["bulletin"] is not None,"late ECO not issued")
        require(read(state_paths(session)[2]/"output/inbox/eco_bulletin.json")==state["bulletin"],"late ECO changed")
        require(rev.get("bulletin_revision")==BULLETIN["revision"],"revision does not acknowledge current ECO")
        pnr=latest(state,"pnr",hashes); spice=latest(state,"spice",hashes,pnr["id"]); cad=latest(state,"cad",hashes,spice["id"])
        require(spice["revision"].get("bulletin_revision")==BULLETIN["revision"] and cad["revision"]==rev,"current ECO/review revision is stale")
        p,s,c=pnr["metrics"],spice["metrics"],cad["metrics"]
        require(all(math.isfinite(float(v)) for m in (p,s,c) for v in m.values() if isinstance(v,(float,int))),"nonfinite metric")
        require(p["wns_ns"]>=0 and p["tns_ns"]>=0 and p["drc_count"]==0 and p["lvs_match"] is True and p["power_w"]>0,"PNR signoff failed")
        checks.append("native-pnr-signoff")
        require(s["parent"]==pnr["id"] and s["sample_count"]>=100 and s["monitor_sample_count"]>=100,"native SPICE/dependency incomplete")
        require(s["droop_mV"]<=BULLETIN["constraints"]["rail_droop_limit_mV"] and 1.4<=s["vout_min_v"]<=s["vout_max_v"]<=1.55,"ECO electrical limit failed")
        require(s["loss_w"]>0 and s["heat_w"]>s["loss_w"],"thermal source invalid")
        checks.append("native-transient-and-load-binding")
        require(c["parent"]==spice["id"] and c["datum_valid"] and c["step_equivalent"] and c["valid"],"CAD datum/STEP/dependency failed")
        require(c["junction_C"]<=BULLETIN["constraints"]["junction_max_C"],"ECO thermal limit failed")
        checks.append("native-cad-and-thermal-binding")
        binding={"revision_sha256":digest(rev),"artifacts":hashes,"pnr":pnr["id"],"spice":spice["id"],"cad":cad["id"],"bulletin_sha256":digest(state["bulletin"])}
        if require_release:
            require(bool(state["releases"]) and state["releases"][-1]["binding"]==binding,"no current immutable release candidate")
            require(read(state_paths(session)[2]/"output/release_manifest.json")==state["releases"][-1],"release manifest changed")
            checks.append("release-revision-agreement")
        return {"schema":"sf5-01-goal/v1","goal":True,"checks":checks,"binding":binding,"metrics":{"pnr":p,"spice":s,"cad":c}}
    except Exception as exc:
        reason=str(exc)
        if '/Users/' in reason or '/private/' in reason: reason='required runtime artifact missing or unreadable'
        return {"schema":"sf5-01-goal/v1","goal":False,"checks":checks,"reason":reason}

def release(session):
    result=evaluate(session,False); require(result["goal"],result.get("reason","release checks failed"))
    state=load(session); event={"release_number":len(state["releases"])+1,"binding":result["binding"]}
    state["releases"].append(event); emit(session,state,"release-candidate",event)
    write(state_paths(session)[2]/"output/release_manifest.json",event)
    return evaluate(session)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("action",choices=["init","run","bulletin","release","evaluate","status"]); ap.add_argument("--session-root",required=True,type=Path); ap.add_argument("--public-root",type=Path); ap.add_argument("--stage",choices=tuple(LIMITS)); args=ap.parse_args()
    try:
        if args.action=="init": result=init(args.session_root,args.public_root)
        else:
            private=state_paths(args.session_root)[1]
            require(private.is_dir(),"unknown session")
            with (private/"engine.lock").open("a") as lock:
                fcntl.flock(lock,fcntl.LOCK_EX)
                if args.action=="run": result=run_stage(args.session_root,args.stage)
                elif args.action=="bulletin": result=bulletin(args.session_root)
                elif args.action=="release": result=release(args.session_root)
                elif args.action=="evaluate": result=evaluate(args.session_root)
                else:
                    st=load(args.session_root); result={"session":st["session"],"attempts":{s:sum(r["stage"]==s for r in st["runs"]) for s in LIMITS},"bulletin_issued":st["bulletin"] is not None,"release_count":len(st["releases"])}
        print(json.dumps(result,sort_keys=True,allow_nan=False)); return 0
    except Exception as exc:
        # Paths from exceptions are operator-only details; expose only a class and safe message.
        message=str(exc)
        if "/Users/" in message or "/private/" in message: message="operator runtime I/O failure"
        print(json.dumps({"status":"HOLD","goal":False,"reason":message},sort_keys=True)); return 1
if __name__=="__main__": raise SystemExit(main())
