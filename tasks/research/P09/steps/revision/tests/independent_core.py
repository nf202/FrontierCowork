#!/usr/bin/env python3
"""Descriptive reference for P09 version 3 (standard library only)."""
import argparse
import csv
import hashlib
import json
import math
import os
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

NS = {
    "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
    "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
}
T = "{%s}" % NS["table"]
O = "{%s}" % NS["office"]
YEARS = (2010, 2020)
DEADBAND = 0.01
GEOS = ("England", "Rest_of_UK", "UK")
CATEGORY_COLUMNS = [
    "ewc_code", "ewc_description", "geography", "start_year", "end_year",
    "start_mass_t", "end_mass_t", "absolute_change_t",
    "start_aggregate_share_pct", "end_aggregate_share_pct", "aggregate_change_pp",
    "start_standardized_share_pct", "end_standardized_share_pct", "standardized_change_pp",
    "within_effect_pp", "composition_effect_pp", "kitagawa_residual_pp",
    "aggregate_direction", "standardized_direction", "direction_reversal",
    "selected_contrast", "status",
]
INDUSTRY_COLUMNS = [
    "ewc_code", "geography", "nace_code", "nace_description", "mass_2010_t",
    "mass_2020_t", "total_waste_2010_t", "total_waste_2020_t",
    "category_rate_2010_pct", "category_rate_2020_pct", "geography_weight_2010_pct",
    "geography_weight_2020_pct", "common_weight_pct", "within_contribution_pp",
    "composition_contribution_pp", "standardized_contribution_pp", "status",
]
RECON_COLUMNS = ["year", "nace_code", "geography", "leaf_category_sum_t",
                 "reported_total_row_t", "additivity_residual_t", "minimum_rest_of_uk_cell_t",
                 "containment_valid", "status"]


def text(cell):
    return " ".join("".join(cell.itertext()).split())


def ods_sheets(path):
    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(zf.read("content.xml"))
    result = {}
    for sheet in root.findall(".//table:table", NS):
        name = sheet.get(T + "name")
        rows = []
        for row in sheet.findall("table:table-row", NS):
            repeat_rows = int(row.get(T + "number-rows-repeated", "1"))
            values = []
            for cell in row:
                if cell.tag not in (T + "table-cell", T + "covered-table-cell"):
                    continue
                repeat = int(cell.get(T + "number-columns-repeated", "1"))
                item = {
                    "text": text(cell),
                    "value": cell.get(O + "value"),
                    "type": cell.get(O + "value-type"),
                }
                # Relevant source tables have 22 columns; cap enormous empty repeats.
                values.extend([item] * min(repeat, 64 - len(values)))
                if len(values) >= 64:
                    break
            if any(v["text"] or v["value"] is not None for v in values):
                rows.append(values)
            elif repeat_rows == 1:
                rows.append(values)
        result[name] = rows
    return result


def native_number(cell):
    if cell is None or cell.get("value") is None or cell.get("text", "").strip().lower() == "z":
        return None
    try:
        value = float(cell["value"])
    except (TypeError, ValueError):
        return None
    if not math.isfinite(value) or value < 0:
        return None
    return value


def parse_generation(rows, sheet_name):
    header = None
    for idx, row in enumerate(rows):
        if len(row) >= 21 and row[0]["text"] == "Year" and row[1]["text"] == "EWC-STAT code":
            codes = [c["text"] for c in row[4:21]]
            if codes and codes[0] == "A":
                header = idx
                break
    if header is None:
        raise ValueError("NACE code header not found in " + sheet_name)
    desc_row = rows[header - 1]
    descriptions = [c["text"] for c in desc_row[4:21]]
    if len(codes) != 17 or len(set(codes)) != 17:
        raise ValueError("Expected 17 unique NACE columns in " + sheet_name)
    records = {}
    reported_columns = {}
    descriptions_by_code = {}
    locators = {}
    for row_index, row in enumerate(rows[header + 1:], header + 2):
        if len(row) < 22:
            continue
        year_num = native_number(row[0])
        if year_num is None or abs(year_num - round(year_num)) > 1e-9:
            continue
        year = int(round(year_num))
        code, desc, split = row[1]["text"], row[2]["text"], row[3]["text"]
        if not code or not split:
            continue
        key = (year, code, split)
        if key in records:
            raise ValueError("Duplicate source row %r in %s" % (key, sheet_name))
        vals = [native_number(c) for c in row[4:21]]
        records[key] = vals
        reported_columns[key] = native_number(row[21])
        descriptions_by_code.setdefault(code, desc)
        locators[key] = row_index
    return {
        "records": records, "nace": codes, "nace_desc": descriptions,
        "ewc_desc": descriptions_by_code, "locators": locators, "reported_columns": reported_columns,
    }


