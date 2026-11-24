#!/usr/bin/env python3
"""CaptureLink API migration starter. Independently constructed; MIT."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--width", type=int, choices=(32, 64), required=True)
    args = parser.parse_args()
    records = []
    pending = bytearray()
    seen = set()
    epoch = 0
    for line in Path(args.input).read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row["kind"] == "reset":
            epoch = row["epoch"]
            continue
        for lane in range(args.width//8):
            if row["keep"] & (1 << lane):
                pending.append((row["data"] >> (8*lane)) & 255)
        if row["last"]:
            if row["seq"] not in seen:
                records.append({"index": len(records), "epoch": epoch,
                                "seq": row["seq"], "channel": row["channel"],
                                "status": row["status"], "payload_hex": pending.hex(),
                                "sum": row["sum"]})
                seen.add(row["seq"])
            pending.clear()
    Path(args.output).write_text(json.dumps({"schema": 2, "records": records,
                                          "last_epoch": epoch}, sort_keys=True)+"\n")


if __name__ == "__main__":
    main()
