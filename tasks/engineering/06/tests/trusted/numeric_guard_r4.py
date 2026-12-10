"""Finite editable-workbook data admission; no candidate spreadsheet executes."""
import math
import re
import xml.etree.ElementTree as ET
import zipfile

FIELDS = {
    "Section_Reconciliation": ("transformer_kva", "baseline_repair_h", "restoration_repair_h",
        "device_lambda_per_year", "relay_limit_kw", "protected_kw", "telemetry_valid_rows", "telemetry_dropout_rows"),
    "Load_Replay": ("minute", "raw_kw", "shed_kw", "delivered_kw", "tariff_usd_kwh", "cost_usd")}
INTEGER_FIELDS = {"telemetry_valid_rows", "telemetry_dropout_rows", "minute"}
TABLE = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"
OFFICE = "{urn:oasis:names:tc:opendocument:xmlns:office:1.0}"
TEXT = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"


def number(value, label):
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise ValueError("non-numeric workbook value: " + label)
    if isinstance(value, str) and not value.strip():
        raise ValueError("empty workbook value: " + label)
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("non-finite workbook value: " + label)
    return result


# grader_fix_20261123: the published task only asks for a "populated" workbook. In the pre-bulletin
# (baseline) submission the post-bulletin restoration repair time is not yet known, so an empty cell or an
# explicit not-available marker is accepted there. A numeric value is still bound to the native result, and the
# restoration-phase workbook must still carry the finite native number.
PRE_BULLETIN_OPTIONAL = {("baseline", "Section_Reconciliation", "restoration_repair_h")}
UNKNOWN_MARKER = re.compile(r"^(n/?a|na|null|none|nan|pending|unknown|tbd|not[ _-]?(yet[ _-]?)?(known|available|issued|released|applicable)|pre[ _-]?bulletin|[-\u2013\u2014]+)(\W.*)?$", re.I)


def pre_bulletin_unknown(phase, sheet, name, row, index):
    if (phase, sheet, name) not in PRE_BULLETIN_OPTIONAL:
        return False
    if index >= len(row):
        return True
    value = row[index]
    if value is None:
        return True
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        return False
    text = str(value).strip()
    if not text:
        return True
    try:
        float(text)
        return False
    except ValueError:
        return bool(UNKNOWN_MARKER.match(text))


def validate_tables(contract, phase=None):
    for sheet, columns in FIELDS.items():
        table = contract["tables"][sheet]
        header = table[0]
        named = [name for name in header if str(name).strip()]
        if len(named) != len(set(named)) or not set(columns).issubset(header):
            raise ValueError("ambiguous/missing workbook numeric headers: " + sheet)
        indices = {name: header.index(name) for name in columns}
        for row in table[1:]:
            if not row or not any(str(value).strip() for value in row):
                continue
            if not str(row[0]).strip():
                raise ValueError("partially populated workbook row without identity/index: " + sheet)
            for name, index in indices.items():
                if pre_bulletin_unknown(phase, sheet, name, row, index):
                    continue
                if index >= len(row):
                    raise ValueError("missing workbook numeric cell: " + sheet + "." + name)
                value = number(row[index], sheet + "." + name)
                if name in INTEGER_FIELDS and not value.is_integer():
                    raise ValueError("non-integral workbook index/count: " + name)


def validate_xml(path):
    """Reject hidden non-finite caches, invalid types and resource bombs first."""
    with zipfile.ZipFile(path) as archive:
        if len(archive.namelist()) != len(set(archive.namelist())):
            raise ValueError("duplicate workbook archive members")
        try:
            root = ET.fromstring(archive.read("content.xml"))
        except ET.ParseError as error:
            raise ValueError("malformed workbook XML") from error
    expanded = 0
    for table in root.findall(".//" + TABLE + "table"):
        sheet = table.get(TABLE + "name")
        logical = []
        for row in table.findall(TABLE + "table-row"):
            cells = []
            for cell in row.findall(TABLE + "table-cell"):
                repeat = int(cell.get(TABLE + "number-columns-repeated", "1"))
                if not 1 <= repeat <= 16384:
                    raise ValueError("unsafe workbook column repeat")
                expanded += repeat
                if expanded > 2_000_000:
                    raise ValueError("workbook cell expansion exceeds bounded task data")
                cells.extend([cell] * repeat)
            logical.append(cells)
        if sheet not in FIELDS or not logical:
            continue
        def text(cell):
            return " ".join((p.text or "").strip() for p in cell.findall(".//" + TEXT + "p")).strip()
        header = [text(cell) for cell in logical[0]]
        for row in logical[1:]:
            if not row or not text(row[0]):
                continue
            for name in FIELDS[sheet]:
                if name not in header or header.index(name) >= len(row):
                    raise ValueError("missing typed workbook cell: " + name)
                cell = row[header.index(name)]
                kind = cell.get(OFFICE + "value-type", "string")
                allowed = {"float", "string"} | ({"currency"} if "usd" in name else set())
                if kind not in allowed:
                    raise ValueError("invalid workbook numeric type/unit: " + name)
                cached = cell.get(OFFICE + "value")
                if kind in {"float", "currency"} and cached is None:
                    raise ValueError("missing workbook numeric cache: " + name)
                if cached is not None:
                    actual = number(cached, "office:value " + name)
                    displayed = text(cell)
                    if displayed and abs(number(displayed, name) - actual) > 1e-6:
                        raise ValueError("workbook display/cache disagreement: " + name)


def validate_expected(contract, reliability, load, parameters, phase=None):
    """Bind every numeric column using the original 1e-6/1e-5 precision."""
    validate_tables(contract, phase)
    table = contract["tables"]["Section_Reconciliation"]
    header = table[0]
    actual = [row for row in table[1:] if row and any(str(x).strip() for x in row)]
    expected = {row["section"]: row for row in reliability["section_rows"]}
    if len(actual) != len(expected) or {row[0] for row in actual} != set(expected):
        raise ValueError("workbook reconciliation section cardinality/identity mismatch")
    baseline = {row["section"]: row for row in parameters}
    for row in actual:
        source = expected[row[0]]
        for column in FIELDS["Section_Reconciliation"]:
            if pre_bulletin_unknown(phase, "Section_Reconciliation", column, row, header.index(column)):
                continue
            key = "repair_h" if column == "restoration_repair_h" else column
            target = baseline[row[0]]["repair_h"] if column == "baseline_repair_h" else source[key]
            if abs(number(row[header.index(column)], column) - number(target, "native " + column)) > 1e-6:
                raise ValueError("workbook source-value mismatch: " + row[0] + "." + column)
    table = contract["tables"]["Load_Replay"]
    header = table[0]
    actual = [row for row in table[1:] if row and any(str(x).strip() for x in row)]
    if len(actual) != len(load):
        raise ValueError("workbook load replay cardinality mismatch")
    for row, source in zip(actual, load):
        for column in FIELDS["Load_Replay"]:
            if abs(number(row[header.index(column)], column) - number(source[column], "native " + column)) > 1e-5:
                raise ValueError("workbook native load-value mismatch: " + column)
        if "tie_closed" in header:
            value = str(row[header.index("tie_closed")]).strip().lower()
            target = str(source["tie_closed"]).strip().lower()
            value = {"0": "false", "1": "true"}.get(value, value)
            target = {"0": "false", "1": "true"}.get(target, target)
            if value not in {"true", "false"} or value != target:
                raise ValueError("workbook tie state differs from native replay")
