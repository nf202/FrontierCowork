#!/usr/bin/env python3
"""P18 v1 reproducible cross-application analysis pipeline.

Only Python's standard library plus lxml/openpyxl are used for package edits.
LibreOffice is invoked for the authoritative Calc recalculation and Writer PDF
export. The input project files are copied and extended, never modified.
"""
from __future__ import annotations

import argparse
import calendar
import csv
import hashlib
import json
import math
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from collections import defaultdict
from datetime import date
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

from lxml import etree
from openpyxl import load_workbook
from docx import Document

MONTHS = ("2023-06", "2023-07", "2023-08")
BASE_THRESHOLD = 0.75
NS = {
    "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
    "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
    "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
    "draw": "urn:oasis:names:tc:opendocument:xmlns:drawing:1.0",
    "xlink": "http://www.w3.org/1999/xlink",
    "chart": "urn:oasis:names:tc:opendocument:xmlns:chart:1.0",
    "svg": "urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0",
    "calcext": "urn:org:documentfoundation:names:experimental:calc:xmlns:calcext:1.0",
}
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
C = "http://schemas.openxmlformats.org/drawingml/2006/chart"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"


def qn(prefix: str, name: str) -> str:
    return "{%s}%s" % (NS[prefix], name)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def find_csv(input_dir: Path) -> Path:
    found = sorted(input_dir.rglob("ny_pm25_2023_summer.csv"))
    if len(found) != 1:
        raise RuntimeError(f"expected one frozen CSV, found {len(found)}")
    return found[0]


