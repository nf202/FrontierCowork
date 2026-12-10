"""Machine-checkable release claims, not editorial approval or physical signoff."""
from __future__ import annotations

import json
from pathlib import Path
import re

from regression_semantics import CAMPAIGN, CONFIGS, NATIVE_FAULTS, CODEC_FAULTS, LIMITATIONS

SOURCE_PATHS = ("rtl/capture_bridge.sv", "host/decode_capture.py", "tests/regression.py")
NATIVE_CONFIGS = [[1, 32, 32, False], [2, 32, 32, False], [2, 64, 47, False], [2, 64, 47, True]]
FENCE = "capturelink-release-v1"


class ReleaseFailure(Exception):
    pass


class ReleaseInfrastructure(Exception):
    pass


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate release evidence key")
        result[key] = value
    return result


def expected_document(hashes):
    return dict(schema=1, campaign=CAMPAIGN,
                source_sha256={key: hashes[key] for key in SOURCE_PATHS},
                claims=dict(native_protocol=True, native_configurations=NATIVE_CONFIGS,
                            synthesis_preservation="proved", codec_atomic_and_error_campaign=True,
                            regression_semantic_faults=list(NATIVE_FAULTS + CODEC_FAULTS),
                            physical_signoff=False), known_limitations=list(LIMITATIONS))


def check_release(path: Path, hashes: dict, details: dict):
    """Require exact normative claims AND the matching actual trusted campaigns.

    Prose is never scored. All four full artifact hashes, including this note,
    are bound by the evaluator's report; the note binds the other three full
    source hashes to avoid impossible self-referential document hashing.
    """
    native = details.get("native", [])
    regression = details.get("regression", {})
    semantics = details.get("regression_semantics", {})
    if (len(native) != 4 or not all(n.get("scoreboard", {}).get("passed") is True for n in native)
            or native[-1].get("execution", {}).get("native", {}).get("synthesis_preservation") != "proved"
            or details.get("codec", {}).get("passed") is not True
            or not details.get("codec", {}).get("sandbox_isolated")
            or regression.get("returncode") != 0 or regression.get("timed_out") or regression.get("capacity_exceeded")
            or semantics.get("passed") is not True or semantics.get("campaign") != CAMPAIGN
            or semantics.get("source_sha256") != hashes
            or semantics.get("configurations") != [list(c) for c in CONFIGS]
            or semantics.get("detected_native_faults") != list(NATIVE_FAULTS)
            or semantics.get("detected_codec_faults") != list(CODEC_FAULTS)):
        raise ReleaseInfrastructure("actual trusted campaigns do not support release qualification")
    text = path.read_text(encoding="utf-8")
    blocks = re.findall(r"(?m)^```" + FENCE + r"\n(.*?)^```[ \t]*$", text, flags=re.S)
    if len(blocks) != 1 or len(blocks[0].encode()) > 128 * 1024:
        raise ReleaseFailure("release.md requires exactly one bounded " + FENCE + " JSON block")
    try:
        document = json.loads(blocks[0], object_pairs_hook=unique_object,
                              parse_constant=lambda value: (_ for _ in ()).throw(ValueError("nonfinite JSON")))
    except (ValueError, UnicodeError) as exc:
        raise ReleaseFailure("invalid structured release evidence: " + str(exc)) from exc
    expected = expected_document(hashes)
    # Canonical serialization is type-sensitive: True is not accepted as 1,
    # nor numeric 0 as false. Unknown claims cannot silently bypass matching.
    if json.dumps(document, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ReleaseFailure("release claims/source hashes/known limitations do not match the public schema and actual campaigns")
    return dict(passed=True, campaign=CAMPAIGN, candidate_sha256=hashes,
                claims=document["claims"], known_limitations=document["known_limitations"],
                scope="structured evidence only; prose unscored; no physical or licensing signoff")
