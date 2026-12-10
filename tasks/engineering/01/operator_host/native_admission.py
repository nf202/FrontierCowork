"""Private exact-CID admission/completion proof. Never interpret native stderr."""
import datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess
import uuid


class NativeInfrastructure(RuntimeError):
    pass


def option(arguments, name):
    for position, value in enumerate(arguments):
        if value == name:
            return arguments[position + 1]
        if value.startswith(name + "="):
            return value.split("=", 1)[1]
    raise NativeInfrastructure("Missing fixed native option " + name)


def stamp(value):
    if not isinstance(value, str) or value.startswith(("0000-", "0001-")):
        raise NativeInfrastructure("Native execution has no real start/finish time")
    parsed = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise NativeInfrastructure("Native execution timestamp lacks timezone")
    return parsed


def run(command, *, task_id, image, user, timeout, receipt_path, logfile=None):
    """Run one charged action, once; only daemon-attested native rc is semantic."""
    command = list(map(str, command))
    if command[:2] != ["docker", "run"] or command.count(image) != 1:
        raise NativeInfrastructure("Unexpected private native Docker specification")
    index = command.index(image)
    before, scientific = command[2:index], command[index + 1:]
    if option(before, "--user") != user:
        raise NativeInfrastructure("Fixed native user differs before admission")
    entrypoint = option(before, "--entrypoint")
    token = uuid.uuid4().hex
    label = "cowork.native" + task_id
    create = ["docker", "create", *[value for value in before if value != "--rm"],
              "--label", label + "=" + token, image, *scientific]
    receipt = {"schema": "exact-native-container-completion/v1", "task_id": task_id,
               "token": token, "expected_image": image, "expected_user": user,
               "expected_entrypoint": [entrypoint], "scientific_argv": scientific,
               "create_argv": create, "verified_native_completion": False,
               "outcome": "infra", "no_native_retry": True}
    receipt_path = Path(receipt_path)
    container, stopped = None, False
    receipt["planned_at_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    # Interrupted/lost transport must retain its unique name/CID for operator
    # recovery, never disappear or trigger a repeat of the charged native work.
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
    try:
        created = subprocess.run(create, capture_output=True, text=True, timeout=30)
        receipt["create_result"] = {"returncode": created.returncode, "stdout": created.stdout, "stderr": created.stderr}
        if created.returncode:
            raise NativeInfrastructure("Native admission failed before execution")
        candidate = created.stdout.strip()
        if not re.fullmatch("[0-9a-f]{64}", candidate):
            raise NativeInfrastructure("Native admission did not return one exact CID")
        container = candidate
        receipt["container_id"] = container
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
        start = ["docker", "start", "--attach", container]
        receipt["start_argv"] = start
        if logfile is None:
            attached = subprocess.run(start, capture_output=True, text=True, timeout=timeout)
            stdout, stderr = attached.stdout, attached.stderr
        else:
            with Path(logfile).open("wb") as stream:
                attached = subprocess.run(start, stdout=stream, stderr=subprocess.STDOUT, timeout=timeout)
            stdout, stderr = "", ""
        receipt["attach_exit_code"] = attached.returncode
        inspected = subprocess.run(["docker", "inspect", container], capture_output=True, text=True, timeout=20)
        if inspected.returncode:
            raise NativeInfrastructure("Native completion inspect unavailable")
        records = json.loads(inspected.stdout)
        if not isinstance(records, list) or len(records) != 1 or not isinstance(records[0], dict):
            raise NativeInfrastructure("Native exact-CID completion receipt malformed")
        record = records[0]
        config, state = record.get("Config", {}), record.get("State", {})
        receipt["completion"] = {"Id": record.get("Id"), "Image": record.get("Image"), "Config": config, "State": state}
        if (record.get("Id") != container or record.get("Image") != image
            or config.get("User") != user or (config.get("Labels") or {}).get(label) != token
            or config.get("Entrypoint") != [entrypoint] or config.get("Cmd") != scientific):
            raise NativeInfrastructure("Native CID/image/user/label/argv identity differs")
        if (state.get("Running") is not False or state.get("Status") != "exited"
            or state.get("Error") or state.get("OOMKilled") is not False
            or type(state.get("ExitCode")) is not int):
            raise NativeInfrastructure("Native process did not complete under its declared runtime")
        if stamp(state.get("FinishedAt")) < stamp(state.get("StartedAt")):
            raise NativeInfrastructure("Native completion predates its start")
        stopped = True
        exit_code = state["ExitCode"]
        if not 0 <= exit_code <= 255:
            raise NativeInfrastructure("Native process exit code is invalid")
        if exit_code == 0 and attached.returncode != 0:
            raise NativeInfrastructure("Native succeeded but attach output transport failed")
        receipt.update(verified_native_completion=True, outcome="native_completed", native_exit_code=exit_code)
        return {"returncode": exit_code, "stdout": stdout, "stderr": stderr,
                "receipt_path": str(receipt_path), "container_id": container,
                "native_stopped_attested": True}
    except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
        receipt["infra_error"] = type(error).__name__ + ": " + str(error)
        raise NativeInfrastructure("Native admission/attachment/completion infrastructure failure: " + str(error)) from error
    except NativeInfrastructure as error:
        receipt["infra_error"] = str(error)
        raise
    finally:
        if container:
            try:
                cleanup = subprocess.run(["docker", "rm", "-f", container], capture_output=True, text=True, timeout=30)
                receipt["cleanup"] = {"exact_cid": container, "returncode": cleanup.returncode,
                                      "stdout": cleanup.stdout, "stderr": cleanup.stderr}
                if cleanup.returncode == 0:
                    receipt["native_stopped_or_removed"] = True
                elif not stopped:
                    receipt["native_stopped_or_removed"] = False
            except (OSError, subprocess.TimeoutExpired) as error:
                receipt["cleanup_error"] = type(error).__name__ + ": " + str(error)
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