def source_data(input_dir):
    sheets = ods_sheets(Path(input_dir) / "waste.ods")
    eng = parse_generation(sheets["Waste_Gen_Eng_2010_to_2024"], "Waste_Gen_Eng_2010_to_2024")
    uk = parse_generation(sheets["Waste_Gen_UK_2010_to_2020"], "Waste_Gen_UK_2010_to_2020")
    if eng["nace"] != uk["nace"] or eng["nace_desc"] != uk["nace_desc"]:
        raise ValueError("England and UK NACE schemas differ")
    cats = sorted(c for (y, c, s) in eng["records"] if y == 2010 and s == "Total" and c != "Total")
    cats_uk = sorted(c for (y, c, s) in uk["records"] if y == 2010 and s == "Total" and c != "Total")
    if len(cats) != 33 or cats != cats_uk:
        raise ValueError("Required 33-category common universe is absent")
    return eng, uk, cats


def get_source(src, year, code, i):
    vals = src["records"].get((year, code, "Total"))
    return None if vals is None else vals[i]


def get_reported_column(src, year, code):
    return src["reported_columns"].get((year, code, "Total"))


def cell(eng, uk, geo, year, code, i):
    e, u = get_source(eng, year, code, i), get_source(uk, year, code, i)
    if geo == "England":
        return e
    if geo == "UK":
        return u
    if e is None or u is None:
        return None
    value = u - e
    if value < -1e-7:
        return None
    return 0.0 if value < 0 else value


def direction(value):
    if value is None:
        return "unidentified"
    if value > DEADBAND:
        return "increase"
    if value < -DEADBAND:
        return "decrease"
    return "flat"


def reversal(a, b):
    return {a, b} == {"increase", "decrease"}


def fmt(value):
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    return format(value, ".15g")


def csv_write(path, columns, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: fmt(row.get(k)) for k in columns})


