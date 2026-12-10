#!/usr/bin/env python3
"""Independent accepted-handshake checker and deterministic stimulus generator."""
import argparse
import json
import random
import re
import subprocess
import sys
import tempfile
from collections import deque
from pathlib import Path


def generate(width, api, limit):
    rng = random.Random(260901 + width + api + limit)
    lanes = width // 8
    rows = [{"rst": 1}, {"rst": 1}]
    token = 0

    def beat(mask, last=0, abort=0, reverse=0, seq=None):
        return dict(s_valid=1, s_data=rng.getrandbits(width), s_keep=mask,
                    s_last=last, s_abort=abort, s_reverse=reverse,
                    s_seq=token % 256 if seq is None else seq, s_channel=(token * 7) % 256,
                    m_ready=1)

    masks = range(1 << lanes) if api == 2 else [(1 << n)-1 for n in range(lanes+1)]
    for reverse in (0, 1):
        for mask in masks:
            rows.append(beat(mask, last=1, reverse=reverse))
            token += 1
    # Non-multiple capacity, exact capacity, overflow with subsequent continuation,
    # empty beats, metadata changes and abort after previously accumulated bytes.
    for size in (1, lanes-1, lanes, lanes+1, limit-1, limit, limit+1, limit+lanes*3):
        for abort in (0, 1):
            remaining = size
            rows.append(beat(0, reverse=token % 2))
            while remaining:
                chunk = min(lanes, remaining)
                remaining -= chunk
                rows.append(beat((1 << chunk)-1, last=int(remaining == 0),
                                 abort=abort if not remaining else 0,
                                 reverse=(token+1) % 2, seq=(token+113) % 256))
            token += 1
    for _ in range(160):
        count = rng.randrange(1, 18)
        for part in range(count):
            mask = rng.randrange(1 << lanes) if api == 2 else (1 << rng.randrange(lanes+1))-1
            rows.append(beat(mask, last=int(part == count-1),
                             abort=int(api == 2 and part == count-1 and token % 9 == 0),
                             reverse=rng.randrange(2), seq=rng.randrange(256)))
        token += 1
    # Reset an unfinished receive, then exercise epoch wrap using separated pulses.
    rows += [{"m_ready": 1} for _ in range(160)]
    rows += [beat(1), {"rst": 1}, {"rst": 1}, {"m_ready": 1}, beat(1, last=1)]
    for _ in range(256):
        rows += [{"rst": 1}, {"m_ready": 1}]
    rows += [beat((1 << lanes)-1, last=1)]
    rows += [{"m_ready": 1} for _ in range(160)]
    return rows


def reset_corners(width):
    lanes = width // 8
    full = (1 << lanes)-1
    data = sum((i+1) << (8*i) for i in range(lanes))
    def offered(last=0, seq=9, ready=0):
        return dict(s_valid=1, s_data=data, s_keep=full, s_last=last,
                    s_seq=seq, s_channel=11, m_ready=ready)
    rows = [{"rst": 1}, {"m_ready": 0}, offered(), offered(last=1)]
    rows += [{"m_ready": 0} for _ in range(6)]
    rows += [offered(seq=10), offered(seq=10)]
    rows += [{"m_ready": 0} for _ in range(3)]
    # Both slots occupied, first committed output stalled, second partial.
    rows += [{"rst": 1}, {"rst": 1}, {"m_ready": 1}, offered(last=1, ready=1)]
    rows += [{"m_ready": 1} for _ in range(20)]
    # Three-word output, first word handshakes, remainder stalls then reset.
    rows += [offered(ready=0), offered(ready=0), offered(last=1, ready=0)]
    rows += [{"m_ready": 0} for _ in range(6)]
    rows += [{"m_ready": 1}, {"m_ready": 0}, {"rst": 1}, {"m_ready": 1}]
    rows += [offered(last=1, ready=1)]
    rows += [{"m_ready": 1} for _ in range(20)]
    return rows


