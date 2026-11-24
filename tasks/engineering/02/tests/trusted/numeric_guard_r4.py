"""Finite physical-data admission for the unchanged depot scientific runtime."""
import csv
import math


def number(value, label):
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise ValueError("non-numeric physical value: " + label)
    if isinstance(value, str) and not value.strip():
        raise ValueError("empty physical value: " + label)
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("non-finite physical value: " + label)
    return result


def check_csv(path, columns, integers=(), nonnegative=()):
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError("missing/duplicate physical CSV columns: " + str(path))
        if not set(columns).issubset(reader.fieldnames):
            raise ValueError("missing physical CSV columns: " + str(path))
        data = list(reader)
    if not data:
        raise ValueError("empty physical CSV: " + str(path))
    for index, row in enumerate(data):
        for key in columns:
            value = number(row[key], str(path) + ":" + str(index) + "." + key)
            if key in integers and not value.is_integer():
                raise ValueError("non-integral physical index: " + key)
            if key in nonnegative and value < 0:
                raise ValueError("negative physical value: " + key)
    return data


def controller(path):
    return check_csv(path, ("epoch", "temperature_c", "hvac_kw", "charger_kw", "tariff_usd_per_kwh"),
                     integers=("epoch",), nonnegative=("epoch", "hvac_kw", "charger_kw", "tariff_usd_per_kwh"))


def install(module):
    """Wrap candidate-output boundaries, without altering the original solver."""
    old_policy, old_capacity = module.run_policy, module.validate_capacity_contract

    def run_policy(script, arrivals, tariff, feedback, bulletin, out):
        result = old_policy(script, arrivals, tariff, feedback, bulletin, out)
        controller(out)
        return result

    def validate_capacity_contract(sub, arrivals, aux_w, policy=None):
        number(aux_w, "auxiliary load W")
        check_csv(sub / "thermal/tariff.csv", ("minute", "usd_per_kwh", "feeder_cap_kw"),
                  integers=("minute",), nonnegative=("minute", "usd_per_kwh", "feeder_cap_kw"))
        check_csv(sub / "sumo/load_schedule.csv", ("load_kw",), nonnegative=("load_kw",))
        check_csv(arrivals, ("epoch", "minute", "charger_kw"), integers=("epoch", "minute"),
                  nonnegative=("epoch", "minute", "charger_kw"))
        if policy is not None:
            controller(policy)
        return old_capacity(sub, arrivals, aux_w, policy)

    module.run_policy, module.validate_capacity_contract = run_policy, validate_capacity_contract