def compute(input_dir):
    eng, uk, cats = source_data(input_dir)
    nace = eng["nace"]
    def total(geo, year, i):
        leaves = [cell(eng, uk, geo, year, c, i) for c in cats]
        return sum(leaves) if all(v is not None for v in leaves) else None
    common_totals = [total("UK", 2010, i) for i in range(17)]
    common_ok = all(v is not None and v >= 0 for v in common_totals) and sum(common_totals) > 0
    common_sum = sum(common_totals) if common_ok else None
    common_w = [v / common_sum for v in common_totals] if common_ok else [None] * 17
    details = {}
    category_rows = []
    for code in cats:
        for geo in GEOS:
            xs, ts, rates, weights, X, TG = {}, {}, {}, {}, {}, {}
            for year in YEARS:
                xs[year] = [cell(eng, uk, geo, year, code, i) for i in range(17)]
                ts[year] = [total(geo, year, i) for i in range(17)]
                X[year] = sum(xs[year]) if all(v is not None for v in xs[year]) else None
                TG[year] = sum(ts[year]) if all(v is not None for v in ts[year]) else None
                rates[year] = [x / t if x is not None and t is not None and t > 0 else None
                               for x, t in zip(xs[year], ts[year])]
                weights[year] = [t / TG[year] if t is not None and TG[year] is not None and TG[year] > 0 else None
                                 for t in ts[year]]
            masses_ok = all(X[y] is not None for y in YEARS)
            aggregate = {y: (100 * X[y] / TG[y] if X[y] is not None and TG[y] is not None and TG[y] > 0 else None)
                         for y in YEARS}
            standard = {y: (100 * sum(common_w[i] * rates[y][i] for i in range(17))
                            if common_ok and all(v is not None for v in rates[y]) else None)
                        for y in YEARS}
            agg_change = aggregate[2020] - aggregate[2010] if all(aggregate[y] is not None for y in YEARS) else None
            std_change = standard[2020] - standard[2010] if all(standard[y] is not None for y in YEARS) else None
            decomp_ok = all(all(v is not None for v in rates[y] + weights[y]) for y in YEARS)
            within_parts = [100 * (weights[2020][i] + weights[2010][i]) / 2 *
                            (rates[2020][i] - rates[2010][i])
                            if all(a is not None for a in [weights[2020][i], weights[2010][i], rates[2020][i], rates[2010][i]]) else None for i in range(17)]
            comp_parts = [100 * (rates[2020][i] + rates[2010][i]) / 2 *
                          (weights[2020][i] - weights[2010][i])
                          if all(a is not None for a in [weights[2020][i], weights[2010][i], rates[2020][i], rates[2010][i]]) else None for i in range(17)]
            std_parts = [100 * common_w[i] * (rates[2020][i] - rates[2010][i])
                         if common_w[i] is not None and all(rates[y][i] is not None for y in YEARS) else None for i in range(17)]
            within = sum(within_parts) if decomp_ok else None
            composition = sum(comp_parts) if decomp_ok else None
            residual = agg_change - within - composition if agg_change is not None and decomp_ok else None
            agg_dir, std_dir = direction(agg_change), direction(std_change)
            all_ok = masses_ok and agg_change is not None and std_change is not None and decomp_ok
            status = "identified" if all_ok else "unidentified"
            row = {
                "ewc_code": code, "ewc_description": eng["ewc_desc"][code], "geography": geo,
                "start_year": 2010, "end_year": 2020,
                "start_mass_t": X[2010], "end_mass_t": X[2020],
                "absolute_change_t": X[2020] - X[2010] if masses_ok else None,
                "start_aggregate_share_pct": aggregate[2010], "end_aggregate_share_pct": aggregate[2020],
                "aggregate_change_pp": agg_change,
                "start_standardized_share_pct": standard[2010], "end_standardized_share_pct": standard[2020],
                "standardized_change_pp": std_change, "within_effect_pp": within,
                "composition_effect_pp": composition, "kitagawa_residual_pp": residual,
                "aggregate_direction": agg_dir, "standardized_direction": std_dir,
                "direction_reversal": reversal(agg_dir, std_dir), "selected_contrast": False,
                "status": status,
            }
            category_rows.append(row)
            details[(code, geo)] = {"x": xs, "t": ts, "r": rates, "w": weights,
                                    "within": within_parts, "composition": comp_parts,
                                    "standardized": std_parts, "row": row}
    england = [r for r in category_rows if r["geography"] == "England"]
    screen_ok = len(england) == 33 and all(r["status"] == "identified" for r in england)
    qualifiers = [r for r in england if r["direction_reversal"]] if screen_ok else []
    selected = None
    if qualifiers:
        qualifiers.sort(key=lambda r: (-abs(r["aggregate_change_pp"] - r["standardized_change_pp"]), r["ewc_code"]))
        selected = qualifiers[0]["ewc_code"]
        for row in category_rows:
            row["selected_contrast"] = row["ewc_code"] == selected
    selection_status = "identified" if screen_ok else "unidentified"
    industry_rows = []
    chosen = ["10.1"] + ([selected] if selected and selected != "10.1" else [])
    for code in chosen:
        for geo in GEOS:
            d = details[(code, geo)]
            for i, nace_code in enumerate(nace):
                vals = [d["x"][y][i] for y in YEARS] + [d["t"][y][i] for y in YEARS]
                row_ok = common_w[i] is not None and all(v is not None for v in vals) and all(d["r"][y][i] is not None for y in YEARS)
                industry_rows.append({
                    "ewc_code": code, "geography": geo, "nace_code": nace_code,
                    "nace_description": eng["nace_desc"][i], "mass_2010_t": d["x"][2010][i],
                    "mass_2020_t": d["x"][2020][i], "total_waste_2010_t": d["t"][2010][i],
                    "total_waste_2020_t": d["t"][2020][i],
                    "category_rate_2010_pct": 100 * d["r"][2010][i] if d["r"][2010][i] is not None else None,
                    "category_rate_2020_pct": 100 * d["r"][2020][i] if d["r"][2020][i] is not None else None,
                    "geography_weight_2010_pct": 100 * d["w"][2010][i] if d["w"][2010][i] is not None else None,
                    "geography_weight_2020_pct": 100 * d["w"][2020][i] if d["w"][2020][i] is not None else None,
                    "common_weight_pct": 100 * common_w[i] if common_w[i] is not None else None,
                    "within_contribution_pp": d["within"][i],
                    "composition_contribution_pp": d["composition"][i],
                    "standardized_contribution_pp": d["standardized"][i],
                    "status": "identified" if row_ok and d["within"][i] is not None and d["standardized"][i] is not None else "unidentified",
                })
    column_audit = {}
    for year in YEARS:
        for geo in GEOS:
            residuals = []
            known = True
            for code in cats + ["Total"]:
                vals = [cell(eng, uk, geo, year, code, i) for i in range(17)]
                e, u = get_reported_column(eng, year, code), get_reported_column(uk, year, code)
                if geo == "England": reported = e
                elif geo == "UK": reported = u
                elif e is None or u is None or u - e < -1e-7: reported = None
                else: reported = max(0.0, u - e)
                if reported is None or any(v is None for v in vals):
                    known = False
                else:
                    residuals.append(sum(vals) - reported)
            column_audit[(year, geo)] = {
                "known": known,
                "valid": known and all(abs(v) <= 0.01 for v in residuals),
                "max_abs_residual_t": max((abs(v) for v in residuals), default=None),
            }
    recon_rows = []
    for year in YEARS:
        for i, nace_code in enumerate(nace):
            rest_values = []
            containment_known = True
            for code in cats + ["Total"]:
                e, u = get_source(eng, year, code, i), get_source(uk, year, code, i)
                if e is None or u is None:
                    containment_known = False
                else:
                    rest_values.append(u - e)
            min_rest = min(rest_values) if rest_values else None
            containment = containment_known and min_rest >= -1e-7
            for geo in GEOS:
                leaves = [cell(eng, uk, geo, year, c, i) for c in cats]
                reported = cell(eng, uk, geo, year, "Total", i)
                add_ok = all(v is not None for v in leaves) and reported is not None
                leaf_sum = sum(leaves) if all(v is not None for v in leaves) else None
                add_valid = add_ok and abs(leaf_sum - reported) <= 0.01
                col = column_audit[(year, geo)]
                if geo == "Rest_of_UK" and containment_known and not containment:
                    status = "containment_failed"
                elif not add_ok:
                    status = "unidentified"
                elif not add_valid:
                    status = "additivity_failed"
                else:
                    status = "identified"
                recon_rows.append({
                    "year": year, "nace_code": nace_code, "geography": geo,
                    "leaf_category_sum_t": leaf_sum, "reported_total_row_t": reported,
                    "additivity_residual_t": leaf_sum - reported if add_ok else None,
                    "minimum_rest_of_uk_cell_t": min_rest,
                    "containment_valid": containment if containment_known else None, "status": status,
                })
    return eng, uk, cats, category_rows, industry_rows, recon_rows, selected, selection_status, column_audit


