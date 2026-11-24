#!/usr/bin/env python3
"""Independent CaptureLink revision 1 JSONL decoder (standard library only)."""

import argparse
import json
import os
from pathlib import Path
import sys
import tempfile


class CaptureError(ValueError):
    """A complete capture record violates the public wire contract."""


def reject_json_constant(value):
    raise CaptureError(f"nonstandard JSON constant: {value}")


def integer_field(row, field, lower, upper):
    value = row.get(field)
    if type(value) is not int or not lower <= value <= upper:
        raise CaptureError(f"{field} must be an integer in [{lower}, {upper}]")
    return value


def decode_capture(source, width):
    """Decode binary JSONL input, ignoring an interrupted final physical line."""
    if type(width) is not int or width <= 0 or width % 8:
        raise CaptureError("width must be a positive multiple of eight")
    lanes = width // 8
    full_keep = (1 << lanes) - 1
    max_data = (1 << width) - 1
    current_epoch = None
    records = []
    packet_header = None
    packet_payload = bytearray()

    for line_number, line in enumerate(source, 1):
        if not line.endswith(b"\n"):
            # Even syntactically valid JSON is not a committed capture line.
            break
        try:
            text = line.decode("utf-8")
            if not text.strip():
                continue
            row = json.loads(text, parse_constant=reject_json_constant)
            if type(row) is not dict:
                raise CaptureError("a complete record must be an object")
            kind = row.get("kind")
            if kind == "reset":
                epoch = integer_field(row, "epoch", 0, 255)
                if current_epoch is not None and epoch != (current_epoch + 1) % 256:
                    raise CaptureError("reset epoch must advance by one modulo 256")
                current_epoch = epoch
                packet_header = None
                packet_payload.clear()
                continue
            if kind != "beat":
                raise CaptureError("unknown or missing record kind")
            if current_epoch is None:
                raise CaptureError("the first record must be reset")

            data = integer_field(row, "data", 0, max_data)
            keep = integer_field(row, "keep", 0, full_keep)
            last = integer_field(row, "last", 0, 1)
            status = integer_field(row, "status", 0, 3)
            seq = integer_field(row, "seq", 0, 255)
            channel = integer_field(row, "channel", 0, 255)
            epoch = integer_field(row, "epoch", 0, 255)
            checksum = integer_field(row, "sum", 0, 65535)
            if epoch != current_epoch:
                raise CaptureError("beat epoch does not match current reset epoch")
            if keep & (keep + 1):
                raise CaptureError("keep must be contiguous low ones")
            header = (seq, channel, status, checksum)
            if packet_header is not None and header != packet_header:
                raise CaptureError("packet metadata changed before its final beat")

            if status:
                if packet_header is not None or (data, keep, last, checksum) != (0, 0, 1, 0):
                    raise CaptureError("an error must be one empty final beat")
                payload = b""
            else:
                if last:
                    if keep == 0:
                        raise CaptureError("a successful final beat must contain bytes")
                elif keep != full_keep:
                    raise CaptureError("a successful non-final beat must be full width")
                byte_count = keep.bit_length()
                if data >> (8 * byte_count):
                    raise CaptureError("unused data lanes must be zero padded")
                packet_payload.extend(data.to_bytes(lanes, "little")[:byte_count])
                if not last:
                    packet_header = header
                    continue
                if sum(packet_payload) % 65536 != checksum:
                    raise CaptureError("completed packet checksum mismatch")
                payload = bytes(packet_payload)

            records.append({
                "index": len(records),
                "epoch": current_epoch,
                "seq": seq,
                "channel": channel,
                "status": status,
                "payload_hex": payload.hex(),
                "sum": checksum,
            })
            packet_header = None
            packet_payload.clear()
        except (CaptureError, UnicodeError, json.JSONDecodeError) as exc:
            raise CaptureError(f"line {line_number}: {exc}") from exc

    if current_epoch is None:
        raise CaptureError("capture contains no complete reset record")
    return {"schema": 2, "records": records, "last_epoch": current_epoch}


def publish_json(destination, result):
    """Publish only a complete, deterministic result via a same-directory rename."""
    destination = Path(destination)
    encoded = (json.dumps(result, ensure_ascii=True, separators=(",", ":")) + "\n").encode("utf-8")
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", dir=destination.parent,
            prefix=f".{destination.name}.", suffix=".tmp", delete=False,
        ) as handle:
            temporary = handle.name
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, destination)
        temporary = None
    finally:
        if temporary is not None:
            os.unlink(temporary)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--width", required=True, type=int)
    args = parser.parse_args(argv)
    try:
        with open(args.input, "rb") as source:
            result = decode_capture(source, args.width)
        publish_json(args.output, result)
    except (CaptureError, OSError) as exc:
        print(f"decode_capture: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
