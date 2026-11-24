"""Independent public-contract implementation for thermal release 40.

Written before reading builder-private reference or evaluator. Always rebuilds
in a new staging directory; normalized intervals, not output row positions,
are the aggregation interface. Standard library only.
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import tempfile

ZONES = ("Archive", "Preparation")
COLUMNS = ("start", "zone", "minutes", "cooling_j", "temperature_c")


def minute(text):
    hour, minute_part = map(int, text.split(":"))
    if not (0 <= hour <= 24 and 0 <= minute_part < 60 and (hour < 24 or minute_part == 0)):
        raise ValueError("invalid civil time")
    return hour * 60 + minute_part


def dates(case):
    first = dt.date.fromisoformat(case["start"])
    last = dt.date.fromisoformat(case["end"])
    return [first + dt.timedelta(days=n) for n in range((last-first).days+1)]


def opening(case, zone, day):
    exceptions = case.get("overrides", {}).get(day.isoformat(), {})
    if zone in exceptions:
        rule = exceptions[zone]
    else:
        rule = case["zones"][zone]
        if day.weekday() not in rule["weekdays"]:
            return None
    if rule is None:
        return None
    start, end = minute(rule["open"]), minute(rule["close"])
    if not 0 <= start < end <= 1440:
        raise ValueError("opening must be a nonempty period within one day")
    return start, end


def validate_case(case):
    if case["start"] != "2025-07-01" or case["end"] != "2025-07-14" or case["clock"] != "local_standard":
        raise ValueError("unsupported simulation window or clock")
    step = case["timestep_minutes"]
    if step not in (10, 15, 30) or set(case["zones"]) != set(ZONES):
        raise ValueError("unsupported timestep or zones")
    for day in dates(case):
        for zone in ZONES:
            period = opening(case, zone, day)
            if period:
                for policy in case["recipes"].values():
                    boundaries = (*period, period[0]-policy["precool_minutes"])
                    if policy["precool_minutes"] < 0 or policy["precool_minutes"] > 1440:
                        raise ValueError("unsupported precooling duration")
                    if period[0] < policy["precool_minutes"]:
                        raise ValueError("commission supports within-day precooling only")
                    if any(value % step for value in boundaries):
                        raise ValueError("calendar boundary must align with timestep")
    if not math.isfinite(case["cop_estimate"]) or case["cop_estimate"] <= 0:
        raise ValueError("COP must be positive")


def compact(name, kind, daily):
    values = ["Schedule:Compact", name, kind]
    for day, points in daily:
        values += ["Through: "+day.strftime("%m/%d"), "For: AllDays"]
        previous = 0
        for boundary, value in points:
            if boundary <= previous:
                continue
            values += [f"Until: {boundary//60:02d}:{boundary%60:02d}", str(value)]
            previous = boundary
    if daily[-1][0] != dt.date(2025, 12, 31):
        values += ["Through: 12/31", "For: AllDays", "Until: 24:00", str(daily[-1][1][-1][1])]
    return ",\n  ".join(values)+";\n"


def compile_project(project, mode="demand"):
    if mode not in ("demand", "installed"):
        raise ValueError("unknown native mode")
    factors = {"W": 1, "kW": 1000, "Btu/h": 0.2930710701722222}

    def power(record):
        value = float(record["value"])*factors[record["unit"]]
        if not math.isfinite(value) or value < 0:
            raise ValueError("invalid power or capacity")
        return value

    assets, owners, capacities = {}, {}, {}

    def assign(asset_id, zone):
        if zone not in ZONES or asset_id not in assets:
            raise ValueError("unknown zone or referenced asset")
        if asset_id in owners and owners[asset_id] != zone:
            raise ValueError("conflicting physical asset ownership")
        owners[asset_id] = zone

    if project["schema"] == 1:
        for zone, data in project["zones"].items():
            capacities[zone] = power({"value": data["cooling_capacity_w"], "unit": "W"})
            for asset in data["equipment"]:
                identity = asset["id"]
                if identity in assets and asset != assets[identity]:
                    raise ValueError("conflicting stable asset definition")
                assets[identity] = dict(asset)
                assign(identity, zone)
        links = project["adjacent_surfaces"]
    elif project["schema"] == 2:
        for identity, record in project["equipment_assets"].items():
            assets[identity] = {"id": identity, "watts": power(record["power"]), **{name: record[name] for name in ("latent_fraction", "radiant_fraction", "lost_fraction")}}
        for zone, terminal in project["terminals"].items():
            capacities[zone] = power(terminal["total_cooling_capacity"])
        spaces = project["spaces"]
        if isinstance(spaces, dict):
            spaces = spaces.values()
        for space in spaces:
            for identity in space["equipment_ids"]:
                assign(identity, space["zone"])
        for zone, inventory in project["zone_inventories"].items():
            for identity in inventory:
                assign(identity, zone)
        links = []
        for link in project["boundary_links"]:
            if link["kind"] != "interzone":
                raise ValueError("unknown thermal boundary link")
            links.append(link["surfaces"])
    else:
        raise ValueError("unsupported commissioning schema")
    if set(capacities) != set(ZONES):
        raise ValueError("terminal zone coverage mismatch")
    zones = {zone: {"equipment": [], "cooling_capacity_w": capacities[zone]} for zone in ZONES}
    for identity in sorted(owners):
        asset = assets[identity]
        fractions = [float(asset[name]) for name in ("latent_fraction", "radiant_fraction", "lost_fraction")]
        if any(not math.isfinite(value) or value < 0 for value in fractions) or sum(fractions) > 1 or not math.isfinite(float(asset["watts"])) or float(asset["watts"]) < 0:
            raise ValueError("invalid asset heat fractions/power")
        if not identity or any(token in identity for token in (",", ";", "!", "\n")):
            raise ValueError("invalid native asset identity")
        zones[owners[identity]]["equipment"].append(asset)
    peers = {}
    canonical_links = []
    for pair in links:
        if len(pair) != 2 or pair[0] == pair[1] or set(pair) != {"Archive_East", "Preparation_West"}:
            raise ValueError("invalid commissioned partition pair")
        for source, target in (pair, pair[::-1]):
            if source in peers and peers[source] != target:
                raise ValueError("conflicting thermal boundary")
            peers[source] = target
        normalized_pair = sorted(pair)
        if normalized_pair not in canonical_links:
            canonical_links.append(normalized_pair)
    if set(peers) != {"Archive_East", "Preparation_West"}:
        raise ValueError("missing commissioned partition")
    return {"zones": zones, "links": sorted(canonical_links)}


def build_model(case, recipe, root, mode="demand"):
    validate_case(case)
    source = (root/case["template"]).read_text()
    model = compile_project(json.loads((root/case["model"]).read_text()), mode)
    policy = case["recipes"][recipe]
    for zone in ZONES:
        terminal = model["zones"][zone]
        equipment = []
        for asset in terminal["equipment"]:
            values = ["ElectricEquipment", asset["id"], zone, zone+"_Occupied", "EquipmentLevel", asset["watts"], "", "", asset["latent_fraction"], asset["radiant_fraction"], asset["lost_fraction"]]
            equipment.append(", ".join(map(str, values))+";")
        source = source.replace("@@"+zone.upper()+"_EQUIPMENT@@", "\n".join(equipment))
        surface = zone+("_East" if zone == "Archive" else "_West")
        peer = next(pair[1-pair.index(surface)] for pair in model["links"] if surface in pair)
        source = source.replace("@@"+zone.upper()+"_LINK_KIND@@", "Surface").replace("@@"+zone.upper()+"_LINK_TARGET@@", peer)
        source = source.replace("@@"+zone.upper()+"_COOLING_LIMIT@@", "LimitCapacity" if mode == "installed" else "NoLimit").replace("@@"+zone.upper()+"_CAPACITY@@", str(terminal["cooling_capacity_w"]))
        occupancy, setpoints = [], []
        for day in dates(case):
            period = opening(case, zone, day)
            if period:
                start, end = period
                occupancy.append((day, [(start, 0), (end, 1), (1440, 0)]))
            else:
                occupancy.append((day, [(1440, 0)]))
            # Opening's conditioning window can begin on the preceding day.
            # Intersect today's and tomorrow's windows with this civil day.
            active = []
            for offset in (0, 1):
                next_period = opening(case, zone, day+dt.timedelta(days=offset))
                if next_period:
                    begin = max(0, offset*1440+next_period[0]-policy["precool_minutes"])
                    finish = min(1440, offset*1440+next_period[1])
                    if begin < finish:
                        active.append((begin, finish))
            boundaries = sorted({0, 1440, *(value for pair in active for value in pair)})
            points = []
            for begin, finish in zip(boundaries, boundaries[1:]):
                midpoint = (begin+finish)/2
                temperature = policy["occupied_c"] if any(a <= midpoint < b for a, b in active) else policy["setback_c"]
                if points and points[-1][1] == temperature:
                    points[-1] = (finish, temperature)
                else:
                    points.append((finish, temperature))
            setpoints.append((day, points))
        source = source.replace("@@"+zone.upper()+"_SCHEDULES@@", compact(zone+"_Occupied", "Fraction", occupancy)+compact(zone+"_Cooling", "Temperature", setpoints))
    return source.replace("@@STEPS@@", str(60//case["timestep_minutes"]))


def normalize(rows, first=None, last=None, timestep=None):
    """Validate coverage by room, then return a stable canonical ordering."""
    normalized = []
    seen = set()
    zone_ranges = {zone: [] for zone in ZONES}
    for row in rows:
        zone = row["zone"]
        if zone not in zone_ranges:
            raise ValueError("unknown zone")
        start = dt.datetime.fromisoformat(row["start"])
        if start.tzinfo is not None:
            raise ValueError("expected local-standard naive timestamp")
        duration, energy, temperature = (float(row[key]) for key in ("minutes", "cooling_j", "temperature_c"))
        if not all(math.isfinite(value) for value in (duration, energy, temperature)) or duration <= 0 or energy < 0:
            raise ValueError("nonfinite, negative cooling, or invalid interval")
        if timestep is not None and duration != timestep:
            raise ValueError("unexpected interval duration")
        end = start+dt.timedelta(minutes=duration)
        key = (start, zone)
        if key in seen:
            raise ValueError("duplicate interval")
        seen.add(key)
        zone_ranges[zone].append((start, end))
        normalized.append(dict(start=start.isoformat(), zone=zone, minutes=duration, cooling_j=energy, temperature_c=temperature))
    previous_ranges = None
    for zone in ZONES:
        periods = sorted(zone_ranges[zone])
        if not periods or any(a[1] != b[0] for a, b in zip(periods, periods[1:])):
            raise ValueError("missing, overlapping or discontinuous intervals")
        if first is not None and periods[0][0] != first or last is not None and periods[-1][1] != last:
            raise ValueError("incomplete commissioned window")
        if previous_ranges is not None and periods != previous_ranges:
            raise ValueError("room interval coverage is not aligned")
        previous_ranges = periods
    return sorted(normalized, key=lambda row: (row["start"], row["zone"]))


def read_legacy(path):
    result = []
    with open(path, newline="") as handle:
        for raw in csv.DictReader(handle):
            duration = float(raw["interval_minutes"])
            if not math.isfinite(duration) or duration <= 0:
                raise ValueError("invalid legacy duration")
            start = dt.datetime.fromisoformat(raw["ending_local"])-dt.timedelta(minutes=duration)
            result.append(dict(start=start.isoformat(), zone=raw["zone"], minutes=duration, cooling_j=float(raw["cooling_w"])*duration*60, temperature_c=float(raw["temperature_c"])))
    return normalize(result)


def read_sql(path, case):
    variables = {"energy": ("Zone Ideal Loads Zone Total Cooling Energy", "J", "Sum"), "rate": ("Zone Ideal Loads Zone Total Cooling Rate", "W", "Avg"), "temperature": ("Zone Mean Air Temperature", "C", "Avg")}
    result = []
    with sqlite3.connect("file:"+str(Path(path).resolve())+"?mode=ro", uri=True) as connection:
        connection.row_factory = sqlite3.Row
        dictionary = list(connection.execute("SELECT * FROM ReportDataDictionary"))
        environment_ids = [row[0] for row in connection.execute("SELECT EnvironmentPeriodIndex FROM EnvironmentPeriods WHERE EnvironmentType=3")]
        if len(environment_ids) != 1:
            raise ValueError("ambiguous weather environment")
        for zone in ZONES:
            ids = {}
            for field, (name, unit, kind) in variables.items():
                expected_key = zone.upper() if field == "temperature" else zone.upper()+" IDEAL LOADS AIR SYSTEM"
                found = [row for row in dictionary if row["Name"] == name and row["KeyValue"].upper() == expected_key and row["Units"] == unit and row["Type"] == kind and row["ReportingFrequency"] == "Zone Timestep" and not row["IsMeter"]]
                if len(found) != 1:
                    raise ValueError(f"missing/ambiguous native dictionary: {zone} {field}")
                ids[field] = found[0]["ReportDataDictionaryIndex"]
            series = {}
            for field, identity in ids.items():
                records = {}
                query = "SELECT t.*,r.Value FROM Time t JOIN ReportData r USING(TimeIndex) WHERE r.ReportDataDictionaryIndex=? AND t.EnvironmentPeriodIndex=? AND COALESCE(t.WarmupFlag,0)=0"
                for row in connection.execute(query, (identity, environment_ids[0])):
                    if row["TimeIndex"] in records:
                        raise ValueError("duplicate native variable/time record")
                    records[row["TimeIndex"]] = row
                series[field] = records
            if not (series["energy"].keys() == series["rate"].keys() == series["temperature"].keys()):
                raise ValueError("mismatched native variable coverage")
            for time_index, row in series["energy"].items():
                duration = float(row["Interval"])
                stamp = dt.datetime(2025, row["Month"], row["Day"])+dt.timedelta(hours=row["Hour"], minutes=row["Minute"])
                start = stamp-dt.timedelta(minutes=duration)
                energy, rate = float(row["Value"]), float(series["rate"][time_index]["Value"])
                if not math.isclose(energy, rate*duration*60, rel_tol=1e-6, abs_tol=1e-4):
                    raise ValueError("native energy/rate conservation failure")
                result.append(dict(start=start.isoformat(), zone=zone, minutes=duration, cooling_j=energy, temperature_c=float(series["temperature"][time_index]["Value"])))
    first = dt.datetime.fromisoformat(case["start"])
    last = dt.datetime.fromisoformat(case["end"])+dt.timedelta(days=1)
    return normalize(result, first, last, case["timestep_minutes"])


def summarize(rows, case):
    rows = normalize(rows)
    hour_energy, simultaneous = {}, {}
    joules, cost, discomfort = 0.0, 0.0, 0.0
    tariff = case["tariff"]
    for row in rows:
        start = dt.datetime.fromisoformat(row["start"])
        end = start+dt.timedelta(minutes=row["minutes"])
        rate = row["cooling_j"]/(row["minutes"]*60)
        joules += row["cooling_j"]
        simultaneous[row["start"]] = simultaneous.get(row["start"], 0)+rate/1000
        cursor = start
        while cursor < end:
            day = cursor.date()
            midnight = dt.datetime.combine(day, dt.time())
            period = opening(case, row["zone"], day)
            boundaries = [end, cursor.replace(minute=0, second=0, microsecond=0)+dt.timedelta(hours=1)]
            for value in (minute(tariff["peak_start"]), minute(tariff["peak_end"]), *(period or ())):
                boundary = midnight+dt.timedelta(minutes=value)
                if boundary > cursor:
                    boundaries.append(boundary)
            stop = min(boundaries)
            seconds = (stop-cursor).total_seconds()
            kwh = rate*seconds/3600000
            hour = cursor.replace(minute=0, second=0, microsecond=0).isoformat()
            hour_energy[hour] = hour_energy.get(hour, 0)+kwh
            clock = (cursor-midnight).total_seconds()/60
            peak = day.weekday() in tariff["peak_weekdays"] and minute(tariff["peak_start"]) <= clock < minute(tariff["peak_end"])
            cost += kwh/case["cop_estimate"]*tariff["peak_usd_per_kwh" if peak else "ordinary_usd_per_kwh"]
            if period and period[0] <= clock < period[1]:
                discomfort += max(0, case["comfort_c"][0]-row["temperature_c"], row["temperature_c"]-case["comfort_c"][1])*seconds/3600
            cursor = stop
    metrics = dict(cooling_kwh=joules/3600000, electricity_estimate_kwh=joules/3600000/case["cop_estimate"], cost_estimate_usd=cost, coincident_peak_kw=max(simultaneous.values()), occupied_discomfort_dh=discomfort)
    return metrics, dict(sorted(hour_energy.items()))


def fingerprint(case, root):
    parts = [json.dumps(case, sort_keys=True, separators=(",", ":")).encode(), (root/case["template"]).read_bytes(), (root/case["weather"]).read_bytes(), (root/case["model"]).read_bytes(), (root/"thermal_release.py").read_bytes()]
    return hashlib.sha256(b"\0".join(parts)).hexdigest()


def write_json(path, value):
    with path.open("w") as handle:
        json.dump(value, handle, indent=2, allow_nan=False)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())


def run(case_path, output, root):
    case = json.loads(case_path.read_text())
    validate_case(case)
    root, output = root.resolve(), output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix="."+output.name+"-staging-", dir=output.parent))
    report = dict(schema=2, case_id=case["case_id"], revision=case["revision"], source_digest=fingerprint(case, root), recipes={})
    try:
        (staging/"source").mkdir()
        shutil.copy2(root/"thermal_release.py", staging/"source/thermal_release.py")
        for recipe, mode in [(recipe, mode) for recipe in sorted(case["recipes"]) for mode in ("demand", "installed")]:
            if Path(recipe).name != recipe:
                raise ValueError("recipe name must be a basename")
            directory = staging/(recipe+"__"+mode)
            directory.mkdir()
            model = directory/"model.idf"
            model.write_text(build_model(case, recipe, root, mode))
            process = subprocess.run([os.environ.get("ENERGYPLUS_BIN", "energyplus"), "-x", "-w", str(root/case["weather"]), "-d", str(directory), str(model)], cwd=directory, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120)
            (directory/"run.log").write_text(process.stdout)
            if process.returncode:
                raise RuntimeError("native simulation failed: "+process.stdout[-1000:])
            rows = read_sql(directory/"eplusout.sql", case)
            metrics, hours = summarize(rows, case)
            report["recipes"].setdefault(recipe, {})[mode] = metrics
            with (directory/"intervals.csv").open("w", newline="") as handle:
                writer = csv.DictWriter(handle, COLUMNS)
                writer.writeheader()
                writer.writerows(rows)
            with (directory/"hourly.csv").open("w", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(["start", "cooling_kwh"])
                writer.writerows(hours.items())
        eligible = [name for name, modes in report["recipes"].items() if modes["demand"]["coincident_peak_kw"] <= case["capacity_limit_kw"] and modes["installed"]["occupied_discomfort_dh"] <= case["comfort_limit_dh"]]
        report["recommendation"] = min(eligible, key=lambda name: (report["recipes"][name]["installed"]["cost_estimate_usd"], name)) if eligible else "review_capacity"
        write_json(staging/"report.json", report)
        files = {}
        for path in sorted(staging.rglob("*")):
            if path.is_file():
                with path.open("rb") as handle:
                    os.fsync(handle.fileno())
                files[path.relative_to(staging).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
        write_json(staging/"manifest.json", dict(source_digest=report["source_digest"], files=files))
        previous = None
        if output.exists():
            previous = Path(tempfile.mkdtemp(prefix="."+output.name+"-previous-", dir=output.parent))
            previous.rmdir()
            output.rename(previous)
        try:
            staging.rename(output)
        except Exception:
            if previous is not None:
                previous.rename(output)
            raise
        if previous is not None:
            shutil.rmtree(previous)
        return report
    except Exception:
        # Failed staging is intentionally kept for diagnosis but has no durable
        # manifest and is never reused by subsequent builds.
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", required=True)
    parser.add_argument("--output", required=True)
    arguments = parser.parse_args()
    print(json.dumps(run(Path(arguments.case), Path(arguments.output), Path.cwd()), indent=2))