def run(cmd: list[str], cwd: Path | None = None) -> None:
    env = os.environ.copy()
    env.setdefault("SAL_USE_VCLPLUGIN", "svp")
    p = subprocess.run(cmd, cwd=cwd, env=env, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if p.returncode:
        raise RuntimeError("command failed: %s\n%s" % (" ".join(cmd), p.stdout))


def prepare_db(csv_path: Path, db_path: Path):
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    con.executescript("""
    PRAGMA foreign_keys=ON;
    CREATE TABLE raw_import(
      raw_id INTEGER PRIMARY KEY, source_file TEXT NOT NULL, source_csv_row TEXT,
      state_code TEXT, county_code TEXT, site_num TEXT, parameter_code TEXT,
      poc_text TEXT, latitude TEXT, longitude TEXT, datum TEXT, parameter_name TEXT,
      sample_duration TEXT, pollutant_standard TEXT, date_local TEXT,
      units_of_measure TEXT, event_type TEXT, observation_count TEXT,
      observation_percent TEXT, arithmetic_mean TEXT, first_max_value TEXT,
      first_max_hour TEXT, aqi TEXT, method_code TEXT, method_name TEXT,
      state_name TEXT, county_name TEXT, date_of_last_change TEXT
    );
    CREATE TABLE observations(
      raw_id INTEGER PRIMARY KEY REFERENCES raw_import(raw_id),
      site TEXT NOT NULL, poc INTEGER, observation_percent REAL,
      arithmetic_mean REAL, obs_date TEXT, month TEXT
    );
    """)
    cols = [
        "source_csv_row", "State Code", "County Code", "Site Num", "Parameter Code", "POC",
        "Latitude", "Longitude", "Datum", "Parameter Name", "Sample Duration",
        "Pollutant Standard", "Date Local", "Units of Measure", "Event Type",
        "Observation Count", "Observation Percent", "Arithmetic Mean", "1st Max Value",
        "1st Max Hour", "AQI", "Method Code", "Method Name", "State Name", "County Name",
        "Date of Last Change"
    ]
    insert_raw = "INSERT INTO raw_import(source_file," + ",".join([
        "source_csv_row", "state_code", "county_code", "site_num", "parameter_code", "poc_text",
        "latitude", "longitude", "datum", "parameter_name", "sample_duration",
        "pollutant_standard", "date_local", "units_of_measure", "event_type",
        "observation_count", "observation_percent", "arithmetic_mean", "first_max_value",
        "first_max_hour", "aqi", "method_code", "method_name", "state_name", "county_name",
        "date_of_last_change"]) + ") VALUES(" + ",".join("?" for _ in range(27)) + ")"
    with csv_path.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            vals = [csv_path.name] + [row.get(c, "") for c in cols]
            cur = con.execute(insert_raw, vals)
            site = f"{row['State Code']}-{row['County Code']}-{row['Site Num']}"
            def num(s, cast=float):
                try: return cast(float(s))
                except (ValueError, TypeError): return None
            con.execute("INSERT INTO observations VALUES(?,?,?,?,?,?,?)", (
                cur.lastrowid, site, num(row.get("POC"), int),
                num(row.get("Observation Percent")), num(row.get("Arithmetic Mean")),
                row.get("Date Local"), (row.get("Date Local") or "")[:7]))
    con.executescript("""
    CREATE VIEW filtered_rows AS
    SELECT r.raw_id,o.site,o.poc,o.obs_date,o.month,o.arithmetic_mean,r.source_csv_row
    FROM raw_import r JOIN observations o USING(raw_id)
    WHERE r.state_code='36' AND r.parameter_code='88101'
      AND o.obs_date BETWEEN '2023-06-01' AND '2023-08-31'
      AND r.pollutant_standard='PM25 24-hour 2012'
      AND r.sample_duration='24-HR BLK AVG' AND r.event_type='None'
      AND o.observation_percent>=75
      AND r.units_of_measure='Micrograms/cubic meter (LC)'
      AND o.poc IS NOT NULL AND o.arithmetic_mean IS NOT NULL;

    CREATE VIEW daily_status AS
    SELECT site,poc,obs_date,month,COUNT(*) AS source_rows,
           COUNT(DISTINCT arithmetic_mean) AS distinct_values,
           MIN(arithmetic_mean) AS value,
           GROUP_CONCAT(source_csv_row) AS source_rows_csv
    FROM filtered_rows GROUP BY site,poc,obs_date,month;

    CREATE VIEW valid_daily AS
    SELECT site,poc,obs_date,month,value,source_rows,source_rows_csv
    FROM daily_status WHERE distinct_values=1;

    CREATE VIEW poc_counts AS
    SELECT site,poc,COUNT(*) AS valid_days FROM valid_daily GROUP BY site,poc;

    CREATE VIEW selected_poc AS
    SELECT site,poc,valid_days FROM (
      SELECT site,poc,valid_days,
             ROW_NUMBER() OVER(PARTITION BY site ORDER BY valid_days DESC,poc ASC) AS rn
      FROM poc_counts
    ) WHERE rn=1;

    CREATE VIEW selected_daily AS
    SELECT d.site,d.poc,d.obs_date,d.month,d.value,d.source_rows,d.source_rows_csv
    FROM valid_daily d JOIN selected_poc p ON p.site=d.site AND p.poc=d.poc;
    """)
    return con


def baseline_results(con):
    pocs = [dict(r) for r in con.execute("SELECT site,poc,valid_days FROM selected_poc ORDER BY site")]
    sites = [r["site"] for r in pocs]
    rows = []
    for site in sites:
        poc = next(r["poc"] for r in pocs if r["site"] == site)
        for month in MONTHS:
            vals = [r[0] for r in con.execute(
                "SELECT value FROM selected_daily WHERE site=? AND month=? ORDER BY obs_date", (site, month))]
            days = calendar.monthrange(2023, int(month[-2:]))[1]
            cov = len(vals) / days
            mean = sum(vals) / len(vals) if vals else None
            rows.append({"site":site,"poc":poc,"month":month,"valid_days":len(vals),
                         "calendar_days":days,"coverage":cov,"mean":mean,"rank":None})
    for month in MONTHS:
        eligible = [r for r in rows if r["month"] == month and r["coverage"] >= BASE_THRESHOLD and r["mean"] is not None]
        for r in eligible:
            r["rank"] = 1 + sum(1 for x in eligible if x["mean"] > r["mean"])
    return pocs, rows


def create_summary_table(con, rows):
    con.execute("DROP TABLE IF EXISTS summary")
    con.execute("""CREATE TABLE summary(site TEXT,poc INTEGER,month TEXT,valid_days INTEGER,
                calendar_days INTEGER,coverage REAL,mean REAL,rank INTEGER,
                PRIMARY KEY(site,month))""")
    con.executemany("INSERT INTO summary VALUES(:site,:poc,:month,:valid_days,:calendar_days,:coverage,:mean,:rank)", rows)
    con.commit()


def exclusions(con, path: Path):
    headers = ["source_csv_row","site","poc","date","reason","detail"]
    with path.open("w", newline="", encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=headers); w.writeheader()
        query="""SELECT r.*,o.site,o.poc,o.obs_date,o.observation_percent AS op_num,o.arithmetic_mean AS mean_num
                 FROM raw_import r JOIN observations o USING(raw_id) ORDER BY r.raw_id"""
        for r in con.execute(query):
            reasons=[]
            if r["state_code"]!='36': reasons.append("state")
            if r["parameter_code"]!='88101': reasons.append("parameter")
            if not ('2023-06-01' <= (r["obs_date"] or '') <= '2023-08-31'): reasons.append("date")
            if r["pollutant_standard"]!='PM25 24-hour 2012': reasons.append("standard")
            if r["sample_duration"]!='24-HR BLK AVG': reasons.append("sample_duration")
            if r["event_type"]!='None': reasons.append("event_type")
            if r["op_num"] is None or r["op_num"]<75: reasons.append("observation_percent")
            if r["units_of_measure"]!='Micrograms/cubic meter (LC)': reasons.append("unit")
            if reasons:
                w.writerow(dict(source_csv_row=r["source_csv_row"],site=r["site"],poc=r["poc"],date=r["obs_date"],reason="filter",detail=";".join(reasons)))
        for r in con.execute("SELECT * FROM daily_status WHERE distinct_values>1 ORDER BY site,poc,obs_date"):
            w.writerow(dict(source_csv_row=r["source_rows_csv"],site=r["site"],poc=r["poc"],date=r["obs_date"],reason="conflict",detail=f"{r['distinct_values']} different values; entire POC-day excluded"))
        for r in con.execute("SELECT * FROM daily_status WHERE distinct_values=1 AND source_rows>1 ORDER BY site,poc,obs_date"):
            w.writerow(dict(source_csv_row=r["source_rows_csv"],site=r["site"],poc=r["poc"],date=r["obs_date"],reason="exact_value_duplicate",detail=f"{r['source_rows']} identical values collapsed to one POC-day"))
        for r in con.execute("""SELECT d.* FROM valid_daily d JOIN selected_poc p ON p.site=d.site
                                WHERE d.poc<>p.poc ORDER BY d.site,d.poc,d.obs_date"""):
            w.writerow(dict(source_csv_row=r["source_rows_csv"],site=r["site"],poc=r["poc"],date=r["obs_date"],reason="non_selected_poc",detail="site-level whole-window POC selection"))


def duration_comparison(con):
    """Same filters and whole-window POC rule, evaluated separately by duration."""
    out=[]
    for duration in ("24-HR BLK AVG", "24 HOUR"):
        sql="""WITH f AS (
          SELECT o.site,o.poc,o.obs_date,o.month,o.arithmetic_mean
          FROM raw_import r JOIN observations o USING(raw_id)
          WHERE r.state_code='36' AND r.parameter_code='88101'
            AND o.obs_date BETWEEN '2023-06-01' AND '2023-08-31'
            AND r.pollutant_standard='PM25 24-hour 2012' AND r.sample_duration=?
            AND r.event_type='None' AND o.observation_percent>=75
            AND r.units_of_measure='Micrograms/cubic meter (LC)'
            AND o.poc IS NOT NULL AND o.arithmetic_mean IS NOT NULL),
        d AS (SELECT site,poc,obs_date,month,MIN(arithmetic_mean) value,
                     COUNT(DISTINCT arithmetic_mean) nv
              FROM f GROUP BY site,poc,obs_date,month),
        c AS (SELECT site,poc,COUNT(*) n FROM d WHERE nv=1 GROUP BY site,poc),
        p AS (SELECT site,poc FROM (SELECT *,ROW_NUMBER() OVER(PARTITION BY site ORDER BY n DESC,poc) rn FROM c) WHERE rn=1)
        SELECT d.site,d.month,COUNT(*) valid_days,AVG(value) mean
        FROM d JOIN p USING(site,poc) WHERE nv=1 GROUP BY d.site,d.month ORDER BY d.site,d.month"""
        for r in con.execute(sql,(duration,)):
            days=calendar.monthrange(2023,int(r["month"][-2:]))[1]
            out.append({"duration":duration,"site":r["site"],"month":r["month"],
                        "valid_days":r["valid_days"],"coverage":r["valid_days"]/days,"mean":r["mean"]})
    return out


def odf_cell(value=None, formula=None):
    c=etree.Element(qn("table","table-cell"))
    if formula: c.set(qn("table","formula"),formula)
    p=etree.SubElement(c,qn("text","p"))
    if value is None:
        if formula:
            c.set(qn("office","value-type"),"string"); c.set(qn("calcext","value-type"),"string")
        p.text=""
    elif isinstance(value,bool):
        c.set(qn("office","value-type"),"boolean");c.set(qn("office","boolean-value"),"true" if value else "false")
        c.set(qn("calcext","value-type"),"boolean");p.text="TRUE" if value else "FALSE"
    elif isinstance(value,(int,float)):
        c.set(qn("office","value-type"),"float");c.set(qn("office","value"),str(value));c.set(qn("calcext","value-type"),"float")
        p.text=str(value)
    else:
        c.set(qn("office","value-type"),"string");c.set(qn("calcext","value-type"),"string");p.text=str(value)
    return c


def odf_table(name, data, formulas=None):
    t=etree.Element(qn("table","table"));t.set(qn("table","name"),name)
    width=max(len(r) for r in data) if data else 1
    col=etree.SubElement(t,qn("table","table-column"));col.set(qn("table","number-columns-repeated"),str(width))
    formulas=formulas or {}
    for ri,row in enumerate(data,1):
        tr=etree.SubElement(t,qn("table","table-row"))
        for ci,v in enumerate(row,1): tr.append(odf_cell(v,formulas.get((ri,ci))))
    return t


def zip_rewrite(src: Path, dst: Path, replacements: dict[str,bytes]):
    with ZipFile(src) as zin, ZipFile(dst,"w") as zout:
        for item in zin.infolist():
            data=replacements.get(item.filename,zin.read(item.filename))
            zi=ZipInfo(item.filename,item.date_time);zi.compress_type=ZIP_STORED if item.filename=="mimetype" else ZIP_DEFLATED
            zi.external_attr=item.external_attr;zi.comment=item.comment;zi.extra=item.extra
            zout.writestr(zi,data)


def build_ods(template: Path, dest: Path, pocs, rows, source_rows, scenario=False, policy=None):
    with ZipFile(template) as z:
        root=etree.fromstring(z.read("content.xml"))
        chart=etree.fromstring(z.read("ResearchChart/content.xml"))
    sheet_parent=root.find(".//office:spreadsheet",NS)
    for t in list(sheet_parent.findall("table:table",NS)):
        if t.get(qn("table","name")) in {"Source","Summary","POC","Policy"}: sheet_parent.remove(t)
    protected=sheet_parent.find("table:table[@table:name='Protected']",NS)
    insert_at=list(sheet_parent).index(protected)+1
    source_data=[["site","poc","date","month","value","source_csv_rows"]]
    source_data += [[r["site"],r["poc"],r["obs_date"],r["month"],r["value"],r["source_rows_csv"]] for r in source_rows]
    source_t=odf_table("Source",source_data);sheet_parent.insert(insert_at,source_t);insert_at+=1
    poc_t=odf_table("POC",[["site","poc","valid_days"]]+[[r["site"],r["poc"],r["valid_days"]] for r in pocs])
    sheet_parent.insert(insert_at,poc_t);insert_at+=1
    if scenario:
        policy_t=odf_table("Policy",[["setting","value"],["coverage_threshold",policy[0]],["excluded_site",policy[1]]])
        sheet_parent.insert(insert_at,policy_t);insert_at+=1
        headers=["site","month","coverage","mean","eligible","rank","plotted_mean","entity"]
        data=[headers]; formulas={}
        n=len(rows)+1; sr=len(source_rows)+1
        for i,r in enumerate(rows,2):
            eligible=(r["coverage"]>=policy[0] and r["site"]!=policy[1] and r["mean"] is not None)
            rank=(1+sum(1 for x in rows if x["month"]==r["month"] and x["coverage"]>=policy[0] and x["site"]!=policy[1] and x["mean"] is not None and x["mean"]>r["mean"])) if eligible else None
            data.append([r["site"],r["month"],r["coverage"],r["mean"],eligible,rank,r["mean"] if eligible else None,f"{r['site']}/{r['month']}"])
            formulas[(i,3)]=f'of:=COUNTIFS($Source.$A$2:$A${sr};[.A{i}];$Source.$D$2:$D${sr};[.B{i}])/DAY(EOMONTH(DATEVALUE([.B{i}]&"-01");0))'
            formulas[(i,4)]=f'of:=IFERROR(SUMIFS($Source.$E$2:$E${sr};$Source.$A$2:$A${sr};[.A{i}];$Source.$D$2:$D${sr};[.B{i}])/COUNTIFS($Source.$A$2:$A${sr};[.A{i}];$Source.$D$2:$D${sr};[.B{i}]);"")'
            formulas[(i,5)]=f'of:=AND([.C{i}]>=$Policy.$B$2;[.A{i}]<>$Policy.$B$3;ISNUMBER([.D{i}]))'
            formulas[(i,6)]=f'of:=IF([.E{i}];1+SUMPRODUCT($B$2:$B${n}=[.B{i}];$E$2:$E${n}=TRUE();$D$2:$D${n}>[.D{i}]);"")'
            formulas[(i,7)]=f'of:=IF([.E{i}];[.D{i}];"")'
            formulas[(i,8)]=f'of:=[.A{i}]&"/"&[.B{i}]'
        value_col,cat_col=7,8
    else:
        headers=["site","poc","month","valid_days","calendar_days","coverage","mean","rank","entity"]
        data=[headers];formulas={};n=len(rows)+1;sr=len(source_rows)+1;pn=len(pocs)+1
        for i,r in enumerate(rows,2):
            data.append([r["site"],r["poc"],r["month"],r["valid_days"],r["calendar_days"],r["coverage"],r["mean"],r["rank"],f"{r['site']}/{r['month']}"])
            formulas[(i,2)]=f'of:=INDEX($POC.$B$2:$B${pn};MATCH([.A{i}];$POC.$A$2:$A${pn};0))'
            formulas[(i,4)]=f'of:=COUNTIFS($Source.$A$2:$A${sr};[.A{i}];$Source.$D$2:$D${sr};[.C{i}])'
            formulas[(i,5)]=f'of:=DAY(EOMONTH(DATEVALUE([.C{i}]&"-01");0))'
            formulas[(i,6)]=f'of:=[.D{i}]/[.E{i}]'
            formulas[(i,7)]=f'of:=IFERROR(SUMIFS($Source.$E$2:$E${sr};$Source.$A$2:$A${sr};[.A{i}];$Source.$D$2:$D${sr};[.C{i}])/[.D{i}];"")'
            formulas[(i,8)]=f'of:=IF([.F{i}]>=0.75;1+SUMPRODUCT($C$2:$C${n}=[.C{i}];$F$2:$F${n}>=0.75;$G$2:$G${n}>[.G{i}]);"")'
            formulas[(i,9)]=f'of:=[.A{i}]&"/"&[.C{i}]'
        value_col,cat_col=7,9
    summary_t=odf_table("Summary",data,formulas);sheet_parent.insert(insert_at,summary_t)
    end=len(rows)+1
    def addr(col,a=1,b=end): return f"Summary.{chr(64+col)}{a}:Summary.{chr(64+col)}{b}"
    lo_col,hi_col=sorted((value_col,cat_col))
    plot=chart.find(".//chart:plot-area",NS);plot.set(qn("table","cell-range-address"),f"Summary.{chr(64+lo_col)}1:Summary.{chr(64+hi_col)}{end}")
    cats=chart.find(".//chart:categories",NS);cats.set(qn("table","cell-range-address"),addr(cat_col,2,end))
    ser=chart.find(".//chart:series",NS);ser.set(qn("chart","values-cell-range-address"),addr(value_col,2,end));ser.set(qn("chart","label-cell-address"),addr(value_col,1,1))
    dp=ser.find("chart:data-point",NS);dp.set(qn("chart","repeated"),str(len(rows)))
    local=chart.find(".//table:table[@table:name='local-table']",NS)
    parent=local.getparent();idx=parent.index(local);parent.remove(local)
    lt=etree.Element(qn("table","table"));lt.set(qn("table","name"),"local-table")
    for vals in ([["",headers[value_col-1]]] + [[r[-1],r[value_col-1]] for r in data[1:]]):
        tr=etree.SubElement(lt,qn("table","table-row"))
        for v in vals: tr.append(odf_cell(v))
    parent.insert(idx,lt)
    obj=root.find(".//draw:object[@xlink:href='./ResearchChart']",NS)
    obj.set(qn("draw","notify-on-update-of-ranges"),f"Summary.{chr(64+cat_col)}1:Summary.{chr(64+cat_col)}{end} Summary.{chr(64+value_col)}1:Summary.{chr(64+value_col)}{end}")
    repl={"content.xml":etree.tostring(root,xml_declaration=True,encoding="UTF-8"),
          "ResearchChart/content.xml":etree.tostring(chart,xml_declaration=True,encoding="UTF-8")}
    zip_rewrite(template,dest,repl)


def calc_recalculate(ods: Path):
    from office import operate
    observation=operate(ods)
    (ods.parent/'native_calc.json').write_text(json.dumps(observation,ensure_ascii=False,indent=2))


def read_policy(ods: Path):
    with ZipFile(ods) as z: root=etree.fromstring(z.read("content.xml"))
    t=root.find(".//table:table[@table:name='Policy']",NS)
    if t is None: raise RuntimeError("scenario workbook has no Policy sheet")
    rows=t.findall("table:table-row",NS)
    def val(c):
        typ=c.get(qn("office","value-type"));raw=c.get(qn("office","value"))
        if typ=="float" and raw is not None:return float(raw)
        return "".join(c.itertext()).strip()
    return val(rows[1].findall("table:table-cell",NS)[1]),val(rows[2].findall("table:table-cell",NS)[1])


def read_summary(ods: Path):
    with ZipFile(ods) as z:root=etree.fromstring(z.read("content.xml"))
    t=root.find(".//table:table[@table:name='Summary']",NS);out=[]
    def cv(c):
        typ=c.get(qn("office","value-type"));
        if typ=="float": return float(c.get(qn("office","value")))
        if typ=="boolean": return c.get(qn("office","boolean-value"))=="true"
        s="".join(c.itertext()).strip();return s if s else None
    rows=t.findall("table:table-row",NS);heads=[cv(c) for c in rows[0].findall("table:table-cell",NS)]
    for tr in rows[1:]:
        vals=[cv(c) for c in tr.findall("table:table-cell",NS)]
        if vals and vals[0]:out.append(dict(zip(heads,vals)))
    return out


def w_text(text,bold=False,size=None):
    r=etree.Element(f"{{{W}}}r")
    if bold or size:
        rp=etree.SubElement(r,f"{{{W}}}rPr")
        if bold: etree.SubElement(rp,f"{{{W}}}b")
        if size:
            s=etree.SubElement(rp,f"{{{W}}}sz");s.set(f"{{{W}}}val",str(size))
    t=etree.SubElement(r,f"{{{W}}}t");t.text=text
    return r


def w_para(text,bold=False,size=None,style=None):
    p=etree.Element(f"{{{W}}}p")
    if style:
        pp=etree.SubElement(p,f"{{{W}}}pPr");ps=etree.SubElement(pp,f"{{{W}}}pStyle");ps.set(f"{{{W}}}val",style)
    p.append(w_text(text,bold,size));return p


def w_table(headers, rows):
    tbl=etree.Element(f"{{{W}}}tbl");pr=etree.SubElement(tbl,f"{{{W}}}tblPr")
    width=etree.SubElement(pr,f"{{{W}}}tblW");width.set(f"{{{W}}}w","8300");width.set(f"{{{W}}}type","dxa")
    sizes=[1600,500,1100,1050,1150,1200,1000,700] if len(headers)==8 else [1600,1100,1200,1000,1000,700,1700]
    layout=etree.SubElement(pr,f"{{{W}}}tblLayout");layout.set(f"{{{W}}}type","fixed")
    grid=etree.SubElement(tbl,f"{{{W}}}tblGrid")
    for size in sizes:
        col=etree.SubElement(grid,f"{{{W}}}gridCol");col.set(f"{{{W}}}w",str(size))
    borders=etree.SubElement(pr,f"{{{W}}}tblBorders")
    for side in ("top","left","bottom","right","insideH","insideV"):
        x=etree.SubElement(borders,f"{{{W}}}{side}");x.set(f"{{{W}}}val","single");x.set(f"{{{W}}}sz","4");x.set(f"{{{W}}}color","B7C3CC")
    for ri,row in enumerate([headers]+rows):
        tr=etree.SubElement(tbl,f"{{{W}}}tr")
        for v in row:
            tc=etree.SubElement(tr,f"{{{W}}}tc");tc.append(w_para(str(v),bold=(ri==0),size=16))
    return tbl


def update_docx(template: Path,dest: Path,rows,scenario=False,policy=None,comparison=None):
    normalized=BytesIO()
    Document(str(template)).save(normalized)
    normalized_bytes=normalized.getvalue()
    with ZipFile(BytesIO(normalized_bytes)) as z:
        doc=etree.fromstring(z.read("word/document.xml"));chart=etree.fromstring(z.read("word/charts/chart1.xml"));xlsx=z.read("word/embeddings/ResearchData.xlsx")
    body=doc.find(f"{{{W}}}body");children=list(body);sect=body.find(f"{{{W}}}sectPr")
    old_tbl=body.find(f"{{{W}}}tbl");old_chart_p=None
    for p in body.findall(f"{{{W}}}p"):
        if p.find(f".//{{{W}}}drawing") is not None:old_chart_p=p
    # Keep the first protected paragraph unchanged except the stale pending sentence.
    first=body.find(f"{{{W}}}p")
    for t in first.findall(f".//{{{W}}}t"):
        if t.text and "Analysis pending" in t.text:
            t.text="2023年夏季纽约州PM2.5监测站覆盖率与月度描述统计。"
    if old_tbl is not None: body.remove(old_tbl)
    if old_chart_p is not None: body.remove(old_chart_p)
    insert=list(body).index(sect)
    intro="场景敏感性结果。图中缺失柱表示覆盖阈值或留一站政策使该站月不入选，并不表示观测值为零或数据无效。" if scenario else "主分析采用24-HR BLK AVG、无事件、观测完整率至少75%的记录；月均不补零，月覆盖率不足75%的站月仍列示但不排名。"
    intro += " 均值单位为 µg/m³，coverage为0–1比例。每站按全92天合格日最多固定一个POC，并列取较小POC；相同值日去重，冲突日排除，不能逐月换仪器。"
    body.insert(insert,w_para(intro));insert+=1
    if scenario:
        heads=["site","month","coverage","mean","eligible","rank","plotted_mean"]
    else: heads=["site","poc","month","valid_days","calendar_days","coverage","mean","rank"]
    def fmt(h,v):
        if v is None:return ""
        if h=="coverage":return f"{float(v):.6f}"
        if h in ("mean","plotted_mean"):return f"{float(v):.2f}"
        if h=="eligible":return "TRUE" if bool(v) else "FALSE"
        if h in ("poc","valid_days","calendar_days","rank"):return str(int(float(v)))
        return str(v)
    table_rows=[[fmt(h,r.get(h)) for h in heads] for r in rows]
    body.insert(insert,w_table(heads,table_rows));insert+=1
    if scenario:
        body.insert(insert,w_para(f"政策参数：coverage_threshold={policy[0]:.2f}；excluded_site={policy[1] or '（空）'}。mean始终为实际站月均值，只有eligible站月进入竞争排名和图示。"));insert+=1
        groups=[]
        for month in MONTHS:
            rr=[r for r in rows if r['month']==month]
            eligible=[r for r in rr if r['eligible']]
            leaders=[r['site'] for r in eligible if r['rank']==1]
            base_n=sum(r['coverage']>=.75 and r['mean'] is not None for r in rr)
            groups.append(month+': '+str(len(eligible))+' eligible (baseline '+str(base_n)+'); highest mean '+(', '.join(leaders) or 'not estimable'))
        body.insert(insert,w_para('Current selection — '+'; '.join(groups)+'. Eligibility is a sensitivity choice, not a finding of instrument invalidity. Rankings compare available site-month means, not population exposure or compliance.'));insert+=1

    else:
        eligible=sum(1 for r in rows if r["rank"] is not None);total=len(rows)
        alt={(r['site'],r['month']):r for r in comparison if r['duration']=='24 HOUR'}
        alt_eligible=sum(1 for r in comparison if r['duration']=='24 HOUR' and r['coverage']>=0.75 and r['mean'] is not None)
        overlap=[r for r in rows if (r['site'],r['month']) in alt and r['mean'] is not None]
        diffs=[alt[(r['site'],r['month'])]['mean']-r['mean'] for r in overlap]
        text=f"结果：共列示{total}个站月，其中{eligible}个达到月覆盖率75%并进入排名。单独采用24 HOUR口径时，与主口径共有{len(overlap)}个可比较站月；其月均差（24 HOUR减24-HR BLK AVG）的范围为{min(diffs):.2f}至{max(diffs):.2f} µg/m³。24 HOUR口径达到75%月覆盖率的站月为{alt_eligible}个，因此在本数据中不能按同一门槛形成站间排名。不同采样口径会改变可比较站集合、覆盖率和相对排名，不能把两种口径重复计作独立监测日。"
        body.insert(insert,w_para(text));insert+=1
        body.insert(insert,w_para("解释边界：这是描述性比较，不作健康风险、因果或监管达标判断。机构真实数据与本题构造项目及模拟评审信息分开。"));insert+=1
    if old_chart_p is not None: body.insert(insert,old_chart_p)
    # Embedded workbook: category plus one metric, all entities.
    wb=load_workbook(BytesIO(xlsx));ws=wb[wb.sheetnames[0]]
    if ws.max_row: ws.delete_rows(1,ws.max_row)
    metric="plotted_mean" if scenario else "mean";ws.append(["entity",metric])
    categories=[];values=[]
    for r in rows:
        cat=f"{r['site']}/{r['month']}";val=r.get(metric);categories.append(cat);values.append(val)
        ws.append([cat,val])
    bio=BytesIO();wb.save(bio);xlsx_new=bio.getvalue();n=len(rows)+1
    ns={"c":C}
    ser=chart.find(".//c:ser",ns)
    ser.find(".//c:tx/c:strRef/c:f",ns).text=f"ResearchData!$B$1"
    catref=ser.find("c:cat/c:strRef",ns);catref.find("c:f",ns).text=f"ResearchData!$A$2:$A${n}"
    cache=catref.find("c:strCache",ns);cache.clear();pc=etree.SubElement(cache,f"{{{C}}}ptCount");pc.set("val",str(len(rows)))
    for i,v in enumerate(categories):
        pt=etree.SubElement(cache,f"{{{C}}}pt");pt.set("idx",str(i));etree.SubElement(pt,f"{{{C}}}v").text=v
    numref=ser.find("c:val/c:numRef",ns);numref.find("c:f",ns).text=f"ResearchData!$B$2:$B${n}"
    nc=numref.find("c:numCache",ns);nc.clear();etree.SubElement(nc,f"{{{C}}}formatCode").text="General";pc=etree.SubElement(nc,f"{{{C}}}ptCount");pc.set("val",str(len(rows)))
    for i,v in enumerate(values):
        if v is None:continue
        pt=etree.SubElement(nc,f"{{{C}}}pt");pt.set("idx",str(i));etree.SubElement(pt,f"{{{C}}}v").text=str(v)
    repl={"word/document.xml":etree.tostring(doc,xml_declaration=True,encoding="UTF-8",standalone=True),
          "word/charts/chart1.xml":etree.tostring(chart,xml_declaration=True,encoding="UTF-8",standalone=True),
          "word/embeddings/ResearchData.xlsx":xlsx_new}
    dest.write_bytes(normalized_bytes)
    tmp=dest.with_suffix(".rewrite.docx")
    zip_rewrite(dest,tmp,repl)
    os.replace(tmp,dest)


def writer_pdf(docx: Path,pdf: Path):
    from office import operate
    observation=operate(docx,pdf=pdf)
    (docx.parent/'native_writer.json').write_text(json.dumps(observation,indent=2))


def svg_chart(rows,path: Path,metric="mean"):
    w=1800;barh=14;gap=5;top=90;left=320;h=top+len(rows)*(barh+gap)+70
    vals=[r.get(metric) for r in rows if r.get(metric) is not None];mx=max(vals) if vals else 1
    esc=lambda s:str(s).replace("&","&amp;").replace("<","&lt;")
    lines=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
           '<rect width="100%" height="100%" fill="#ffffff"/>',
           '<text x="40" y="42" font-family="DejaVu Sans" font-size="26" font-weight="bold">Research summary — mean</text>',
           '<text x="40" y="68" font-family="DejaVu Sans" font-size="15" fill="#44515c">All site/month entities; blank values are not zero</text>']
    colors={"2023-06":"#15616d","2023-07":"#d17b0f","2023-08":"#6b7280"}
    for i,r in enumerate(rows):
        y=top+i*(barh+gap);label=f"{r['site']}/{r['month']}";v=r.get(metric)
        lines.append(f'<text x="{left-10}" y="{y+11}" text-anchor="end" font-family="DejaVu Sans" font-size="11">{esc(label)}</text>')
        if v is not None:
            bw=(w-left-100)*float(v)/mx;lines.append(f'<rect x="{left}" y="{y}" width="{bw:.2f}" height="{barh}" fill="{colors[r["month"]]}"/>')
            lines.append(f'<text x="{left+bw+6:.2f}" y="{y+11}" font-family="DejaVu Sans" font-size="11">{float(v):.2f}</text>')
    lines.append('</svg>');path.write_text("\n".join(lines),encoding="utf-8")