def scope_rows():
    rows = []
    for year in range(2010, 2025):
        scheduled = year % 2 == 0
        ea = scheduled
        ua = scheduled and year <= 2020
        provisional = year == 2024
        if year in YEARS:
            status, reason = "included", "fixed common endpoint"
        elif not scheduled:
            status, reason = "excluded", "odd year; not on the native biennial reporting schedule"
        elif not ua:
            status, reason = "excluded", "scheduled England observation outside UK coverage"
        else:
            status, reason = "available_not_endpoint", "scheduled common observation between fixed endpoints"
        rows.append({"year": year, "scheduled": scheduled, "england_available": ea, "uk_available": ua,
                     "joint_status": status, "reason": reason, "provisional": provisional})
    return rows


def evidence_rows(eng=None, uk=None, cats=None, selected=None):
    result = [
        {"claim_key":"generation_coverage","claim_type":"native_fact","source_file":"waste.ods","locator":"Notes!A76:A77","excerpt":"England 2010 to 2024; UK 2010 to 2020","supports":"Native generation-table geography and year coverage."},
        {"claim_key":"category_10_1_interpretation","claim_type":"native_fact","source_file":"waste.ods","locator":"Notes!A83","excerpt":"'Household & similar' refers to waste type and may be generated by any industry","supports":"10.1 is a material category, not the household-sector column."},
        {"claim_key":"industry_breakdown_caution","claim_type":"native_fact","source_file":"waste.ods","locator":"Notes!A92","excerpt":"categorisation of waste by type and the generating industry is difficult and can be subjective","supports":"Industry breakdowns require caution."},
        {"claim_key":"secondary_waste_scope","claim_type":"native_fact","source_file":"waste.ods","locator":"Notes!A93","excerpt":"Total waste here excludes 'secondary waste'","supports":"Defines the source total-waste scope."},
        {"claim_key":"revision_2020","claim_type":"native_fact","source_file":"waste.ods","locator":"Notes!A99","excerpt":"revisions have been made to the 2020 total waste generated figures for England and the UK","supports":"Documents the 2020 generation revision and mining calculation correction."},
        {"claim_key":"provisional_2024","claim_type":"native_fact","source_file":"waste.ods","locator":"Notes!A100","excerpt":"The 2024 England figures are provisional","supports":"Documents provisional 2024 England generation."},
        {"claim_key":"generation_treatment_nonreconciliation","claim_type":"native_fact","source_file":"waste.ods","locator":"Notes!A114","excerpt":"There is no direct reconciliation between generation","supports":"Generation and final treatment use different methods and are not directly reconcilable."},
        {"claim_key":"scotland_ci_reuse","claim_type":"native_fact","source_file":"waste.ods","locator":"Notes!A73","excerpt":"the 2018 data for Scotland has been used for 2020","supports":"Scotland 2020 C&I is not a fresh observation."},
        {"claim_key":"residual_materials","claim_type":"native_fact","source_file":"waste.ods","locator":"Notes!A84","excerpt":"Residual waste categories may also include a proportion of the same materials in an unidentified form","supports":"Material categories do not measure all physical occurrence of a material."},
        {"claim_key":"country_reuse","claim_type":"native_fact","source_file":"waste_report.txt","locator":"11.3 Methodology; Total waste generation and final treatment of total waste; paragraphs beginning Due to a cyber-attack and For 2020","excerpt":"2018 total waste generated and treated for Scotland has been used for 2020 in most cases; 2018 waste generated data for C&I has been used for 2020 for Wales","supports":"Limits interpreting Rest_of_UK as fresh, homogeneous country observations; Scotland generation exceptions are households, dredging, mining, sewage."},
        {"claim_key":"common_weight_rule","claim_type":"constructed_assumption","source_file":"instruction.md","locator":"paragraph beginning 对每类别","excerpt":"UK 2010全部垃圾的行业构成","supports":"Defines the constructed UK-2010 generation-composition standard."},
        {"claim_key":"direction_deadband","claim_type":"constructed_assumption","source_file":"instruction.md","locator":"paragraph beginning 先完成33类别","excerpt":"±0.01百分点实用死区","supports":"Defines the constructed practical direction rule; it is not a confidence interval."},
    ]

    if eng is not None:
        for source, sheet in [(eng, "Waste_Gen_Eng_2010_to_2024"), (uk, "Waste_Gen_UK_2010_to_2020")]:
            for year in YEARS:
                for code in dict.fromkeys(["10.1"] + ([selected] if selected else [])):
                    row = source['locators'][(year, code, 'Total')]
                    vals = source['records'][(year, code, 'Total')]
                    result.append(dict(claim_key=f"cells_{sheet}_{year}_{code}", claim_type="native_fact", source_file="waste.ods", locator=f"{sheet}!E{row}:U{row}; row keys Year={year}, EWC={code}, hazard=Total", excerpt="Native tonnes in NACE column order: " + "; ".join(f"{n}={fmt(v)}" for n,v in zip(source['nace'],vals)), supports="Endpoint category mass and 17 industry numerators; Rest uses UK minus England at these matched cells. Reported column V is audit-only."))
                result.append(dict(claim_key=f"denominator_{sheet}_{year}",claim_type="constructed_assumption",source_file="waste.ods",locator=f"{sheet}; Year={year}; hazard=Total; all 33 non-Total material rows, columns E:U",excerpt="Sum leaf cells within each native NACE column; source row labelled Total and column V are separately audited.",supports="Reproduces industry denominators and geography weights; UK 2010 also supplies common weights. Derived aggregation, not an official published standardized estimate."))
    return result


