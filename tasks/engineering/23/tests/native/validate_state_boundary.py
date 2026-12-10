#!/usr/bin/env python3
"""Fail-closed structural/init gate for source-to-model preservation.

This does not prove combinational equivalence. A native strict SAT proof of the
prepared miter is still mandatory. The sole clock restriction is the public
single-positive-edge top-level clk contract, not an internal architecture rule.
"""
import argparse
import hashlib
import json
from pathlib import Path

SEP = ".__task26_state_"


def require(test, message):
    if not test:
        raise ValueError(message)


def state_bits(module):
    bits = set()
    for name, cell in module["cells"].items():
        kind = cell["type"]
        lowered = kind.lower()
        if "ff" in lowered or "latch" in lowered or lowered in ("$sr", "$_sr_") or lowered.startswith("$mem"):
            require(kind == "$dff", f"unsupported remaining state cell {name}:{kind}")
            q = cell["connections"]["Q"]
            require(all(type(bit) is int for bit in q), f"non-net Q at {name}")
            require(not bits.intersection(q), f"multiply driven state at {name}")
            bits.update(q)
    return bits


def validate_clock_contract(module, side):
    """Reject unsupported clocks before trusting expose to produce clock ports."""
    clock = module["ports"].get("clk", {})
    bits = clock.get("bits", [])
    require(clock.get("direction") == "input" and len(bits) == 1 and type(bits[0]) is int,
            f"unsupported clock contract in {side}: top clk must be one binary input")
    for name, cell in module["cells"].items():
        if cell["type"] != "$dff":
            continue  # state_bits separately rejects every other state type.
        require(cell["connections"].get("CLK") == bits,
                f"unsupported clock contract in {side}:{name}: derived or non-top clock")
        polarity = cell.get("parameters", {}).get("CLK_POLARITY")
        require(isinstance(polarity, str) and bool(polarity) and set(polarity) <= set("01")
                and int(polarity, 2) == 1,
                f"unsupported clock contract in {side}:{name}: not positive-edge clk")


def init_bits(module):
    result = {}
    for name, net in module["netnames"].items():
        value = net.get("attributes", {}).get("init")
        if value is None:
            continue
        require(isinstance(value, str) and len(value) <= len(net["bits"]), f"bad init width at {name}")
        value = value.rjust(len(net["bits"]), "x")
        require(set(value) <= set("01x"), f"bad init value at {name}")
        for bit, char in zip(net["bits"], reversed(value)):
            if type(bit) is not int:
                require(char == "x" or bit == char, f"init contradicts constant at {name}")
                continue
            require(bit not in result or result[bit] in (char, "x") or char == "x", f"conflicting init at {name}")
            if char != "x" or bit not in result:
                result[bit] = char
    return result


def add_definedness(design, state_ports):
    module = design["modules"]["preservation"]
    require(not state_bits(module), "state remains inside miter")
    arrays = [net["bits"] for net in module["netnames"].values()]
    arrays += [port["bits"] for port in module["ports"].values()]
    arrays += [bits for cell in module["cells"].values() for bits in cell["connections"].values()]
    all_bits = [b for bits in arrays for b in bits if type(b) is int]
    next_bit = max(all_bits) + 1
    flags = []
    for index, port in enumerate(state_ports):
        bits = module["ports"]["gold_" + port]["bits"]
        reduced, flag = next_bit, next_bit + 1
        next_bit += 2
        prefix = f"$task26_totality_{index}"
        require(prefix + "_xor" not in module["cells"] and prefix + "_isx" not in module["cells"], "diagnostic name collision")
        module["cells"][prefix + "_xor"] = {
            "hide_name": 1, "type": "$reduce_xor", "attributes": {},
            "parameters": {"A_SIGNED": "0", "A_WIDTH": format(len(bits), "032b"), "Y_WIDTH": "1"},
            "port_directions": {"A": "input", "Y": "output"},
            "connections": {"A": bits, "Y": [reduced]}}
        module["cells"][prefix + "_isx"] = {
            "hide_name": 1, "type": "$eqx", "attributes": {},
            "parameters": {"A_SIGNED": "0", "B_SIGNED": "0", "A_WIDTH": "1", "B_WIDTH": "1", "Y_WIDTH": "1"},
            "port_directions": {"A": "input", "B": "input", "Y": "output"},
            "connections": {"A": [reduced], "B": ["x"], "Y": [flag]}}
        flags.append(flag)
    require(flags, "empty next-state definedness proof")
    name = "nextstate_has_undef"
    require(name not in module["ports"] and name not in module["netnames"], "diagnostic port collision")
    require("$task26_totality_or" not in module["cells"], "diagnostic OR cell collision")
    module["cells"]["$task26_totality_or"] = {
        "hide_name": 1, "type": "$reduce_or", "attributes": {},
        "parameters": {"A_SIGNED": "0", "A_WIDTH": format(len(flags), "032b"), "Y_WIDTH": "1"},
        "port_directions": {"A": "input", "Y": "output"},
        "connections": {"A": flags, "Y": [next_bit]}}
    module["ports"][name] = {"direction": "output", "bits": [next_bit]}
    module["netnames"][name] = {"hide_name": 0, "bits": [next_bit], "attributes": {}}
    return design


