"""Transport-only replacement for engine.docker; scientific stage code is intact."""
import hashlib
import importlib.util
import json
from pathlib import Path
import secrets
import shutil
import subprocess


def install(engine):
    helper_path = Path(__file__).with_name("native_io.py")
    spec = importlib.util.spec_from_file_location("task01_private_native_io", helper_path)
    admission = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(admission)
    spec = importlib.util.spec_from_file_location("task01_exact_native_admission", Path(__file__).with_name("native_admission.py"))
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    infra_failures = []

    def assert_healthy():
        if infra_failures:
            raise RuntimeError("Authoritative native infrastructure failure; charged attempt retained: " + repr(infra_failures))
    engine.assert_native_infrastructure = assert_healthy

    def native(stage, runroot):
        if shutil.disk_usage(engine.HERE).free < 4_000_000_000:
            raise runner.NativeInfrastructure("Free disk below task01 fixed 4 GB infrastructure floor")
        image = engine.ORFS if stage == "pnr" else engine.NATIVE
        inspected = subprocess.run(["docker", "image", "inspect", image, "--format", "{{.Id}}"],
                                   capture_output=True, text=True, timeout=20)
        if inspected.returncode != 0 or inspected.stdout.strip() != image:
            raise runner.NativeInfrastructure("Pinned native image identity unavailable; no pulls")
        inputs, input_receipt = admission.stage_inputs(runroot / "input", runroot)
        native, code_receipt = admission.stage_inputs(engine.HERE / "native", runroot)
        output = runroot / "result"
        output.mkdir()
        grant = admission.prepare_output(output, (0, 0))
        name = "sf5-t01-stage-" + secrets.token_hex(8)
        command = ["docker", "run", "--name", name, "--rm", "--pull=never", "--network=none",
                   "--cpus=1", "--memory=1g", "--memory-swap=1g", "--pids-limit=256",
                   "--cap-drop=ALL", "--security-opt=no-new-privileges", "--user=0:0",
                   "--workdir=/tmp", "--env=PYTHONDONTWRITEBYTECODE=1", "--entrypoint=/bin/bash",
                   "--platform=" + ("linux/amd64" if stage == "pnr" else "linux/arm64"),
                   "--mount", "type=bind,src=" + str(inputs) + ",dst=/input,readonly",
                   "--mount", "type=bind,src=" + str(output) + ",dst=/result",
                   "--mount", "type=bind,src=" + str(native) + ",dst=/native,readonly",
                   image, "-lc", "umask 0022; python3 /native/run.py " + stage]
        (runroot / "transport-admission.json").write_text(json.dumps({
            "schema": "task01-native-transport-permissions/v1", "worker": "0:0",
            "output_admission": grant, "input_admission": input_receipt,
            "native_code_admission": code_receipt, "argv": command,
            "original_engine_sha256": hashlib.sha256(Path(engine.__file__).read_bytes()).hexdigest(),
            "scientific_stage_code_unchanged": True}, indent=2) + "\n")
        result = runner.run(command, task_id="01", image=image, user="0:0", timeout=1680,
                            receipt_path=runroot / "native-completion.json", logfile=output / "launcher.log")
        readback = admission.readable_output(output)
        (runroot / "transport-readback.json").write_text(json.dumps(readback, indent=2) + "\n")
        return result["returncode"], image

    def docker(stage, runroot):
        assert_healthy()
        try:
            return native(stage, runroot)
        except Exception as error:
            # Original science engine catches every Exception and records125.
            # This private structured side channel survives that catch without
            # inspecting candidate/native stderr or deleting charged history.
            record = {"stage": stage, "runroot": str(runroot), "type": type(error).__name__, "error": str(error)}
            infra_failures.append(record)
            (runroot / "native-infrastructure-failure.json").write_text(json.dumps(record, indent=2) + "\n")
            raise

    engine.docker = docker
