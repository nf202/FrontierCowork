#!/usr/bin/env python3
"""Group the unchanged full chunk manifest; no obligation is assumed or waived."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("ungrouped_boundary", Path(__file__).resolve().with_name("partition_boundary.py"))
base = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(base)
GROUP_BITS = 512


def group_manifest(manifest):
    result = copy.deepcopy(manifest)
    groups = []
    # Group adjacent complete output vectors of the same role, up to a fixed
    # width budget. A single wider vector remains intact in its own group.
    vectors = []
    for part in result["parts"]:
        if not vectors or vectors[-1][0] != part["port"]:
            vectors.append((part["port"], []))
        vectors[-1][1].append(part)
    for _, parts in vectors:
        kind = parts[0]["kind"]
        width = sum(len(p["bits"]) for p in parts)
        if not groups or groups[-1]["kind"] != kind or groups[-1]["equality_bits"] + width > GROUP_BITS:
            groups.append({"id": "task26_group_" + f"{len(groups):04d}", "kind": kind,
                           "members": [], "obligations": [], "equality_bits": 0})
        group = groups[-1]
        group["members"] += [p["id"] for p in parts]
        group["obligations"] += [o for p in parts for o in p["obligations"]]
        group["equality_bits"] += width
    for group in groups:
        group["obligations"].sort()
    result["groups"] = groups
    result["grouping"] = {"max_equality_bits": GROUP_BITS, "whole_vectors": True, "queries": len(groups)}
    validate_groups(result)
    return result


def validate_groups(manifest):
    require = base.require
    parts = {p["id"]: p for p in manifest["parts"]}
    require(len(parts) == len(manifest["parts"]), "duplicate base part")
    ids, members, obligations = [], [], []
    vector_owner = {}
    for group in manifest["groups"]:
        ids.append(group["id"])
        require(group["members"], "empty group")
        require(all(name in parts for name in group["members"]), "unknown group member")
        chunk_parts = [parts[name] for name in group["members"]]
        require(all(p["kind"] == group["kind"] for p in chunk_parts), "mixed group roles")
        expected = sorted(o for p in chunk_parts for o in p["obligations"])
        require(group["obligations"] == expected, "group obligation mismatch")
        require(group["equality_bits"] == sum(len(p["bits"]) for p in chunk_parts), "group width mismatch")
        for part in chunk_parts:
            require(vector_owner.setdefault(part["port"], group["id"]) == group["id"], "split output vector")
        members += group["members"]
        obligations += expected
    require(len(ids) == len(set(ids)), "duplicate group")
    require(sorted(members) == sorted(parts), "group coverage incomplete or duplicated")
    require(sorted(obligations) == manifest["expected_obligations"], "group obligation coverage incomplete")
    require(manifest["grouping"] == {"max_equality_bits": GROUP_BITS, "whole_vectors": True,
                                    "queries": len(ids)}, "group count mismatch")


def grouped_miter(checked, manifest):
    validate_groups(manifest)
    design = base.build_partition_miter(checked, manifest)
    module = design["modules"]["preservation"]
    old_ports = module["ports"]
    arrays = [p["bits"] for p in old_ports.values()] + [n["bits"] for n in module["netnames"].values()]
    arrays += [v for c in module["cells"].values() for v in c["connections"].values()]
    next_bit = max(b for bits in arrays for b in bits if type(b) is int) + 1
    module["ports"] = copy.deepcopy(manifest["input_domain"])
    for group in manifest["groups"]:
        name = group["id"]
        base.require(name not in module["netnames"] and name not in old_ports and "$" + name not in module["cells"],
                     "reserved group name collision")
        inputs = [old_ports[member]["bits"][0] for member in group["members"]]
        module["cells"]["$" + name] = {"hide_name": 1, "type": "$reduce_and", "attributes": {},
            "parameters": {"A_SIGNED": "0", "A_WIDTH": format(len(inputs), "032b"), "Y_WIDTH": "1"},
            "port_directions": {"A": "input", "Y": "output"}, "connections": {"A": inputs, "Y": [next_bit]}}
        module["ports"][name] = {"direction": "output", "bits": [next_bit]}
        module["netnames"][name] = {"hide_name": 0, "bits": [next_bit], "attributes": {}}
        next_bit += 1
    return design


def query_manifest(manifest):
    result = copy.deepcopy(manifest)
    result["parts"] = result["groups"]
    return result


def generate(root):
    after = json.loads((root / "boundary_after.json").read_text())
    checked = json.loads((root / "boundary_miter_checked.json").read_text())
    certificate_path = root / "boundary_validation.json"
    certificate = json.loads(certificate_path.read_text())
    base.require(certificate["status"] == "boundary_and_init_checked_not_yet_equivalence_proved", "missing certificate")
    for name, digest in certificate["files"].items():
        base.require(hashlib.sha256((root / name).read_bytes()).hexdigest() == digest, "stale certificate")
    manifest = group_manifest(base.make_manifest(after, checked))
    base.validate_manifest(manifest, after, checked)
    model = grouped_miter(checked, manifest)
    script = base.batch_script(query_manifest(manifest))
    manifest["boundary_certificate_sha256"] = hashlib.sha256(certificate_path.read_bytes()).hexdigest()
    manifest["partition_miter_sha256"] = hashlib.sha256(base.canonical(model).encode()).hexdigest()
    manifest["batch_script_sha256"] = hashlib.sha256(script.encode()).hexdigest()
    (root / "partition_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    (root / "partition_miter.json").write_text(base.canonical(model))
    (root / "partition_batch.ys").write_text(script)
    (root / "parts").mkdir(exist_ok=False)
    return manifest


def collect_receipts(root, manifest, process_completed):
    validate_groups(manifest)
    report = base.collect_receipts(root, query_manifest(manifest), process_completed)
    report["original_chunks"] = len(manifest["parts"])
    report["expected_obligations"] = len(manifest["expected_obligations"])
    report["group_membership_sha256"] = base.sha(manifest["groups"])
    return report


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    validator_spec = importlib.util.spec_from_file_location(
        "preservation_boundary_validator", Path(__file__).resolve().with_name("validate_state_boundary.py"))
    validator = importlib.util.module_from_spec(validator_spec)
    validator_spec.loader.exec_module(validator)
    try:
        validator.validate(args.directory)
        manifest = generate(args.directory)
    except (ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"status": "unsupported", "error": str(exc)}), flush=True)
        return 2
    print(json.dumps({"status": "validated", "counts": manifest["counts"],
                      "grouping": manifest["grouping"]}, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

