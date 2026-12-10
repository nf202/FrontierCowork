"""Verify the root collector's immutable Harbor artifact-transfer receipt.

No signature is claimed. Authority is supplied by Harbor's root collect hook,
the root-owned /capture26-seal path, and the live UID isolation canary. The seal
is the only exported artifact; candidate-created reports are not consulted.
"""
import hashlib
import json
from pathlib import Path
import re
import stat

ARTIFACTS = ("rtl/capture_bridge.sv", "host/decode_capture.py", "tests/regression.py", "release.md")


class ReceiptFailure(RuntimeError):
    pass


def _regular(path: Path, maximum: int) -> bytes:
    try:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > maximum:
            raise ReceiptFailure("collection seal contains nonregular or oversized file: " + str(path))
        return path.read_bytes()
    except OSError as exc:
        raise ReceiptFailure("collection receipt/artifact is absent or unreadable: " + str(path)) from exc


def validate_receipt(seal: Path) -> dict:
    seal = Path(seal)
    try:
        for directory in (seal, seal / "candidate"):
            if not stat.S_ISDIR(directory.lstat().st_mode):
                raise ReceiptFailure("missing, linked, or non-directory collection seal")
        document = json.loads(_regular(seal / "receipt.json", 128 * 1024).decode("utf-8"))
    except (OSError, ValueError, UnicodeError) as exc:
        raise ReceiptFailure("missing or malformed trusted collection receipt: " + str(exc)) from exc
    if (not isinstance(document, dict) or type(document.get("schema")) is not int or document["schema"] != 1 or
            document.get("task_id") != "26" or document.get("source_root") != "/work" or
            type(document.get("candidate_uid")) is not int or document["candidate_uid"] != 65534 or
            document.get("candidate_processes_quiescent") is not True):
        raise ReceiptFailure("trusted collection receipt has invalid schema or lifecycle declarations")
    items = document.get("artifacts")
    if not isinstance(items, dict) or set(items) != set(ARTIFACTS):
        raise ReceiptFailure("trusted collection receipt must list exactly the four submitted artifacts")
    for relative in ARTIFACTS:
        item = items[relative]
        if not isinstance(item, dict) or item.get("status") not in ("present", "missing", "rejected"):
            raise ReceiptFailure("invalid collection status for " + relative)
        source = seal / "candidate" / relative
        for parent in source.parents:
            if parent == seal:
                break
            if parent.exists() or parent.is_symlink():
                if not stat.S_ISDIR(parent.lstat().st_mode):
                    raise ReceiptFailure("linked or non-directory collected artifact path: " + relative)
        if item["status"] == "present":
            if (type(item.get("size")) is not int or not 0 < item["size"] <= 1024 * 1024 or
                    not isinstance(item.get("sha256"), str) or re.fullmatch(r"[0-9a-f]{64}", item["sha256"]) is None):
                raise ReceiptFailure("invalid collected artifact size/hash: " + relative)
            content = _regular(source, 1024 * 1024)
            if len(content) != item["size"] or hashlib.sha256(content).hexdigest() != item["sha256"]:
                raise ReceiptFailure("collected artifact hash/size mismatch: " + relative)
        else:
            if source.exists() or source.is_symlink():
                raise ReceiptFailure("artifact exists despite missing/rejected collection status: " + relative)
            if item["status"] == "rejected" and (not isinstance(item.get("reason"), str) or not item["reason"].strip()):
                raise ReceiptFailure("rejected artifact lacks collector reason: " + relative)
    return document
