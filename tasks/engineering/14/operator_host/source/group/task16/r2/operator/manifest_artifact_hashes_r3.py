"""Validate required artifact hashes plus truthful optional ordinary-file claims.

This changes only the manifest mapping contract. It never relaxes the frozen
candidate inventory/budget, baseline, source, native geometry or media checks.
"""
import hashlib
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import stat

SHA256 = re.compile(r'[0-9a-f]{64}\Z')


def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            value.update(block)
    return value.hexdigest()


def canonical_artifact(name):
    if not isinstance(name, str) or not name or '\\' in name or any(ord(c) < 32 or ord(c) == 127 for c in name):
        raise ValueError('artifact claim path is not a canonical relative path')
    path = PurePosixPath(name)
    if (path.is_absolute() or PureWindowsPath(name).drive or path.as_posix() != name
            or any(part in ('', '.', '..') for part in name.split('/'))):
        raise ValueError('artifact claim path is not a canonical relative path')
    if name == 'release_manifest.json':
        raise ValueError('release manifest cannot claim its own hash')
    return path


def validate_artifact_hashes(submission, claims, required, candidates):
    if not isinstance(claims, dict) or not set(required).issubset(claims):
        raise ValueError('release manifest must bind every required artifact')
    if any(claims[name] != expected for name, expected in required.items()):
        raise ValueError('release manifest required artifact hash mismatch')
    root = Path(submission)
    if root.is_symlink() or not root.is_dir():
        raise ValueError('ordinary submission root required')
    resolved_root = root.resolve()
    for name, expected in claims.items():
        relative = canonical_artifact(name)
        if not isinstance(expected, str) or not SHA256.fullmatch(expected):
            raise ValueError('artifact claim requires lowercase SHA256')
        path = root
        for part in relative.parts:
            path = path/part
            if path.is_symlink():
                raise ValueError('artifact claim may not traverse a symlink')
        try:
            info = path.stat()
            inside = path.resolve(strict=True).is_relative_to(resolved_root)
        except (FileNotFoundError, NotADirectoryError, OSError):
            raise ValueError('artifact claim file does not exist') from None
        if not inside or not stat.S_ISREG(info.st_mode):
            raise ValueError('artifact claim must name an ordinary submission file')
        if candidates.get(name) != expected or digest(path) != expected:
            raise ValueError('artifact claim differs from actual file bytes')
    return {'required_count': len(required), 'optional_count': len(claims)-len(required)}
