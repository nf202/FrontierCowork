"""Task33-local transport contract. Metadata tests do not allocate 2GiB."""
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import stat
import time

MAX_ARCHIVE_BYTES = 2 * 1024**3
MAX_ENTRIES = 100_000
MAX_FILE_BYTES = 100_000_000  # strict '<100 MB', decimal, matching the instruction
EPISODE_SECONDS = 7_200
COMMAND_SECONDS = 3_600
OPS = frozenset(("review_checkpoint", "status"))


def command_timeout(deadline, requested=None, now=None):
    remaining = deadline - (time.monotonic() if now is None else now)
    if remaining <= 0:
        raise ValueError("The same7200s episode budget is exhausted")
    requested = COMMAND_SECONDS if requested is None else requested
    if type(requested) not in (int, float) or not math.isfinite(requested) or requested <= 0:
        raise ValueError("Command timeout must be a finite positive duration")
    return min(COMMAND_SECONDS, requested, remaining)


def relative(value):
    if not isinstance(value, str) or not value or "\\" in value:
        raise ValueError("Expected relative POSIX path")
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or path.as_posix() != value or value == ".":
        raise ValueError("Unsafe or noncanonical relative path")
    return path


def strict_json(data):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = value
        return result
    def floating(value):
        result = float(value)
        if not math.isfinite(result):
            raise ValueError("Nonfinite JSON number")
        return result
    try:
        result = json.loads(data, object_pairs_hook=pairs, parse_float=floating,
                            parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Nonfinite JSON")))
        # None of the fixed operator/receipt schemas need deep nesting. Check
        # iteratively before equality/canonicalization can recurse later.
        stack = [(result, 0)]
        while stack:
            value, depth = stack.pop()
            if depth > 128:
                raise ValueError("Unsupported nested operator record")
            if isinstance(value, dict):
                stack.extend((child, depth + 1) for child in value.values())
            elif isinstance(value, list):
                stack.extend((child, depth + 1) for child in value)
        return result
    except (RecursionError, UnicodeError) as error:
        raise ValueError("Unsupported JSON nesting or encoding") from error


def read_regular(root, name, limit=MAX_FILE_BYTES - 1):
    """No-follow every path component; never block on a candidate FIFO."""
    path = relative(name)
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in path.parts[:-1]:
            nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = nxt
        child = os.open(path.parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        try:
            info = os.fstat(child)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > limit:
                raise ValueError("Not an ordinary singly-linked bounded file: " + name)
            with os.fdopen(os.dup(child), "rb") as stream:
                data = stream.read(limit + 1)
            if len(data) > limit:
                raise ValueError("File grew beyond contract: " + name)
            return data
        finally:
            os.close(child)
    except OSError as error:
        raise ValueError("Unsafe or missing artifact: " + name) from error
    finally:
        os.close(fd)


def manifest(root):
    root = Path(root)
    if not stat.S_ISDIR(root.lstat().st_mode):
        raise ValueError("Workspace root must be an ordinary directory")
    result, count, size = {}, 0, 0
    for path in sorted(root.rglob("*")):
        count += 1
        if count > MAX_ENTRIES:
            raise ValueError("Workspace entry contract exceeded")
        info = path.lstat()
        if stat.S_ISDIR(info.st_mode):
            continue
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size >= MAX_FILE_BYTES:
            raise ValueError("Workspace ordinary-file/size contract violated")
        size += info.st_size
        if size > MAX_ARCHIVE_BYTES:
            raise ValueError("Workspace byte contract exceeded")
        name = path.relative_to(root).as_posix()
        result[name] = hashlib.sha256(read_regular(root, name)).hexdigest()
    return result


def validate_tar_members(members):
    """Same public limits, no hidden20k/384MiB fallback. No payload extraction."""
    structural_roots = sum(m.isdir() and m.name in (".", "./") for m in members)
    if len(members) - structural_roots > MAX_ENTRIES:
        raise ValueError("Archive entry contract exceeded")
    seen, total = set(), 0
    for member in members:
        # docker cp uses '.' as its ordinary directory root.
        name = member.name[2:] if member.name.startswith("./") else member.name
        if name in ("", ".") and member.isdir():
            name = "."
        else:
            name = relative(name).as_posix()
        if name in seen or not (member.isfile() or member.isdir()) or member.issparse():
            raise ValueError("Duplicate, linked, sparse or special archive entry")
        seen.add(name)
        if member.size < 0 or member.size >= MAX_FILE_BYTES:
            raise ValueError("Archive file-size contract violated")
        total += member.size
        if total > MAX_ARCHIVE_BYTES:
            raise ValueError("Archive byte contract exceeded")
    return total


async def copy_bounded(reader, sink, limit=MAX_ARCHIVE_BYTES):
    total = 0
    while True:
        chunk = await reader.read(65536)
        if not chunk:
            return total
        total += len(chunk)
        if total > limit:
            raise ValueError("Uncompressed workspace archive exceeds2GiB contract")
        sink.write(chunk)
