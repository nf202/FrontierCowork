#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arrivals", type=Path, required=True)
    ap.add_argument("--tariff", type=Path, required=True)
    ap.add_argument("--thermal", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--bulletin", type=Path)
    args = ap.parse_args()
    arrivals = list(csv.DictReader(args.arrivals.open(newline="")))
    thermal = list(csv.DictReader(args.thermal.open(newline="")))
    tariff = {int(r["minute"]): float(r["usd_per_kwh"]) for r in csv.DictReader(args.tariff.open(newline=""))}
    bulletin = json.loads(args.bulletin.read_text()) if args.bulletin else None
    effective = int(bulletin["effective_epoch"]) if bulletin else None
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="") as handle:
        fields = ["epoch", "minute", "policy", "temperature_c", "hvac_kw", "charger_kw", "tariff_usd_per_kwh"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for idx, row in enumerate(arrivals):
            epoch = int(float(row["epoch"]))
            minute = int(float(row["minute"]))
            temp = float(thermal[idx]["temperature_c"])
            charger = min(70.0, max(0.0, float(row["charger_kw"]) * 0.5))
            if effective is not None and epoch >= effective:
                charger = 0.0
            hvac = max(0.0, min(10.0, (temp - 22.0) * 3.0))
            writer.writerow({
                "epoch": epoch,
                "minute": minute,
                "policy": "hvac_plus_charging",
                "temperature_c": f"{temp:.9f}",
                "hvac_kw": f"{hvac:.6f}",
                "charger_kw": f"{charger:.6f}",
                "tariff_usd_per_kwh": f"{tariff[minute]:.9f}",
            })
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