def validate(root):
    before = json.loads((root / "boundary_before.json").read_text())["modules"]
    after = json.loads((root / "boundary_after.json").read_text())["modules"]
    require(set(before) == set(after) == {"gold", "gate"}, "unexpected module set")
    interfaces = []
    init_maps = []
    alias_partitions = []
    input_connections = []
    coverage = {}
    for side in ("gold", "gate"):
        pre, post = before[side], after[side]
        require(not state_bits(post), f"unexposed state remains in {side}")
        require(all(not cell["type"].startswith(("$mem", "$any", "$all")) for cell in post["cells"].values()),
                f"memory/nondeterministic state remains in {side}")
        require(all(name in post["ports"] and port["direction"] == post["ports"][name]["direction"]
                    and len(port["bits"]) == len(post["ports"][name]["bits"])
                    for name, port in pre["ports"].items()), f"original interface changed in {side}")
        state = state_bits(pre)
        validate_clock_contract(pre, side)
        require(all(cell["type"].startswith("$") for cell in post["cells"].values()), f"child module remains in {side}")
        initial = init_bits(pre)
        covered = set()
        mapping = {}
        aliases = {}
        for name, port in post["ports"].items():
            if name in pre["ports"]:
                continue
            require(SEP in name, f"unexpected added port {name}")
            origin, suffix = name.rsplit(SEP, 1)
            require(origin in pre["netnames"], f"missing origin for {name}")
            original_bits = pre["netnames"][origin]["bits"]
            require(set(original_bits) <= state, f"non-state origin for {name}")
            require(suffix in ("q", "d", "c"), f"unsupported exposed role {name}")
            require(port["direction"] == ("input" if suffix == "q" else "output"), f"bad direction {name}")
            require(len(port["bits"]) == (1 if suffix == "c" else len(original_bits)), f"bad exposed width {name}")
            require(origin + SEP + "q" in post["ports"], f"missing current-state obligation {origin}")
            if suffix == "q":
                require(len(port["bits"]) == len(original_bits), f"bad state width {name}")
                require(origin + SEP + "d" in post["ports"] and origin + SEP + "c" in post["ports"],
                        f"missing next-state/clock obligation {origin}")
                covered.update(original_bits)
                mapping[name] = "".join(initial.get(bit, "x") for bit in original_bits)
                for index, bit in enumerate(original_bits):
                    aliases.setdefault(bit, []).append((name, index))
        require(state and state == covered, f"incomplete state coverage in {side}: {len(covered)}/{len(state)}")
        actual_inputs = []
        for entries in aliases.values():
            driven = {post["netnames"][name.rsplit(SEP, 1)[0]]["bits"][index] for name, index in entries}
            require(len(driven) == 1, f"state alias connection changed in {side}")
            driver = next(iter(driven))
            representatives = tuple(sorted((name, index) for name, index in entries
                                           if post["ports"][name]["bits"][index] == driver))
            require(representatives, f"state is not driven by corresponding Q input in {side}")
            actual_inputs.append((tuple(sorted(entries)), representatives))
        coverage[side] = {"state_bits": len(state), "exposed_state_ports": len(mapping)}
        init_maps.append(mapping)
        alias_partitions.append(sorted(tuple(sorted(entries)) for entries in aliases.values()))
        input_connections.append(sorted(actual_inputs))
        interfaces.append({name: (port["direction"], len(port["bits"])) for name, port in post["ports"].items()})
    require(interfaces[0] == interfaces[1], "state/output interface differs")
    require(init_maps[0] == init_maps[1], "mapped initialization differs")
    require(alias_partitions[0] == alias_partitions[1], "state correspondence is not bijective")
    require(input_connections[0] == input_connections[1], "state inputs are not coupled to corresponding Q bits")
    miter = json.loads((root / "boundary_miter.json").read_text())
    require(set(miter["modules"]) == {"preservation"}, "unexpected miter hierarchy")
    original_ports = before["gold"]["ports"]
    require(any(p["direction"] == "input" for p in original_ports.values()) and
            any(p["direction"] == "output" for p in original_ports.values()) and
            all(p["direction"] in ("input", "output") for p in original_ports.values()), "bad original interface")
    require({name: (p["direction"], len(p["bits"])) for name, p in original_ports.items()}
            == {name: (p["direction"], len(p["bits"])) for name, p in before["gate"]["ports"].items()},
            "original gold/gate interface mismatch")
    expected_miter = {"trigger": ("output", 1)}
    for name, (direction, width) in interfaces[0].items():
        if direction == "input":
            expected_miter["in_" + name] = ("input", width)
        else:
            expected_miter["gold_" + name] = ("output", width)
            expected_miter["gate_" + name] = ("output", width)
    require({name: (p["direction"], len(p["bits"])) for name, p in miter["modules"]["preservation"]["ports"].items()}
            == expected_miter, "miter omitted or changed required input/output obligations")
    state_ports = sorted(name[:-1] + "d" for name in init_maps[0])
    miter = add_definedness(miter, state_ports)
    (root / "boundary_miter_checked.json").write_text(json.dumps(miter, separators=(",", ":")))
    report = {"status": "boundary_and_init_checked_not_yet_equivalence_proved", "coverage": coverage,
              "clock_contract": "all pre-exposure state is positive-edge generic $dff on the one-bit top input clk",
              "initialization": "same mapped 0/1/x constraints; x denotes corresponding arbitrary binary initial values",
              "next_state_definedness": "added mandatory predicate; still requires native SAT proof",
              "files": {name: hashlib.sha256((root / name).read_bytes()).hexdigest()
                        for name in ("boundary_before.json", "boundary_after.json", "boundary.il", "boundary_miter.json", "boundary_miter_checked.json")}}
    (root / "boundary_validation.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = validate(args.directory)
    except (ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"status": "unsupported", "error": str(exc)}))
        return 2
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

