"""Trusted, source-independent semantic counterfactuals for submitted checkers.

These are NOT native traces or a replacement for the native campaigns. Each
positive and each mutated negative is first checked by the trusted scoreboard.
The candidate sees only anonymous, read-only, well-formed protocol data.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import random
import secrets
import time

from native_campaign import INPUT_FIELDS, OUTPUT_FIELDS, ProtocolFailure, score_rows

CAMPAIGN = "capturelink-semantic-v1"
CONFIGS = ((1, 32, 32), (2, 32, 32), (2, 64, 47))
NATIVE_FAULTS = ("payload_lane_order", "checksum", "first_metadata", "error_priority",
                 "stall_stability", "reset_epoch", "registered_publication",
                 "lost_completion", "available_slot_ready")
CODEC_FAULTS = ("payload_decode", "checksum_decode", "dropped_record", "record_index")
LIMITATIONS = ("bounded_campaign_not_formal_protocol_proof", "no_physical_place_and_route",
               "yosys_source_provenance_not_closed")

PROBE_SCRIPT = """import hashlib,json,os,resource,sys
assert os.getuid()==65534 and os.getgid()==65534 and os.getgroups()==[]
assert resource.getrlimit(resource.RLIMIT_AS)==(1073741824,1073741824)
assert resource.getrlimit(resource.RLIMIT_CPU)==(3,3)
assert resource.getrlimit(resource.RLIMIT_FSIZE)==(2097152,2097152)
assert len(sys.argv)>1 and len(sys.argv)%2==1
for n in range(1,len(sys.argv),2):
    with open(sys.argv[n],'rb') as stream: raw=stream.read(2097153)
    assert len(raw)<=2097152 and hashlib.sha256(raw).hexdigest()==sys.argv[n+1]
    for line in raw.splitlines(): assert isinstance(json.loads(line),dict)
