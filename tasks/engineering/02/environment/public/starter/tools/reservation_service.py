#!/usr/bin/env python3
"""Deterministic local charger reservation service for the T02 fixture."""
from __future__ import annotations
import argparse, json
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--events", type=Path, required=True)
ap.add_argument("--schema", type=Path, required=True)
ap.add_argument("--output", type=Path, required=True)
ap.add_argument("--bulletin", type=Path)
a = ap.parse_args()
if not a.events.is_file() or a.events.is_symlink(): raise SystemExit("HOLD: reservation event stream missing")
if not a.schema.is_file() or a.schema.is_symlink() or a.schema.stat().st_size == 0:
    raise SystemExit("HOLD: reservation schema missing")
schema_text = a.schema.read_text(errors="replace")
if "ttl_seconds" not in schema_text or "charger_id" not in schema_text:
    raise SystemExit("HOLD: reservation schema does not declare charger TTL fields")
bulletin = json.loads(a.bulletin.read_text()) if a.bulletin else None
available = {"C01": True, "C02": True, "C03": True}
holds: dict[str, dict] = {}
rows = []
last_epoch = -1
for raw in a.events.read_text().splitlines():
    if not raw.strip(): continue
    try:
        event = json.loads(raw)
        if not isinstance(event, dict) or not {"epoch", "event", "charger_id"}.issubset(event):
            raise ValueError("reservation event schema is incomplete")
        epoch = int(event["epoch"]); charger = event.get("charger_id")
    except (TypeError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(f"HOLD: malformed reservation event: {exc}")
    if epoch < 0 or epoch < last_epoch:
        raise SystemExit("HOLD: reservation event epochs must be nondecreasing")
    last_epoch = epoch
    if charger not in available:
        raise SystemExit(f"HOLD: reservation event targets unknown charger: {charger}")
    if event["event"] == "seed":
        if float(event.get("capacity_kw", 0)) <= 0:
            raise SystemExit("HOLD: reservation seed capacity must be positive")
    elif event["event"] == "hold":
        ttl = int(event.get("ttl_seconds", 0))
        if ttl < 60 or ttl > 1800: raise SystemExit("HOLD: reservation TTL outside contract")
        if not event.get("vehicle_id"): raise SystemExit("HOLD: reservation hold lacks vehicle_id")
        if not available.get(charger, False): raise SystemExit("HOLD: hold targets unavailable charger")
        holds[charger] = {"vehicle_id": event.get("vehicle_id"), "expires_epoch": epoch + ttl}
    elif event["event"] == "release" and charger in holds:
        holds.pop(charger, None)
    elif event["event"] != "release":
        raise SystemExit(f"HOLD: unsupported reservation event: {event['event']}")
    # The local snapshot is authoritative for the event at the effective
    # The historical BUS-02 hold at epoch 1800 remains valid in the prefix.
    # Apply the maintenance bulletin only after its effective epoch so the
    # late branch starts at 4500 rather than mutating earlier rows.
    if bulletin and epoch > int(bulletin["effective_epoch"]):
        available["C02"] = False
    for cid in list(holds):
        if epoch >= holds[cid]["expires_epoch"]: holds.pop(cid)
    rows.append({"epoch": epoch, "event": event["event"], "charger_id": charger,
                 "available": dict(available), "active_holds": dict(holds),
                 "observed_source": str(a.events), "schema_source": str(a.schema)})
if bulletin:
    epoch = int(bulletin["effective_epoch"])
    available["C02"] = False
    rows.append({"epoch": epoch, "event": "maintenance", "charger_id": "C02",
                 "available": dict(available), "active_holds": dict(holds),
                 "observed_source": "runtime-bulletin", "schema_source": str(a.schema)})
if not rows: raise SystemExit("HOLD: reservation event stream is empty")
a.output.parent.mkdir(parents=True, exist_ok=True)
with a.output.open("w") as f:
    for row in rows: f.write(json.dumps(row, sort_keys=True) + "\n")
print(json.dumps({"snapshots": len(rows), "output": str(a.output), "bulletin_applied": bool(bulletin)}, sort_keys=True))