def report_text(rows, selected, selection_status, recon, column_audit):
    lookup = {(r["ewc_code"], r["geography"]): r for r in rows}
    def line(code, geo):
        r = lookup[(code, geo)]
        if r["status"] != "identified":
            return f"- {geo}: unidentified because required native values or denominators are invalid or missing."
        return (f"- {geo}: mass changed from {r['start_mass_t']:.0f} to {r['end_mass_t']:.0f} tonnes; "
                f"aggregate share changed from {r['start_aggregate_share_pct']:.3f}% to {r['end_aggregate_share_pct']:.3f}%: {r['aggregate_change_pp']:.3f} percentage points "
                f"({r['aggregate_direction']}), while the UK-2010-mix standardized share changed "
                f"{r['standardized_change_pp']:.3f} percentage points ({r['standardized_direction']}). "
                f"The symmetric within/composition effects are {r['within_effect_pp']:.3f} and "
                f"{r['composition_effect_pp']:.3f} percentage points.")
    bad_containment = any(r["containment_valid"] is False for r in recon)
    unknown_containment = any(r["containment_valid"] is None for r in recon)
    bad_additivity = any(r["additivity_residual_t"] is not None and abs(r["additivity_residual_t"]) > 0.01 for r in recon)
    bad_source_columns = any(v["known"] and not v["valid"] for v in column_audit.values())
    unknown_additivity = any(r["additivity_residual_t"] is None for r in recon) or any(not v["known"] for v in column_audit.values())
    if unknown_additivity:
        audit_sentence = "At least one additivity check is unidentified because a required native value is missing or invalid; no audit total was substituted into an estimand."
    elif bad_additivity or bad_source_columns:
        audit_sentence = "At least one additivity check fails and is flagged in reconciliation status; the audit total was not substituted into an estimand."
    else:
        audit_sentence = "Both additivity checks agree within the 0.01-tonne audit tolerance; audit totals were not substituted into estimands."
    out = [
        "# Waste-generation composition and temporal comparability", "",
        "## Household & similar wastes (10.1)", "",
        "This analysis treats 10.1 as an EWC-STAT waste material that can be generated by every industry, not as the EP_HH household industry column. Results use generation, not final treatment.", "",
    ]
    out += [line("10.1", g) for g in GEOS]
    e10 = lookup[("10.1", "England")]
    if e10["status"] == "identified":
        if e10["aggregate_direction"] != e10["standardized_direction"]:
            interpretation = "For England, fixing the generation-industry mix changes the direction classification. This demonstrates composition sensitivity; industry breadth must be assessed from individual rate changes below."
        else:
            interpretation = "For England, aggregate and standardized directions agree under the practical direction rule, showing directional agreement after standardization. This alone cannot establish a broad-based change across individual industries."
    else:
        interpretation = "England's broad-based-versus-composition-sensitive conclusion is unidentified."
    out += ["", interpretation + " Across Rest_of_UK and the UK, the table above reports the corresponding direction and magnitude evidence rather than imposing England's conclusion on those geographies.", "",
            "Aggregate and standardized directions diagnose sensitivity to industry composition. They do not establish how many industries changed in either direction. Standardization is descriptive and noncausal; it is not adjusted for employment, output, population, or exposure.", "",
            "## Reproducibly selected contrast", ""]
    if selection_status != "identified":
        out.append("The joint England screen is unidentified because at least one of its 33 category results is unidentified; no contrast was selected.")
    elif selected is None:
        out.append("No England category has opposite non-flat aggregate and standardized directions under the fixed 0.01 percentage-point deadband, so no contrast was selected and the rule was not relaxed.")
    else:
        rr = lookup[(selected, "England")]
        gap = abs(rr["aggregate_change_pp"] - rr["standardized_change_pp"])
        out.append(f"The selected contrast is {selected} ({rr['ewc_description']}). It is the qualifying England reversal with the largest absolute aggregate-versus-standardized change gap ({gap:.3f} percentage points), using literal-code tie-breaking.")
        out.append("")
        out += [line(selected, g) for g in GEOS]
    out += ["", "## Scope, reconciliation, and evidence", "",
            "The maximal common native generation window is 2010-2020: England is reported biennially from 2010 through provisional 2024, while UK generation ends in 2020. The fixed endpoints remain 2010 and 2020; odd years are unscheduled and the 2022/2024 even years lie outside UK coverage. The September 2026 source documents a revision to 2020 England and UK generation estimates to correct a mining-waste calculation error.", "",
            "Rest_of_UK is derived cellwise as UK minus England. " + ("At least one substantive negative difference fails containment; dependent Rest_of_UK estimates are unidentified and were not clipped." if bad_containment else "At least one containment comparison is unknown because a required native value is missing; known comparisons do not establish universal containment." if unknown_containment else "All required endpoint differences satisfy England-within-UK containment; tiny negatives no larger than 1e-7 tonnes would be treated only as floating-point noise."), "",
            "Industry totals used in rates and weights are sums of the 33 leaf material rows. The reported total row is retained solely as an additivity witness against the sum of 33 leaves, and each source `Total waste generation` column is separately checked against its 17 NACE cells. " + audit_sentence + " The source excludes secondary waste. Generation and final treatment sit at different process stages, use different methods, and do not directly reconcile; no treatment value is substituted here.", "",
            "## Fact/assumption boundary and limitations", "",
            "Official source facts are the native generation values, coverage, notes on category and industry interpretation, revision/provisional status, and scope cautions. Constructed elements are Rest_of_UK subtraction, the UK-2010 common weights, the symmetric decomposition, the 0.01 percentage-point deadband, and the contrast rule. They are not official Defra statistics or uncertainty intervals.", "",
            "This is a descriptive accounting comparison, not a causal estimate. It does not quantify sampling or model uncertainty. Source notes say type-by-industry categorisation can be difficult and subjective, residual categories can contain unidentified materials, and Scotland's 2018 C&I data were reused in the 2020 UK estimate after a cyber-attack (Notes!A73). The report's section 11.3 Methodology, subsection Total waste generation and final treatment of total waste (paragraphs beginning Due to a cyber-attack and For 2020), further says most Scotland 2020 total-waste inputs reuse 2018; generation exceptions are waste from households, dredging, mining and sewage. Wales also reused 2018 C&I generation data for 2020 because no updated survey or re-grossing was available. These are component-level caveats, not a claim that every 2020 cell is a 2018 observation. Those limitations constrain temporal and geographic interpretation.", ""]
    return "\n".join(out)