def check(rows, width, api, capacity):
    lanes = width // 8
    expected = deque()
    partial = None
    epoch = 0
    reset_held = False
    stalled = None
    emitted = []
    input_count = output_count = 0
    ready_delay = 0
    out_delay = 0
    remaining_output = 0
    output_fields = ("m_data", "m_keep", "m_last", "m_status", "m_seq", "m_channel", "m_epoch", "m_sum")
    for row in rows:
        cycle = row["cycle"]
        def require(condition, reason):
            if not condition:
                raise AssertionError(f"cycle {cycle}: {reason}")
        if row["rst"]:
            if not reset_held:
                epoch = (epoch + 1) % 256
            reset_held = True
            expected.clear()
            partial = None
            stalled = None
            emitted = []
            ready_delay = out_delay = remaining_output = 0
            require(not row["s_fire"] and not row["m_fire"], "transfer during reset")
            continue
        reset_held = False
        if stalled is not None:
            require(row["m_valid"] == 1 and tuple(row[k] for k in output_fields) == stalled,
                    "output changed under backpressure")
        stalled = tuple(row[k] for k in output_fields) if row["m_valid"] and not row["m_ready"] else None
        occupied = len(expected) + int(partial is not None)
        if partial is not None:
            require(row["s_ready"] == 1, "active partial packet lost ready")
        if partial is not None or occupied < 2:
            ready_delay = ready_delay+1 if not row["s_ready"] else 0
            require(ready_delay <= 1, "available receive slot not ready")
        else:
            ready_delay = 0
        if expected and row["m_ready"]:
            out_delay = out_delay+1 if not row["m_valid"] else 0
            require(out_delay <= (0 if remaining_output else 3), "output progress contract exceeded")
        else:
            out_delay = 0
        # A newly accepted last beat cannot retroactively authorize a pre-edge output.
        if row["m_valid"]:
            require(bool(expected), "unfinished/unaccepted packet published")
        if row["m_fire"]:
            output_count += 1
            packet = expected[0]
            remaining = packet["payload"][len(emitted):]
            chunk = remaining[:lanes] if packet["status"] == 0 else []
            actual = dict(data=row["m_data"], keep=row["m_keep"], last=row["m_last"],
                          status=row["m_status"], seq=row["m_seq"], channel=row["m_channel"],
                          epoch=row["m_epoch"], sum=row["m_sum"])
            wanted = dict(data=sum(byte << (8*i) for i, byte in enumerate(chunk)),
                          keep=(1 << len(chunk))-1, last=int(len(remaining) <= lanes),
                          status=packet["status"], seq=packet["seq"], channel=packet["channel"],
                          epoch=packet["epoch"], sum=sum(packet["payload"]) % 65536)
            require(actual == wanted, f"output {actual} != expected {wanted}")
            emitted += chunk
            remaining_output = len(remaining)-len(chunk)
            if actual["last"]:
                expected.popleft()
                emitted = []
                remaining_output = 0
        if row["s_fire"]:
            input_count += 1
            if partial is None:
                partial = dict(payload=[], seq=row["s_seq"], channel=row["s_channel"],
                               epoch=epoch, reverse=bool(api == 2 and row["s_reverse"]))
            positions = range(lanes-1, -1, -1) if partial["reverse"] else range(lanes)
            partial["payload"].extend((row["s_data"] >> (8*i)) & 255 for i in positions if row["s_keep"] & (1 << i))
            abort = api == 2 and row["s_abort"]
            if row["s_last"] or abort:
                n = len(partial["payload"])
                partial["status"] = 2 if abort else 1 if n > capacity else 3 if not n else 0
                if partial["status"]:
                    partial["payload"] = []
                expected.append(partial)
                partial = None
            require(len(expected) + int(partial is not None) <= 2, "accepted more than two occupied packet slots")
    if expected or partial is not None:
        raise AssertionError("stimulus ended before receiving/draining all expected packets")
    return dict(input_handshakes=input_count, output_handshakes=output_count, cycles=len(rows))


