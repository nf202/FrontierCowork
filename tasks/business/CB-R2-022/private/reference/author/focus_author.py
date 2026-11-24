"""Authored reference for constructed visual mark, not multimodal blind-run evidence."""
import json,csv,subprocess
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.chart.series import DataPoint
from openpyxl.chart.shapes import GraphicalProperties
O=Path('/workspace/output');phase=json.loads(Path('/workspace/input/focus_round.json').read_text())['round'];target=('Community','positive_gbp') if phase==1 else ('Legal','negative_gbp');w=load_workbook(O/'control.xlsx');s=w['Dashboard'];values=load_workbook(O/'control.xlsx',data_only=True)['Dashboard'];chart=s._charts[0]
for series in chart.series:series.data_points=[]
rows=[tuple(c.value for c in row) for row in values.iter_rows(min_row=2) if row[0].value is not None];idx=next(i for i,r in enumerate(rows) if r[0]==target[0]);series_idx=0 if target[1]=='positive_gbp' else 1;chart.series[series_idx].data_points=[DataPoint(idx=idx,spPr=GraphicalProperties(solidFill='FFC000'))]
if 'Focus' not in w:w.create_sheet('Focus')
f=w['Focus'];f.delete_rows(1,f.max_row);f.append(['service_area','component','amount_gbp','review_note']);f.append([target[0],target[1],f'=SUMIF(Dashboard!A$2:A${s.max_row},A2,Dashboard!'+('B' if series_idx==0 else 'C')+f'$2:'+('B' if series_idx==0 else 'C')+f'${s.max_row})','Selection from constructed visual review card; published values unchanged.'])
w.save(O/'control.xlsx');subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(O/'control.xlsx'),'--output',str(O/'focused.xlsx')],check=True);(O/'focused.xlsx').replace(O/'control.xlsx');v=load_workbook(O/'control.xlsx',data_only=True)
with (O/'focus.csv').open('w',newline='') as stream:out=csv.writer(stream);out.writerow(['service_area','component','amount_gbp']);out.writerow([target[0],target[1],v['Focus']['C2'].value])
w=load_workbook(O/'control.xlsx')
for sheet in w:
 if sheet.title!='Dashboard':sheet.sheet_state='hidden'
w.active=w.sheetnames.index('Dashboard');w.save(O/'printview.xlsx');subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(O/'printview.xlsx'),'--output',str(O/'print-recalc.xlsx'),'--pdf',str(O/'control.pdf')],check=True);subprocess.run(['pdftoppm','-singlefile','-scale-to','1400','-png',str(O/'control.pdf'),str(O/'preview')],check=True)
