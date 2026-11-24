"""Bound a business table by its declared native Excel table, when present."""
import openpyxl
from openpyxl.utils.cell import range_boundaries


def declared_regions(path, sheet):
    book = openpyxl.load_workbook(path, data_only=False)
    try:
        return [range_boundaries(t.ref) for t in book[sheet].tables.values()]
    finally:
        book.close()


def bounded_rows(rows, heads, regions, normalize):
    matches = []
    for left, top, right, bottom in regions:
        header = [normalize(x) for x in rows[top - 1][left - 1:right]]
        if all(header.count(normalize(h)) == 1 for h in heads):
            matches.append((top, bottom))
    if len(matches) > 1:
        raise ValueError('multiple declared business tables for ' + str(heads))
    if matches:
        top, bottom = matches[0]
        return rows[top - 1:bottom]
    return rows
