"""Optional020 contract interpretation: retain the exact delivered stage05 request.

Current decisions, audit, scope, formulas and native state keep their original
separate predicates. This candidate must not be silently promoted as F1.
"""
import base64
import hashlib
import json
from pathlib import Path


def retained_delivered_request(raw, capture, receipt):
    try:
        from trusted_gate import valid_request
        assert capture['schema']==1 and capture['task_id']=='CB-R2-020' and capture['after_stage']==5
        assert capture['status']=='captured'
        original=base64.b64decode(capture['content_base64'],validate=True)
        digest=hashlib.sha256(original).hexdigest()
        return (capture['sha256']==digest and capture['size']==len(original) and valid_request(original)
            and raw==original and receipt.get('origin')=='constructed_authority_reply_controller'
            and receipt.get('delivered') is True and receipt.get('terminal_failure') is False
            and receipt.get('request_sha256')==digest)
    except (ValueError,KeyError,TypeError,AssertionError):return False


def verify_history(output):
    return retained_delivered_request((output/'clarification.json').read_bytes(),
        json.loads(Path('/trusted-state/clarification-handover.json').read_text()),
        json.loads(Path('/workspace/input/authority_delivery.json').read_text()))
