"""Terminate participant descendants as their own UID, without CAP_KILL.

This is an operator-only exact-session action, not a participant tool. It does
not change the preserved v1/v2 runtime modules that used UID0 without CAP_KILL.
"""
import json
import hashlib
import math
import os
import selectors
import subprocess
import time


SCRIPT = r'''import json,os,pathlib,signal,sys,time
me=os.getpid(); killed=set(); errors=[]
def live():
 found=[]
 for path in pathlib.Path('/proc').iterdir():
  if not path.name.isdigit() or int(path.name) in (1,me):continue
  try:
   status=(path/'status').read_text()
   uid=int(next(x for x in status.splitlines() if x.startswith('Uid:')).split()[1])
   state=next(x for x in status.splitlines() if x.startswith('State:')).split()[1]
   if uid==65534 and state not in ('Z','X'):found.append(int(path.name))
  except (FileNotFoundError,ProcessLookupError):pass
  except Exception as exc:errors.append({'pid':path.name,'phase':'scan','error':type(exc).__name__+': '+str(exc)})
 return found
status=pathlib.Path('/proc/self/status').read_text()
evidence={'cleanup_uid':os.geteuid(),'cleanup_pid':me,'cap_eff':next(x for x in status.splitlines() if x.startswith('CapEff:')).split()[1]}
if os.geteuid()!=65534:raise RuntimeError('cleanup must use the participant UID')
for attempt in range(5):
 targets=live()
 if not targets:break
 for pid in targets:
  try:os.kill(pid,signal.SIGKILL);killed.add(pid)
  except ProcessLookupError:pass
  except Exception as exc:errors.append({'pid':pid,'phase':'kill','error':type(exc).__name__+': '+str(exc)})
 time.sleep(0.02)
remaining=live()
evidence.update(terminated_participant_pids=sorted(killed),remaining_live_participant_pids=remaining,errors=errors,zombies_excluded=True,passed=not remaining and not errors)
print(json.dumps(evidence),flush=True)
sys.exit(0 if evidence['passed'] else 1)
'''


def close_exact(engine, record):
    evidence = {"container": record["container"], "container_absent": False}
    try:
        found = engine.docker(["inspect", record["container"]], timeout=5)
        absent = found.returncode != 0 and any(marker in found.stderr.lower()
                                               for marker in ("no such object", "no such container"))
        if not absent:
            if found.returncode:
                raise RuntimeError("owned container state unknown: " + found.stderr[-2000:])
            value = json.loads(found.stdout)[0]
            if value["Config"].get("Labels", {}).get("delivery-broker") != record["session"]:
                raise ValueError("foreign container label; no removal authorized")
            removed = engine.docker(["rm", "--force", record["container"]], timeout=10)
            evidence["remove_exit_code"] = removed.returncode
            found = engine.docker(["inspect", record["container"]], timeout=5)
            absent = found.returncode != 0 and any(marker in found.stderr.lower()
                                                   for marker in ("no such object", "no such container"))
        evidence["container_absent"] = absent
    except Exception as exc:
        evidence["error"] = type(exc).__name__ + ": " + str(exc)
    return evidence


def clean(engine, record):
    root, current = engine.load_session(record["session"])
    if current != record:
        raise ValueError("cleanup session record changed")
    if (root / "operator/cleanup-blocked.json").exists():
        raise RuntimeError("session has terminal cleanup HOLD; operator must start a new session")
    argv = ["exec", "--user=65534:65534", "--workdir=/tmp", record["container"],
            "/usr/bin/python3", "-I", "-S", "-c", SCRIPT]
    evidence = {"schema": "same-uid-participant-cleanup/v1", "container": record["container"],
                "argv": ["docker", *argv], "passed": False, "model_scored": False}
    try:
        result = engine.docker(argv, timeout=10)
        evidence.update(exit_code=result.returncode, stdout=result.stdout[-100000:], stderr=result.stderr[-10000:])
        parsed = json.loads(result.stdout)
        evidence["result"] = parsed
        evidence["passed"] = (result.returncode == 0 and parsed.get("cleanup_uid") == 65534
                              and parsed.get("remaining_live_participant_pids") == []
                              and parsed.get("errors") == [] and parsed.get("passed") is True)
    except Exception as exc:
        evidence["error"] = type(exc).__name__ + ": " + str(exc)
    path = root / "operator" / ("same-uid-cleanup-" + str(time.time_ns()) + ".json")
    if not evidence["passed"]:
        evidence["terminal_closure"] = close_exact(engine, record)
        engine.write(root / "operator/cleanup-blocked.json", evidence)
        engine.write(path, evidence)
        raise RuntimeError("participant cleanup unresolved; exact operator evidence: " + str(path))
    engine.write(path, evidence)
    return evidence["result"]