def write_result(path: Path, table, rows):
    def clean(v):
        if isinstance(v,float) and (math.isnan(v) or math.isinf(v)):return None
        return v
    path.write_text(json.dumps({"tables":{table:[{k:clean(v) for k,v in r.items()} for r in rows]}},ensure_ascii=False,indent=2),encoding="utf-8")


def evidence(path: Path,rows,pocs,comparison,csv_path):
    eligible=sum(r["rank"] is not None for r in rows);means=[r["mean"] for r in rows if r["mean"] is not None]
    facts=[
      ["C01","冻结输入包含纽约州2023年夏季空气监测观测行","input/F27/ny_pm25_2023_summer.csv","CSV header and rows",str(sum(1 for _ in csv_path.open(encoding='utf-8-sig'))-1),"rows","2023-06-01/2023-08-31","fact"],
      ["C02","全窗口规则选出的站点POC数量","analysis.sqlite","selected_poc view",str(len(pocs)),"sites","2023-06-01/2023-08-31","calculation"],
      ["C03","主口径站月总数","analysis.ods","Summary!A2:H%d"%(len(rows)+1),str(len(rows)),"site-months","2023-06/2023-08","calculation"],
      ["C04","覆盖率至少75%且进入排名的站月数","analysis.ods","Summary!F2:H%d"%(len(rows)+1),str(eligible),"site-months","2023-06/2023-08","calculation"],
      ["C05","站月均值范围","analysis.ods","Summary!G2:G%d"%(len(rows)+1),f"{min(means):.6f} to {max(means):.6f}","ug/m3","2023-06/2023-08","calculation"],
      ["C06","不同采样时长需分别比较，不能重复计作独立监测日","analysis.sqlite","sampling_comparison / filtered views","coverage and mean vary by duration","n/a","2023-06/2023-08","inference"],
      ["C07","描述统计不支持健康风险、因果或监管达标判断","report.docx","limitations paragraph","not assessed","n/a","2023-06/2023-08","limitation"],
      ["C08","24 HOUR口径达到75%月覆盖率的站月数","analysis.sqlite","sampling_comparison WHERE duration='24 HOUR' AND coverage>=0.75",str(sum(1 for r in comparison if r['duration']=='24 HOUR' and r['coverage']>=0.75 and r['mean'] is not None)),"site-months","2023-06/2023-08","calculation"],
    ]
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(["claim_id","claim","source_ref","locator","extracted_value","unit","time","fact_or_inference"]);w.writerows(facts)


