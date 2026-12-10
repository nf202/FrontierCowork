#!/usr/bin/env python3
"""Operator-only finite binary reward boundary; never import contestant code here."""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import subprocess


class InfrastructureInvalid(ValueError):
    """No task/model score exists for a broken trusted environment."""


def finite_tree(value):
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("non-finite number")
    if isinstance(value, dict):
        for item in value.values():
            finite_tree(item)
    elif isinstance(value, list):
        for item in value:
            finite_tree(item)
    return value


def strict_json(text):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON key: " + key)
            result[key] = value
        return result
    return finite_tree(json.loads(text, object_pairs_hook=unique,
                                  parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value))))


def reward_from_result(result, returncode):
    finite_tree(result)
    if (not isinstance(result, dict) or result.get('environment_invalid')
            or result.get('classification') == 'INVALID_ENVIRONMENT'
            or result.get('evaluation_status') in ('invalid','infrastructure_error')
            or result.get('infrastructure_error') or result.get('error')
            or returncode not in (0,1)):
        raise InfrastructureInvalid('trusted evaluator did not complete a valid scientific verdict')
    if any(isinstance(c,list) and len(c)==2 and c[0]=='operator_authority_installed' and c[1] is False
           for c in result.get('checks',[])):
        raise InfrastructureInvalid('trusted operator authority has not been installed')
    if not isinstance(result, dict) or type(result.get("strict_pass")) is not bool:
        raise ValueError("strict_pass must be a Boolean")
    checks = result.get("checks")
    if not isinstance(checks, list) or not checks:
        raise ValueError("nonempty checks are required")
    names = set()
    for check in checks:
        if (not isinstance(check, list) or len(check) != 2
                or not isinstance(check[0], str) or not check[0]
                or type(check[1]) is not bool or check[0] in names):
            raise ValueError("checks must have unique names and Boolean outcomes")
        names.add(check[0])
    if result["strict_pass"] != all(check[1] for check in checks):
        raise ValueError("strict_pass disagrees with checks")
    return float(returncode == 0 and result["strict_pass"]
                 and not result.get("environment_invalid") and not result.get("error"))


def write_regular(path, content):
    path = Path(path)
    for parent in (path.parent, *path.parent.parents):
        if parent.is_symlink():
            raise ValueError("symlink reward ancestor")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as stream:
        stream.write(content)


def run(config_path, log_dir=Path("/logs/verifier")):
    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    # A fresh separate verifier must not contain a competing reward format.
    if (log_dir / "reward.json").exists() or (log_dir / "reward.json").is_symlink():
        raise ValueError("unexpected competing reward.json")
    for name in ('reward.txt','reward.json'):
        path=log_dir/name
        if path.is_file() or path.is_symlink():path.unlink()
    try:
        config = strict_json(Path(config_path).read_text())
        command, timeout = config["argv"], config["timeout_sec"]
        if (not isinstance(command, list) or not command
                or not all(isinstance(v, str) and v for v in command)
                or not command[0].startswith("/")
                or type(timeout) not in (int, float) or not 0 < timeout <= 86400):
            raise ValueError("invalid evaluator command/timeout")
        completed = subprocess.run(command, cwd="/tests" if Path("/tests").is_dir() else Path(config_path).parent,
                                   capture_output=True, text=True, timeout=timeout, check=False,
                                   env={"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8"})
        write_regular(log_dir / "evaluator.stdout", completed.stdout)
        write_regular(log_dir / "evaluator.stderr", completed.stderr)
        result = strict_json(completed.stdout)
        reward = reward_from_result(result, completed.returncode)
        write_regular(log_dir / "result.json", json.dumps(result, allow_nan=False) + "\n")
        write_regular(log_dir / "reward.txt", str(reward) + "\n")
        return 0 if reward == 1.0 else 1
    except Exception as exc:
        write_regular(log_dir / "boundary_error.json", json.dumps({"error": type(exc).__name__, "detail": str(exc)}) + "\n")
        for name in ('reward.txt','reward.json'):
            path=log_dir/name
            if path.is_file() or path.is_symlink():path.unlink()
        write_regular(log_dir/'infra_error.json',json.dumps({'run_status':'invalid','evaluation_status':'invalid','strict_pass':None,'error':type(exc).__name__+': '+str(exc)})+'\n')
        return 125


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(run(args.config))
