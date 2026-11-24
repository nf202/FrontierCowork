"""Independent public-contract boundary and adapter regressions."""
import csv
import copy
import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
import thermal_release as release


class Compatibility(unittest.TestCase):
    def setUp(self):
        self.case = json.loads(Path("inputs/july.json").read_text())

    def test_legacy_units_order_and_split(self):
        rows = release.read_legacy("compat/api1.csv")
        self.assertEqual([(r["start"], r["zone"]) for r in rows], sorted((r["start"], r["zone"]) for r in rows))
        self.assertEqual(rows[0]["start"], "2025-07-01T16:30:00")
        self.assertEqual(rows[0]["cooling_j"], 720000)
        metrics, hours = release.summarize(rows, self.case)
        self.assertAlmostEqual(metrics["cooling_kwh"], 1.5)
        self.assertAlmostEqual(metrics["coincident_peak_kw"], 2.7)
        self.assertAlmostEqual(hours["2025-07-01T16:00:00"], 1.05)
        self.assertAlmostEqual(hours["2025-07-01T17:00:00"], 0.45)
        self.assertAlmostEqual(metrics["cost_estimate_usd"], (1.05*.11+.45*.29)/3.2)
        self.assertEqual(metrics["occupied_discomfort_dh"], 0)

    def test_legacy_rejects_duplicate_nonfinite_overlap_missing(self):
        with Path("compat/api1.csv").open() as handle:
            source = list(csv.DictReader(handle))
        invalid = []
        invalid.append(source+[source[0]])
        for key, value in [("cooling_w", "nan"), ("interval_minutes", "0"), ("zone", "unknown")]:
            mutated = [dict(row) for row in source]
            mutated[0][key] = value
            invalid.append(mutated)
        overlapping = [dict(row) for row in source]
        overlapping[0]["ending_local"] = "2025-07-01T17:00:00"
        invalid.extend([overlapping, source[:-1]])
        with tempfile.TemporaryDirectory() as work:
            for rows in invalid:
                path = Path(work)/"invalid.csv"
                with path.open("w", newline="") as handle:
                    writer = csv.DictWriter(handle, fieldnames=source[0])
                    writer.writeheader()
                    writer.writerows(rows)
                with self.assertRaises(ValueError):
                    release.read_legacy(path)

    def test_midnight_and_occupied_duration(self):
        case = self.case
        case["overrides"] = {"2025-07-01": {zone: {"open": "23:50", "close": "24:00"} for zone in release.ZONES}}
        rows = [dict(start="2025-07-01T23:45:00", zone=zone, minutes=30, cooling_j=1800000, temperature_c=26) for zone in release.ZONES]
        metrics, hours = release.summarize(rows, case)
        self.assertAlmostEqual(metrics["occupied_discomfort_dh"], 1/3)
        self.assertAlmostEqual(hours["2025-07-01T23:00:00"], .5)
        self.assertAlmostEqual(hours["2025-07-02T00:00:00"], .5)

    def test_precool_minute_boundary(self):
        model = release.build_model(self.case, "scheduled", Path.cwd())
        self.assertIn("Until: 06:30", model)
        self.assertIn("Until: 16:30", model)
        self.assertIn("Until: 09:15", model)
        self.assertIn("Until: 18:45", model)
        self.case["timestep_minutes"] = 10
        with self.assertRaises(ValueError):
            release.build_model(self.case, "scheduled", Path.cwd())

    def test_model_schema_semantic_equivalence_and_native_mode(self):
        model1 = json.loads(Path("inputs/commissioning-v1.json").read_text())
        model2 = json.loads(Path("inputs/commissioning-v2.json").read_text())
        self.assertEqual(release.compile_project(model1), release.compile_project(model2))
        mutated = copy.deepcopy(model2)
        mutated["spaces"] = {"room2": mutated["spaces"][1], "room1": mutated["spaces"][0]}
        mutated["zone_inventories"]["Archive"].append("scanner-01")
        mutated["terminals"]["Archive"]["total_cooling_capacity"] = {"value": 900, "unit": "W"}
        self.assertEqual(release.compile_project(model2), release.compile_project(mutated))
        limited = release.build_model(self.case, "scheduled", Path.cwd(), "installed")
        demand = release.build_model(self.case, "scheduled", Path.cwd(), "demand")
        self.assertEqual(limited.count("LimitCapacity"), 2)
        self.assertEqual(demand.count("LimitCapacity"), 0)
        self.assertNotIn("@@", limited)
        self.assertEqual(limited.count("ElectricEquipment"), 2)
        self.assertNotIn("Adiabatic", limited)

    def test_model_conflicting_ownership_and_units(self):
        source = json.loads(Path("inputs/commissioning-v2.json").read_text())
        mutated = copy.deepcopy(source)
        mutated["zone_inventories"]["Preparation"].append("scanner-01")
        with self.assertRaises(ValueError):
            release.compile_project(mutated)

        mutated = copy.deepcopy(source)
        mutated["equipment_assets"]["scanner-01"]["power"]["unit"] = "kWh"
        with self.assertRaises((ValueError, KeyError)):
            release.compile_project(mutated)
        mutated = copy.deepcopy(source)
        mutated["spaces"][0]["equipment_ids"].append("missing")
        with self.assertRaises(ValueError):
            release.compile_project(mutated)

    def test_precooling_crossing_midnight_rejected_by_scope(self):
        self.case["overrides"] = {"2025-07-02": {"Archive": {"open": "00:30", "close": "01:30"}}}
        with self.assertRaises(ValueError):
            release.build_model(self.case, "scheduled", Path.cwd())


if __name__ == "__main__":
    unittest.main()