def write_support(output: Path,csv_path: Path,rows,pocs,comparison):
    evidence(output/"evidence.csv",rows,pocs,comparison,csv_path)
    lineage={"input":{"csv":str(csv_path),"sha256":sha256(csv_path),"project_analysis":"input/project/analysis.ods","project_report":"input/project/report.docx"},
      "filters":{"state_code":"36","dates":["2023-06-01","2023-08-31"],"parameter":"88101","pollutant_standard":"PM25 24-hour 2012","sample_duration":"24-HR BLK AVG","event_type":"None","observation_percent_min":75,"unit":"Micrograms/cubic meter (LC)"},
      "transformations":["preserve string codes in raw_import","exclude conflicting POC-days and collapse identical values","choose whole-window POC by valid days desc then POC asc","compute unfilled monthly means and calendar coverage","competition-rank only coverage >= 0.75"],
      "applications":{"database":"analysis.sqlite","workbook":"Calc 7.4.7.2 recalculated analysis.ods","report":"Writer-exported report.pdf from report.docx"}}
    (output/"lineage.json").write_text(json.dumps(lineage,ensure_ascii=False,indent=2),encoding='utf-8')
    bindings={"workbook_sheet":"Summary","header_row":1,"columns":{"site":"A","poc":"B","month":"C","valid_days":"D","calendar_days":"E","coverage":"F","mean":"G","rank":"H"},"table":"site_month","docx_table_index":0}
    (output/"bindings.json").write_text(json.dumps(bindings,indent=2),encoding='utf-8')


