"""Validate private same-trial native authority and exact final artifact bytes."""
import hashlib
import json
import math
from pathlib import Path
import re
import stat


def scientific_review_pending(grade, score):
    """Only a trusted grader's explicit root disposition can defer a success.

    Do not recursively search arbitrary candidate manifests/metric dictionaries:
    a candidate-controlled manual-review flag must not hide an actual failure.
    The original task-10 private verifier owns the root manual_review_required.
    """
    details = grade.get("details", {})
    return score == 1 and isinstance(details, dict) and (
        details.get("manual_review_required") is True
        or details.get("scientific_review_status") in ("pending", "required")
    )


logs = Path("/logs/verifier")
logs.mkdir(parents=True, exist_ok=True)
for name in ("reward.txt", "reward.json"):
    (logs / name).unlink(missing_ok=True)
try:
    authority = Path("/run/cowork-authority/grade.json")
    if not authority.is_file() or authority.is_symlink():
        raise RuntimeError("Trusted same-trial operator authority was not staged")
    grade = json.loads(authority.read_text(), parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Nonfinite grade")))
    binding = json.loads(Path("/run/cowork-authority/binding.json").read_text())
    if grade.get("binding") != binding or not re.fullmatch(r"[0-9a-f]{32}", binding.get("nonce", "")) or not re.fullmatch(r"[0-9a-f]{64}", binding.get("container_id", "")) or not re.fullmatch(r"sha256:[0-9a-f]{64}", binding.get("image_id", "")):
        raise RuntimeError("Grade is not bound to this fresh trial and candidate image/CID")
    if grade.get("valid") is not True or grade.get("authority") != "same-trial-host-native-replay/v1":
        raise RuntimeError("Native replay is invalid or unbound")
    score = grade.get("score")
    if type(score) not in (int, float) or score not in (0, 1):
        raise RuntimeError("Malformed authoritative score")
    actual = {}
    root = Path("/workspace")
    for path in sorted(root.rglob("*")):
        info = path.lstat()
        if stat.S_ISDIR(info.st_mode):
            continue
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            score = 0
            break
        actual[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != grade["workspace_hashes"]:
        score = 0
        grade["artifact_changed_after_final_native_replay"] = True
    if scientific_review_pending(grade, score):
        (logs / "result.json").write_text(json.dumps({
            "evaluation_status": "scientific_review_pending", "score": None,
            "native_machine_checks_passed": True, "manual_review_required": True,
            "model_score_claim": False, "details": grade}, indent=2) + "\n")
        # Harbor has no nullable scalar reward. Absence is intentional and the
        # release qualification reads the explicit pending disposition above.
    else:
        (logs / "result.json").write_text(json.dumps({"evaluation_status": "scored", "score": score, "details": grade}, indent=2) + "\n")
        (logs / "reward.txt").write_text(str(int(score)) + "\n")
except Exception as exc:
    (logs / "infra_error.json").write_text(json.dumps({"evaluation_status": "invalid", "infrastructure_error": type(exc).__name__, "message": str(exc), "model_score_claim": False}, indent=2) + "\n")
    raise SystemExit(125)
