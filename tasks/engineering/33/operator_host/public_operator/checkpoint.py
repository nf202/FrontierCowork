"""Score-blind calendar delivery. No reference, candidate import or native run."""
import datetime
import hashlib
import hmac
import json
from pathlib import Path

from limits import manifest, read_regular, relative, strict_json

RECIPES = ("continuous__demand", "continuous__installed", "scheduled__demand", "scheduled__installed")
PUBLIC_PATHS = ("inputs/july-reviewed.json", "feedback/opening-hours-review-r2.md")
RECEIPT = "delivery/checkpoint-receipt.json"


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sign(value, key):
    if len(key) != 32:
        raise RuntimeError("Checkpoint authority requires a fresh32-byte key")
    result = dict(value)
    result["signature"] = hmac.new(key, canonical(value), hashlib.sha256).hexdigest()
    return result


def valid(receipt, key):
    signature = receipt.get("signature")
    return isinstance(signature, str) and hmac.compare_digest(signature, sign({k: v for k, v in receipt.items() if k != "signature"}, key)["signature"])


def receipt_binding(binding):
    # Bind the exact private trial directory without publishing host paths.
    return {**{name: binding[name] for name in ("session_id", "nonce", "container_id", "image_id", "handler_sha256")},
            "private_trial_binding_sha256": hashlib.sha256(canonical(binding)).hexdigest()}


def prepare(capture, public_case, event_bytes, key, binding, attempt_id):
    """Gate only the declared file/hash/native-completion trigger, never quality.

    A wrong-but-completed report receives exactly the same fixed amendment.
    Native completion is a marker-presence assertion, not numerical acceptance.
    Actual scientific truth remains solely the unchanged private evaluator.
    """
    capture = Path(capture)
    inventory = manifest(capture)
    request = strict_json(read_regular(capture, "delivery/review-request.json", 65536))
    required = {"case_id", "revision", "draft_report", "draft_report_sha256"}
    if not isinstance(request, dict) or set(request) != required:
        raise ValueError("Review request requires the four documented fields")
    if request["case_id"] != "july-plan" or type(request["revision"]) is not int or request["revision"] != 1:
        raise ValueError("Wrong declared checkpoint identity")
    report = relative(request["draft_report"])
    if report.parts[:2] != ("delivery", "draft") or len(report.parts) < 3:
        raise ValueError("Draft report must stay in declared draft")
    report_name = report.as_posix()
    if inventory.get(report_name) != request["draft_report_sha256"]:
        raise ValueError("Declared draft report hash differs")
    parent = report.parent
    for recipe in RECIPES:
        for filename in ("model.idf", "eplusout.sql", "eplusout.err", "run.log"):
            name = (parent / recipe / filename).as_posix()
            if name not in inventory:
                raise ValueError("Incomplete declared native checkpoint: " + name)
        completion = read_regular(capture, (parent / recipe / "eplusout.err").as_posix())
        if b"EnergyPlus Completed Successfully" not in completion:
            raise ValueError("Declared native run has no completion marker")
    if any(name in inventory for name in (*PUBLIC_PATHS, RECEIPT)):
        raise ValueError("Unissued public event destination already exists")
    event = strict_json(event_bytes)
    case = strict_json(public_case)
    if not isinstance(event, dict) or not isinstance(event.get("patch"), dict) or not isinstance(case, dict):
        raise RuntimeError("Frozen calendar source is invalid")
    case.update(event["patch"])
    payloads = {PUBLIC_PATHS[0]: (json.dumps(case, indent=2, allow_nan=False) + "\n").encode(),
                PUBLIC_PATHS[1]: (event["public_feedback"] + "\n").encode()}
    body = dict(event_id=event["event_id"], utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                source_event_sha256=hashlib.sha256(event_bytes).hexdigest(),
                draft_files={name: value for name, value in inventory.items()
                             if name.startswith("delivery/draft/") or name == "delivery/review-request.json"},
                public_files={name: hashlib.sha256(value).hexdigest() for name, value in payloads.items()},
                trigger="declared fixed review_checkpoint request; existence/native completion only",
                scores_inspected=False, attempt_id=attempt_id, public_receipt=RECEIPT,
                binding=receipt_binding(binding))
    receipt = sign(body, key)
    payloads[RECEIPT] = (json.dumps(receipt, indent=2, allow_nan=False) + "\n").encode()
    return receipt, payloads


def verify_preserved(capture, receipt, key, binding, attempt_id):
    if not valid(receipt, key) or receipt.get("binding") != receipt_binding(binding) or receipt.get("attempt_id") != attempt_id:
        raise ValueError("Checkpoint is not bound to this actual fresh session/CID/image")
    inventory = manifest(capture)
    prefix = {name: value for name, value in inventory.items()
              if name.startswith("delivery/draft/") or name == "delivery/review-request.json"}
    if prefix != receipt["draft_files"]:
        raise ValueError("Committed draft/request changed")
    for name, digest in receipt["public_files"].items():
        if inventory.get(name) != digest:
            raise ValueError("Official calendar payload changed")
    public_receipt = strict_json(read_regular(capture, RECEIPT))
    if public_receipt != receipt:
        raise ValueError("Official checkpoint receipt changed")
    return inventory
