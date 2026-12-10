"""Bounded PNG base-raster decoder/validator, Python standard library only.

validate_png(path_or_bytes) returns image metadata or raises PNGValidationError.
All PNG color types/depths, filters and Adam7 passes are decoded. Indexed pixels
are checked after unfiltering/unpacking against PLTE, not just against bit depth.
This establishes a decodable base raster, not visual meaning, PDF correspondence,
animation-frame correctness, or validity of arbitrary ancillary metadata payloads.
"""
import hashlib
import struct
import zlib
from pathlib import Path

SIGNATURE = b'\x89PNG\r\n\x1a\n'
DEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
ADAM7 = ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4),
         (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2))


class PNGValidationError(ValueError):
    """Malformed or over-limit PNG; no partially decoded image is accepted."""


def _require(ok, message):
    if not ok:
        raise PNGValidationError(message)


def _paeth(left, up, upper_left):
    p = left + up - upper_left
    a, b, c = abs(p - left), abs(p - up), abs(p - upper_left)
    return left if a <= b and a <= c else up if b <= c else upper_left


def _unfilter(encoded, previous, stride, kind):
    _require(0 <= kind <= 4, 'illegal PNG scanline filter')
    row = bytearray(encoded)
    if kind == 0:
        return row
    for index in range(len(row)):
        left = row[index - stride] if index >= stride else 0
        up = previous[index]
        upper_left = previous[index - stride] if index >= stride else 0
        predictor = (left if kind == 1 else up if kind == 2 else
                     (left + up) // 2 if kind == 3 else _paeth(left, up, upper_left))
        row[index] = (row[index] + predictor) & 255
    return row


def validate_png(source, *, max_pixels=40_000_000, max_file_bytes=64 * 1024 * 1024,
                 max_decoded_bytes=192 * 1024 * 1024):
    """Decode every base-image scanline; limits are explicit verifier resource caps.

    source is a path or bytes/bytearray/memoryview. No optional decoder packages,
    network, subprocesses, filesystem writes, or dependency downloads are used.
    """
    if isinstance(source, (bytes, bytearray, memoryview)):
        _require(len(source) <= max_file_bytes, 'PNG file exceeds resource limit')
        data = bytes(source)
    else:
        with Path(source).open('rb') as stream:
            data = stream.read(max_file_bytes + 1)
        _require(len(data) <= max_file_bytes, 'PNG file exceeds resource limit')
    _require(data[:8] == SIGNATURE, 'invalid PNG signature')
    position, header, palette, transparency = 8, None, None, False
    compressed = []
    idat_started, idat_ended, ended = False, False, False
    while position < len(data):
        _require(len(data) - position >= 12, 'truncated PNG chunk header/CRC')
        length = struct.unpack_from('>I', data, position)[0]
        _require(length <= 0x7fffffff and length <= len(data) - position - 12,
                 'invalid/truncated PNG chunk length')
        kind = data[position + 4:position + 8]
        _require(all(65 <= c <= 90 or 97 <= c <= 122 for c in kind)
                 and not kind[2] & 32, 'invalid PNG chunk name/reserved bit')
        payload = data[position + 8:position + 8 + length]
        crc = struct.unpack_from('>I', data, position + 8 + length)[0]
        _require(zlib.crc32(payload, zlib.crc32(kind)) == crc, 'PNG chunk CRC mismatch')
        _require(header is not None or kind == b'IHDR', 'IHDR must be first')
        if kind == b'IHDR':
            _require(header is None and position == 8 and length == 13, 'invalid/duplicate IHDR')
            header = struct.unpack('>IIBBBBB', payload)
            width, height, depth, color, compression, filtering, interlace = header
            _require(0 < width <= 0x7fffffff and 0 < height <= 0x7fffffff
                     and width * height <= max_pixels, 'PNG dimensions exceed resource limit')
            _require(color in DEPTHS and depth in DEPTHS[color], 'illegal PNG color type/bit depth')
            _require(compression == filtering == 0 and interlace in (0, 1),
                     'unsupported PNG compression/filter/interlace method')
        elif kind == b'PLTE':
            _require(palette is None and not idat_started and not transparency,
                     'duplicate/out-of-order PLTE')
            _require(color not in (0, 4), 'grayscale PNG cannot have PLTE')
            _require(0 < length <= 768 and length % 3 == 0, 'invalid palette length')
            palette = length // 3
            _require(color != 3 or palette <= 1 << depth, 'palette exceeds index bit depth')
        elif kind == b'tRNS':
            _require(not transparency and not idat_started, 'duplicate/out-of-order tRNS')
            if color == 3:
                _require(palette is not None and 0 < length <= palette, 'invalid indexed transparency')
            elif color in (0, 2):
                _require(length == 2 * CHANNELS[color], 'invalid transparent sample length')
                values = struct.unpack('>' + 'H' * CHANNELS[color], payload)
                _require(all(v < 1 << depth for v in values), 'transparent sample outside bit depth')
            else:
                raise PNGValidationError('alpha PNG cannot have tRNS')
            transparency = True
        elif kind == b'IDAT':
            _require(not idat_ended, 'PNG IDAT chunks must be consecutive')
            _require(color != 3 or palette is not None, 'indexed PNG missing PLTE before IDAT')
            idat_started = True
            compressed.append(payload)
        elif kind == b'IEND':
            _require(length == 0 and idat_started, 'invalid/premature IEND')
            ended = True
        elif not kind[0] & 32:
            raise PNGValidationError('unknown critical PNG chunk')
        if idat_started and kind != b'IDAT':
            idat_ended = True
        position += length + 12
        if ended:
            break
    _require(header is not None and ended and position == len(data), 'PNG missing IEND or trailing bytes')
    _require(bool(compressed), 'PNG missing IDAT')
    bits_per_pixel = CHANNELS[color] * depth
    stride = max(1, (bits_per_pixel + 7) // 8)
    passes = []
    for x, y, dx, dy in ADAM7 if interlace else ((0, 0, 1, 1),):
        pw, ph = max(0, (width - x + dx - 1) // dx), max(0, (height - y + dy - 1) // dy)
        if pw and ph:
            passes.append((pw, ph, (pw * bits_per_pixel + 7) // 8))
    expected = sum((row_bytes + 1) * ph for _, ph, row_bytes in passes)
    _require(expected <= max_decoded_bytes, 'decoded PNG exceeds resource limit')
    decoder = zlib.decompressobj()
    try:
        raster = decoder.decompress(b''.join(compressed), expected + 1)
    except zlib.error as error:
        raise PNGValidationError('invalid PNG zlib stream') from error
    _require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
             and len(raster) == expected, 'truncated/extra/oversized PNG zlib raster')
    offset, pixel_count = 0, 0
    digest = hashlib.sha256()
    for pw, ph, row_bytes in passes:
        previous = bytearray(row_bytes)
        for _ in range(ph):
            kind = raster[offset]
            row = _unfilter(raster[offset + 1:offset + 1 + row_bytes], previous, stride, kind)
            if color == 3:
                mask = (1 << depth) - 1
                for index in range(pw):
                    bit = index * depth
                    value = row[bit // 8] >> (8 - depth - bit % 8) & mask
                    _require(value < palette, 'PNG pixel index outside PLTE')
            digest.update(row)
            previous = row
            offset += row_bytes + 1
            pixel_count += pw
    _require(offset == len(raster) and pixel_count == width * height, 'PNG pass coverage mismatch')
    return {'width': width, 'height': height, 'bit_depth': depth, 'color_type': color,
            'interlace': interlace, 'palette_entries': palette, 'pixels_decoded': pixel_count,
            'decoded_bytes': expected, 'pass_raster_sha256': digest.hexdigest(),
            'raster_decoded': True, 'visual_semantics_reviewed': False}
