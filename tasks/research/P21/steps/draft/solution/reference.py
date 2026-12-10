#!/usr/bin/python3
from pathlib import Path
import json,argparse,shutil
from openpyxl import Workbook
from openpyxl.chart import BarChart,Reference
from openpyxl.styles import Font,PatternFill
from openpyxl.utils import get_column_letter
from refresh import render

def build(input_dir,out,stage,alternate=False):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);data=json.loads((Path(input_dir)/'euro_renew.json').read_text());w=Workbook();w.remove(w.active)
 current='REN' if stage=='draft' else 'REN_HEAT_CL';version='V1 draft' if stage=='draft' else 'V2 current'
 settings=w.create_sheet('Settings');settings.append(['current_metric',current]);settings.append(['version',version]);settings.append(['decision','defer' if alternate else 'conditional'])
 source=w.create_sheet('Evidence');source.append(['geo','metric','start','end','start_flag','end_flag','start_locator','end_locator','unit','start_year','end_year'])
 metrics=list(data['dimension']['nrg_bal']['category']['index'])[:4 if stage=='draft' else 6]
 countries=['IT','FR','ES','DE'] if alternate else ['DE','ES','FR','IT']
 for m in metrics:
  for g in countries:
   vals=[];flags=[];locs=[]
   for y in ['2018','2024']:
    codes={'freq':'A','unit':'PC','geo':g,'nrg_bal':m,'time':y};index=0
    for k,size in zip(data['id'],data['size']):index=index*size+data['dimension'][k]['category']['index'][codes[k]]
    vals.append(data['value'].get(str(index)));flags.append(data.get('status',{}).get(str(index),'missing' if vals[-1] is None else ''))
    locs.append(f'nrg_ind_ren:A/{m}/PC/{g}/{y}; value[{index}]')
   source.append([g,m,*vals,*flags,*locs,'PC',2018,2024])
 calc=w.create_sheet('Comparison');calc.append(['geo','metric','start','end','delta_pp','relative_pct','rank'])
 for i in range(2,source.max_row+1):
  groupstart=2+4*((i-2)//4);groupend=groupstart+3
  calc.append([f'=Evidence!A{i}',f'=Evidence!B{i}',f'=IF(ISNUMBER(Evidence!C{i}),Evidence!C{i},"")',f'=IF(ISNUMBER(Evidence!D{i}),Evidence!D{i},"")',f'=IF(COUNT(C{i}:D{i})=2,D{i}-C{i},"")',f'=IF(AND(COUNT(C{i}:D{i})=2,C{i}<>0),(D{i}/C{i}-1)*100,"")',f'=IF(ISNUMBER(E{i}),RANK(E{i},E${groupstart}:E${groupend},0),"")'])
  if alternate:calc.cell(i,6,f'=IF(AND(ISNUMBER(C{i}),ISNUMBER(D{i}),C{i}<>0),100*(D{i}-C{i})/C{i},"")')
 chart=BarChart();chart.title=f'{current}: 2018–2024 change';chart.y_axis.title='Percentage points';chart.x_axis.title='Country'
 begin=2+4*metrics.index(current);chart.add_data(Reference(calc,min_col=5,min_row=begin,max_row=begin+3));chart.set_categories(Reference(calc,min_col=1,min_row=begin,max_row=begin+3));calc.add_chart(chart,'I2')
 notes=w.create_sheet('Notes');notes.append(['Source','Eurostat nrg_ind_ren; frozen update '+data['updated']]);notes.append(['Method','Eurostat Data sources, methodology_v2.txt M1/M3/M6; RED I/II break 2020/2021; descriptive only']);notes.append(['Scope','REN cannot be reconstructed by unweighted sector means; waste heat and district series are separate']);notes.append(['Status','Constructed local commission; no official policy endorsement']);notes.append(['Units','start/end: PC; delta_pp: percentage points; relative_pct: percent; missing not zero'])
 for s in w:
  s.freeze_panes='A2'
  for c in s[1]:c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='245B56')
  for col in range(1,s.max_column+1):s.column_dimensions[get_column_letter(col)].width=18 if col<7 else 48
  s.sheet_properties.pageSetUpPr.fitToPage=True;s.page_setup.orientation='landscape';s.page_setup.paperSize=s.PAPERSIZE_A3;s.page_setup.fitToWidth=1;s.page_setup.fitToHeight=1
  s.print_options.horizontalCentered=True
  for row in s:
   for c in row:
    if c.data_type=='f' or isinstance(c.value,(int,float)):c.number_format='0.000'
  s.print_area=f'A1:{get_column_letter(s.max_column)}{s.max_row}'
 tmp=out/'seed.xlsx';w.save(tmp);render(tmp,out);tmp.unlink()
 for name in ['refresh.py','native.py']:shutil.copyfile(Path(__file__).parent/name,out/name)
 (out/'README.md').write_text('Use /usr/bin/python3 refresh.py --workbook indicators.xlsx --output-dir refreshed\nThe Evidence sheet holds editable endpoints. Comparison formulas, current-metric chart and report are refreshed without reloading JSON. Native engine: LibreOffice, macros NEVER_EXECUTE, external updates NO_UPDATE. Preserve collected/ and correction.md when refreshing.\n')
 if stage=='revision':
  (out/'correction.md').write_text('''# V2 correction / supersession notice
Local event P21-HC-01 changes the meeting scope from REN overall to REN_HEAT_CL. It is not an official statistical revision. The controller-protected collected/draft archive remains the original V1; it is historical, not current guidance for the heating/cooling meeting.

V1 ranked overall-share increases ES > FR > DE > IT (8.394, 6.845, 5.814, 1.589 pp). Its conditional overall-scope lead ES is withdrawn for the new meeting scope; the valid overall statistics remain background. V2 heating/cooling increases rank FR > ES > DE > IT (10.100, 5.437, 3.457, 0.944 pp). This ranking is only descriptive, not a causal policy or investment ranking. Both endpoint comparisons span the RED I/II break.

Changed resources: current metric in indicators.xlsx Settings and live chart; Comparison and comparison.csv coverage now includes both waste-heat series; brief.docx / brief.pdf narrative, table and chart; comparison.svg/png. Point changes and relative changes remain separate. Source JSON is unchanged. Waste-heat series have missing 2018 endpoints: their growth ranking is unsupported. Spain district heating/cooling 82% does not mean national renewable heating/cooling 82% or justify investment. Obtain denominator coverage, network scale and project evidence.
''')
  if alternate:
   p=out/'correction.md';s=p.read_text().replace('Its conditional overall-scope lead ES is withdrawn for the new meeting scope','V1 deferred selection; its overall-scope ranking is withdrawn as a basis for the new meeting scope');p.write_text(s)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--input-dir',default='/work/input');p.add_argument('--output-dir',default='/work/out');p.add_argument('--stage',choices=['draft','revision'],default='revision');p.add_argument('--alternate',action='store_true');a=p.parse_args();build(a.input_dir,a.output_dir,a.stage,a.alternate)
