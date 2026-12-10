"""Fail-closed parser for this task's declared millimetre absolute linear NC."""
import math
import pathlib
import re

WORD = re.compile(r'([A-Z])\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+))')


def parse(path):
    point = [0.0, 0.0, 22.0]
    rows, errors = [], []
    modal, tool, feed = None, None, 0.0
    pending_tool=None
    spindle_on, spindle_rpm, coolant = False, 0.0, False
    units = absolute = ended = False
    for number, raw in enumerate(pathlib.Path(path).read_text().splitlines(), 1):
        line = re.sub(r'\([^)]*\)', '', raw.split(';', 1)[0]).strip().upper()
        if not line or line == '%':
            continue
        words = WORD.findall(line)
        if WORD.sub('', line).strip():
            errors.append(f'line {number}: unsupported NC syntax')
            continue
        axes = {}
        seen=set(); motion_words=[]; change_tool=False
        for key, text in words:
            value = float(text)
            if key!='G' and key in seen: errors.append(f'line {number}: repeated control word {key}')
            seen.add(key)
            if not math.isfinite(value):
                errors.append(f'line {number}: nonfinite NC value')
            if key == 'G':
                if value == 21: units = True
                elif value == 90: absolute = True
                elif value in (0, 1):
                    motion_words.append(value); modal = int(value)
                elif value not in (17, 40, 49, 80):
                    errors.append(f'line {number}: unsupported G{value:g}')
            elif key == 'M':
                if value == 30: ended = True
                elif value == 3: spindle_on = True
                elif value == 5: spindle_on = False
                elif value == 8: coolant = True
                elif value == 9: coolant = False
                elif value == 6: change_tool = True
                elif value not in (3, 5, 6, 8, 9): errors.append(f'line {number}: unsupported M{value:g}')
            elif key == 'T':
                if not value.is_integer(): errors.append(f'line {number}: tool selection must be an integer')
                pending_tool = f'T{int(value):02d}'
            elif key == 'F': feed = value
            elif key == 'S': spindle_rpm = value
            elif key in 'XYZ':
                if key in axes: errors.append(f'line {number}: repeated {key}')
                axes[key] = value
            elif key not in ('N', 'S'):
                errors.append(f'line {number}: unsupported word {key}')
        if len(motion_words)>1: errors.append(f'line {number}: conflicting/repeated motion modes')
        if change_tool:
            if pending_tool is None: errors.append(f'line {number}: M6 requires a selected tool')
            if spindle_on: errors.append(f'line {number}: stop spindle before M6')
            tool=pending_tool
        if axes:
            if not units or not absolute or modal is None:
                errors.append(f'line {number}: G21 G90 and G0/G1 required before motion')
            if ended: errors.append(f'line {number}: motion after M30')
            end = [axes.get(key, point[i]) for i, key in enumerate('XYZ')]
            if any(abs(a-b) > 1e-9 for a,b in zip(point,end)):
                rows.append({'line': number, 'mode': modal, 'start': point, 'end': end, 'tool': tool, 'feed': feed,
                             'spindle_on':spindle_on,'spindle_rpm':spindle_rpm,'coolant':coolant})
            point = end
    if not ended: errors.append('missing M30 terminator')
    if not rows: errors.append('no motion')
    if errors: raise ValueError('; '.join(errors))
    return rows
