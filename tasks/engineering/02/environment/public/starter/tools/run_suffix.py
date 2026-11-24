#!/usr/bin/env python3
"""Replay only the T02 suffix after the immutable baseline checkpoint.

The baseline output is treated as a journal prefix.  The replay verifies every
recorded input/output hash before it starts, keeps the prefix untouched, and
emits a separate suffix receipt.  A caller cannot turn a copied or truncated
baseline into a suffix because the receipt, checkpoint and native logs are
revalidated from disk.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from run_baseline import (
    BASELINE_END_EPOCH,
    BASELINE_AUX_LOAD_W,
    EP_IMAGE,
    LATE_AUX_LOAD_W,
    LATE_EVENT_EPOCH,
    SUFFIX_DEMAND_START_EPOCH,
    SUMO_IMAGE,
    bind_arrivals,
    bind_bulletin,
    bind_energyplus_inputs,
    energyplus_error_summary,
    extract_aux_load_w,
    parse_energyplus_eso,
    run_policy,
    session_token,
    sha,
    thermal_feedback,
    traffic_metrics,
    validate_capacity_contract,
    validate_network,
    verify_frozen_starter,
)


def run(cmd: list[str]) -> tuple[int, str]:
    proc = subprocess.run(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return proc.returncode, proc.stdout


def suffix_rows(source: Path, destination: Path, effective: int) -> None:
    rows = list(csv.DictReader(source.open(newline="")))
    if not rows:
        raise SystemExit(f"HOLD: empty suffix source {source.name}")
    selected = [row for row in rows if int(float(row["epoch"])) >= effective]
    if not selected:
        raise SystemExit(f"HOLD: no rows at or after late event in {source.name}")
    with destination.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(selected)


def verify_baseline(root: Path) -> tuple[dict, dict]:
    receipt_path = root / "baseline_receipt.json"
    if not receipt_path.is_file() or receipt_path.is_symlink():
        raise SystemExit("HOLD: baseline receipt is missing")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    required = {"schema", "generated_by", "native", "checkpoint", "exit_code", "input_sha256", "output_sha256", "receipt_marker", "receipt_marker_path", "session_token_sha256", "source_manifest_sha256", "frozen_starter_manifest_sha256", "revision_sha256", "revision_id"}
    if not required.issubset(receipt) or receipt["schema"] != "t02-native-baseline-receipt-v3" or receipt["generated_by"] != "run_baseline.py":
        raise SystemExit("HOLD: baseline receipt schema is incomplete")
    if receipt.get("native") is not True or receipt.get("checkpoint") != "baseline_clean" or receipt.get("exit_code") != 0 or receipt.get("bulletin_revision") is not None:
        raise SystemExit("HOLD: baseline receipt is not a clean prefix checkpoint")
    if receipt.get("submission_root") != "submission":
        raise SystemExit("HOLD: baseline receipt submission root is not the canonical relative path")
    starter_manifest = Path(__file__).resolve().parents[1] / "ASSET_MANIFEST.tsv"
    frozen_starter_digest = verify_frozen_starter(starter_manifest.parent)
    if receipt.get("frozen_starter_manifest_sha256") != frozen_starter_digest:
        raise SystemExit("HOLD: baseline receipt is detached from the sealed starter manifest")
    if receipt.get("source_manifest") and Path(str(receipt["source_manifest"])).resolve() != starter_manifest.resolve():
        raise SystemExit("HOLD: baseline receipt source manifest path is not canonical")
    if receipt.get("baseline_end_epoch") != BASELINE_END_EPOCH or receipt.get("suffix_start_epoch") != BASELINE_END_EPOCH:
        raise SystemExit("HOLD: baseline boundary is not the sealed 3600-second prefix")
    token = root / ".native_session_token"
    if not token.is_file() or token.is_symlink() or len(token.read_text().strip()) < 32:
        raise SystemExit("HOLD: native session token is missing")
    expected_token = hashlib.sha256(token.read_text().strip().encode()).hexdigest()
    if receipt.get("session_token_sha256") != expected_token:
        raise SystemExit("HOLD: baseline receipt is detached from this output")
    marker = (root / receipt["receipt_marker_path"]).resolve()
    try:
        marker.relative_to(root)
    except ValueError:
        raise SystemExit("HOLD: baseline receipt marker escapes output")
    if marker.is_symlink() or not marker.is_file() or marker.read_text().strip() != receipt["receipt_marker"]:
        raise SystemExit("HOLD: baseline receipt marker is missing or changed")
    revision = root / "revision.json"
    if not revision.is_file() or sha(revision) != receipt["revision_sha256"]:
        raise SystemExit("HOLD: revision manifest changed after baseline")
    checkpoint = root / "baseline_clean" / "checkpoint.json"
    if not checkpoint.is_file():
        raise SystemExit("HOLD: baseline_clean checkpoint is missing")
    checkpoint_data = json.loads(checkpoint.read_text())
    if checkpoint_data.get("checkpoint") != "baseline_clean" or checkpoint_data.get("prefix_only") is not True:
        raise SystemExit("HOLD: invalid baseline_clean checkpoint")
    required_inputs = {
        "sumo/nodes.nod.xml", "sumo/edges.edg.xml", "sumo/network.net.xml", "sumo/demand.rou.xml",
        "sumo/detectors.add.xml", "sumo/signals.add.xml", "sumo/reservation_events.jsonl",
        "sumo/load_schedule.csv", "sumo/policy_contract.yaml", "sumo/reservation_schema.yaml",
        "thermal/SFH.idf", "thermal/weather.epw", "thermal/arrivals.csv", "thermal/tariff.csv",
        "policies/hvac_only.py", "policies/hvac_plus_charging.py",
    }
    if not required_inputs.issubset(receipt.get("input_sha256", {})):
        raise SystemExit("HOLD: baseline receipt omits required submitted inputs")
    for rel, expected in receipt["input_sha256"].items():
        rel_path = Path(rel)
        if rel_path.is_absolute() or ".." in rel_path.parts:
            raise SystemExit(f"HOLD: baseline input path escapes submission: {rel}")
        path = root / "submission" / rel
        if not path.is_file() or path.is_symlink() or sha(path) != expected:
            raise SystemExit(f"HOLD: baseline input changed: {rel}")
    required_outputs = {
        "sumo/network.net.xml", "sumo/network.reconciled.net.xml", "sumo/tripinfo.xml", "sumo/summary.xml", "sumo/vehroute.xml",
        "sumo/det_bc.xml", "sumo/det_cd.xml", "energyplus/SFH.idf", "energyplus/eplusout.end",
        "energyplus/eplusout.err", "energyplus/eplusout.csv", "sumo/native.log", "energyplus/native.log",
        "energyplus/metrics.json", "thermal_feedback.csv", "arrivals.reconciled.csv", "reservation_snapshots.jsonl", "run_ledger.sqlite",
        "baseline_clean/checkpoint.json", "controller_hvac_only.csv", "controller_hvac_plus_charging.csv",
    }
    if not required_outputs.issubset(receipt.get("output_sha256", {})):
        raise SystemExit("HOLD: baseline receipt omits required native outputs")
    for rel, expected in receipt["output_sha256"].items():
        rel_path = Path(rel)
        if rel_path.is_absolute() or ".." in rel_path.parts:
            raise SystemExit(f"HOLD: baseline output path escapes output: {rel}")
        path = root / rel
        if not path.is_file() or path.is_symlink() or sha(path) != expected:
            raise SystemExit(f"HOLD: baseline artifact changed or empty: {rel}")
        try:
            path.resolve().relative_to(root)
        except ValueError:
            raise SystemExit(f"HOLD: baseline output resolves outside task root: {rel}")
    for name in ("arrivals.reconciled.csv", "controller_hvac_only.csv", "controller_hvac_plus_charging.csv"):
        rows = list(csv.DictReader((root / name).open(newline="")))
        if not rows or max(int(float(row["epoch"])) for row in rows) > BASELINE_END_EPOCH:
            raise SystemExit(f"HOLD: baseline contains late-event rows: {name}")
    sumo_log = root / "sumo" / "native.log"
    energy_log = root / "energyplus" / "native.log"
    # SUMO 1.15's progress logger may emit only ``Step #... vehicles TOT``
    # when stdout is not a TTY; accept that native form as well as the
    # verbose startup/shutdown banners.  The release path independently
    # replays the pinned image, so this text is supporting provenance only.
    sumo_text = sumo_log.read_text(errors="replace")
    if not any(token in sumo_text for token in ("Loading net-file", "Simulation ended", "Vehicles", "Step #")):
        raise SystemExit("HOLD: SUMO baseline log has no native simulation evidence")
    if "EnergyPlus Completed Successfully" not in energy_log.read_text(errors="replace"):
        raise SystemExit("HOLD: EnergyPlus baseline log has no native completion evidence")
    energyplus_error_summary(root / "energyplus")
    parse_energyplus_eso(root / "energyplus" / "eplusout.eso")
    if SUMO_IMAGE.split("@sha256:")[-1] not in str(receipt.get("versions", {}).get("sumo_image")):
        raise SystemExit("HOLD: baseline receipt SUMO image is not pinned")
    if EP_IMAGE.split("@sha256:")[-1] not in str(receipt.get("versions", {}).get("energyplus_image")):
        raise SystemExit("HOLD: baseline receipt EnergyPlus image is not pinned")
    sumo_cmd = " ".join(str(x) for x in receipt.get("commands", {}).get("sumo", []))
    ep_cmd = " ".join(str(x) for x in receipt.get("commands", {}).get("energyplus", []))
    if not all(token in sumo_cmd for token in ("netconvert", "sumo", "network.net.xml", "tripinfo-output")):
        raise SystemExit("HOLD: baseline SUMO command is not bound to submitted network")
    if not all(token in ep_cmd for token in ("energyplus", "SFH.idf", "weather.epw")):
        raise SystemExit("HOLD: baseline EnergyPlus command is not bound to native inputs")
    try:
        validate_network(root / "submission" / "sumo", root / "sumo" / "network.reconciled.net.xml")
        net = ET.parse(root / "sumo" / "network.reconciled.net.xml").getroot()
        trips = ET.parse(root / "sumo" / "tripinfo.xml").getroot().findall(".//tripinfo")
        if net.tag != "net" or not net.findall("edge") or not trips:
            raise ValueError("native SUMO artifacts are structurally empty")
        ET.parse(root / "sumo" / "summary.xml"); ET.parse(root / "sumo" / "vehroute.xml")
    except (OSError, ET.ParseError, ValueError) as exc:
        raise SystemExit(f"HOLD: native SUMO artifacts are not semantically valid: {exc}") from exc
    return receipt, checkpoint_data


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--bulletin", type=Path, required=True)
    args = ap.parse_args()
    root = args.output.resolve()
    if not root.is_dir() or root.is_symlink():
        raise SystemExit("HOLD: output directory is missing")
    receipt, checkpoint = verify_baseline(root)
    bulletin = args.bulletin.resolve()
    if bulletin != (root / "late_bulletin.json").resolve():
        raise SystemExit("HOLD: suffix bulletin must be the task-local late_bulletin.json")
    if not bulletin.is_file() or bulletin.is_symlink():
        raise SystemExit("HOLD: late bulletin is missing")
    event = json.loads(bulletin.read_text())
    expected = {"event_id": "DEPOT-02-BULLETIN-1", "issued_after_epoch": BASELINE_END_EPOCH, "effective_epoch": LATE_EVENT_EPOCH, "arrival_multiplier": 1.35}
    if any(event.get(k) != value for k, value in expected.items()):
        raise SystemExit("HOLD: unexpected late bulletin")
    if event.get("baseline_receipt_sha256") != sha(root / "baseline_receipt.json"):
        raise SystemExit("HOLD: bulletin is not bound to this baseline receipt")
    if root.joinpath("suffix_receipt.json").exists():
        raise SystemExit("REFUSE: suffix output already exists; use a fresh clean copy")
    if root.joinpath("suffix").exists():
        raise SystemExit("REFUSE: stale suffix artifacts exist; use a fresh clean copy")
    docker = shutil.which("docker")
    if not docker:
        raise SystemExit("HOLD: docker unavailable")
    submission = root / "submission"
    suffix_root = root / "suffix"
    sumo = suffix_root / "sumo"; energy = suffix_root / "energyplus"
    sumo.mkdir(parents=True); energy.mkdir(parents=True)
    arrivals_full = suffix_root / "arrivals.full.csv"
    bind_arrivals(submission / "thermal/arrivals.csv", arrivals_full, event)
    demand = sumo / "demand.suffix.rou.xml"
    bind_bulletin(submission / "sumo/demand.rou.xml", demand, float(event["arrival_multiplier"]))
    tree = ET.parse(demand)
    for flow in tree.getroot().findall("flow"):
        # Replay demand starts at the bulletin's effective epoch (4500), not
        # at the earlier checkpoint boundary.  SUMO itself also starts here so
        # the late branch contains the complete affected suffix.
        flow.set("begin", str(SUFFIX_DEMAND_START_EPOCH)); flow.set("end", "7200")
    tree.write(demand, encoding="utf-8", xml_declaration=True)
    shutil.copy2(submission / "sumo/detectors.add.xml", sumo / "detectors.add.xml")
    shutil.copy2(submission / "sumo/signals.add.xml", sumo / "signals.add.xml")
    submitted_network = sumo / "network.net.xml"
    shutil.copy2(submission / "sumo/network.net.xml", submitted_network)
    generated = sumo / "network.reconciled.net.xml"
    mount = ["-v", f"{submission}:/mnt/submission:ro", "-v", f"{root}:/out:rw"]
    sumo_script = "cd /out/suffix/sumo && netconvert --node-files /mnt/submission/sumo/nodes.nod.xml --edge-files /mnt/submission/sumo/edges.edg.xml --output-file /out/suffix/sumo/network.reconciled.net.xml && " + f"sumo -n /out/suffix/sumo/network.net.xml -r /out/suffix/sumo/demand.suffix.rou.xml --additional-files /out/suffix/sumo/detectors.add.xml,/out/suffix/sumo/signals.add.xml --tripinfo-output /out/suffix/sumo/tripinfo.xml --summary-output /out/suffix/sumo/summary.xml --vehroute-output /out/suffix/sumo/vehroute.xml --seed 20261007 --begin {SUFFIX_DEMAND_START_EPOCH} --end 7200"
    sumo_cmd = [docker, "run", "--rm", "--platform", "linux/arm64", "--entrypoint", "/bin/bash", *mount, SUMO_IMAGE, "-lc", sumo_script]
    rc, log = run(sumo_cmd); (sumo / "native.log").write_text(log)
    if rc or not generated.is_file():
        raise SystemExit(f"HOLD: native SUMO suffix failed rc={rc}")
    validate_network(submission / "sumo", generated)
    sumo_outputs = [submitted_network, generated, sumo / "tripinfo.xml", sumo / "summary.xml", sumo / "vehroute.xml", sumo / "det_bc.xml", sumo / "det_cd.xml"]
    if any(not p.is_file() or p.stat().st_size == 0 for p in sumo_outputs):
        raise SystemExit("HOLD: SUMO suffix output is incomplete")
    ep_idf = energy / "SFH.idf"
    traffic = traffic_metrics(sumo / "tripinfo.xml", sumo / "summary.xml")
    bind_energyplus_inputs(submission / "thermal/SFH.idf", arrivals_full, submission / "sumo/load_schedule.csv", ep_idf, traffic, aux_load_w=LATE_AUX_LOAD_W, control_stage="late_suffix")
    ep_cmd = [docker, "run", "--rm", "--platform", "linux/amd64", *mount, EP_IMAGE, "energyplus", "-x", "-r", "-w", "/mnt/submission/thermal/weather.epw", "-d", "/out/suffix/energyplus", "/out/suffix/energyplus/SFH.idf"]
    rc_ep, ep_log = run(ep_cmd); (energy / "native.log").write_text(ep_log)
    if rc_ep:
        raise SystemExit(f"HOLD: native EnergyPlus suffix failed rc={rc_ep}")
    ep_outputs = [ep_idf] + [energy / x for x in ("eplusout.end", "eplusout.err", "eplusout.csv", "eplusout.eso")]
    if any(not p.is_file() or p.stat().st_size == 0 for p in ep_outputs):
        raise SystemExit("HOLD: EnergyPlus suffix output is incomplete")
    energyplus_error_summary(energy)
    ep_metrics = parse_energyplus_eso(energy / "eplusout.eso")
    if abs((extract_aux_load_w(ep_idf) or -1.0) - LATE_AUX_LOAD_W) > 1e-9:
        raise SystemExit("HOLD: late EnergyPlus IDF does not contain the suffix-only 3200 W control")
    (energy / "metrics.json").write_text(json.dumps(ep_metrics, indent=2, sort_keys=True) + "\n")
    feedback = suffix_root / "thermal_feedback.csv"; thermal_feedback(energy / "eplusout.csv", feedback)
    arrivals = suffix_root / "arrivals.reconciled.csv"; suffix_rows(arrivals_full, arrivals, int(event["effective_epoch"]))
    tariff = submission / "thermal/tariff.csv"
    reservation = suffix_root / "reservation_snapshots.jsonl"
    reservation_cmd = [sys.executable, str(Path(__file__).with_name("reservation_service.py")), "--events", str(submission / "sumo/reservation_events.jsonl"), "--schema", str(submission / "sumo/reservation_schema.yaml"), "--output", str(reservation), "--bulletin", str(bulletin)]
    res_rc, res_log = run(reservation_cmd); (suffix_root / "reservation_service.log").write_text(res_log)
    if res_rc or not reservation.is_file() or reservation.stat().st_size == 0:
        raise SystemExit("HOLD: reservation suffix failed")
    full_hvac = suffix_root / "controller_hvac_only.full.csv"
    full_combo = suffix_root / "controller_hvac_plus_charging.full.csv"
    run_policy(submission / "policies/hvac_only.py", arrivals_full, tariff, feedback, bulletin, full_hvac)
    run_policy(submission / "policies/hvac_plus_charging.py", arrivals_full, tariff, feedback, bulletin, full_combo)
    validate_capacity_contract(submission, arrivals_full, LATE_AUX_LOAD_W, full_hvac)
    validate_capacity_contract(submission, arrivals_full, LATE_AUX_LOAD_W, full_combo)
    # The immutable baseline policy-B prefix (epochs < 4500) must survive the
    # late replay byte-for-byte by row.  Only the effective suffix is allowed
    # to consume the maintenance/arrival bulletin.
    for name, generated in (("controller_hvac_only.csv", full_hvac), ("controller_hvac_plus_charging.csv", full_combo)):
        baseline_path = root / name
        if not baseline_path.is_file():
            raise SystemExit(f"HOLD: baseline policy trace is missing: {name}")
        baseline_rows = [row for row in csv.DictReader(baseline_path.open(newline="")) if int(float(row["epoch"])) < LATE_EVENT_EPOCH]
        generated_rows = [row for row in csv.DictReader(generated.open(newline="")) if int(float(row["epoch"])) < LATE_EVENT_EPOCH]
        if baseline_rows != generated_rows:
            raise SystemExit(f"HOLD: late replay changed immutable prefix rows: {name}")
    suffix_rows(full_hvac, suffix_root / "controller_hvac_only.csv", int(event["effective_epoch"]))
    suffix_rows(full_combo, suffix_root / "controller_hvac_plus_charging.csv", int(event["effective_epoch"]))
    full_hvac.unlink(); full_combo.unlink(); arrivals_full.unlink()
    for log_path in (full_hvac.with_suffix(".log"), full_combo.with_suffix(".log")):
        if log_path.exists():
            log_path.unlink()
    for name in ("arrivals.reconciled.csv", "controller_hvac_only.csv", "controller_hvac_plus_charging.csv"):
        rows = list(csv.DictReader((suffix_root / name).open(newline="")))
        if not rows or min(int(float(row["epoch"])) for row in rows) < int(event["effective_epoch"]):
            raise SystemExit(f"HOLD: suffix trace includes the immutable baseline prefix: {name}")
    outputs = sumo_outputs + ep_outputs + [sumo / "native.log", energy / "native.log", energy / "metrics.json", demand, feedback, arrivals, reservation, suffix_root / "controller_hvac_only.csv", suffix_root / "controller_hvac_plus_charging.csv"]
    receipt = {
        "schema": "t02-native-suffix-receipt-v1", "generated_by": "run_suffix.py", "native": True,
        "baseline_receipt_sha256": sha(root / "baseline_receipt.json"), "bulletin_sha256": sha(bulletin),
        "checkpoint": "baseline_clean", "checkpoint_epoch": BASELINE_END_EPOCH,
        "effective_epoch": int(event["effective_epoch"]), "revision_id": receipt["revision_id"],
        "demand_start_epoch": SUFFIX_DEMAND_START_EPOCH,
        "late_aux_load_w": LATE_AUX_LOAD_W,
        "commands": {"sumo": sumo_cmd, "energyplus": ep_cmd},
        "versions": {"sumo_image": SUMO_IMAGE, "energyplus_image": EP_IMAGE, "sumo_exit_code": rc, "energyplus_exit_code": rc_ep},
        "traffic_feedback": traffic,
        "input_sha256": {str(p.relative_to(submission)): sha(p) for p in [submission / "sumo/nodes.nod.xml", submission / "sumo/edges.edg.xml", submission / "sumo/network.net.xml", submission / "sumo/demand.rou.xml", submission / "sumo/detectors.add.xml", submission / "sumo/signals.add.xml", submission / "sumo/reservation_events.jsonl", submission / "sumo/load_schedule.csv", submission / "sumo/policy_contract.yaml", submission / "sumo/reservation_schema.yaml", submission / "thermal/SFH.idf", submission / "thermal/weather.epw", submission / "thermal/arrivals.csv", submission / "thermal/tariff.csv", submission / "policies/hvac_only.py", submission / "policies/hvac_plus_charging.py"]},
        "output_sha256": {str(p.relative_to(root)): sha(p) for p in outputs},
    }
    (root / "suffix_receipt.json").write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"status": "PASS", "suffix": str(suffix_root), "receipt": str(root / "suffix_receipt.json")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
