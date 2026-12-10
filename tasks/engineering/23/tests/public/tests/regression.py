#!/usr/bin/env python3
"""Extend this executable regression with migration and recovery assertions."""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--rows', type=Path)
    parser.add_argument('--capture', type=Path)
    parser.add_argument('--records', type=Path)
    parser.add_argument('--width', type=int, default=32)
    parser.add_argument('--api', type=int, default=2)
    parser.add_argument('--max-bytes', type=int, default=32)
    args = parser.parse_args()
    if args.rows or args.capture or args.records:
        raise NotImplementedError('Implement the independent bounded checker modes in AUTO_ACCEPTANCE.md')
    with tempfile.TemporaryDirectory(prefix="capture-regression-") as work:
        out = Path(work)
        subprocess.run([sys.executable, str(ROOT/"tools/run_native.py"),
                        "--rtl", str(ROOT/"rtl/capture_bridge.sv"),
                        "--stimulus", str(ROOT/"fixtures/demo.jsonl"),
                        "--out", str(out/"native"), "--width", "32",
                        "--max-bytes", "32", "--api", "2"], check=True)
        subprocess.run([sys.executable, str(ROOT/"host/decode_capture.py"),
                        "--input", str(out/"native/capture.jsonl"),
                        "--output", str(out/"records.json"), "--width", "32"], check=True)
        records = json.loads((out/"records.json").read_text())["records"]
        assert records and records[0]["payload_hex"] == "01020304", records
    print("basic capture smoke passed")


if __name__ == "__main__":
    main()