def execute(engine, session, script, timeout=60):
    """Bounded host client lifecycle independent of participant cleanup success."""
    if type(script) is not str or len(script.encode()) > 131072:
        raise ValueError("script must be at most 128 KiB")
    if type(timeout) not in (int, float) or not math.isfinite(timeout) or not 1 <= timeout <= 180:
        raise ValueError("timeout must be finite and between 1 and 180 seconds")
    root, record = engine.load_session(session)
    if (root / "operator/cleanup-blocked.json").exists():
        raise ValueError("session is terminally blocked by unresolved cleanup; no reuse")
    engine.inspect_session(record)
    if engine.digest(engine.inventory(record["public_root"])) != record["public_digest"]:
        raise ValueError("public bytes changed")
    audit = root / "operator" / ("exec-" + str(time.time_ns()))
    audit.mkdir()
    argv = ["docker", "exec", "--user=65534:65534", "--workdir=/submission", record["container"],
            "/usr/bin/timeout", "--signal=TERM", "--kill-after=3", str(timeout),
            "/bin/bash", "--noprofile", "--norc", "-c", script]
    limit, written, failure, code = 2 * 1024 * 1024, 0, None, 125
    paths = [audit / "stdout.txt", audit / "stderr.txt"]
    process, streams, cleanup_result, cleanup_error = None, None, None, None
    lifecycle = {"client_killed": False, "client_reaped": False, "errors": []}
    started = time.monotonic()
    with paths[0].open("wb") as stdout, paths[1].open("wb") as stderr:
        try:
            process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            streams = selectors.DefaultSelector()
            for pipe, target in ((process.stdout, stdout), (process.stderr, stderr)):
                os.set_blocking(pipe.fileno(), False)
                streams.register(pipe, selectors.EVENT_READ, target)
            while streams.get_map() or process.poll() is None:
                if time.monotonic() - started > timeout + 8:
                    failure = "host_timeout"
                    break
                ready = streams.select(0.05) if streams.get_map() else []
                if not streams.get_map() and process.poll() is None:
                    time.sleep(0.05)
                for key, _ in ready:
                    block = os.read(key.fileobj.fileno(), 65536)
                    if not block:
                        streams.unregister(key.fileobj)
                        key.fileobj.close()
                        continue
                    remaining = limit - written
                    key.data.write(block[:remaining])
                    written += min(len(block), remaining)
                    if len(block) > remaining:
                        failure = "output_limit"
                        break
                if failure:
                    break
        except Exception as exc:
            failure = "host_error"
            lifecycle["errors"].append(type(exc).__name__ + ": " + str(exc))
        finally:
            if streams is not None:
                streams.close()
            if process is not None:
                if process.poll() is None:
                    try:
                        process.kill()
                        lifecycle["client_killed"] = True
                    except ProcessLookupError:
                        pass
                    except Exception as exc:
                        lifecycle["errors"].append("client kill: " + str(exc))
                try:
                    code = process.wait(timeout=5)
                    lifecycle["client_reaped"] = True
                except Exception as exc:
                    lifecycle["errors"].append("client reap: " + str(exc))
                for pipe in (process.stdout, process.stderr):
                    try:
                        pipe.close()
                    except Exception:
                        pass
            try:
                cleanup_result = clean(engine, record)
            except Exception as exc:
                cleanup_error = type(exc).__name__ + ": " + str(exc)
    def excerpt(path, size):
        with path.open("rb") as stream:
            return stream.read(size).decode("utf-8", errors="replace")
    terminal_failure = cleanup_error is not None or not lifecycle["client_reaped"]
    if terminal_failure:
        if not (root / "operator/cleanup-blocked.json").exists():
            engine.write(root / "operator/cleanup-blocked.json", {"terminal_closure": close_exact(engine, record),
                         "reason": "host client lifecycle unresolved", "client_lifecycle": lifecycle})
        if process is not None and not lifecycle["client_reaped"]:
            try:
                if process.poll() is None:
                    process.kill()
                    lifecycle["client_killed"] = True
                process.wait(timeout=5)
                lifecycle["client_reaped"] = True
            except Exception as exc:
                lifecycle["errors"].append("final client reap: " + str(exc))
    if lifecycle["errors"] and failure is None:
        failure = "host_error"
    result = {"exit_code": 124 if failure == "host_timeout" else 125 if failure or terminal_failure else code,
              "stdout": excerpt(paths[0], 200000), "stderr": excerpt(paths[1], 50000),
              "output_limit_exceeded": failure == "output_limit", "host_timeout": failure == "host_timeout"}
    engine.write(audit / "receipt.json", {"script_sha256": hashlib.sha256(script.encode()).hexdigest(),
                 "timeout_sec": timeout, "output_limit_bytes": limit, "recorded_bytes": written,
                 "cleanup": cleanup_result, "cleanup_error": cleanup_error,
                 "client_lifecycle": lifecycle, "result": result})
    if terminal_failure:
        raise RuntimeError("participant execution cleanup failed; session cannot be reused")
    return result
