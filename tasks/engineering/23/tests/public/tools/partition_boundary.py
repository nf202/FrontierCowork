#!/usr/bin/env python3
"""Generate a complete conjunction of strict state-boundary SAT partitions.

This is a preservation-obligation generator, not a protocol grader. Its input must first pass the
unchanged state/init validator. No signal inside a combinational cone is cut.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path

SEP = ".__task26_state_"
CHUNK_BITS = 32
SAT_SECONDS = 20
PREFIX = "task26_partition_"
SUCCESS = "SAT proof finished - no model found: SUCCESS!"


def require(value, message):
    if not value:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def sha(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def inventory(after, checked):
    require(set(after["modules"]) == {"gold", "gate"}, "unexpected after modules")
    require(set(checked["modules"]) == {"preservation"}, "unexpected miter modules")
    gold = after["modules"]["gold"]["ports"]
    gate = after["modules"]["gate"]["ports"]
    shape = lambda ports: {n: (p["direction"], len(p["bits"])) for n, p in ports.items()}
    require(shape(gold) == shape(gate), "after interfaces differ")
    expected = {"trigger": ("output", 1), "nextstate_has_undef": ("output", 1)}
    obligations, inputs = [], {}
    for name, port in sorted(gold.items()):
        require(port["direction"] in ("input", "output") and port["bits"], "invalid port")
        if port["direction"] == "input":
            expected["in_" + name] = ("input", len(port["bits"]))
            inputs["in_" + name] = checked["modules"]["preservation"]["ports"]["in_" + name]
            continue
        if SEP in name:
            role = name.rsplit(SEP, 1)[1]
            require(role in ("d", "c"), "unexpected state output role")
            kind = "next_state" if role == "d" else "clock"
        else:
            kind = "observable"
        for side in ("gold_", "gate_"):
            expected[side + name] = ("output", len(port["bits"]))
        for bit in range(len(port["bits"])):
            obligations.append(["equality", name, bit])
            if kind == "next_state":
                obligations.append(["definedness", name, bit])
    require(shape(checked["modules"]["preservation"]["ports"]) == expected,
            "checked miter omitted or added ports")
    require(inputs and obligations, "empty proof")
    return sorted(obligations), copy.deepcopy(inputs)


def make_manifest(after, checked):
    obligations, inputs = inventory(after, checked)
    outputs = []
    for name, port in after["modules"]["gold"]["ports"].items():
        if port["direction"] != "output":
            continue
        kind = "observable" if SEP not in name else ("next_state" if name.endswith(SEP + "d") else "clock")
        outputs.append((kind, name, len(port["bits"])))
    # Fixed architecture-neutral order: observables, then largest next-state
    # words (to expose difficult cones early), then clocks. No jobs are skipped.
    rank = {"observable": 0, "next_state": 1, "clock": 2}
    outputs.sort(key=lambda item: (rank[item[0]], -item[2], item[1]))
    parts = []
    for kind, name, width in outputs:
        for start in range(0, width, CHUNK_BITS):
            indices = list(range(start, min(start + CHUNK_BITS, width)))
            keys = [["equality", name, bit] for bit in indices]
            if kind == "next_state":
                keys += [["definedness", name, bit] for bit in indices]
            parts.append({"id": PREFIX + f"{len(parts):04d}", "kind": kind,
                          "port": name, "bits": indices, "obligations": sorted(keys)})
    result = {"schema": 1, "chunk_bits": CHUNK_BITS, "sat_seconds": SAT_SECONDS,
              "input_domain": inputs, "input_domain_sha256": sha(inputs),
              "checked_miter_sha256": sha(checked), "after_sha256": sha(after),
              "expected_obligations": obligations, "parts": parts,
              "counts": {"parts": len(parts), "input_ports": len(inputs),
                         "input_bits": sum(len(p["bits"]) for p in inputs.values()),
                         "equality": sum(k[0] == "equality" for k in obligations),
                         "definedness": sum(k[0] == "definedness" for k in obligations)}}
    validate_manifest(result, after, checked)
    return result


def validate_manifest(manifest, after, checked):
    expected, inputs = inventory(after, checked)
    require(manifest["input_domain"] == inputs and manifest["input_domain_sha256"] == sha(inputs),
            "input domain changed")
    require(manifest["checked_miter_sha256"] == sha(checked) and manifest["after_sha256"] == sha(after),
            "manifest provenance mismatch")
    require(manifest["expected_obligations"] == expected, "expected manifest incomplete")
    covered, names = [], []
    for part in manifest["parts"]:
        require(re.fullmatch(PREFIX + r"[0-9]{4}", part["id"]), "invalid partition id")
        require(0 < len(part["bits"]) <= CHUNK_BITS, "invalid chunk width")
        require(part["bits"] == list(range(part["bits"][0], part["bits"][-1] + 1)), "noncontiguous chunk")
        port = after["modules"]["gold"]["ports"][part["port"]]
        require(port["direction"] == "output" and part["bits"][-1] < len(port["bits"]), "bad target")
        kind = "observable" if SEP not in part["port"] else ("next_state" if part["port"].endswith(SEP + "d") else "clock")
        require(part["kind"] == kind, "incorrect role")
        keys = [["equality", part["port"], bit] for bit in part["bits"]]
        if kind == "next_state":
            keys += [["definedness", part["port"], bit] for bit in part["bits"]]
        require(part["obligations"] == sorted(keys), "incorrect chunk obligations")
        covered.extend(keys)
        names.append(part["id"])
    require(len(names) == len(set(names)), "duplicate partition")
    require(sorted(covered) == expected, "partition coverage incomplete or duplicated")
    require(manifest["counts"] == {"parts": len(names), "input_ports": len(inputs),
            "input_bits": sum(len(p["bits"]) for p in inputs.values()),
            "equality": sum(k[0] == "equality" for k in expected),
            "definedness": sum(k[0] == "definedness" for k in expected)}, "wrong manifest counts")


def build_partition_miter(checked, manifest):
    result = copy.deepcopy(checked)
    module = result["modules"]["preservation"]
    arrays = [p["bits"] for p in module["ports"].values()]
    arrays += [p["bits"] for p in module["netnames"].values()]
    arrays += [v for c in module["cells"].values() for v in c["connections"].values()]
    next_bit = max(b for bits in arrays for b in bits if type(b) is int) + 1
    old_ports = module["ports"]
    module["ports"] = copy.deepcopy(manifest["input_domain"])

    def cell(name, kind, a, b=None):
        nonlocal next_bit
        require(name not in module["cells"], "reserved cell collision")
        output = next_bit
        next_bit += 1
        parameters = {"A_SIGNED": "0", "A_WIDTH": format(len(a), "032b"), "Y_WIDTH": "1"}
        connections, directions = {"A": a, "Y": [output]}, {"A": "input", "Y": "output"}
        if b is not None:
            parameters.update(B_SIGNED="0", B_WIDTH=format(len(b), "032b"))
            connections["B"], directions["B"] = b, "input"
        module["cells"][name] = {"hide_name": 1, "type": kind, "parameters": parameters,
                                  "attributes": {}, "port_directions": directions, "connections": connections}
        return output

    for part in manifest["parts"]:
        name, port, indices = part["id"], part["port"], part["bits"]
        require(name not in module["netnames"] and name not in old_ports, "reserved port collision")
        gold = [old_ports["gold_" + port]["bits"][i] for i in indices]
        gate = [old_ports["gate_" + port]["bits"][i] for i in indices]
        predicate = cell("$" + name + "_eq", "$eqx", gold, gate)
        if part["kind"] == "next_state":
            reduced = cell("$" + name + "_xor", "$reduce_xor", gold)
            isx = cell("$" + name + "_isx", "$eqx", [reduced], ["x"])
            defined = cell("$" + name + "_defined", "$not", [isx])
            predicate = cell("$" + name + "_both", "$and", [predicate], [defined])
        module["ports"][name] = {"direction": "output", "bits": [predicate]}
        module["netnames"][name] = {"hide_name": 0, "bits": [predicate], "attributes": {}}
    require({n: p for n, p in module["ports"].items() if p["direction"] == "input"}
            == manifest["input_domain"], "partition input domain changed")
    return result


def batch_script(manifest):
    lines = ["read_json partition_miter.json", "hierarchy -top preservation", "rename -hide",
             "opt_expr -keepdc", "wreduce -keepdc", "opt_merge", "opt_clean -purge",
             "check -assert", "scc -expect 0", "design -save task26_full_partition_base"]
    ids = [p["id"] for p in manifest["parts"]]
    for name in ids:
        lines += ["design -load task26_full_partition_base", "log TASK26_BEGIN_" + name]
        others = ["w:" + p for p in ids if p != name]
        if others:
            lines.append("delete -output " + " ".join(others))
        lines += ["rename -hide", "opt_clean -purge"]
        # Width/cell slicing is trusted Yosys lowering, never an extra input or
        # hypothesis. keepdc forbids replacing explicit X behavior with a value.
        for _ in range(2):
            lines += ["splitcells", "opt_clean -purge", "wreduce -keepdc", "opt_expr -keepdc",
                      "opt_merge", "opt_clean -purge"]
        lines += ["check -assert", "scc -expect 0", "select -assert-count 1 o:*",
                  "select -assert-count 1 w:" + name,
                  "select -assert-count " + str(manifest["counts"]["input_ports"]) + " i:*",
                  "select -clear",
                  "write_json active_partition_cone.json",
                  "tee -q -o parts/" + name + ".stat.log stat",
                  "tee -q -o parts/" + name + ".sat.log sat -enable_undef -set-def-inputs -verify "
                  "-prove " + name + " 1 -timeout " + str(SAT_SECONDS) + " -show-inputs -show " + name +
                  " -dump_json parts/" + name + ".counterexample.json",
                  "log TASK26_PASS_" + name]
    lines.append("log TASK26_ALL_PARTITIONS_PASSED")
    return "\n".join(lines) + "\n"


def validate_receipts(manifest, receipts, process_completed):
    ids = [receipt["id"] for receipt in receipts]
    expected = {part["id"]: sha(part["obligations"]) for part in manifest["parts"]}
    require(len(ids) == len(set(ids)) and set(ids) == set(expected), "receipt coverage incomplete or duplicated")
    for receipt in receipts:
        require(receipt["obligations_sha256"] == expected[receipt["id"]], "receipt obligation mismatch")
        require(type(receipt["proved"]) is bool, "invalid receipt status")
        if receipt["proved"]:
            require(isinstance(receipt["log_sha256"], str) and re.fullmatch(r"[0-9a-f]{64}", receipt["log_sha256"]),
                    "missing proof log binding")
    return process_completed and all(receipt["proved"] for receipt in receipts)


def collect_receipts(root, manifest, process_completed):
    receipts = []
    for part in manifest["parts"]:
        path = root / "parts" / (part["id"] + ".sat.log")
        content = path.read_text(errors="replace") if path.exists() else ""
        proved = content.count(SUCCESS) == 1 and "FAIL!" not in content and "ERROR:" not in content
        receipts.append({"id": part["id"], "proved": proved,
                         "obligations_sha256": sha(part["obligations"]),
                         "log_sha256": hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None})
    batch_path = root / "partition_batch.log"
    batch_lines = batch_path.read_text(errors="replace").splitlines() if batch_path.exists() else []
    markers_complete = batch_lines.count("TASK26_ALL_PARTITIONS_PASSED") == 1 and all(
        batch_lines.count("TASK26_PASS_" + part["id"]) == 1 for part in manifest["parts"])
    complete = validate_receipts(manifest, receipts, process_completed and markers_complete)
    return {"complete": complete, "proved_parts": sum(r["proved"] for r in receipts),
            "expected_parts": len(receipts), "batch_markers_complete": markers_complete, "receipts": receipts}


def generate(root: Path):
    after = json.loads((root / "boundary_after.json").read_text())
    checked = json.loads((root / "boundary_miter_checked.json").read_text())
    validation = json.loads((root / "boundary_validation.json").read_text())
    require(validation["status"] == "boundary_and_init_checked_not_yet_equivalence_proved", "missing boundary certificate")
    for name, digest in validation["files"].items():
        require(hashlib.sha256((root / name).read_bytes()).hexdigest() == digest, "stale boundary certificate")
    manifest = make_manifest(after, checked)
    manifest["boundary_certificate_sha256"] = hashlib.sha256((root / "boundary_validation.json").read_bytes()).hexdigest()
    model = build_partition_miter(checked, manifest)
    script = batch_script(manifest)
    manifest["partition_miter_sha256"] = hashlib.sha256(canonical(model).encode()).hexdigest()
    manifest["batch_script_sha256"] = hashlib.sha256(script.encode()).hexdigest()
    (root / "partition_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    (root / "partition_miter.json").write_text(canonical(model))
    (root / "partition_batch.ys").write_text(script)
    (root / "parts").mkdir(exist_ok=False)
    return manifest
