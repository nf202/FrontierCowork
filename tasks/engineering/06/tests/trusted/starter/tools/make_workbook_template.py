#!/usr/bin/env python3
"""Create the editable feeder reconciliation ODS starter.

The workbook is deliberately a blank reconciliation surface with section and
load columns, never a reference answer. It is generated only from the public
starter identifiers.
"""
from __future__ import annotations

import html
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "workbook_template.ods"


def cell(value: object = "") -> str:
    text = html.escape(str(value))
    return f'<table:table-cell office:value-type="string"><text:p>{text}</text:p></table:table-cell>'


def table(name: str, rows: list[list[object]]) -> str:
    body = []
    for row in rows:
        body.append("<table:table-row>" + "".join(cell(v) for v in row) + "</table:table-row>")
    return f'<table:table table:name="{html.escape(name)}">' + "".join(body) + "</table:table>"


def content() -> str:
    instructions = [
        ["Task", "07 feeder restoration and building-load reliability"],
        ["Rule", "Use XML/SVG/CSV and native EnergyPlus outputs; do not type terminal totals"],
        ["Late event", "PB-07-2 is released only after baseline reliability plus native load run"],
        ["Protected", "hospital_min_kw, water_min_kw, power_cap_kw and tie_state from protected_baseline.csv"],
    ]
    sections = [["section", "transformer_id", "transformer_kva", "customer_ids", "baseline_repair_h",
                 "restoration_repair_h", "device_lambda_per_year", "relay_limit_kw", "protected_kw",
                 "telemetry_valid_rows", "telemetry_dropout_rows", "energized", "graph_sha256", "bulletin_id"]]
    sections += [[s, "", "", "", "", "", "", "", "", "", "", "", "", ""] for s in ("S1", "S2", "S3", "S4", "S5", "S6")]
    loads = [["minute", "raw_kw", "shed_kw", "delivered_kw", "tariff_usd_kwh", "cost_usd", "tie_closed", "source_manifest_sha256"]]
    evidence = [["source", "role", "sha256", "used_by", "notes"],
                ["feeder.xml", "CIM/as-built object model", "", "reliability", "count PowerTransformer objects"],
                ["topology.svg", "as-built connectivity", "", "graph hash", "dashed SW_TIE is normally open"],
                ["relay_limits.csv", "relay limits and protected kW", "", "reliability/reconciliation", "must be consumed"],
                ["sensor_stream.csv", "SCADA quality evidence", "", "telemetry rows", "dropout rows are excluded"],
                ["load_profile.csv + tariff.csv", "building replay inputs", "", "load trace", "24 intervals"],
                ["load.idf + weather.epw", "native EnergyPlus", "", "native receipt", "see NOTICE file"],
                ["protection_bulletin.json", "late authority event", "", "restoration suffix", "released after baseline"],
                ]
    ns = {
        "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
        "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
        "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
        "fo": "urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0",
    }
    # Keep the XML compact and compatible with LibreOffice/ODF readers.
    return ('<?xml version="1.0" encoding="UTF-8"?>'
            '<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
            'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
            'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
            'xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" office:version="1.2">'
            '<office:body><office:spreadsheet>' + table("Instructions", instructions) +
            table("Section_Reconciliation", sections) + table("Load_Replay", loads) +
            table("Evidence", evidence) + '</office:spreadsheet></office:body></office:document-content>')


def main() -> None:
    manifest = ('<?xml version="1.0" encoding="UTF-8"?>'
                '<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.2">'
                '<manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.spreadsheet"/>'
                '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
                '<manifest:file-entry manifest:full-path="styles.xml" manifest:media-type="text/xml"/>'
                '<manifest:file-entry manifest:full-path="settings.xml" manifest:media-type="text/xml"/>'
                '</manifest:manifest>')
    styles = ('<?xml version="1.0" encoding="UTF-8"?>'
              '<office:document-styles xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" office:version="1.2"><office:styles/></office:document-styles>')
    settings = ('<?xml version="1.0" encoding="UTF-8"?>'
                '<office:document-settings xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" office:version="1.2"><office:settings/></office:document-settings>')
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w") as z:
        z.writestr("mimetype", "application/vnd.oasis.opendocument.spreadsheet", compress_type=zipfile.ZIP_STORED)
        z.writestr("content.xml", content())
        z.writestr("styles.xml", styles)
        z.writestr("settings.xml", settings)
        z.writestr("META-INF/manifest.xml", manifest)
    print(f"wrote {OUT} sheets=4")


if __name__ == "__main__":
    main()