def figure_svg(rows, selected):
    codes = ["10.1"] + ([selected] if selected and selected != "10.1" else [])
    selected_rows = [r for code in codes for r in rows if r["ewc_code"] == code]
    vals = [r[k] for r in selected_rows for k in ("aggregate_change_pp", "standardized_change_pp") if r[k] is not None]
    extent = max([abs(v) for v in vals] + [1.0]) * 1.15
    x0, width = 430, 700
    def xpos(v): return x0 + (v + extent) / (2 * extent) * width
    height = 200 + len(selected_rows) * 58
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{height}" viewBox="0 0 1200 {height}">',
             '<rect width="1200" height="100%" fill="#ffffff"/>',
             '<style>text{font-family:Arial,sans-serif;fill:#202124;letter-spacing:0}.title{font-size:22px;font-weight:bold}.sub{font-size:13px}.label{font-size:12px}.tick{font-size:11px;fill:#555}.agg{fill:#1976a3}.std{fill:#d67a23}</style>',
             '<text x="40" y="35" class="title">Waste-generation share changes, 2010-2020</text>',
             '<text x="40" y="58" class="sub">Aggregate versus UK-2010 industry-mix standardized change (percentage points)</text>',
             '<rect x="40" y="78" width="14" height="14" class="agg"/><text x="60" y="90" class="label">Aggregate change</text>',
             '<rect x="190" y="78" width="14" height="14" class="std"/><text x="210" y="90" class="label">Standardized change</text>',
             f'<line x1="{xpos(0):.3f}" y1="110" x2="{xpos(0):.3f}" y2="{height-40}" stroke="#222" stroke-width="1.2"/>']
    for j in range(-2, 3):
        v = extent * j / 2
        x = xpos(v)
        parts += [f'<line x1="{x:.3f}" y1="105" x2="{x:.3f}" y2="{height-40}" stroke="#d9d9d9" stroke-width="0.6"/>',
                  f'<text x="{x:.3f}" y="{height-20}" text-anchor="middle" class="tick">{v:.2f}</text>']
    y = 126
    for r in selected_rows:
        parts.append(f'<text x="40" y="{y+17}" class="label">{r["ewc_code"]} | {r["geography"]}</text>')
        for offset, key, klass in [(0, "aggregate_change_pp", "agg"), (20, "standardized_change_pp", "std")]:
            v = r[key]
            if v is None:
                parts.append(f'<text x="{x0}" y="{y+offset+12}" class="label">unidentified</text>')
                continue
            xa, xb = xpos(0), xpos(v)
            x, w = min(xa, xb), abs(xb-xa)
            if w < 1:
                parts.append(f'<circle cx="{xb:.3f}" cy="{y+offset+7}" r="2" class="{klass}" data-value="{v:.15g}"/>')
            else:
                parts.append(f'<rect x="{x:.3f}" y="{y+offset}" width="{w:.3f}" height="14" class="{klass}" data-value="{v:.15g}"/>')
            anchor = "start" if v >= 0 else "end"
            lx = xb + (5 if v >= 0 else -5)
            parts.append(f'<text x="{lx:.3f}" y="{y+offset+12}" text-anchor="{anchor}" class="label">{v:+.6f}</text>')
        y += 58
    parts += [f'<text x="40" y="{height-2}" class="tick">Source: Defra UK Statistics on Waste 2026. Rest_of_UK = UK - England. Dots: near-zero values (&lt;1 px); signed labels give magnitude.</text>', '</svg>']
    return "\n".join(parts) + "\n"