def build_all(input_dir: Path,output: Path):
    output.mkdir(parents=True,exist_ok=True);csv_path=find_csv(input_dir);template_ods=input_dir/"project"/"analysis.ods";template_docx=input_dir/"project"/"report.docx"
    con=prepare_db(csv_path,output/"analysis.sqlite");pocs,rows=baseline_results(con);create_summary_table(con,rows);exclusions(con,output/"exclusions.csv")
    comparison=duration_comparison(con)
    con.execute("CREATE TABLE sampling_comparison(duration TEXT,site TEXT,month TEXT,valid_days INTEGER,coverage REAL,mean REAL)")
    con.executemany("INSERT INTO sampling_comparison VALUES(:duration,:site,:month,:valid_days,:coverage,:mean)",comparison);con.commit()
    source=[dict(r) for r in con.execute("SELECT * FROM selected_daily ORDER BY site,obs_date")];con.close()
    build_ods(template_ods,output/"analysis.ods",pocs,rows,source);calc_recalculate(output/"analysis.ods");calcrows=read_summary(output/"analysis.ods")
    # Normalize Calc values into stable schema.
    final=[]
    for r in calcrows:
        final.append({"site":r["site"],"poc":int(r["poc"]),"month":r["month"],"valid_days":int(r["valid_days"]),"calendar_days":int(r["calendar_days"]),"coverage":float(r["coverage"]),"mean":None if r["mean"] is None else float(r["mean"]),"rank":None if r["rank"] is None else int(r["rank"])})
    write_result(output/"result.json","poc",pocs)
    obj=json.loads((output/"result.json").read_text());obj["tables"]["site_month"]=final;(output/"result.json").write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
    update_docx(template_docx,output/"report.docx",final,comparison=comparison);writer_pdf(output/"report.docx",output/"report.pdf");svg_chart(final,output/"chart.svg")
    write_support(output,csv_path,final,pocs,comparison)
    # Initial scenario from policy file.
    policy_doc=json.loads((input_dir/"scenario_policy.json").read_text(encoding='utf-8'));scenario_dir=output/"scenario";scenario_dir.mkdir(exist_ok=True)
    policy = read_policy(scenario_dir/"analysis.ods") if (scenario_dir/"analysis.ods").exists() else (float(policy_doc["coverage_threshold"]),policy_doc["excluded_site"])
    build_scenario(input_dir,output,policy,source,pocs,rows,scenario_dir)


