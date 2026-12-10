"""Task-local exact-CID lifecycle transport (not scientific scoring).

The fixed original Docker run template is retained, except --rm is replaced by
explicit create/start/inspect/remove. A private journal survives scientific
catch-all handlers. No native stage is retried and stderr never classifies it.
"""
import json
import os
from pathlib import Path
import re
import selectors
import subprocess
import time
import uuid

REVISION = "exact-native-completion-r2"


class NativeInfrastructure(RuntimeError):
    pass


def write(path, value):
    temporary = path.with_name("." + path.name + ".tmp")
    temporary.write_text(json.dumps(value, indent=2) + "\n")
    temporary.chmod(0o600)
    temporary.replace(path)


def assert_healthy(authority):
    authority = Path(authority)
    for path in sorted(authority.glob("*.json")):
        try:
            row = json.loads(path.read_text())
        except Exception as exc:
            raise NativeInfrastructure("Unreadable private native lifecycle journal: " + str(path)) from exc
        if (row.get("schema") != "exact-owned-native-completion/v2"
                or row.get("disposition") != "verified_native_exit"
                or row.get("closed") is not True):
            raise NativeInfrastructure("Native infrastructure disposition retained: " + str(path))


def attach(command, timeout, limit, merge=False):
    """Bound both output and elapsed time, always reap this exact CLI child."""
    process = subprocess.Popen(command, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT if merge else subprocess.PIPE)
    streams = selectors.DefaultSelector()
    output = [bytearray(), bytearray()]
    total = 0
    started = time.monotonic()
    try:
        for index, pipe in enumerate((process.stdout,) if merge else (process.stdout, process.stderr)):
            os.set_blocking(pipe.fileno(), False)
            streams.register(pipe, selectors.EVENT_READ, index)
        while streams.get_map() or process.poll() is None:
            if time.monotonic() - started > timeout:
                raise NativeInfrastructure("Native attach exceeded its fixed timeout")
            for key, _ in streams.select(0.05):
                data = os.read(key.fileobj.fileno(), 65536)
                if not data:
                    streams.unregister(key.fileobj)
                    key.fileobj.close()
                    continue
                total += len(data)
                if total > limit:
                    raise NativeInfrastructure("Native attach exceeded its fixed output bound")
                output[key.data].extend(data)
            if not streams.get_map() and process.poll() is None:
                time.sleep(0.05)
        code = process.wait(timeout=15)
        return subprocess.CompletedProcess(command, code,
            output[0].decode(errors="replace"), output[1].decode(errors="replace"))
    finally:
        streams.close()
        if process.poll() is None:
            process.kill()
        process.wait(timeout=15)
        for pipe in (process.stdout, process.stderr):
            if pipe is not None and not pipe.closed:
                pipe.close()