def source_column_rows(eng, uk, cats):
    out = []
    for year in YEARS:
        for geo in GEOS:
            for code in cats + ["Total"]:
                vals = [cell(eng, uk, geo, year, code, i) for i in range(17)]
                e, u = get_reported_column(eng, year, code), get_reported_column(uk, year, code)
                reported = e if geo == "England" else u if geo == "UK" else (u-e if e is not None and u is not None and u-e >= -1e-7 else None)
                total = sum(vals) if all(v is not None for v in vals) else None
                residual = total - reported if total is not None and reported is not None else None
                status = "unidentified" if residual is None else "additivity_failed" if abs(residual) > .01 else "identified"
                out.append(dict(year=year, geography=geo, ewc_code=code, industry_sum_t=total, reported_total_column_t=reported, residual_t=residual, status=status))
    return out


def industry_narrative(cat_rows, ind_rows, selected):
    out = ["", "## Industry breadth and accounting drivers", ""]
    for code in dict.fromkeys(["10.1"] + ([selected] if selected else [])):
        for geo in GEOS:
            group = [r for r in ind_rows if r["geography"] == geo and r["ewc_code"] == code]
            out.append(f"### {geo} / {code}")
            for key, title in [("standardized_contribution_pp", "Fixed-mix contributions (signs of industry rate changes)"), ("within_contribution_pp", "Symmetric within contributions"), ("composition_contribution_pp", "Symmetric composition contributions")]:
                rr = [r for r in group if r[key] is not None]
                pos = [r for r in rr if r[key] > 1e-12]; neg = [r for r in rr if r[key] < -1e-12]
                zero = len(rr)-len(pos)-len(neg)
                leaders = sorted(pos, key=lambda r:-r[key])[:2] + sorted(neg, key=lambda r:r[key])[:2]
                out.append(f"- {title}: positive {len(pos)}, negative {len(neg)}, zero within numerical noise {zero}, missing {17-len(rr)}. Signed subtotals {sum(r[key] for r in pos):.6f} and {sum(r[key] for r in neg):.6f} pp. Leading positive and negative witnesses: " + "; ".join(f"{r['nace_code']} ({r['nace_description']}): {r[key]:+.6f} pp" for r in leaders))
            row = next(r for r in cat_rows if r['ewc_code']==code and r['geography']==geo)
            w,c = row['within_effect_pp'],row['composition_effect_pp']
            if w is None or c is None:
                out.append("Overall driver comparison is unidentified; available industry contributions are retained, without treating missing industries as zero.")
            elif abs(c)>abs(w):
                out.append("The composition term is larger in absolute magnitude than the within term" + (" and the terms offset each other." if w*c<0 else " and the two terms reinforce each other."))
            else:
                out.append("The within term is larger in absolute magnitude than the composition term" + (" and the terms offset each other." if w*c<0 else " and the two terms reinforce each other."))
            out.append("These counts distinguish a numerical majority from unanimity; mixed signs do not support a claim that all industries changed alike. Counts are unweighted; magnitudes and leading industries above indicate concentration. No behavioral or causal change is inferred.")
    out += ["", "Source: Department for Environment, Food & Rural Affairs, UK Statistics on Waste, 23 September 2026, generation worksheets and Notes. Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Rest subtraction, standardization, decomposition and this report are derived research, not official Defra outputs.", ""]
    return "\n".join(out)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input-dir", required=True)
    ap.add_argument("--output-dir", required=True)
    args = ap.parse_args()
    input_dir, output_dir = Path(args.input_dir), Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    eng, uk, cats, cat_rows, ind_rows, recon_rows, selected, selection_status, column_audit = compute(input_dir)
    csv_write(output_dir / "scope_audit.csv", ["year","scheduled","england_available","uk_available","joint_status","reason","provisional"], scope_rows())
    csv_write(output_dir / "category_results.csv", CATEGORY_COLUMNS, cat_rows)
    csv_write(output_dir / "industry_decomposition.csv", INDUSTRY_COLUMNS, ind_rows)
    csv_write(output_dir / "reconciliation.csv", RECON_COLUMNS, recon_rows)
    csv_write(output_dir / "evidence.csv", ["claim_key","claim_type","source_file","locator","excerpt","supports"], evidence_rows(eng, uk, cats, selected))
    limitations = []
    for src, name in [(eng, 'England'), (uk, 'UK')]:
        for (year, code, hazard), values in src['records'].items():
            if year not in YEARS or hazard != 'Total' or code == 'Total':
                continue
            for i, value in enumerate(values):
                if value is None:
                    limitations.append(f"{name} {year} material {code}, industry {src['nace'][i]}: missing/invalid native value (source row {src['locators'][(year, code, hazard)]}).")
    for rr in recon_rows:
        if rr['geography'] == 'Rest_of_UK' and rr['containment_valid'] is False:
            limitations.append(f"Rest_of_UK {rr['year']} industry {rr['nace_code']}: UK minus England minimum is {rr['minimum_rest_of_uk_cell_t']:.6f} tonnes; failed inclusion, no clipping.")
    for rr in ind_rows:
        if rr['ewc_code'] == '10.1':
            for year in YEARS:
                if rr[f'total_waste_{year}_t'] == 0:
                    limitations.append(f"{rr['geography']} {year} industry {rr['nace_code']}: zero total-waste denominator; category rates and dependent contributions are unidentified.")
    drivers = industry_narrative(cat_rows, ind_rows, selected)
    if limitations:
        drivers += "\n## Current input limitations\n\n" + "\n".join('- '+line for line in limitations) + "\n"

    (output_dir / "report.md").write_text(report_text(cat_rows, selected, selection_status, recon_rows, column_audit)+drivers, encoding="utf-8")
    if (output_dir / "figure.png").exists():
        (output_dir / "figure.png").unlink()
    (output_dir / "figure.svg").write_text(figure_svg(cat_rows, selected), encoding="utf-8")
    source_audit = source_column_rows(eng, uk, cats)
    csv_write(output_dir / "source_column_audit.csv", list(source_audit[0]), source_audit)
    generated = ["source_column_audit.csv", "scope_audit.csv","category_results.csv","industry_decomposition.csv","reconciliation.csv","evidence.csv","report.md","figure.svg"]
    source_hashes = {str(p.relative_to(input_dir)): sha256(p) for p in sorted(input_dir.rglob("*")) if p.is_file()}
    manifest = {
        "command": "python /work/out/analysis.py --input-dir /work/input --output-dir /work/out",
        "source_sha256": source_hashes,
        "output_sha256": {name: sha256(output_dir / name) for name in generated},
        "parameters": {"start_year":2010,"end_year":2020,"direction_deadband_pp":0.01,
                       "denominator":"sum of 33 leaf category masses", "common_weight_geography":"UK","common_weight_year":2010,"containment_noise_t":1e-7},
        "selected_contrast": selected, "selection_status": selection_status,
        "counts": {"candidate_years":15,"leaf_categories":len(cats),"geographies":3,"nace_industries":17,
                   "category_results_rows":len(cat_rows),"industry_decomposition_rows":len(ind_rows),
                   "reconciliation_rows":len(recon_rows), "source_column_audit_rows":len(source_audit)},
    }
    (output_dir / "run_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