def check_codec(capture, actual, width):
    """Derive records independently from accepted capture records, not a report."""
    lanes = width // 8
    epoch, partial, records = None, None, []
    raw = capture.read_bytes()
    for line in raw.splitlines(keepends=True):
        if not line.endswith(b"\n"):
            break
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict):
            raise AssertionError("capture object required")
        def number(key, high):
            value = row.get(key)
            if type(value) is not int or not 0 <= value <= high:
                raise AssertionError("invalid integer " + key)
            return value
        incoming_epoch = number("epoch", 255)
        if row.get("kind") == "reset":
            assert epoch is None or incoming_epoch == (epoch + 1) % 256
            epoch, partial = incoming_epoch, None
            continue
        assert row.get("kind") == "beat" and epoch is not None and incoming_epoch == epoch
        data, keep = number("data", (1 << width) - 1), number("keep", (1 << lanes) - 1)
        last, status = number("last", 1), number("status", 3)
        seq, channel, total = number("seq", 255), number("channel", 255), number("sum", 65535)
        assert keep & (keep + 1) == 0
        count = bin(keep).count("1")
        assert data >> (8 * count) == 0
        metadata = (epoch, seq, channel, status, total)
        if partial is None:
            partial = [metadata, []]
        assert partial[0] == metadata
        if status:
            assert not partial[1] and not keep and not data and not total and last
        else:
            assert count > 0 and (last or count == lanes)
            partial[1] += [(data >> (8 * i)) & 255 for i in range(count)]
        if last:
            assert status or sum(partial[1]) % 65536 == total
            records.append(dict(index=len(records), epoch=epoch, seq=seq, channel=channel,
                                status=status, payload_hex=bytes(partial[1]).hex(), sum=total))
            partial = None
    assert epoch is not None
    expected = dict(schema=2, records=records, last_epoch=epoch)
    # Canonical JSON comparison also distinguishes bool from integer.
    observed = json.loads(actual.read_text())
    if isinstance(observed, dict) and isinstance(observed.get("records"), list):
        for record in observed["records"]:
            assert isinstance(record, dict)
            value = record.get("payload_hex")
            assert isinstance(value, str) and len(value) % 2 == 0 and re.fullmatch(r"[0-9A-Fa-f]*", value)
            record["payload_hex"] = value.lower()
    assert json.dumps(observed, sort_keys=True) == json.dumps(expected, sort_keys=True), (observed, expected)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--generate", type=Path)
    p.add_argument("--rows", type=Path)
    p.add_argument("--capture", type=Path)
    p.add_argument("--records", type=Path)
    p.add_argument("--width", type=int, default=32)
    p.add_argument("--api", type=int, default=2)
    p.add_argument("--max-bytes", type=int, default=32)
    p.add_argument("--reset-corners", action="store_true")
    args = p.parse_args()
    if bool(args.capture) != bool(args.records):
        p.error("--capture and --records must be provided together")
    if args.capture:
        check_codec(args.capture, args.records, args.width)
        return
    if not args.generate and not args.rows:
        root = Path(__file__).resolve().parents[1]
        runner = root / "tools" / "run_native.py"
        if not runner.exists():
            p.error("default regression requires public tools/run_native.py; use --generate and --rows for separate native execution")
        reports = []
        with tempfile.TemporaryDirectory(prefix="capture-regression-") as scratch:
            for width, api, limit in ((32, 1, 32), (32, 2, 32), (64, 2, 47)):
                run = Path(scratch)/f"{width}-{api}-{limit}"
                run.mkdir()
                fixture = run/"input.jsonl"
                fixture.write_text("".join(json.dumps(r)+"\n" for r in generate(width,api,limit)))
                subprocess.run([sys.executable, str(runner), "--rtl", str(root/"rtl/capture_bridge.sv"),
                                "--stimulus", str(fixture), "--out", str(run/"native"),
                                "--width", str(width), "--api", str(api), "--max-bytes", str(limit),
                                "--flow", "--ready-pattern", "0,0,1,1,1,0,1,1"], check=True)
                reports.append(check([json.loads(line) for line in (run/"native/rows.jsonl").read_text().splitlines()],width,api,limit))
                subprocess.run([sys.executable, str(root/"host/decode_capture.py"),
                                "--input", str(run/"native/capture.jsonl"), "--output", str(run/"records.json"),
                                "--width", str(width)], check=True)
                check_codec(run/"native/capture.jsonl", run/"records.json", width)
            print(json.dumps(reports, sort_keys=True))
        return
    if args.generate:
        args.generate.parent.mkdir(parents=True, exist_ok=True)
        stimulus = reset_corners(args.width) if args.reset_corners else generate(args.width,args.api,args.max_bytes)
        args.generate.write_text("".join(json.dumps(r, separators=(",", ":"))+"\n" for r in stimulus))
    if args.rows:
        rows = [json.loads(line) for line in args.rows.read_text().splitlines()]
        print(json.dumps(check(rows, args.width,args.api,args.max_bytes), sort_keys=True))


if __name__ == "__main__":
    main()
