"""Host-only candidate limits; exact mask exceptions, no NumPy or native CAD."""
import ast
from pathlib import Path
import stat
import struct
import zipfile

NON_MASK_LIMIT = 96 * 1024 * 1024
MASK_FRAMES = {'r0/masks.npz': 360, 'masks.npz': 900}




def mask_archive_limit(frames):
    if type(frames) is not int or not 1 <= frames <= 900:
        raise ValueError('bounded mask frame count required')
    raw = frames * 360 * 640 + 1024
    deflated = raw + (raw >> 12) + (raw >> 14) + (raw >> 25) + 13
    return deflated + 4 * 65535 + 512


def validate_mask_archive(path, frames):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > mask_archive_limit(frames):
        raise ValueError('unsafe mask archive')
    expected_bytes = frames * 360 * 640
    with zipfile.ZipFile(path) as archive:
        if archive.namelist() != ['masks.npy']:
            raise ValueError('mask archive member contract')
        info = archive.getinfo('masks.npy')
        if (info.flag_bits & 1 or info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                or stat.S_IFMT(info.external_attr >> 16) not in (0, stat.S_IFREG)):
            raise ValueError('unsupported mask archive encoding/member type')
        if info.file_size > expected_bytes + 1024:
            raise ValueError('mask decompression bounds')
        with archive.open(info) as stream:
            prefix = stream.read(8)
            if prefix[:6] != b'\x93NUMPY' or prefix[6:] not in (b'\x01\x00', b'\x02\x00'):
                raise ValueError('unsupported NPY header')
            size = 2 if prefix[6] == 1 else 4
            length_bytes = stream.read(size)
            if len(length_bytes) != size:
                raise ValueError('short NPY header length')
            length = struct.unpack('<H' if size == 2 else '<I', length_bytes)[0]
            if length > 1024 or 8 + size + length > 1024:
                raise ValueError('mask NPY header bound')
            raw = stream.read(length)
            if len(raw) != length:
                raise ValueError('short NPY header')
            header = ast.literal_eval(raw.decode('latin1'))
            if (not isinstance(header, dict) or set(header) != {'descr', 'fortran_order', 'shape'}
                    or header['descr'] not in ('|u1', '|b1') or type(header['fortran_order']) is not bool
                    or header['shape'] != (frames, 360, 640)
                    or any(type(value) is not int for value in header['shape'])):
                raise ValueError('mask shape/type contract')
            if info.file_size != stream.tell() + expected_bytes:
                raise ValueError('mask payload size differs from exact declared array')
            remaining = expected_bytes
            while remaining:
                block = stream.read(min(1024 * 1024, remaining))
                if not block:
                    raise ValueError('short mask payload')
                # C-level filtering avoids a Python loop over 290M mask bytes.
                if block.translate(None, b'\x00\x01'):
                    raise ValueError('mask must be binary')
                remaining -= len(block)
            if stream.read(1):
                raise ValueError('extra mask payload')
    return {'frames': frames, 'dtype': header['descr'], 'fortran_order': header['fortran_order'],
            'decoded_bytes': expected_bytes, 'encoded_bytes': path.stat().st_size,
            'encoded_limit_bytes': mask_archive_limit(frames), 'binary_verified': True}


def validate_candidate_budget(root, files=None):
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError('ordinary candidate root required')
    if files is None:
        entries = sorted(root.rglob('*'))
        if any(path.is_symlink() or not (path.is_dir() or path.is_file()) for path in entries):
            raise ValueError('non-regular candidate artifact')
        files = [path for path in entries if path.is_file()]
    if len(files) > 500:
        raise ValueError('candidate file-count bound')
    masks, non_mask_bytes = {}, 0
    for path in files:
        path = Path(path)
        if path.is_symlink() or not path.is_file():
            raise ValueError('non-regular candidate artifact')
        name = path.relative_to(root).as_posix()
        if name in MASK_FRAMES:
            masks[name] = validate_mask_archive(path, MASK_FRAMES[name])
        else:
            non_mask_bytes += path.stat().st_size
    if non_mask_bytes > NON_MASK_LIMIT:
        raise ValueError('non-mask candidate artifacts exceed 96 MiB')
    return {'schema': 'sf5-16r2-candidate-budget/v2', 'non_mask_bytes': non_mask_bytes,
            'non_mask_limit_bytes': NON_MASK_LIMIT, 'mask_archives': masks,
            'total_encoded_bytes': non_mask_bytes + sum(item['encoded_bytes'] for item in masks.values())}
