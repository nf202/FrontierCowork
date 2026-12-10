#!/usr/bin/env python3
"""Release the deterministic operations bulletin after a clean checkpoint.

This is part of the local task fixture. It accepts only the
machine-produced receipt from ``run_baseline.py``. It verifies the pinned
native commands, exit codes, receipt marker, and every listed output hash
before release. The event is immutable and usable only for the suffix.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, sqlite3, math, shutil, subprocess, tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from run_baseline import (
    BASELINE_END_EPOCH,
    BASELINE_AUX_LOAD_W,
    EP_IMAGE,
    LATE_EVENT_EPOCH,
    SUMO_IMAGE,
    bind_energyplus_inputs,
    energyplus_error_summary,
    parse_energyplus_eso,
    thermal_feedback,
    traffic_metrics,
    validate_network,
    verify_frozen_starter,
)

EXPECTED = {
    "event_id": "DEPOT-02-BULLETIN-1",
    "issued_after_epoch": 3600,
    "effective_epoch": LATE_EVENT_EPOCH,
    "maintenance": {"charger_id": "C02", "available": False, "reason": "thermal inspection"},
    "arrival_multiplier": 1.35,
    "priority_route": "ab bc cd",
}

def sha(path: Path) -> str:
    if not path.is_file() or path.is_symlink() or path.stat().st_size == 0:
        raise SystemExit(f"HOLD: missing or empty artifact: {path}")
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _numeric_feedback(path: Path) -> list[tuple[float, float]]:
    rows = list(csv.DictReader(path.open(newline="")))
    result = []
    for row in rows:
        result.append((float(row["temperature_c"]), float(row["heating_kw"])))
    return result


def replay_native_prefix(root: Path, submission_root: Path) -> None:
    """Re-run SUMO and EnergyPlus before releasing the late bulletin.

    Receipt fields, logs, markers, and caller-minted tokens are provenance
    only.  This release boundary executes both pinned images itself, then
    compares native traffic metrics and the derived thermal feedback with the
    recorded baseline.  A forged package therefore cannot unlock merely by
    looking like a successful wrapper run.
    """
    docker = shutil.which("docker")
    if not docker:
        raise SystemExit("HOLD: docker unavailable for independent native replay")
    with tempfile.TemporaryDirectory(prefix="sf5-t02-release-") as temp_name:
        temp = Path(temp_name)
        sumo = temp / "sumo"; sumo.mkdir()
        energy = temp / "energyplus"; energy.mkdir()
        for name in ("demand.rou.xml", "detectors.add.xml", "signals.add.xml"):
            shutil.copy2(submission_root / "sumo" / name, sumo / name.replace("demand.rou.xml", "demand.reconciled.rou.xml"))
        # Keep the submitted network as the actual native input; netconvert is
        # an independent reconciliation product, matching run_baseline.py.
        shutil.copy2(submission_root / "sumo" / "network.net.xml", sumo / "network.net.xml")
        sumo_script = (
            "cd /out/sumo && "
            "netconvert --node-files /mnt/submission/sumo/nodes.nod.xml "
            "--edge-files /mnt/submission/sumo/edges.edg.xml "
            "--output-file /out/sumo/network.reconciled.net.xml && "
            f"sumo -n /out/sumo/network.net.xml -r /out/sumo/demand.reconciled.rou.xml "
            "--additional-files /out/sumo/detectors.add.xml,/out/sumo/signals.add.xml "
            "--tripinfo-output /out/sumo/tripinfo.xml "
            "--summary-output /out/sumo/summary.xml "
            "--vehroute-output /out/sumo/vehroute.xml "
            f"--seed 20261007 --begin 0 --end {BASELINE_END_EPOCH}"
        )
        sumo_cmd = [docker, "run", "--rm", "--platform", "linux/arm64", "--entrypoint", "/bin/bash",
                    "-v", f"{submission_root}:/mnt/submission:ro", "-v", f"{temp}:/out:rw",
                    SUMO_IMAGE, "-lc", sumo_script]
        sumo_proc = subprocess.run(sumo_cmd, text=True, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, timeout=300)
        if sumo_proc.returncode != 0:
            raise SystemExit(f"HOLD: independent SUMO replay failed rc={sumo_proc.returncode}: {sumo_proc.stdout[-500:]}")
        generated = sumo / "network.reconciled.net.xml"
        validate_network(submission_root / "sumo", generated)
        for name in ("tripinfo.xml", "summary.xml", "vehroute.xml"):
            if not (sumo / name).is_file() or (sumo / name).stat().st_size == 0:
                raise SystemExit(f"HOLD: independent SUMO replay missing {name}")
        actual_traffic = traffic_metrics(sumo / "tripinfo.xml", sumo / "summary.xml")
        recorded_traffic = traffic_metrics(root / "sumo" / "tripinfo.xml", root / "sumo" / "summary.xml")
        if actual_traffic["trip_count"] != recorded_traffic["trip_count"] or abs(actual_traffic["mean_duration_s"] - recorded_traffic["mean_duration_s"]) > 1e-9:
            raise SystemExit("HOLD: recorded SUMO feedback is detached from independent replay")

        # Recreate the exact thermal boundary from the independently measured
        # traffic result and the immutable submitted baseline streams.
        ep_idf = energy / "SFH.idf"
        bind_energyplus_inputs(submission_root / "thermal" / "SFH.idf",
                               root / "arrivals.reconciled.csv",
                               submission_root / "sumo" / "load_schedule.csv",
                               ep_idf, actual_traffic,
                               aux_load_w=BASELINE_AUX_LOAD_W,
                               control_stage="baseline")
        ep_cmd = [docker, "run", "--rm", "--platform", "linux/amd64", "-v",
                  f"{submission_root}:/mnt/submission:ro", "-v", f"{temp}:/out:rw",
                  EP_IMAGE, "energyplus", "-x", "-r", "-w",
                  "/mnt/submission/thermal/weather.epw", "-d", "/out/energyplus",
                  "/out/energyplus/SFH.idf"]
        ep_proc = subprocess.run(ep_cmd, text=True, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, timeout=900)
        end = energy / "eplusout.end"
        if ep_proc.returncode != 0 or not end.is_file():
            raise SystemExit(f"HOLD: independent EnergyPlus replay failed rc={ep_proc.returncode}: {ep_proc.stdout[-500:]}")
        energyplus_error_summary(energy)
        parse_energyplus_eso(energy / "eplusout.eso")
        replay_feedback = energy / "thermal_feedback.csv"
        thermal_feedback(energy / "eplusout.csv", replay_feedback)
        recorded_feedback = root / "thermal_feedback.csv"
        if _numeric_feedback(replay_feedback) != _numeric_feedback(recorded_feedback):
            raise SystemExit("HOLD: recorded EnergyPlus feedback is detached from independent replay")

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--receipt", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    if not args.receipt.is_file():
        raise SystemExit("HOLD: native baseline receipt is missing")
    root = args.receipt.resolve().parent
    if args.receipt.resolve() != (root / "baseline_receipt.json").resolve():
        raise SystemExit("HOLD: baseline receipt must be the canonical task-local file")
    if args.output.resolve().parent != root or args.output.name != "late_bulletin.json":
        raise SystemExit("HOLD: bulletin output must be the task-local late_bulletin.json")
    receipt = json.loads(args.receipt.read_text())
    starter_dir = Path(__file__).resolve().parents[1]
    frozen_starter_digest = verify_frozen_starter(starter_dir)
    required = {"schema", "generated_by", "native", "receipt_marker", "receipt_marker_path", "checkpoint", "commands", "versions", "input_sha256", "output_sha256", "frozen_starter_manifest_sha256", "exit_code"}
    if not required.issubset(receipt):
        raise SystemExit("HOLD: receipt schema is incomplete")
    if receipt["schema"] != "t02-native-baseline-receipt-v3" or receipt["generated_by"] != "run_baseline.py":
        raise SystemExit("HOLD: receipt was not written by the native baseline workflow")
    if receipt["native"] is not True or receipt["checkpoint"] != "baseline_clean" or receipt["exit_code"] != 0:
        raise SystemExit("HOLD: receipt is not a successful native baseline")
    if receipt.get("frozen_starter_manifest_sha256") != frozen_starter_digest:
        raise SystemExit("HOLD: receipt is detached from the sealed starter manifest")
    if receipt.get("bulletin_revision") is not None or receipt.get("baseline_end_epoch") != BASELINE_END_EPOCH or receipt.get("suffix_start_epoch") != BASELINE_END_EPOCH:
        raise SystemExit("HOLD: baseline receipt already contains a late-event revision")
    versions = receipt["versions"]
    if versions.get("sumo_exit_code") != 0 or versions.get("energyplus_exit_code") != 0:
        raise SystemExit("HOLD: native command exit code is nonzero")
    if receipt.get("submission_root") != "submission":
        raise SystemExit("HOLD: receipt submission_root must be the canonical relative path")
    submission_root = (root / "submission").resolve()
    if not submission_root.is_dir() or submission_root.name != "submission" or submission_root.parent != root:
        raise SystemExit("HOLD: receipt does not identify an agent submission")
    for rel, expected_hash in receipt["input_sha256"].items():
        p = submission_root / rel
        if not p.is_file() or p.is_symlink() or sha(p) != expected_hash:
            raise SystemExit(f"HOLD: submitted input hash mismatch for {rel}")
    if "49072e169cc6d0244ce8a326af3f77d7ce5e43d890cdeaa5eaab4cc21a0648af" not in str(versions.get("sumo_image")):
        raise SystemExit("HOLD: SUMO image digest is not pinned")
    if "f5049166677456ca9d7aa88c514119b4ff893b92be7e10c0c30e53eea4d3494b" not in str(versions.get("energyplus_image")):
        raise SystemExit("HOLD: EnergyPlus image digest is not pinned")
    manifest = root.parent / "starter" / "ASSET_MANIFEST.tsv"
    if not manifest.is_file():
        manifest = Path(__file__).resolve().parents[1] / "ASSET_MANIFEST.tsv"
    if receipt.get("source_manifest") and Path(str(receipt["source_manifest"])).resolve() != manifest.resolve():
        raise SystemExit("HOLD: receipt source manifest path is not canonical")
    if receipt.get("source_manifest_sha256") != sha(manifest):
        raise SystemExit("HOLD: baseline source manifest hash is missing or stale")
    for line in manifest.read_text(encoding="utf-8").splitlines()[1:]:
        fields = line.split("\t")
        if len(fields) >= 3:
            source_path = manifest.parent / fields[0]
            if not source_path.is_file() or source_path.is_symlink() or source_path.stat().st_size == 0 or sha(source_path) != fields[2]:
                raise SystemExit(f"HOLD: frozen source manifest entry is stale: {fields[0]}")
    revision_path = root / "revision.json"
    if receipt.get("revision_sha256") != sha(revision_path):
        raise SystemExit("HOLD: baseline revision manifest has changed")
    commands = receipt["commands"]
    if not isinstance(commands.get("sumo"), list) or not isinstance(commands.get("energyplus"), list):
        raise SystemExit("HOLD: receipt lacks native command arrays")
    sumo_command = " ".join(str(x) for x in commands["sumo"])
    ep_command = " ".join(str(x) for x in commands["energyplus"])
    if not all(token in sumo_command for token in ("netconvert", "sumo", "network.net.xml", "tripinfo-output")):
        raise SystemExit("HOLD: receipt SUMO command is not bound to the submitted network")
    if not all(token in ep_command for token in ("energyplus", "SFH.idf", "weather.epw")):
        raise SystemExit("HOLD: receipt EnergyPlus command is not bound to the native IDF/weather")
    token_path = root / ".native_session_token"
    if not token_path.is_file() or token_path.is_symlink() or len(token_path.read_text().strip()) < 32:
        raise SystemExit("HOLD: native session token is missing")
    expected_token = hashlib.sha256(token_path.read_text().strip().encode()).hexdigest()
    if receipt.get("session_token_sha256") != expected_token:
        raise SystemExit("HOLD: receipt is detached from the native session")
    marker_path = root / receipt["receipt_marker_path"]
    if not marker_path.is_file() or marker_path.read_text().strip() != receipt["receipt_marker"]:
        raise SystemExit("HOLD: receipt marker is missing or was hand-written")
    required_outputs = {
        "sumo/network.net.xml", "sumo/network.reconciled.net.xml", "sumo/tripinfo.xml", "sumo/summary.xml", "sumo/vehroute.xml",
        "sumo/det_bc.xml", "sumo/det_cd.xml",
        "energyplus/SFH.idf", "energyplus/eplusout.end", "energyplus/eplusout.err", "energyplus/eplusout.csv",
        "sumo/native.log", "energyplus/native.log", "thermal_feedback.csv", "arrivals.reconciled.csv", "reservation_snapshots.jsonl", "run_ledger.sqlite", "baseline_clean/checkpoint.json",
        "controller_hvac_only.csv", "controller_hvac_plus_charging.csv",
    }
    listed = receipt["output_sha256"]
    if not required_outputs.issubset(listed):
        raise SystemExit("HOLD: receipt omits required native/controller outputs")
    for rel, expected_hash in listed.items():
        rel_path = Path(rel)
        if rel_path.is_absolute() or ".." in rel_path.parts:
            raise SystemExit(f"HOLD: output path escapes task root: {rel}")
        p = root / rel
        if not p.is_file() or sha(p) != expected_hash:
            raise SystemExit(f"HOLD: output hash mismatch for {rel}")
        if p.resolve().parent != p.parent.resolve():
            raise SystemExit(f"HOLD: output path resolves outside its recorded task root: {rel}")
    checkpoint = root / "baseline_clean" / "checkpoint.json"
    try:
        checkpoint_data = json.loads(checkpoint.read_text())
    except Exception as exc:
        raise SystemExit(f"HOLD: baseline checkpoint is unreadable: {exc}")
    if checkpoint_data.get("checkpoint") != "baseline_clean" or checkpoint_data.get("baseline_end_epoch") != BASELINE_END_EPOCH or checkpoint_data.get("suffix_start_epoch") != BASELINE_END_EPOCH or checkpoint_data.get("late_event_epoch") != LATE_EVENT_EPOCH or checkpoint_data.get("prefix_only") is not True:
        raise SystemExit("HOLD: baseline checkpoint does not describe the sealed prefix/late-event boundary")
    for csv_name in ("arrivals.reconciled.csv", "controller_hvac_only.csv", "controller_hvac_plus_charging.csv"):
        rows = list(__import__("csv").DictReader((root / csv_name).open(newline="")))
        if not rows or max(int(float(row["epoch"])) for row in rows) > BASELINE_END_EPOCH:
            raise SystemExit(f"HOLD: baseline artifact contains late-event rows: {csv_name}")
    sumo_log = root / "sumo" / "native.log"
    energy_log = root / "energyplus" / "native.log"
    sumo_text = sumo_log.read_text(errors="replace") if sumo_log.is_file() else ""
    if not sumo_log.is_file() or not any(x in sumo_text for x in ("Loading net-file", "Simulation ended", "Vehicles", "Step #")):
        raise SystemExit("HOLD: SUMO native log has no simulation evidence")
    if not energy_log.is_file() or "EnergyPlus Completed Successfully" not in energy_log.read_text(errors="replace"):
        raise SystemExit("HOLD: EnergyPlus native log has no completion evidence")
    # Receipt JSON and log text are not native evidence by themselves.  Parse
    # the SUMO products and reconcile the submitted network against the
    # netconvert network before releasing the late authority.
    try:
        validate_network(submission_root / "sumo", root / "sumo" / "network.reconciled.net.xml")
        net_root = ET.parse(root / "sumo" / "network.reconciled.net.xml").getroot()
        if net_root.tag != "net" or not net_root.findall("edge"):
            raise ValueError("reconciled network has no edge elements")
        trip_root = ET.parse(root / "sumo" / "tripinfo.xml").getroot()
        trip_rows = trip_root.findall(".//tripinfo")
        if not trip_rows or any(not math.isfinite(float(row.attrib.get("duration", "nan"))) for row in trip_rows):
            raise ValueError("tripinfo has no finite native durations")
        ET.parse(root / "sumo" / "summary.xml")
        ET.parse(root / "sumo" / "vehroute.xml")
        if not (root / "energyplus" / "eplusout.csv").read_text(errors="replace").strip() or not (root / "energyplus" / "eplusout.eso").read_text(errors="replace").strip():
            raise ValueError("EnergyPlus native result files are empty")
    except (OSError, ET.ParseError, ValueError, TypeError) as exc:
        raise SystemExit(f"HOLD: native artifact semantics are invalid: {exc}") from exc
    # Final producer-boundary check: execute both pinned native images rather
    # than trusting receipt fields, logs, or caller-minted markers.
    replay_native_prefix(root, submission_root)
    try:
        db = sqlite3.connect(root / "run_ledger.sqlite")
        row = db.execute("SELECT committed FROM stage_runs WHERE run_id=?", (receipt.get("run_id"),)).fetchone()
        db.close()
    except Exception as exc:
        raise SystemExit(f"HOLD: run ledger is unreadable: {exc}")
    if not row or row[0] != 1:
        raise SystemExit("HOLD: native run is not committed in the append-only ledger")
    receipt_hash = sha(args.receipt)
    if args.output.exists():
        existing = json.loads(args.output.read_text())
        if existing != EXPECTED | {"baseline_receipt_sha256": receipt_hash}:
            raise SystemExit("HOLD: immutable bulletin already differs")
        print(json.dumps(existing, sort_keys=True))
        return 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    event = dict(EXPECTED)
    event["baseline_receipt_sha256"] = receipt_hash
    args.output.write_text(json.dumps(event, indent=2, sort_keys=True) + "\n")
    print(json.dumps(event, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
