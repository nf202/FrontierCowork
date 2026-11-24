"""Small production checks shared by the four new-report graders.

The readonly archive is supplied by the selected host/compose mount. These
checks establish retained source bytes, not a claim about solver build history.
"""
import hashlib
import os
import stat
from pathlib import Path


def identity(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_size,
            s.st_mtime_ns, s.st_ctime_ns)


def readonly_sources(archive, selected):
    archive = Path(archive)
    if not selected or archive.is_symlink() or not archive.is_dir():
        return False
    try:
        for name, pin in selected.items():
            rel = Path(name)
            if rel.is_absolute() or any(x in ('', '.', '..') for x in name.split('/')):
                return False
            p = archive
            for part in rel.parts:
                p = p / part
                if p.is_symlink():
                    return False
            before = p.stat()
            if not stat.S_ISREG(before.st_mode):
                return False
            with p.open('rb') as f:
                if identity(before) != identity(os.fstat(f.fileno())):
                    return False
                h = hashlib.sha256()
                for block in iter(lambda: f.read(1024 * 1024), b''):
                    h.update(block)
                if identity(before) != identity(os.fstat(f.fileno())):
                    return False
            if identity(before) != identity(p.lstat()):
                return False
            if before.st_size != pin['bytes'] or h.hexdigest() != pin['sha256']:
                return False
        return True
    except (OSError, ValueError, KeyError, TypeError):
        return False
