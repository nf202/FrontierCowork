"""Check native chart bounds in points; visual semantics require image review.

No reference chart coordinates, solver self-attestation, or guessed image-view
events are accepted as evidence of a visual interaction.
"""
from pathlib import Path
import json
import math
from openpyxl import load_workbook
from openpyxl.utils import column_index_from_string


def col_points(sheet, index):
    dimension = None
    for candidate in sheet.column_dimensions.values():
        start = candidate.min or column_index_from_string(candidate.index)
        end = candidate.max or start
        if start <= index <= end:
            dimension = candidate
    if dimension and dimension.hidden:
        return 0
    width = dimension.width if dimension and dimension.width is not None else (sheet.sheet_format.defaultColWidth or 8.43)
    # OOXML width in default-font characters. This is a conservative Calibri
    # 11 approximation, used only as a geometric screen, not pixel certification.
    pixels = math.floor(width * 12 + .5) if width < 1 else math.floor(width * 7 + .5) + 5
    return pixels * .75


def row_points(sheet, index):
    dimension = sheet.row_dimensions.get(index)
    if dimension and dimension.hidden:
        return 0
    return dimension.height if dimension and dimension.height is not None else (sheet.sheet_format.defaultRowHeight or 15)


def marker_points(sheet, marker):
    return (sum(col_points(sheet, x) for x in range(1, marker.col + 1)) + marker.colOff / 12700,
            sum(row_points(sheet, x) for x in range(1, marker.row + 1)) + marker.rowOff / 12700)


def chart_bounds(sheet, chart):
    anchor = chart.anchor
    if hasattr(anchor, '_from'):
        x, y = marker_points(sheet, anchor._from)
        if hasattr(anchor, 'to'):
            right, bottom = marker_points(sheet, anchor.to)
        else:
            right, bottom = x + anchor.ext.cx / 12700, y + anchor.ext.cy / 12700
    else:
        x, y = anchor.pos.x / 12700, anchor.pos.y / 12700
        right, bottom = x + anchor.ext.cx / 12700, y + anchor.ext.cy / 12700
    return [x, y, right, bottom]


def cell_bounds(sheet, cell):
    left = right = cell.column
    top = bottom = cell.row
    for merged in sheet.merged_cells.ranges:
        if cell.coordinate in merged:
            left, top, right, bottom = merged.bounds
            break
    return [sum(col_points(sheet, x) for x in range(1, left)),
            sum(row_points(sheet, y) for y in range(1, top)),
            sum(col_points(sheet, x) for x in range(1, right + 1)),
            sum(row_points(sheet, y) for y in range(1, bottom + 1))]


def overlaps(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > 1 and min(a[3], b[3]) - max(a[1], b[1]) > 1


def inspect(book, stage):
    checks = []
    for name, rows in [('Dashboard', 5)] + ([('Comparison', 4)] if stage >= 5 else []):
        sheet = book[name]
        notes = {sheet.cell(row, 1).coordinate: cell_bounds(sheet, sheet.cell(row, 1))
                 for row in range(1, rows + 1) if sheet.cell(row, 1).value not in (None, '')}
        bounds = [chart_bounds(sheet, chart) for chart in sheet._charts]
        # Compare actual two-dimensional cell/merge rectangles. A chart beside
        # wrapped notes is allowed. Text overflow and readability remain visual
        # review concerns; neither all-width notes nor exact anchors are imposed.
        for index, box in enumerate(bounds):
            checks.append({'name': f'visual_native:{name}:chart{index}:clear_of_retained_notes',
                           'passed': not any(overlaps(box, note) for note in notes.values())
                                     and box[3] > box[1] and box[2] > box[0],
                           'bounds_points': box, 'protected_note_rectangles_points': notes})
        for first in range(len(bounds)):
            for second in range(first + 1, len(bounds)):
                a, b = bounds[first], bounds[second]
                checks.append({'name': f'visual_native:{name}:charts{first},{second}:nonoverlap', 'passed': not overlaps(a, b)})
    return checks


def main():
    logs = Path('/logs/verifier')
    report = json.loads((logs / 'evaluation.json').read_text())
    stage = json.loads(Path('/tests/spec.json').read_text())['stage']
    try:
        checks = inspect(load_workbook('/workspace/output/channels.xlsx'), stage)
    except Exception as error:
        checks = [{'name': 'visual_native:inspection_completed', 'passed': False, 'detail': str(error)}]
    report['checks'].extend(checks)
    report['reward'] = int(bool(report['checks']) and all(row['passed'] for row in report['checks']))
    report['visual_scope'] = ('Native note/chart collision screening only. Actual before/after image observation, '
        'legibility, clipping, layout and semantic correspondence require independent images and host trace review.')
    (logs / 'evaluation.json').write_text(json.dumps(report, indent=2) + '\n')
    (logs / 'reward.txt').write_text(str(report['reward']) + '\n')
    print(json.dumps({'reward': report['reward'], 'visual_checks': checks}))


if __name__ == '__main__':
    main()