def run(argv, *, image, user, authority, timeout, prefix, limit=2*1024*1024,
        merge=False, attacher=None):
    argv = list(argv)
    authority = Path(authority)
    authority.mkdir(parents=True, exist_ok=True, mode=0o700)
    authority.chmod(0o700)
    nonce = uuid.uuid4().hex
    path = authority / (prefix + "-" + nonce + ".json")
    receipt = {"schema": "exact-owned-native-completion/v2", "revision": REVISION,
               "scientific_run_argv": argv, "expected_image": image, "expected_user": user,
               "nonce": nonce, "native_action_retried": False, "disposition": "started",
               "closed": None}
    write(path, receipt)  # A killed wrapper cannot silently disappear.
    cid = None
    identity_verified = False
    result = primary = cleanup_error = None

    def call(command, seconds=20):
        return subprocess.run(command, capture_output=True, text=True, timeout=seconds)

    def owned():
        nonlocal identity_verified
        checked = call([argv[0], "inspect", cid])
        if checked.returncode:
            raise NativeInfrastructure("Exact native CID inspect transport failed")
        try:
            values = json.loads(checked.stdout)
            if not isinstance(values, list) or len(values) != 1 or not isinstance(values[0], dict):
                raise ValueError("one exact container required")
            value = values[0]
            config = value["Config"]
            if (value["Id"] != cid or value["Image"] != image or config["User"] != user
                    or (config.get("Labels") or {}).get("cowork.native.nonce") != nonce):
                raise ValueError("CID/image/user/nonce mismatch")
            identity_verified = True
            if not isinstance(value["State"], dict):
                raise ValueError("State absent")
            return value
        except (ValueError, TypeError, KeyError) as exc:
            raise NativeInfrastructure("Malformed or foreign native identity/state") from exc

    try:
        if (len(argv) < 4 or Path(argv[0]).name != "docker" or argv[1] != "run"
                or not re.fullmatch(r"sha256:[0-9a-f]{64}", image)
                or not re.fullmatch(r"[0-9]+:[0-9]+", user)):
            raise NativeInfrastructure("Expected a fixed pinned native Docker run")
        image_index = argv.index(image)
        head, tail = argv[2:image_index], argv[image_index + 1:]
        rewritten, index = [], 0
        name = prefix + "-" + nonce
        while index < len(head):
            value = head[index]
            if value == "--rm":
                index += 1
                continue
            if value == "--name":
                name = head[index + 1]
                index += 2
                continue
            if value.startswith("--name="):
                name = value.split("=", 1)[1]
                index += 1
                continue
            rewritten.append(value)
            index += 1
        create = [argv[0], "create", "--name", name, "--label",
                  "cowork.native.nonce=" + nonce, *rewritten, image, *tail]
        receipt.update(name=name, create_argv=create)
        platform = None
        for index, value in enumerate(head):
            if value == "--platform":
                platform = head[index + 1]
            elif value.startswith("--platform="):
                platform = value.split("=", 1)[1]
        admission = call([argv[0], "image", "inspect", image])
        receipt["image_admission"] = {"returncode": admission.returncode,
                                      "stdout": admission.stdout, "stderr": admission.stderr}
        if admission.returncode:
            raise NativeInfrastructure("Pinned native image admission unavailable")
        actual = json.loads(admission.stdout)
        if (not isinstance(actual, list) or len(actual) != 1 or actual[0].get("Id") != image
                or (platform is not None and actual[0].get("Os", "") + "/" +
                    actual[0].get("Architecture", "") != platform)):
            raise NativeInfrastructure("Pinned native image identity/platform mismatch")
        receipt["actual_image_inspect"] = actual[0]
        created = call(create, 30)
        receipt["create_result"] = {"returncode": created.returncode,
                                    "stdout": created.stdout, "stderr": created.stderr}
        if created.returncode:
            raise NativeInfrastructure("Native Docker create admission failed")
        returned = created.stdout.strip()
        if not re.fullmatch(r"[0-9a-f]{64}", returned):
            raise NativeInfrastructure("Docker create did not return an exact CID")
        cid = returned
        receipt["container_id"] = cid
        before = owned()
        receipt["inspect_before_start"] = before
        if (before["State"].get("Status") != "created"
                or before["State"].get("Running") is not False
                or before["State"].get("Error") != ""):
            raise NativeInfrastructure("Native CID was not freshly admitted")
        start = [argv[0], "start", "--attach", cid]
        receipt["start_argv"] = start
        write(path, receipt)
        completed = (attacher or attach)(start, timeout, limit, merge)
        receipt["attach_result"] = {"returncode": completed.returncode,
                                    "stdout": completed.stdout, "stderr": completed.stderr}
        after = owned()
        receipt["inspect_after_exit"] = after
        state = after["State"]
        if (state.get("Status") != "exited" or state.get("Running") is not False
                or state.get("Paused") is not False or state.get("Restarting") is not False
                or state.get("Dead") is not False or state.get("OOMKilled") is not False
                or state.get("Error") != "" or type(state.get("ExitCode")) is not int
                or not 0 <= state["ExitCode"] <= 255
                or not isinstance(state.get("StartedAt"), str)
                or not isinstance(state.get("FinishedAt"), str)
                or not state["StartedAt"] or state["StartedAt"].startswith("0001-")
                or not state["FinishedAt"] or state["FinishedAt"].startswith("0001-")):
            raise NativeInfrastructure("Native stopped/completed state is unproven")
        if completed.returncode != state["ExitCode"]:
            raise NativeInfrastructure("Native attach exit disagrees with trusted stopped exit")
        result = subprocess.CompletedProcess(argv, state["ExitCode"], completed.stdout, completed.stderr)
        receipt.update(native_exit_code=state["ExitCode"], disposition="verified_native_exit")
    except Exception as exc:
        primary = exc
        receipt.update(disposition="infrastructure", error=type(exc).__name__ + ": " + str(exc))
    finally:
        if cid is not None:
            try:
                # Identity may be retried read-only, execution never is.
                inspection_failure = None
                try:
                    receipt["inspect_before_cleanup"] = owned()
                except Exception as exc:
                    # A previously verified immutable CID is still the only
                    # removable identity. Do not strand it merely because the
                    # daemon lost an inspect reply; the trial remains invalid.
                    if not identity_verified:
                        raise
                    inspection_failure = exc
                    receipt["cleanup_inspection_error"] = type(exc).__name__ + ": " + str(exc)
                removed = call([argv[0], "rm", "--force", cid])
                receipt["cleanup_result"] = {"returncode": removed.returncode,
                                            "stdout": removed.stdout, "stderr": removed.stderr}
                if removed.returncode:
                    raise NativeInfrastructure("Exact owned native CID removal failed")
                absent = call([argv[0], "container", "ls", "--all", "--no-trunc",
                               "--filter", "id=" + cid, "--format", "{{.ID}}"])
                receipt["cleanup_absence"] = {"returncode": absent.returncode,
                                             "stdout": absent.stdout, "stderr": absent.stderr}
                if absent.returncode or absent.stdout.strip():
                    raise NativeInfrastructure("Exact native absence is unproven")
                receipt["closed"] = True
                if inspection_failure is not None:
                    raise NativeInfrastructure("Cleanup inspect transport was unavailable") from inspection_failure
            except Exception as exc:
                cleanup_error = exc
                receipt.update(closed=receipt.get("closed") is True, disposition="infrastructure",
                               cleanup_error=type(exc).__name__ + ": " + str(exc))
        else:
            receipt["unverified_admission_retained"] = receipt.get("name")
        write(path, receipt)
    if primary is not None or cleanup_error is not None:
        raise NativeInfrastructure("Native lifecycle invalid; private journal: " + str(path)) from (primary or cleanup_error)
    result.native_execution_receipt = str(path)
    result.native_execution_record = receipt
    return result

