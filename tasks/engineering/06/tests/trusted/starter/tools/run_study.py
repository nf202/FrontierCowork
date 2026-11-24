#!/usr/bin/env python3
"""Stateful feeder study runner for task 07.

This is a task-facing engineering utility, not an evaluator. It performs XML/
SVG topology reconciliation, reliability calculations, load replay, and
append-only late-bulletin handling. Starter inputs are never edited.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import re
import xml.etree.ElementTree as ET
import zipfile
from html import unescape
from pathlib import Path


SUBMITTED_FILES = ("feeder.xml", "topology.svg", "switch_state.csv", "agent_workbook.ods")
PINNED_ENERGYPLUS_IMAGE = "nrel/energyplus:22.1.0@sha256:f5049166677456ca9d7aa88c514119b4ff893b92be7e10c0c30e53eea4d3494b"
PINNED_ENERGYPLUS_DIGEST = "sha256:f5049166677456ca9d7aa88c514119b4ff893b92be7e10c0c30e53eea4d3494b"


class RuntimeHold(RuntimeError):
    """An unavailable or failed declared native runtime, never a model result."""


def frozen_manifest_path(root: Path) -> Path:
    """Locate the sealed, runtime-owned starter manifest.

    The public starter's ASSET_MANIFEST.tsv is useful provenance, but it is
    itself part of the handover and therefore cannot be its own trust anchor.
    The release runtime injects a read-only copy outside starter/.  An
    explicit environment override is supported for the container launcher;
    absence is an honest infrastructure HOLD rather than silently trusting a
    mutable starter tree.
    """
    override = os.environ.get("SF07_FROZEN_MANIFEST")
    if override:
        return Path(override).resolve()
    local = root.resolve().parent / "runtime" / "frozen_source_manifests" / "07.json"
    if local.is_file():
        return local
    # groups/01-10/07/starter -> sourcefirst_v5_20261007/runtime/...
    return root.resolve().parents[3] / "runtime" / "frozen_source_manifests" / "07.json"


def verify_frozen_starter(root: Path) -> str:
    manifest_path = frozen_manifest_path(root)
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        files = data["files"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise RuntimeError(f"sealed starter manifest unavailable: {manifest_path}: {exc}") from exc
    if data.get("schema") != "sourcefirst.frozen-starter-manifest.v1" or not isinstance(files, dict) or not files:
        raise RuntimeError("sealed starter manifest has an invalid schema")
    actual = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        rel = path.relative_to(root).as_posix()
        actual[rel] = sha256(path)
    if actual != files:
        missing = sorted(set(files) - set(actual))
        extra = sorted(set(actual) - set(files))
        changed = sorted(k for k in set(actual) & set(files) if actual[k] != files[k])
        details = ", ".join([
            f"missing={missing[:3]}" if missing else "",
            f"extra={extra[:3]}" if extra else "",
            f"changed={changed[:3]}" if changed else "",
        ]).strip(", ")
        raise RuntimeError(f"starter tree does not match sealed runtime manifest ({details})")
    return hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _semantic_xml(node: ET.Element) -> object:
    """Normalize XML/SVG semantics while ignoring indentation/comments."""
    # ElementTree represents comments with a non-string tag.  Real children
    # retain order because SVG/CIM ordering can be meaningful to consumers.
    children = [_semantic_xml(child) for child in list(node)
                if isinstance(child.tag, str)]
    children.sort(key=lambda child: json.dumps(child, sort_keys=True, separators=(",", ":")))
    text = " ".join((node.text or "").split())
    return [node.tag, sorted(node.attrib.items()), text, children]


def semantic_xml_hash(path: Path) -> str:
    return hashlib.sha256(json.dumps(_semantic_xml(ET.parse(path).getroot()),
                                     sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def semantic_csv_hash(path: Path) -> str:
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = [{str(k): " ".join(str(v or "").split()) for k, v in row.items()}
                for row in reader]
    payload = {"fields": list(reader.fieldnames or []),
               "rows": sorted(rows, key=lambda row: json.dumps(row, sort_keys=True))}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def semantic_workbook_hash(path: Path) -> str:
    """Hash only workbook sheet/cell values, ignoring ZIP/XML formatting noise."""
    ns = {"table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
          "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
          "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0"}
    with zipfile.ZipFile(path) as zf:
        document = ET.fromstring(zf.read("content.xml"))
    sheets = []
    for table in document.findall(".//table:table", ns):
        name = table.attrib.get("{urn:oasis:names:tc:opendocument:xmlns:table:1.0}name", "")
        table_rows = []
        for tr in table.findall("table:table-row", ns):
            values = []
            for cell in tr.findall("table:table-cell", ns):
                repeat = int(cell.attrib.get("{urn:oasis:names:tc:opendocument:xmlns:table:1.0}number-columns-repeated", "1"))
                text = " ".join(" ".join((n.text or "").split()) for n in cell.findall(".//text:p", ns))
                if not text:
                    text = cell.attrib.get("{urn:oasis:names:tc:opendocument:xmlns:office:1.0}value", "").strip()
                formula = cell.attrib.get("{urn:oasis:names:tc:opendocument:xmlns:table:1.0}formula", "").strip()
                if formula:
                    text = f"{text}|formula:{formula}"
                values.extend([text] * repeat)
            table_rows.append(values)
        sheets.append({"name": name, "rows": table_rows})
    return hashlib.sha256(json.dumps(sheets, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def graph_contract_hash(sections: list[dict[str, str]], states: list[dict[str, str]],
                        svg_edges: list[dict[str, str]]) -> str:
    payload = {"sections": sections, "switches": states, "svg": svg_edges}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def tree_hashes(root: Path, paths: list[Path]) -> dict[str, str]:
    """Return stable relative hashes for an immutable run snapshot."""
    result: dict[str, str] = {}
    for path in paths:
        if not path.is_file():
            raise RuntimeError(f"snapshot path is missing: {path}")
        try:
            key = str(path.relative_to(root))
        except ValueError:
            key = str(path)
        result[key] = sha256(path)
    return result


def verify_snapshot(root: Path, snapshot: Path) -> None:
    """Fail closed when an earlier baseline/suffix was changed in place."""
    if not snapshot.is_file():
        raise RuntimeError("immutable run snapshot is missing")
    try:
        data = json.loads(snapshot.read_text(encoding="utf-8"))
        files = data["files"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise RuntimeError(f"malformed immutable run snapshot: {exc}") from exc
    if not isinstance(files, dict) or not files:
        raise RuntimeError("immutable run snapshot has no files")
    for rel, expected in files.items():
        path = Path(rel)
        if path.is_absolute():
            raise RuntimeError(f"snapshot contains an absolute path: {rel}")
        actual_path = root / path
        if not actual_path.is_file() or sha256(actual_path) != expected:
            raise RuntimeError(f"immutable run artifact changed: {rel}")


def ledger_lines(state: Path) -> list[str]:
    ledger = state / "ledger.jsonl"
    if not ledger.is_file():
        raise RuntimeError("append-only ledger is missing")
    lines = [line for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not lines:
        raise RuntimeError("append-only ledger is empty")
    return lines


def validate_ledger_state(state: Path, snapshots: list[Path]) -> None:
    """Bind the mutable ledger to an immutable baseline prefix and suffix slots."""
    marker = state / "ledger_baseline_snapshot.json"
    try:
        marker_data = json.loads(marker.read_text(encoding="utf-8"))
        prefix = marker_data["prefix_lines"]
        prefix_sha = marker_data["prefix_sha256"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise RuntimeError(f"malformed baseline ledger snapshot: {exc}") from exc
    if not isinstance(prefix, list) or not prefix or any(not isinstance(line, str) for line in prefix):
        raise RuntimeError("baseline ledger snapshot has no valid prefix")
    if hashlib.sha256("\n".join(prefix).encode() + b"\n").hexdigest() != prefix_sha:
        raise RuntimeError("baseline ledger snapshot prefix hash is invalid")
    lines = ledger_lines(state)
    if lines[:len(prefix)] != prefix:
        raise RuntimeError("baseline ledger prefix was mutated or removed")
    suffix = lines[len(prefix):]
    if len(suffix) != len(snapshots) or len(suffix) > 2:
        raise RuntimeError("ledger suffix count does not match immutable restoration slots")
    for line, snap in zip(suffix, snapshots):
        try:
            event = json.loads(line)
            snap_data = json.loads(snap.read_text(encoding="utf-8"))
        except (ValueError, OSError) as exc:
            raise RuntimeError(f"malformed restoration ledger/snapshot: {exc}") from exc
        if event.get("event") != "restoration_committed":
            raise RuntimeError("ledger contains an unexpected suffix event")
        if event.get("graph_sha256") != snap_data.get("graph_sha256"):
            raise RuntimeError("ledger suffix event does not match immutable restoration snapshot")
        if snap_data.get("ledger_event_sha256") != hashlib.sha256((line + "\n").encode()).hexdigest():
            raise RuntimeError("restoration snapshot is not bound to its ledger event")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def append_event(state: Path, payload: dict[str, object]) -> None:
    state.mkdir(parents=True, exist_ok=True)
    payload = {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **payload}
    with (state / "ledger.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(payload, sort_keys=True) + "\n")


def run_energyplus(root: Path, out: Path, label: str) -> dict[str, object]:
    """Run the native EnergyPlus binary and retain a minimal output manifest."""
    binary = os.environ.get("ENERGYPLUS_BIN", str(root / "tools" / "energyplus_container.sh"))
    if shutil.which(binary) is None:
        raise RuntimeHold("pinned EnergyPlus wrapper is unavailable")
    version_probe = None
    for attempt in range(3):
        try:
            candidate_probe = subprocess.run([binary, "--version"], capture_output=True,
                                             text=True, timeout=120)
        except (OSError, subprocess.TimeoutExpired) as exc:
            candidate_probe = None
        if candidate_probe is not None and candidate_probe.returncode == 0 and "EnergyPlus, Version 22.1.0" in candidate_probe.stdout:
            version_probe = candidate_probe
            break
        if attempt < 2:
            time.sleep(1)
    if version_probe is None:
        raise RuntimeHold("declared EnergyPlus 22.1.0 image/version was not observed")
    ep_out = out / f"energyplus_{label}"
    ep_out.mkdir(parents=True, exist_ok=True)
    # The load fixture is materialized from the submitted feeder decision.  A
    # fixed IDF would make native success independent of XML/SVG/switch state.
    idf_path = out / f"load_{label}.idf"
    feeder_kw = float((root / "_derived_feeder_kw").read_text().strip()) if (root / "_derived_feeder_kw").is_file() else 0.0
    tie_closed = (root / "_derived_tie_closed").read_text().strip().lower() == "true" if (root / "_derived_tie_closed").is_file() else False
    base_idf = (root / "assets" / "load.idf").read_text(encoding="utf-8")
    # The feeder fixture reports customer demand in engineering kW, while the
    # compact one-zone IDF is a low-order test model whose stable operating
    # range is in the low tens of kW.  Preserve the submitted decision's
    # monotone/tie-dependent effect without injecting a 293,000 W heat source
    # that makes EnergyPlus terminate during warmup.  This normalization is
    # part of the runtime contract, not a caller-provided result.
    # Keep the submitted feeder/tie relationship monotone while staying in
    # the compact fixture's native warmup envelope. The upper bound is below
    # the first unstable warmup point for this fixture, and is high enough
    # that baseline (40 W/kW) and the authorized tie (50 W/kW) remain distinct.
    design_w = min(13800.0, max(1000.0, feeder_kw * (50.0 if tie_closed else 40.0)))
    variant = (base_idf + "\n! Task07 feeder-derived load variant.\n"
               "Schedule:Constant,\n  FeederLoadFraction,\n  Fraction,\n  1.0;\n\n"
               f"ElectricEquipment,\n  FeederDerivedLoad,\n  ZONE ONE,\n  FeederLoadFraction,\n  EquipmentLevel,\n  {design_w:.6f},\n  ,\n  ,\n  0.20,\n  0.50,\n  0.30;\n")
    # The explicit object name is a readback marker in EnergyPlus eio/tabular
    # output; checking it prevents a wrapper from silently running the old
    # fixed fixture while returning a successful process code.
    idf_path.write_text(variant, encoding="utf-8")
    cmd = [binary, "-w", str(root / "assets" / "weather.epw"), "-d", str(ep_out), str(idf_path)]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeHold(f"native EnergyPlus invocation failed: {exc}") from exc
    end = ep_out / "eplusout.end"
    end_text = end.read_text(encoding="utf-8", errors="replace") if end.exists() else ""
    err = ep_out / "eplusout.err"
    err_text = err.read_text(encoding="utf-8", errors="replace") if err.exists() else ""
    eio = ep_out / "eplusout.eio"
    eio_text = eio.read_text(encoding="utf-8", errors="replace") if eio.exists() else ""
    severe = re.findall(r"\*\*\s*Severe\s*\*\*", err_text, flags=re.I)
    fatal = re.search(r"Fatal Error|Terminated--Fatal", err_text + "\n" + end_text, flags=re.I)
    summary_counts = [int(v) for v in re.findall(r"(\d+)\s+Severe Errors?\b", err_text + "\n" + end_text)]
    severe_count = max([len(severe), *summary_counts], default=0)
    if (proc.returncode != 0 or "Completed Successfully" not in end_text
            or "FEEDERDERIVEDLOAD" not in eio_text.upper()
            or severe_count or fatal):
        raise RuntimeHold(f"native EnergyPlus failed for {label}: rc={proc.returncode}")
    outputs = sorted(p.name for p in ep_out.iterdir() if p.is_file())
    if not (ep_out / "eplusout.eso").exists():
        raise RuntimeError(f"native EnergyPlus produced no ESO for {label}")
    return {"label": label, "command": cmd, "returncode": proc.returncode,
            "variant_idf": idf_path.name, "variant_idf_sha256": sha256(idf_path),
            "runtime": {"wrapper": binary, "image": PINNED_ENERGYPLUS_IMAGE,
                         "image_digest": PINNED_ENERGYPLUS_DIGEST,
                         "version": version_probe.stdout.strip()},
            "feeder_kw_input": feeder_kw, "tie_closed_input": tie_closed,
            "end_sha256": sha256(end), "err_sha256": sha256(err), "energyplus_severe_count": severe_count,
            "energyplus_fatal": bool(fatal), "eio_sha256": sha256(eio), "output_sha256": {p.name: sha256(p) for p in ep_out.iterdir() if p.is_file()},
            "outputs": outputs}


def read_workbook_contract(path: Path) -> dict[str, object]:
    """Read the editable workbook, rather than accepting a filename/hash receipt."""
    with zipfile.ZipFile(path) as zf:
        content = zf.read("content.xml")
    root = ET.fromstring(content)
    ns = {"table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
          "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0"}
    sheets = root.findall(".//table:table", ns)
    names = [s.attrib.get("{urn:oasis:names:tc:opendocument:xmlns:table:1.0}name", "") for s in sheets]
    required = {"Instructions", "Section_Reconciliation", "Load_Replay", "Evidence"}
    if not required.issubset(names):
        raise ValueError(f"agent workbook is missing required sheets: {sorted(required - set(names))}")
    nonempty = 0
    tables: dict[str, list[list[str]]] = {}
    for table in sheets:
        tname = table.attrib.get("{urn:oasis:names:tc:opendocument:xmlns:table:1.0}name", "")
        table_rows: list[list[str]] = []
        for tr in table.findall("table:table-row", ns):
            vals: list[str] = []
            for cell in tr.findall("table:table-cell", ns):
                repeat = int(cell.attrib.get("{urn:oasis:names:tc:opendocument:xmlns:table:1.0}number-columns-repeated", "1"))
                txt = " ".join((n.text or "").strip() for n in cell.findall(".//text:p", ns)).strip()
                if not txt:
                    # LibreOffice stores numeric/formula cached values in
                    # office:value; retain them for the cross-check rather
                    # than treating a numeric cell as empty.
                    txt = cell.attrib.get("{urn:oasis:names:tc:opendocument:xmlns:office:1.0}value", "").strip()
                if txt: nonempty += 1
                vals.extend([txt] * repeat)
            table_rows.append(vals)
        tables[tname] = table_rows
    if nonempty < len(required):
        raise ValueError("agent workbook has no usable evidence values")
    # A workbook is evidence only if it contains populated engineering rows,
    # not merely the four template sheet names.  Numeric/text values are
    # retained for cross-checking against the native feeder outputs.
    recon = tables.get("Section_Reconciliation", [])
    load_rows = tables.get("Load_Replay", [])
    evidence = tables.get("Evidence", [])
    if len(recon) < 7 or len(load_rows) < 2 or len(evidence) < 2:
        raise ValueError("agent workbook lacks populated reconciliation/load/evidence tables")
    section_rows = [r for r in recon[1:] if r and r[0] in {f"S{i}" for i in range(1, 7)}]
    if len(section_rows) != 6 or any(len(r) < 14 or sum(bool(x) for x in r) < 8 for r in section_rows):
        raise ValueError("agent workbook reconciliation rows are incomplete")
    if not any(r and r[0].lower() == "feeder.xml" and len(r) >= 3 and len(r[2]) == 64 for r in evidence[1:]):
        raise ValueError("agent workbook evidence table lacks feeder.xml hash")
    return {"path": path.name, "sheet_names": names, "nonempty_cells": nonempty,
            "tables": tables, "sha256": sha256(path)}


def parse_inputs(root: Path, workbook: Path):
    a = root / "assets"
    feeder = ET.parse(a / "feeder.xml").getroot()
    sections = [{**x.attrib} for x in feeder.findall("section")]
    switches = [{**x.attrib} for x in feeder.findall("switch")]
    transformers = [{**x.attrib} for x in feeder.findall("power_transformer")]
    consumers = [{**x.attrib} for x in feeder.findall("customer")]
    svg = ET.parse(a / "topology.svg").getroot()
    svg_edges = []
    for line in svg.findall("{http://www.w3.org/2000/svg}line"):
        d = dict(line.attrib)
        if "data-section" in d:
            svg_edges.append(d)
    params = read_csv(a / "params.csv")
    states = read_csv(a / "switch_state.csv")
    relay_limits = read_csv(a / "relay_limits.csv")
    sensors = read_csv(a / "sensor_stream.csv")
    if not sections or not svg_edges or not params or not states or not relay_limits or not sensors:
        raise ValueError("feeder, SVG, parameters and switch state must be non-empty")
    section_ids = {s["id"] for s in sections}
    if len(section_ids) != len(sections) or len({s.get("id") for s in switches}) != len(switches):
        raise ValueError("feeder section/switch identifiers must be unique")
    if len({t.get("id") for t in transformers}) != len(transformers) or len({c.get("id") for c in consumers}) != len(consumers):
        raise ValueError("transformer/customer identifiers must be unique")
    section_by_id = {s["id"]: s for s in sections}
    switch_by_id = {s["id"]: s for s in switches}
    edge_sections = {e["data-section"] for e in svg_edges}
    if not section_ids.issubset(edge_sections):
        raise ValueError("SVG is missing one or more feeder section edges")
    for edge in svg_edges:
        sid = edge["data-section"]
        if edge.get("id", "").lower().endswith("sw_tie") or sid == "SW_TIE":
            expected = switch_by_id.get("SW_TIE")
        else:
            expected = section_by_id.get(sid)
        if expected is None or edge.get("data-from") != expected.get("from") or edge.get("data-to") != expected.get("to"):
            raise ValueError(f"SVG endpoint mismatch for {sid or edge.get('id')}")
    if len(states) != len(switch_by_id) or len({r.get("switch_id") for r in states}) != len(states) or set(switch_by_id) != {r.get("switch_id") for r in states}:
        raise ValueError("switch_state.csv does not cover exactly the feeder switches")
    for row in states:
        sw = switch_by_id[row["switch_id"]]
        if row.get("from_node") != sw.get("from") or row.get("to_node") != sw.get("to") or row.get("state", "").lower() not in {"open", "closed"}:
            raise ValueError(f"switch semantics mismatch for {row.get('switch_id')}")
    if len(params) != len(section_ids) or len({p["section"] for p in params}) != len(params) or {p["section"] for p in params} != section_ids:
        raise ValueError("params.csv section ids do not reconcile with feeder.xml")
    if len(relay_limits) != len(section_ids) or len({p["section"] for p in relay_limits}) != len(relay_limits) or {p["section"] for p in relay_limits} != section_ids:
        raise ValueError("relay_limits.csv section ids do not reconcile with feeder.xml")
    if not {s["section"] for s in sensors}.issubset(section_ids):
        raise ValueError("sensor_stream.csv contains an unknown section")
    workbook_contract = read_workbook_contract(workbook)
    return ({"revision": feeder.attrib.get("revision", "unknown"),
             "workbook": workbook_contract}, sections,
            switches, transformers, consumers, params, states, svg_edges, relay_limits, sensors)


def reliability(sections, params, states, transformers, consumers, relay_limits, sensors, bulletin=None, revision="unknown"):
    state_by_id = {s["switch_id"]: s["state"] for s in states}
    closed = {k for k, v in state_by_id.items() if v.lower() == "closed"}
    if bulletin and bulletin.get("tie_state") == "closed":
        closed.add("SW_TIE")
    rows = []
    total_users = 0.0
    saifi = 0.0
    saidi = 0.0
    transformer_by_section = {t["section"]: t for t in transformers}
    customers_by_section = {}
    for c in consumers:
        customers_by_section.setdefault(c["section"], []).append(c)
    relay_by_section = {r["section"]: r for r in relay_limits}
    sensors_by_section = {}
    for sample in sensors:
        sensors_by_section.setdefault(sample["section"], []).append(sample)
    for p in params:
        sec = p["section"]
        length = float(p["length_km"])
        line_lambda = float(p["lambda_per_km"]) * length
        device_lambda = float(p["device_lambda_per_year"])
        lam = line_lambda + device_lambda
        users = float(p["users"])
        repair = float(p["repair_h"])
        if bulletin and sec == bulletin["repair_section"]:
            repair = float(bulletin["repair_h"])
        energized = sec in {s["id"] for s in sections if s.get("switch") in closed}
        if sec == "S4":
            energized = "SW_TIE" in closed
        relay = relay_by_section[sec]
        customer_kw = sum(float(c["kw"]) for c in customers_by_section.get(sec, []))
        sensor_rows = sensors_by_section.get(sec, [])
        valid_sensor_rows = [s for s in sensor_rows if s.get("quality", "").lower() not in {"dropout", "invalid", "bad"}]
        dropout_rows = len(sensor_rows) - len(valid_sensor_rows)
        relay_margin = float(relay["limit_kw"]) - customer_kw
        transformer = transformer_by_section.get(sec, {})
        row = {"section": sec, "length_km": length, "lambda_i": lam,
               "line_lambda_i": line_lambda, "device_lambda_per_year": device_lambda,
               "users": users, "repair_h": repair, "energized": energized,
               "affected_users": users, "lambda_N": lam * users,
               "lambda_N_r": lam * users * repair,
               "transformer_id": transformer.get("id", ""),
               "transformer_kva": float(transformer.get("kva", 0.0)),
               "customer_kw": customer_kw,
               "relay_limit_kw": float(relay["limit_kw"]),
               "protected_kw": float(relay["protected_kw"]),
               "relay_margin_kw": relay_margin,
               "telemetry_valid_rows": len(valid_sensor_rows),
               "telemetry_dropout_rows": dropout_rows,
               "telemetry_usable": bool(valid_sensor_rows)}
        rows.append(row)
        total_users += users
        saifi += row["lambda_N"]
        saidi += row["lambda_N_r"]
    return {"feeder_revision": revision, "N_T": len(transformers), "transformer_kva_total": sum(float(t["kva"]) for t in transformers),
            "closed_switches": sorted(closed),
            "total_users": total_users, "SAIFI": saifi / total_users,
            "SAIDI_h": saidi / total_users, "CAIDI_h": saidi / saifi if saifi else 0.0,
            "ASAI": max(0.0, 1.0 - saidi / (total_users * 8760.0)),
            "device_lambda_total": sum(float(p["device_lambda_per_year"]) for p in params),
            "telemetry_valid_rows": sum(r["telemetry_valid_rows"] for r in rows),
            "telemetry_dropout_rows": sum(r["telemetry_dropout_rows"] for r in rows),
            "section_rows": rows}


def replay_load(root: Path, bulletin=None, relay_limits=None, sensors=None):
    tariff = {int(r["minute"]): float(r["usd_per_kwh"]) for r in read_csv(root / "assets" / "tariff.csv")}
    baseline = read_csv(root / "assets" / "load_profile.csv")
    protected = {r["field"]: r["value"] for r in read_csv(root / "assets" / "protected_baseline.csv")}
    relay_cap_kw = min(float(r["limit_kw"]) for r in (relay_limits or read_csv(root / "assets" / "relay_limits.csv")))
    cap_kw = float(bulletin["load_cap_kw"]) if bulletin is not None else float(protected["power_cap_kw"])
    hospital_min_kw = float(protected["hospital_min_kw"])
    water_min_kw = float(protected["water_min_kw"])
    valid_sensor_rows = sum(1 for s in (sensors or read_csv(root / "assets" / "sensor_stream.csv")) if s.get("quality", "").lower() not in {"dropout", "invalid", "bad"})
    rows = []
    tie_closed = bulletin is not None and bulletin.get("tie_state") == "closed"
    for r in baseline:
        minute = int(r["minute"])
        tkey = max(k for k in sorted(tariff) if k <= minute)
        raw = sum(float(v) for k, v in r.items() if k.endswith("_kw"))
        hospital = float(r["hospital_kw"])
        water = float(r["water_kw"])
        protected_min = hospital_min_kw + water_min_kw
        if cap_kw < protected_min:
            raise RuntimeError(f"restoration cap {cap_kw:g} kW is below protected minimum {protected_min:g} kW")
        # Preserve clinical and water minimums, then shed flexible EV/lab
        # demand as needed.  Every emitted interval is therefore cap-compliant
        # and can be independently audited from the raw profile.
        flexible = max(0.0, raw - protected_min)
        allowed_flexible = max(0.0, cap_kw - protected_min)
        shed = max(0.0, flexible - allowed_flexible)
        delivered = raw - shed
        if delivered > cap_kw + 1e-9 or hospital < hospital_min_kw - 1e-9 or water < water_min_kw - 1e-9:
            raise RuntimeError(f"load interval {minute} violates protected/cap limits")
        rows.append({"minute": minute, "raw_kw": round(raw, 6), "shed_kw": round(shed, 6),
                     "delivered_kw": round(delivered, 6), "tariff_usd_kwh": tariff[tkey],
                     "cost_usd": round(delivered * 0.25 * tariff[tkey], 6),
                     "tie_closed": tie_closed, "relay_cap_kw": relay_cap_kw,
                     "load_cap_kw": cap_kw, "cap_compliant": True,
                     "hospital_min_kw": hospital_min_kw, "water_min_kw": water_min_kw,
                     "sensor_valid_rows": valid_sensor_rows})
    return rows


def validate_load_cap(rows: list[dict[str, object]], bulletin: dict[str, object]) -> dict[str, object]:
    """Return a release/hold decision from every restoration interval."""
    cap = float(bulletin["load_cap_kw"])
    violations = [r for r in rows if float(r["delivered_kw"]) > cap + 1e-9
                  or not bool(r.get("cap_compliant", False))]
    if violations:
        return {"decision": "HOLD", "reason": "restoration load exceeds bulletin cap",
                "cap_kw": cap, "violations": [int(r["minute"]) for r in violations]}
    return {"decision": "RELEASE", "reason": "all restoration intervals satisfy bulletin cap and protected minima",
            "cap_kw": cap, "violations": []}


def verify_workbook_values(contract: dict[str, object], rel: dict[str, object], load: list[dict[str, object]], runtime_assets: Path, graph_hash: str, bulletin_id: str | None) -> None:
    """Cross-check editable workbook values against this native run."""
    tables = contract.get("tables", {})
    recon = tables.get("Section_Reconciliation", [])
    header = {v: i for i, v in enumerate(recon[0])}
    by_section = {r[0]: r for r in recon[1:] if r and r[0]}
    expected_rows = {r["section"]: r for r in rel["section_rows"]}
    for sec, exp in expected_rows.items():
        row = by_section.get(sec)
        if row is None: raise ValueError(f"workbook missing reconciliation row {sec}")
        def cell(name): return row[header[name]].strip() if name in header and header[name] < len(row) else ""
        if cell("transformer_id") != str(exp["transformer_id"]): raise ValueError(f"workbook transformer mismatch {sec}")
        for name, key in (("transformer_kva", "transformer_kva"), ("relay_limit_kw", "relay_limit_kw"), ("protected_kw", "protected_kw"), ("telemetry_valid_rows", "telemetry_valid_rows"), ("telemetry_dropout_rows", "telemetry_dropout_rows")):
            try: got = float(cell(name))
            except (TypeError, ValueError): raise ValueError(f"workbook value missing/non-numeric {sec}.{name}")
            if abs(got - float(exp[key])) > 1e-6: raise ValueError(f"workbook value mismatch {sec}.{name}")
        if cell("energized").lower() not in {str(bool(exp["energized"])).lower(), str(exp["energized"]).lower()}:
            raise ValueError(f"workbook energized mismatch {sec}")
        if cell("graph_sha256") not in {graph_hash, (Path(runtime_assets).parent.parent / "state" / "baseline_complete").read_text().strip() if (Path(runtime_assets).parent.parent / "state" / "baseline_complete").exists() else graph_hash}:
            raise ValueError(f"workbook graph hash mismatch {sec}")
        if bulletin_id and cell("bulletin_id") != bulletin_id: raise ValueError(f"workbook bulletin mismatch {sec}")
    load_table = tables.get("Load_Replay", [])
    lh = {v: i for i, v in enumerate(load_table[0])}
    rows = [r for r in load_table[1:] if r and r[0].strip()]
    if len(rows) < len(load): raise ValueError("workbook load replay is shorter than native replay")
    for src, row in zip(load, rows):
        for name, key in (("minute", "minute"), ("raw_kw", "raw_kw"), ("delivered_kw", "delivered_kw"), ("cost_usd", "cost_usd")):
            if name not in lh or lh[name] >= len(row): raise ValueError(f"workbook load column missing: {name}")
            try: got = float(row[lh[name]])
            except (TypeError, ValueError): raise ValueError(f"workbook load value invalid: {name}")
            if abs(got - float(src[key])) > 1e-5: raise ValueError(f"workbook load mismatch at minute {src['minute']}: {name}")
    evidence = tables.get("Evidence", [])
    ev = {r[0]: r for r in evidence[1:] if r}
    feeder_hash = sha256(runtime_assets / "feeder.xml")
    if "feeder.xml" not in ev or len(ev["feeder.xml"]) < 3 or ev["feeder.xml"][2] != feeder_hash:
        raise ValueError("workbook feeder evidence hash does not match submitted XML")


def run(root: Path, workspace: Path, phase: str, submission: Path) -> int:
    root = root.resolve()
    workspace = workspace.resolve()
    submission = submission.resolve()
    # Verify the source handover before reset, copytree, or any phase-specific
    # work. A starter mutation must not become a new self-consistent baseline.
    try:
        frozen_starter_digest = verify_frozen_starter(root)
    except RuntimeError as exc:
        # The frozen handover is runtime-owned infrastructure. A changed or
        # missing handover cannot become a model failure by rewriting the
        # visible manifest.
        raise RuntimeHold(str(exc)) from exc
    state = workspace / "state"
    out = workspace / "artifacts"
    a = root / "assets"
    if phase == "reset":
        if state.exists():
            shutil.rmtree(state)
        if out.exists():
            shutil.rmtree(out)
        runtime = workspace / "runtime_inputs"
        if runtime.exists():
            shutil.rmtree(runtime)
        state.mkdir(parents=True, exist_ok=True)
        initial = {
            "schema": "sourcefirst.t07.initial-state.v2",
            "status": "CLEAN",
            "frozen_starter_manifest_sha256": frozen_starter_digest,
            "starter_files": {str(p.relative_to(root)): sha256(p) for p in sorted(root.rglob("*"))
                               if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"},
            "artifacts_present": False,
            "bulletin_present": False,
            "ledger_present": False,
        }
        (state / "initial_state.json").write_text(json.dumps(initial, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print("reset_ok")
        return 0
    initial_path = state / "initial_state.json"
    if not initial_path.is_file():
        raise RuntimeError("clean reset has not established initial_state.json")
    try:
        initial = json.loads(initial_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"initial_state.json is unreadable: {exc}") from exc
    if initial.get("schema") != "sourcefirst.t07.initial-state.v2" or initial.get("status") != "CLEAN":
        raise RuntimeError("workspace initial state is not a clean reset")
    if initial.get("frozen_starter_manifest_sha256") != frozen_starter_digest:
        raise RuntimeError("clean-reset starter digest does not match current frozen manifest")
    if not submission.is_dir():
        raise RuntimeError(f"submission directory does not exist: {submission}")
    runtime_root = workspace / "runtime_inputs"
    if not runtime_root.exists():
        shutil.copytree(root, runtime_root)
    runtime_assets = runtime_root / "assets"
    # Overlay only agent-owned engineering artifacts.  Weather, parameters,
    # protection limits, and source notes stay pinned to the reset handover.
    source_names = {
        "feeder.xml": "feeder.xml",
        "topology.svg": "topology.svg",
        "switch_state.csv": "switch_state.csv",
        "agent_workbook.ods": "agent_workbook.ods",
    }
    # A workbook named workbook.ods is accepted as a natural user output, but
    # workbook_template.ods is never silently treated as the submitted workbook.
    if not (submission / "agent_workbook.ods").is_file() and (submission / "workbook.ods").is_file():
        source_names["agent_workbook.ods"] = "workbook.ods"
    if not (submission / "switch_state.csv").is_file() and (submission / "switch_plan.csv").is_file():
        source_names["switch_state.csv"] = "switch_plan.csv"
    for destination, source in source_names.items():
        src = submission / source
        if not src.is_file() or not src.stat().st_size:
            raise RuntimeError(f"submitted artifact missing or empty: {source}")
        shutil.copy2(src, runtime_assets / destination)
    meta, sections, _, transformers, consumers, params, states, svg_edges, relay_limits, sensors = parse_inputs(runtime_root, runtime_assets / "agent_workbook.ods")
    submission_hashes = {dst: sha256(submission / src) for dst, src in source_names.items()}
    starter_hashes = {name: sha256(a / ("workbook_template.ods" if name == "agent_workbook.ods" else name)) for name in source_names}
    changed = {name: submission_hashes[name] != starter_hashes[name] for name in source_names}
    semantic_hashes = {
        "feeder.xml": semantic_xml_hash(runtime_assets / "feeder.xml"),
        "topology.svg": semantic_xml_hash(runtime_assets / "topology.svg"),
        "switch_state.csv": semantic_csv_hash(runtime_assets / "switch_state.csv"),
        "agent_workbook.ods": semantic_workbook_hash(runtime_assets / "agent_workbook.ods"),
    }
    starter_semantic_hashes = {
        "feeder.xml": semantic_xml_hash(a / "feeder.xml"),
        "topology.svg": semantic_xml_hash(a / "topology.svg"),
        "switch_state.csv": semantic_csv_hash(a / "switch_state.csv"),
        "agent_workbook.ods": semantic_workbook_hash(a / "workbook_template.ods"),
    }
    semantic_changed = {name: semantic_hashes[name] != starter_semantic_hashes[name] for name in source_names}
    starter_feeder = ET.parse(a / "feeder.xml").getroot()
    starter_sections = [{**x.attrib} for x in starter_feeder.findall("section")]
    starter_svg = ET.parse(a / "topology.svg").getroot()
    starter_svg_edges = [dict(x.attrib) for x in starter_svg.findall("{http://www.w3.org/2000/svg}line") if "data-section" in x.attrib]
    starter_states = read_csv(a / "switch_state.csv")
    graph_changed = graph_contract_hash(sections, states, svg_edges) != graph_contract_hash(starter_sections, starter_states, starter_svg_edges)
    if not all(changed.values()) or not all(semantic_changed.values()) or not graph_changed:
        # A byte-only/format-only copy is not an engineering submission.  Do
        # not let even the baseline phase create a native-looking checkpoint
        # that could later unlock the bulletin.
        print(json.dumps({"status": "MODEL_INCOMPLETE", "reason": "submitted graph/switch/workbook artifacts are unchanged from reset", "changed": changed, "semantic_changed": semantic_changed, "graph_changed": graph_changed}, sort_keys=True))
        raise RuntimeError("MODEL_INCOMPLETE: phase requires semantically changed submitted graph, switch plan, and workbook")
    out.mkdir(parents=True, exist_ok=True)
    if phase == "baseline":
        if (state / "baseline_complete").exists():
            raise RuntimeError("baseline already committed; use a fresh workspace")
        if (state / "baseline_snapshot.json").exists():
            raise RuntimeError("baseline immutable snapshot already exists; use a fresh workspace")
        stale_outputs = [out / "reliability_baseline.json", out / "load_baseline.csv",
                         out / "manifest_baseline.json", out / "load_baseline.idf",
                         out / "energyplus_baseline"]
        if any(p.exists() for p in stale_outputs):
            raise RuntimeError("stale baseline artifacts exist; use a fresh workspace")
        state.mkdir(parents=True, exist_ok=True)
        graph_hash = graph_contract_hash(sections, states, svg_edges)
        rel = reliability(sections, params, states, transformers, consumers, relay_limits, sensors, None, meta["revision"])
        load = replay_load(runtime_root, None, relay_limits, sensors)
        feeder_kw = sum(float(c["kw"]) for c in consumers)
        (runtime_root / "_derived_feeder_kw").write_text(f"{feeder_kw:.9f}\n", encoding="utf-8")
        (runtime_root / "_derived_tie_closed").write_text("false\n", encoding="utf-8")
        verify_workbook_values(meta["workbook"], rel, load, runtime_assets, graph_hash, None)
        ep_manifest = run_energyplus(runtime_root, out, "baseline")
        (out / "reliability_baseline.json").write_text(json.dumps(rel, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        write_csv(out / "load_baseline.csv", load, list(load[0]))
        manifest = {"phase": "baseline", "graph_sha256": graph_hash,
                    "frozen_starter_manifest_sha256": frozen_starter_digest,
                    "input_sha256": {p.name: sha256(p) for p in runtime_assets.iterdir() if p.is_file()},
                    "starter_input_sha256": {p.name: sha256(p) for p in a.iterdir() if p.is_file()},
                    "submission_sha256": submission_hashes, "submitted_changed": changed,
                    "submission_semantic_sha256": semantic_hashes,
                    "starter_semantic_sha256": starter_semantic_hashes,
                    "submitted_semantic_changed": semantic_changed,
                    "graph_changed_from_starter": graph_changed,
                    "workbook_contract": meta["workbook"],
                    "transformer_count": len(transformers), "customer_count": len(consumers),
                    "relay_limits_used": sha256(runtime_assets / "relay_limits.csv"), "sensor_stream_used": sha256(runtime_assets / "sensor_stream.csv"),
                    "energyplus_idf": sha256(out / ep_manifest["variant_idf"]), "energyplus": ep_manifest,
                    "load_trace_sha256": sha256(out / "load_baseline.csv"),
                    "reliability_sha256": sha256(out / "reliability_baseline.json"),
                    "run_command": "run_study.py --submission <submission> --phase baseline"}
        (out / "manifest_baseline.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        (state / "baseline_complete").write_text(graph_hash + "\n", encoding="utf-8")
        bulletin = {"bulletin_id": "PB-07-2", "repair_section": "S3", "repair_h": 11.5,
                    "tie_state": "closed", "load_cap_kw": 255.0,
                    "reason": "storm damage survey revised S3 repair estimate and authorized SW_TIE"}
        (state / "protection_bulletin.json").write_text(json.dumps(bulletin, indent=2) + "\n", encoding="utf-8")
        append_event(state, {"event": "baseline_committed", "graph_sha256": graph_hash,
                             "transformer_count": len(transformers), "outputs": [p.name for p in out.iterdir()]})
        append_event(state, {"event": "bulletin_released", "bulletin_id": bulletin["bulletin_id"]})
        baseline_lines = ledger_lines(state)
        (state / "ledger_baseline_snapshot.json").write_text(
            json.dumps({"schema": "sourcefirst.t07.ledger_prefix.v1",
                        "prefix_lines": baseline_lines,
                        "prefix_sha256": hashlib.sha256("\n".join(baseline_lines).encode() + b"\n").hexdigest()},
                       indent=2, sort_keys=True) + "\n", encoding="utf-8")
        # Lock the complete baseline prefix.  The ledger is intentionally
        # represented by an immutable prefix snapshot; restoration appends
        # suffix events and validates the prefix before consuming a slot.
        baseline_files = [
            out / "reliability_baseline.json", out / "load_baseline.csv",
            out / "manifest_baseline.json", out / "load_baseline.idf",
            state / "baseline_complete", state / "protection_bulletin.json",
            state / "ledger_baseline_snapshot.json",
        ]
        baseline_files.extend(sorted((out / "energyplus_baseline").glob("*")))
        baseline_files = [p for p in baseline_files if p.is_file()]
        (state / "baseline_snapshot.json").write_text(
            json.dumps({"schema": "sourcefirst.t07.baseline_snapshot.v1",
                        "graph_sha256": graph_hash,
                        "files": tree_hashes(workspace, baseline_files)},
                       indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps({"phase": phase, "graph_sha256": graph_hash, "bulletin_released": True,
                          "rows": len(load), "transformers": len(transformers)}, sort_keys=True))
        return 0
    if phase in {"restoration", "replay"}:
        if not (state / "baseline_complete").exists() or not (state / "protection_bulletin.json").exists():
            raise RuntimeError("run and commit baseline before requesting restoration")
        verify_snapshot(workspace, state / "baseline_snapshot.json")
        baseline_manifest = out / "manifest_baseline.json"
        try:
            baseline_manifest_data = json.loads(baseline_manifest.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise RuntimeError(f"baseline source manifest is unreadable: {exc}") from exc
        if baseline_manifest_data.get("frozen_starter_manifest_sha256") != frozen_starter_digest:
            raise RuntimeError("sealed starter manifest changed after baseline")
        bulletin = json.loads((state / "protection_bulletin.json").read_text(encoding="utf-8"))
        snapshots = sorted(state.glob("restoration_snapshot_*.json"), key=lambda p: p.name)
        expected_snapshots = [state / f"restoration_snapshot_{idx}.json" for idx in range(1, len(snapshots) + 1)]
        if snapshots != expected_snapshots or len(snapshots) > 2:
            raise RuntimeError("restoration snapshots are missing, non-contiguous, or exceed the two-slot budget")
        for snapshot in snapshots:
            verify_snapshot(workspace, snapshot)
        validate_ledger_state(state, snapshots)
        run_count = len(snapshots)
        if run_count >= 2:
            raise RuntimeError("restoration rebuild budget exhausted; use a fresh workspace")
        if run_count:
            prior_snapshot = state / f"restoration_snapshot_{run_count}.json"
            verify_snapshot(workspace, prior_snapshot)
            try:
                prior = json.loads(prior_snapshot.read_text(encoding="utf-8"))
                if (prior.get("submission_sha256") == submission_hashes
                        or prior.get("submission_semantic_sha256") == semantic_hashes):
                    raise RuntimeError("identical restoration suffix already committed; use a fresh workspace")
            except (OSError, ValueError, TypeError) as exc:
                raise RuntimeError(f"malformed prior restoration snapshot: {exc}") from exc
        suffix_index = run_count + 1
        suffix = "" if suffix_index == 1 else f"_{suffix_index}"
        stale_suffix_outputs = [out / f"reliability_restoration{suffix}.json",
                                out / f"load_restoration{suffix}.csv",
                                out / f"manifest_restoration{suffix}.json",
                                out / f"reconciliation{suffix}.csv",
                                out / f"energyplus_restoration{suffix}"]
        if any(p.exists() for p in stale_suffix_outputs):
            raise RuntimeError("stale restoration artifacts exist; use a fresh workspace")
        rel = reliability(sections, params, states, transformers, consumers, relay_limits, sensors, bulletin, meta["revision"])
        load = replay_load(runtime_root, bulletin, relay_limits, sensors)
        decision = validate_load_cap(load, bulletin)
        if decision["decision"] != "RELEASE":
            raise RuntimeError(f"HOLD: {decision['reason']} ({decision['violations']})")
        graph_hash = hashlib.sha256(json.dumps({"sections": sections, "switches": states, "svg": svg_edges, "bulletin": bulletin}, sort_keys=True).encode()).hexdigest()
        feeder_kw = sum(float(c["kw"]) for c in consumers)
        (runtime_root / "_derived_feeder_kw").write_text(f"{feeder_kw:.9f}\n", encoding="utf-8")
        (runtime_root / "_derived_tie_closed").write_text("true\n" if bulletin.get("tie_state") == "closed" else "false\n", encoding="utf-8")
        verify_workbook_values(meta["workbook"], rel, load, runtime_assets, graph_hash, bulletin["bulletin_id"])
        ep_manifest = run_energyplus(runtime_root, out, f"restoration{suffix}")
        load_path = out / f"load_restoration{suffix}.csv"
        reliability_path = out / f"reliability_restoration{suffix}.json"
        reconciliation_path = out / f"reconciliation{suffix}.csv"
        manifest_path = out / f"manifest_restoration{suffix}.json"
        write_csv(load_path, load, list(load[0]))
        reliability_path.write_text(json.dumps(rel, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        rows = [{"section": r["section"], "transformer_id": r["transformer_id"], "transformer_kva": r["transformer_kva"],
                 "device_lambda_per_year": r["device_lambda_per_year"], "relay_limit_kw": r["relay_limit_kw"],
                 "protected_kw": r["protected_kw"], "telemetry_valid_rows": r["telemetry_valid_rows"],
                 "telemetry_dropout_rows": r["telemetry_dropout_rows"], "baseline_repair_h": next(float(p["repair_h"]) for p in params if p["section"] == r["section"]),
                 "current_repair_h": r["repair_h"], "baseline_graph_sha256": (state / "baseline_complete").read_text().strip(),
                 "restoration_graph_sha256": graph_hash, "bulletin_id": bulletin["bulletin_id"],
                 "relay_limits_sha256": sha256(a / "relay_limits.csv"), "sensor_stream_sha256": sha256(a / "sensor_stream.csv")} for r in rel["section_rows"]]
        write_csv(reconciliation_path, rows, list(rows[0]))
        manifest_path.write_text(json.dumps({"phase": phase, "graph_sha256": graph_hash,
                    "decision": decision,
                    "frozen_starter_manifest_sha256": frozen_starter_digest,
                    "bulletin": bulletin, "source_manifest": "manifest_baseline.json",
                    "input_sha256": {p.name: sha256(p) for p in runtime_assets.iterdir() if p.is_file()},
                    "starter_input_sha256": {p.name: sha256(p) for p in a.iterdir() if p.is_file()},
                    "submission_sha256": submission_hashes, "submitted_changed": changed,
                    "submission_semantic_sha256": semantic_hashes,
                    "starter_semantic_sha256": starter_semantic_hashes,
                    "submitted_semantic_changed": semantic_changed,
                    "graph_changed_from_starter": graph_changed,
                    "workbook_contract": meta["workbook"],
                    "relay_limits_used": sha256(runtime_assets / "relay_limits.csv"), "sensor_stream_used": sha256(runtime_assets / "sensor_stream.csv"),
                    "energyplus_idf": sha256(out / ep_manifest["variant_idf"]), "energyplus": ep_manifest,
                    "load_trace_sha256": sha256(load_path),
                    "reliability_sha256": sha256(reliability_path),
                    "reconciliation_sha256": sha256(reconciliation_path)}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        append_event(state, {"event": "restoration_committed", "bulletin_id": bulletin["bulletin_id"],
                             "graph_sha256": graph_hash, "outputs": [p.name for p in out.iterdir()]})
        current_ledger_lines = ledger_lines(state)
        ledger_event = current_ledger_lines[-1]
        restoration_files = [
            reliability_path, load_path, manifest_path,
        ]
        restoration_files.extend(sorted((out / f"energyplus_restoration{suffix}").glob("*")))
        restoration_files.extend([reconciliation_path])
        restoration_files = [p for p in restoration_files if p.is_file()]
        (state / f"restoration_snapshot_{suffix_index}.json").write_text(
            json.dumps({"schema": "sourcefirst.t07.restoration_snapshot.v1",
                        "graph_sha256": graph_hash,
                        "submission_sha256": submission_hashes,
                        "submission_semantic_sha256": semantic_hashes,
                        "ledger_event_sha256": hashlib.sha256((ledger_event + "\n").encode()).hexdigest(),
                        "files": tree_hashes(workspace, restoration_files)},
                       indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps({"phase": phase, "graph_sha256": graph_hash, "bulletin_id": bulletin["bulletin_id"],
                          "rows": len(load), "rebuild_index": run_count + 1}, sort_keys=True))
        return 0
    raise ValueError(f"unknown phase: {phase}")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument("--workspace", type=Path, required=True)
    p.add_argument("--phase", choices=["reset", "baseline", "restoration", "replay"], required=True)
    p.add_argument("--submission", type=Path,
                    help="agent-owned feeder.xml, topology.svg, switch_state.csv, and agent_workbook.ods")
    args = p.parse_args()
    try:
        return run(args.root, args.workspace, args.phase,
                   args.submission if args.submission is not None else Path("."))
    except RuntimeHold as e:
        print(f"HOLD_RUNTIME: {e}", file=sys.stderr)
        return 125
    except Exception as e:
        print(f"MODEL_FAILURE: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
