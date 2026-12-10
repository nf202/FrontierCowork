"""Independent CaptureLink stimulus construction and transaction/timing oracle.

No candidate helper, reference implementation or candidate-generated expectation
is imported. Expected packets are derived exclusively from accepted native inputs.
"""
from __future__ import annotations

from collections import Counter, deque
import json
from pathlib import Path
import random

INPUT_FIELDS = ("rst", "s_valid", "s_data", "s_keep", "s_last", "s_abort", "s_reverse", "s_seq", "s_channel", "m_ready")
OUTPUT_FIELDS = ("m_data", "m_keep", "m_last", "m_status", "m_seq", "m_channel", "m_epoch", "m_sum")
READY_PATTERN = [1] * 29 + [0] * 17 + [1] * 11 + [0] * 3


class ProtocolFailure(Exception):
    pass


def scenario(width: int, maximum: int, api: int) -> list[dict]:
    """Thousands of useful cycles, including wrap, holes, quarantine and recovery."""
    rng = random.Random(0x26CA7100 + width * 61 + maximum * 7 + api)
    lanes = width // 8
    full = (1 << lanes) - 1
    rows = []
    serial = 0

    def emit(**values):
        row = dict.fromkeys(INPUT_FIELDS, 0)
        row.update(m_ready=1)
        row.update(values)
        rows.append(row)

    def idle(count):
        for _ in range(count):
            emit()

    def reset(count=1):
        for _ in range(count):
            # Inputs on reset edges are deliberately nonzero and must be ignored.
            emit(rst=1, s_valid=1, s_data=(1 << width) - 1, s_keep=full,
                 s_last=1, s_abort=1, s_reverse=1, s_seq=237, s_channel=129)

    def packet(masks, reverse=0, abort=False, partial=False, gap=False):
        nonlocal serial
        seq = serial % 256
        channel = (serial * 31) % 9
        serial += 1
        for index, mask in enumerate(masks):
            if gap and index and rng.randrange(3) == 0:
                idle(rng.randrange(1, 4))
            payload = sum(rng.randrange(256) << (8 * lane) for lane in range(lanes))
            # Poison late metadata: only beat zero is authoritative.
            emit(s_valid=1, s_data=payload, s_keep=mask,
                 s_last=int(index == len(masks) - 1 and not partial and not abort),
                 s_abort=int(index == len(masks) - 1 and abort),
                 s_reverse=reverse if not index else 1 - reverse,
                 s_seq=seq if not index else (seq + index * 67) % 256,
                 s_channel=channel if not index else (channel + 131 + index) % 256)

    reset(3)
    idle(3)
    # Boundary lengths, all single-lane positions, zero keeps and late errors.
    for length in (0, 1, lanes - 1, lanes, lanes + 1, maximum - 1, maximum, maximum + 1, maximum + lanes + 1):
        masks = [full] * (length // lanes)
        if length % lanes:
            masks.append((1 << (length % lanes)) - 1)
        masks = [0] + masks + [0]
        packet(masks, reverse=serial % 2, gap=True)
    if api == 2:
        for lane in range(lanes):
            packet([1 << lane, 0, full ^ (1 << lane)], reverse=lane % 2)
        packet([full] * (maximum // lanes + 4), reverse=1, abort=True)
        packet([full, 0], abort=True)
        packet([0], abort=True)
    else:
        # API1 ignores abort and reverse, including abort on an interior beat.
        packet([full, 1], reverse=1)
        rows[-2]["s_abort"] = 1
        rows[-1]["s_abort"] = 1

    # A long receive cannot fill the second slot forever: overflow is sticky,
    # and reception must continue while an earlier packet is stalled.
    packet([full] * (maximum // lanes), reverse=0)
    packet([full] * 40 + [0], reverse=1)
    idle(80)

    # Continuous offers ensure both banks are exercised and sequence wraps.
    for index in range(320):
        shape = index % 13
        if shape == 0:
            masks = [0, 0]
        elif shape == 1:
            masks = [full] * (maximum // lanes + 2)
        elif shape == 2:
            masks = [full] * (maximum // lanes) + ([(1 << (maximum % lanes)) - 1] if maximum % lanes else [])
        else:
            n = rng.randint(1, 6)
            masks = [rng.randrange(full + 1) if api == 2 else (1 << rng.randrange(lanes + 1)) - 1 for _ in range(n)]
        abort = api == 2 and shape in (3, 12)
        packet(masks, reverse=rng.randrange(2), abort=abort, gap=(index % 7 == 0))
        if index % 47 == 0:
            # Reset after a complete input packet with its output still pending.
            reset(1 + index % 3)
            idle(index % 4)
        if index % 71 == 0:
            packet([full, 0, full], partial=True)
            reset(2)
            idle(1)
    idle(100)

    # Ensure reset edge detection also wraps its 8-bit epoch. Each reset has
    # independently offered transfers and varying phase relative to sink stalls.
    for index in range(270):
        packet([full] * (maximum // lanes) if index % 19 == 0 else [1], reverse=index % 2)
        idle(index % 5 if index % 19 == 0 else index % 2)
        reset(1 + index % 3)
        idle(1)
        if index % 19 == 0:
            packet([1], reverse=index % 2)
            idle(50)
    packet([full, 1], reverse=1)
    idle(160)
    return rows


def write_scenario(path: Path, width: int, maximum: int, api: int) -> list[dict]:
    rows = scenario(width, maximum, api)
    path.write_text("".join(json.dumps(row, separators=(",", ":")) + "\n" for row in rows), encoding="utf-8")
    return rows


def score_rows(path: Path, width: int, maximum: int, api: int,
               stimulus: list[dict], ready_pattern=READY_PATTERN, enforce_coverage=True) -> dict:
    lanes = width // 8
    slots = deque()
    active = None
    epoch = 0
    reset_held = False
    previous_stall = None
    ready_low = 0
    first_wait = 0
    wait_identity = None
    previous_nonfinal = None
    records = []
    coverage = Counter()
    expected_stimulus = 0
    reset_indices = []

    def fail(cycle, message):
        raise ProtocolFailure(f"cycle {cycle}: {message}")

    def expected_beats(packet):
        status = packet["status"]
        common = {"m_status": status, "m_seq": packet["seq"], "m_channel": packet["channel"],
                  "m_epoch": packet["epoch"], "m_sum": 0 if status else sum(packet["payload"]) % 65536}
        if status:
            return [dict(common, m_data=0, m_keep=0, m_last=1)]
        chunks = [packet["payload"][i:i + lanes] for i in range(0, len(packet["payload"]), lanes)]
        return [dict(common, m_data=int.from_bytes(bytes(chunk), "little"), m_keep=(1 << len(chunk)) - 1,
                     m_last=int(index == len(chunks) - 1)) for index, chunk in enumerate(chunks)]

    cycles = 0
    with path.open(encoding="utf-8") as stream:
        for cycle, line in enumerate(stream):
            row = json.loads(line)
            cycles += 1
            if row["cycle"] != cycle or row["stimulus_index"] != expected_stimulus:
                raise RuntimeError("native harness trace cycle/stimulus sequence is invalid")
            if expected_stimulus >= len(stimulus):
                raise RuntimeError("native harness consumed more rows than supplied")
            offer = stimulus[expected_stimulus]
            for field in INPUT_FIELDS:
                expected = ready_pattern[cycle % len(ready_pattern)] if field == "m_ready" and ready_pattern else offer[field]
                if row[field] != expected:
                    raise RuntimeError("native harness input readback disagrees with stimulus")
            s_fire = bool(not row["rst"] and row["s_valid"] and row["s_ready"])
            m_fire = bool(not row["rst"] and row["m_valid"] and row["m_ready"])
            if row["s_fire"] != int(s_fire) or row["m_fire"] != int(m_fire):
                raise RuntimeError("native harness reported inconsistent handshake flags")
            if row["rst"] or not row["s_valid"] or row["s_ready"]:
                expected_stimulus += 1
            if row["rst"]:
                if not reset_held:
                    epoch = (epoch + 1) % 256
                    coverage["reset_intervals"] += 1
                    coverage["reset_with_partial_input"] += int(active is not None)
                    coverage["reset_with_stalled_output"] += int(previous_stall is not None)
                    coverage["reset_with_partial_output"] += int(bool(slots and slots[0].get("offset", 0)))
                    reset_indices.append(cycle)
                reset_held = True
                slots.clear()
                active = None
                previous_stall = previous_nonfinal = wait_identity = None
                ready_low = first_wait = 0
                continue
            reset_held = False
            if row["epoch"] != epoch:
                raise RuntimeError("native harness reset epoch annotation is inconsistent")
            if previous_stall is not None:
                if not row["m_valid"] or tuple(row[key] for key in OUTPUT_FIELDS) != previous_stall:
                    fail(cycle, "output changed or valid dropped while stalled")
            previous_stall = tuple(row[key] for key in OUTPUT_FIELDS) if row["m_valid"] and not row["m_ready"] else None
            coverage["stall_cycles"] += int(previous_stall is not None)

            available = active is not None or len(slots) < 2
            if active is not None and not row["s_ready"]:
                fail(cycle, "partial receive is not ready, including while the other slot is occupied")
            if available and not row["s_ready"]:
                ready_low += 1
                if ready_low > 1:
                    fail(cycle, "input ready remained low for more than one cycle with an available slot")
            else:
                ready_low = 0

            before_head = slots[0] if slots and slots[0].get("complete") else None
            if before_head is not None and row["m_ready"]:
                identity = id(before_head)
                if wait_identity != identity:
                    wait_identity, first_wait = identity, 0
                if not row["m_valid"]:
                    first_wait += 1
                    if first_wait >= 3:
                        fail(cycle, "committed head did not start output within the three-cycle progress allowance")
                if previous_nonfinal == identity and not row["m_valid"]:
                    fail(cycle, "output inserted a bubble during continuously ready packet drain")
            else:
                first_wait = 0
                wait_identity = None
            previous_nonfinal = None

            if s_fire:
                coverage["input_handshakes"] += 1
                if active is None:
                    active = {"seq": row["s_seq"], "channel": row["s_channel"], "epoch": epoch,
                              "reverse": bool(api == 2 and row["s_reverse"]), "payload": [], "complete": False,
                              "offset": 0, "start": cycle}
                    slots.append(active)
                    coverage["packets_started"] += 1
                    coverage["reverse_packets"] += int(active["reverse"])
                else:
                    coverage["late_metadata_changes"] += int(row["s_seq"] != active["seq"] or row["s_channel"] != active["channel"] or bool(row["s_reverse"]) != active["reverse"])
                indices = range(lanes - 1, -1, -1) if active["reverse"] else range(lanes)
                selected = [(row["s_data"] >> (8 * lane)) & 255 for lane in indices if row["s_keep"] & (1 << lane)]
                active["payload"].extend(selected)
                coverage["zero_keep_beats"] += int(row["s_keep"] == 0)
                coverage["sparse_keep_beats"] += int(row["s_keep"] & (row["s_keep"] + 1) != 0)
                coverage["overflow_receive_beats"] += int(len(active["payload"]) > maximum)
                terminated = row["s_last"] or (api == 2 and row["s_abort"])
                if terminated:
                    status = 2 if api == 2 and row["s_abort"] else 1 if len(active["payload"]) > maximum else 3 if not active["payload"] else 0
                    active.update(status=status, complete=True, committed=cycle)
                    active["beats"] = expected_beats(active)
                    coverage["committed_status_" + str(status)] += 1
                    active = None

            if row["m_valid"]:
                if not slots or not slots[0].get("complete"):
                    fail(cycle, "output exposed an unfinished packet or emitted unsolicited data")
                packet = slots[0]
                if packet["committed"] == cycle:
                    fail(cycle, "output became valid on the same edge as input termination; publication must be registered")
                expected = packet["beats"][packet["offset"]]
                for key in OUTPUT_FIELDS:
                    if row[key] != expected[key]:
                        fail(cycle, f"{key} expected {expected[key]}, got {row[key]} (packet seq={packet['seq']}, epoch={packet['epoch']})")
                if m_fire:
                    coverage["output_handshakes"] += 1
                    coverage["overlap_handshakes"] += int(s_fire)
                    packet["offset"] += 1
                    if expected["m_last"]:
                        records.append({"index": len(records), "epoch": packet["epoch"], "seq": packet["seq"],
                                        "channel": packet["channel"], "status": packet["status"],
                                        "payload_hex": bytes(packet["payload"]).hex() if not packet["status"] else "",
                                        "sum": expected["m_sum"]})
                        slots.popleft()
                        coverage["completed_status_" + str(packet["status"])] += 1
                    elif row["m_ready"]:
                        previous_nonfinal = id(packet)
            if len(slots) > 2:
                fail(cycle, "accepted a third packet before releasing one of the two occupied slots")
            coverage["two_slots_occupied_cycles"] += int(len(slots) == 2)
    if expected_stimulus != len(stimulus):
        raise RuntimeError("native trace ended before supplied stimulus completed")
    if slots:
        raise ProtocolFailure("undrained packet or partial receive remains after the final drain window")
    if enforce_coverage and (cycles < 3000 or coverage["input_handshakes"] < 1500):
        raise RuntimeError("trusted stimulus campaign did not achieve intended native scale")
    # Output scheduling is allowed to differ. Stall/reset-during-output counts
    # are useful diagnostics, never gates against a legal implementation that
    # begins output only once its sink is ready.
    for name in ("late_metadata_changes", "zero_keep_beats", "overflow_receive_beats", "reset_with_partial_input"):
        if enforce_coverage and not coverage[name]:
            raise RuntimeError("trusted campaign missed required behavioral coverage: " + name)
    if enforce_coverage and api == 2 and not coverage["sparse_keep_beats"]:
        raise RuntimeError("trusted API2 campaign missed sparse masks")
    for status in ((0, 1, 2, 3) if api == 2 else (0, 1, 3)):
        if enforce_coverage and not coverage["completed_status_" + str(status)]:
            raise RuntimeError("trusted campaign missed completion status " + str(status))
    return {"passed": True, "cycles": cycles, "coverage": dict(coverage), "last_epoch": epoch,
            "expected_codec": {"schema": 2, "records": records, "last_epoch": epoch}}