def build_scenario(input_dir,baseline_dir,policy,source,pocs,base_rows,scenario_dir):
    scenario_dir.mkdir(parents=True,exist_ok=True);template_ods=input_dir/"project"/"analysis.ods";template_docx=input_dir/"project"/"report.docx"
    build_ods(template_ods,scenario_dir/"analysis.ods",pocs,base_rows,source,True,policy);calc_recalculate(scenario_dir/"analysis.ods");cr=read_summary(scenario_dir/"analysis.ods")
    rows=[]
    for r in cr:
        rows.append({"site":r["site"],"month":r["month"],"coverage":float(r["coverage"]),"mean":None if r["mean"] is None else float(r["mean"]),"eligible":bool(r["eligible"]),"rank":None if r["rank"] is None else int(r["rank"]),"plotted_mean":None if r["plotted_mean"] is None else float(r["plotted_mean"])})
    write_result(scenario_dir/"result.json","scenario_summary",rows)
    bindings={"workbook_sheet":"Summary","header_row":1,"columns":{"site":"A","month":"B","coverage":"C","mean":"D","eligible":"E","rank":"F","plotted_mean":"G"},"table":"scenario_summary","docx_table_index":0}
    (scenario_dir/"bindings.json").write_text(json.dumps(bindings,indent=2),encoding='utf-8')
    update_docx(template_docx,scenario_dir/"report.docx",rows,True,policy);writer_pdf(scenario_dir/"report.docx",scenario_dir/"report.pdf")
    with (scenario_dir/'evidence.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(['claim_id','claim','source_ref','locator','extracted_value','unit','time','fact_or_inference'])
        w.writerow(['S01','Current editable policy','analysis.ods','Policy!B2:B3',json.dumps(policy),'threshold/site','2023-06/2023-08','constructed_policy'])
        for month in MONTHS:
            rr=[r for r in rows if r['month']==month and r['eligible']]
            w.writerow(['S-'+month,'Eligible sites and highest mean','analysis.ods','Summary!A2:G'+str(len(rows)+1),json.dumps({'sites':[r['site'] for r in rr],'leaders':[r['site'] for r in rr if r['rank']==1]}),'site IDs',month,'calculation'])
        w.writerow(['S-LIM','Excluded and low-coverage sites are not established invalid; missing plotted values are not zero','report.docx','scenario explanation','descriptive sensitivity only','n/a','2023-06/2023-08','limitation'])



def refresh_scenario(input_dir: Path,output: Path):
    sdir=output/"scenario";ods=sdir/"analysis.ods";policy=read_policy(ods)
    # Rebuild source facts from current input but retain policy from editable workbook.
    with tempfile.TemporaryDirectory(prefix="q58-db-") as td:
        con=prepare_db(find_csv(input_dir),Path(td)/"a.sqlite");pocs,rows=baseline_results(con);source=[dict(r) for r in con.execute("SELECT * FROM selected_daily ORDER BY site,obs_date")];con.close()
    build_scenario(input_dir,output,policy,source,pocs,rows,sdir)


def main():
    ap=argparse.ArgumentParser();ap.add_argument("--input-dir",required=True);ap.add_argument("--output-dir",required=True);ap.add_argument("--stage",default="complete");ap.add_argument("--prior-dir");ap.add_argument("--mode",choices=["baseline","scenario"],default="baseline")
    a=ap.parse_args();inp=Path(a.input_dir).resolve();out=Path(a.output_dir).resolve()
    if a.stage!="complete": raise SystemExit("only stage 'complete' is supported")
    if a.mode=="scenario":refresh_scenario(inp,out)
    else:build_all(inp,out)

if __name__=="__main__":main()