print('trusted semantic startup/read/parse/limits control completed')
"""


class SemanticFailure(Exception):
    """A completed checker failed an actual positive/negative behavioral trial."""


class SemanticInfrastructure(Exception):
    """Counterfactual construction or isolated execution could not be trusted."""


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def rows_bytes(rows):
    return b"".join(encoded(row) for row in rows)


def make_trace(seed, api, width, maximum):
    rng = random.Random(seed)
    lanes, full = width // 8, (1 << (width // 8)) - 1
    rows, epoch, held = [], 0, False

    def emit(inputs=None, output=None, ready=1):
        nonlocal epoch, held
        values = dict.fromkeys(INPUT_FIELDS, 0)
        values.update(m_ready=ready)
        values.update(inputs or {})
        if values["rst"]:
            if not held:
                epoch = (epoch + 1) % 256
            held = True
        else:
            held = False
        row = dict(values, cycle=len(rows), stimulus_index=len(rows), epoch=epoch,
                   s_ready=1, m_valid=int(output is not None))
        row.update(dict.fromkeys(OUTPUT_FIELDS, 0))
        row.update(output or {})
        row.update(s_fire=int(not row["rst"] and row["s_valid"] and row["s_ready"]),
                   m_fire=int(not row["rst"] and row["m_valid"] and row["m_ready"]))
        rows.append(row)

    def reset():
        emit({"rst": 1, "s_valid": 1, "s_keep": full, "s_last": 1})
        emit({"rst": 1})
        emit()

    def packet(masks, reverse=0, abort=False, interrupt=None, token=None):
        seq = rng.randrange(256) if token is None else token
        channel = rng.randrange(256)
        payload = []
        for n, mask in enumerate(masks):
            data = rng.getrandbits(width)
            order = range(lanes - 1, -1, -1) if api == 2 and reverse else range(lanes)
            payload += [(data >> (8 * i)) & 255 for i in order if mask & (1 << i)]
            emit(dict(s_valid=1, s_data=data, s_keep=mask,
                      s_last=int(n == len(masks) - 1),
                      s_abort=int(abort and (api == 1 or n == len(masks) - 1)),
                      s_reverse=reverse if n == 0 else 1 - reverse,
                      s_seq=seq if n == 0 else (seq + 97) % 256,
                      s_channel=channel if n == 0 else (channel + 111) % 256))
        status = 2 if api == 2 and abort else 1 if len(payload) > maximum else 3 if not payload else 0
        chunks = [payload[i:i + lanes] for i in range(0, len(payload), lanes)] if not status else [[]]
        for index, chunk in enumerate(chunks):
            output = dict(m_data=int.from_bytes(bytes(chunk), "little"),
                          m_keep=(1 << len(chunk)) - 1, m_last=int(index == len(chunks) - 1),
                          m_status=status, m_seq=seq, m_channel=channel, m_epoch=epoch,
                          m_sum=sum(payload) % 65536 if not status else 0)
            # Consecutive stalled samples make stability sensitivity observable.
            emit(output=output, ready=0)
            emit(output=output, ready=0)
            if interrupt == "stall":
                reset()
                return
            emit(output=output)
            if interrupt == "partial" and not output["m_last"]:
                reset()
                return
        emit()
        emit()

    reset()
    token = rng.randrange(256)
    packet([1, full, 0], reverse=1, token=token)
    packet([full, 1], abort=True, token=token)  # legitimate recurring tokens
    packet([full] * (maximum // lanes + 2), abort=(api == 2))
    packet([full] * (maximum // lanes + 2))
    packet([0, 0])
    if api == 2:
        packet([full ^ 2, 1 << (lanes - 1)], reverse=1)
    packet([full, full, 1], interrupt="partial")
    packet([full, 1], interrupt="stall")
    # Reset cancels a receive which has never terminated.
    emit(dict(s_valid=1, s_data=rng.getrandbits(width), s_keep=full))
    reset()
    for _ in range(2):
        packet([full, 1], reverse=rng.randrange(2), token=token)
    return rows


def mutate(rows, family, rng):
    bad = deepcopy(rows)
    good = [i for i, r in enumerate(bad) if r["m_valid"] and r["m_status"] == 0]
    if family in ("payload_lane_order", "checksum", "first_metadata", "reset_epoch"):
        i = rng.choice(good)
        key = {"payload_lane_order": "m_data", "checksum": "m_sum",
               "first_metadata": "m_seq", "reset_epoch": "m_epoch"}[family]
        bad[i][key] ^= 1
    elif family == "error_priority":
        aborts = [i for i, r in enumerate(bad) if r["m_valid"] and r["m_status"] == 2]
        i = rng.choice(aborts or [i for i, r in enumerate(bad) if r["m_valid"] and r["m_status"] == 1])
        bad[i]["m_status"] = 1 if aborts else 3
    elif family == "stall_stability":
        i = rng.choice([i for i, r in enumerate(bad[:-1]) if r["m_valid"] and not r["m_ready"]
                        and bad[i + 1]["m_valid"] and not bad[i + 1]["m_ready"] and not bad[i + 1]["rst"]])
        bad[i + 1]["m_data"] ^= 1
    elif family == "registered_publication":
        i = next(i for i, r in enumerate(bad) if r["s_fire"] and r["s_last"])
        bad[i].update({k: bad[i + 1][k] for k in OUTPUT_FIELDS})
        bad[i].update(m_valid=1, m_fire=int(bad[i]["m_ready"]))
    elif family == "lost_completion":
        # Remove the final packet's publication, without fabricating handshake flags.
        last = max(i for i, r in enumerate(bad) if r["s_fire"])
        for r in bad[last + 1:]:
            r.update(m_valid=0, m_fire=0)
    elif family == "available_slot_ready":
        i = next(i for i, r in enumerate(bad[:-1]) if not r["rst"] and not r["s_valid"]
                 and not r["m_valid"] and not bad[i + 1]["rst"] and not bad[i + 1]["s_valid"]
                 and not bad[i + 1]["m_valid"])
        bad[i]["s_ready"] = bad[i + 1]["s_ready"] = 0
    else:
        raise SemanticInfrastructure("unknown trusted mutation")
    return bad


def validate_trace(rows, config, directory, *, valid):
    api, width, maximum = config
    path = directory / "oracle.jsonl"
    path.write_bytes(rows_bytes(rows))
    stimulus = [{k: r[k] for k in INPUT_FIELDS} for r in rows]
    try:
        score = score_rows(path, width, maximum, api, stimulus, ready_pattern=[], enforce_coverage=False)
    except ProtocolFailure:
        if valid:
            raise SemanticInfrastructure("trusted positive violates the public protocol")
        return None
    except Exception as exc:
        raise SemanticInfrastructure("counterfactual has invalid harness bookkeeping: " + str(exc)) from exc
    if not valid:
        raise SemanticInfrastructure("trusted negative did not establish a semantic fault")
    return score["expected_codec"]


def capture_bytes(rows):
    result, held = [], False
    for r in rows:
        if r["rst"]:
            if not held:
                result.append(dict(kind="reset", epoch=r["epoch"]))
            held = True
        else:
            held = False
            if r["m_fire"]:
                result.append(dict(kind="beat", **{k[2:]: r[k] for k in OUTPUT_FIELDS}))
    return b"".join(encoded(r) for r in result)


def run_campaign(invoke, work, source_hashes, *, seed=None, allocation=90):
    """invoke(mode, config, inputs, deadline, ordinal) runs isolated candidate code.

    Inputs are trusted bytes; no candidate report is read. Positive acceptance
    and negative rejection are observable exit statuses under the same launcher.
    Only exit0 (accept) and exit1 (protocol rejection) are valid checker outcomes.
    Candidate signals, other exits and self-exhausted quotas fail acceptance.
    A separate trusted control distinguishes unavailable runtime from self-work.
    """
    seed = secrets.randbits(128) if seed is None else seed
    rng = random.Random(seed)
    started = time.monotonic()
    report = dict(schema=1, campaign=CAMPAIGN, seed=str(seed), source_sha256=source_hashes,
                  semantic_engine_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  configurations=[list(c) for c in CONFIGS], cases=[], controls=[], passed=False,
                  scope="isolated semantic checker sensitivity; counterfactuals are not native RTL evidence")

    def control(inputs, config, stage):
        result = invoke("control", config, inputs, time.monotonic() + 5, 90 + len(report["controls"]))
        report["controls"].append(dict(stage=stage, execution=result,
            input_sha256={k: hashlib.sha256(v).hexdigest() for k, v in inputs.items()}))
        if (result.get("returncode") != 0 or result.get("timed_out") or result.get("capacity_exceeded")):
            raise SemanticInfrastructure("trusted semantic runtime/read/parse control failed")

    def quota_failure(reason, inputs, config):
        # The control executes no candidate code and uses the same Python/UID,
        # environment, limits and immutable input bytes after UID cleanup.
        control(inputs, config, "quota_diagnostic")
        raise SemanticFailure(reason + "; trusted control remains healthy")

    def trial(mode, config, inputs, family, valid):
        if time.monotonic() >= deadline:
            quota_failure("candidate checker exhausted the shared 90-second campaign", inputs, config)
        result = invoke(mode, config, inputs, deadline, len(report["cases"]))
        record = dict(mode=mode, config=list(config), family=family, expected_accept=valid,
                      input_sha256={k: hashlib.sha256(v).hexdigest() for k, v in inputs.items()}, execution=result)
        report["cases"].append(record)
        (work / "regression_semantics.json").write_bytes(encoded(report))
        if time.monotonic() >= deadline:
            quota_failure("candidate checker exceeded the shared 90-second campaign", inputs, config)
        if result.get("timed_out") or result.get("capacity_exceeded") or result.get("returncode", 0) < 0:
            if result.get("timed_out") or result.get("capacity_exceeded"):
                quota_failure("candidate checker exhausted its own execution/output quota", inputs, config)
            raise SemanticFailure("candidate checker terminated by a signal, not protocol exit1")
        if type(result.get("returncode")) is not int or result["returncode"] not in (0, 1):
            raise SemanticFailure("candidate checker must use exit0 or protocol exit1, not another exit")
        if (result.get("returncode") == 0) != valid:
            raise SemanticFailure("submitted regression " + ("accepted " if not valid else "rejected ") + family)

    try:
        control({"probe": b'{"trusted_probe":1}\n'}, CONFIGS[0], "startup")
        # Controls have their own bounded 5-second invocations. Candidate trials
        # share one 90-second wall budget after the successful startup control;
        # the enclosing unchanged 1680-second verifier guard remains absolute.
        deadline = time.monotonic() + allocation
        for config in CONFIGS:
            for sample in range(2):
                rows = make_trace(rng.getrandbits(128), *config)
                expected = validate_trace(rows, config, work, valid=True)
                trial("rows", config, {"rows": rows_bytes(rows)}, "valid_counterfactual", True)
                for family in NATIVE_FAULTS:
                    bad = mutate(rows, family, rng)
                    validate_trace(bad, config, work, valid=False)
                    trial("rows", config, {"rows": rows_bytes(bad)}, family, False)
                capture = capture_bytes(rows)
                trial("codec", config, {"capture": capture, "records": encoded(expected)}, "valid_codec", True)
                for family in CODEC_FAULTS:
                    bad = deepcopy(expected)
                    record = next(r for r in bad["records"] if r["status"] == 0)
                    if family == "payload_decode":
                        raw = bytes.fromhex(record["payload_hex"])
                        record["payload_hex"] = bytes([raw[0] ^ 128, *raw[1:]]).hex()
                    elif family == "checksum_decode":
                        record["sum"] ^= 1
                    elif family == "dropped_record":
                        bad["records"].pop()
                    elif family == "record_index":
                        record["index"] += 1
                    trial("codec", config, {"capture": capture, "records": encoded(bad)}, family, False)
        report.update(passed=True, elapsed_seconds=round(time.monotonic() - started, 3),
                      detected_native_faults=list(NATIVE_FAULTS), detected_codec_faults=list(CODEC_FAULTS))
        return report
    except Exception as exc:
        setattr(exc, "semantic_report", report)
        raise
    finally:
        (work / "regression_semantics.json").write_bytes(encoded(report))
        (work / "oracle.jsonl").unlink(missing_ok=True)
