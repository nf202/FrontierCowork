"""Author implementation using only public data and retained workbook state."""
import csv,json,shutil,subprocess,tempfile
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.chart import BarChart,Reference
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.utils import get_column_letter

root=Path('/workspace'); inp=root/'input';out=root/'output';out.mkdir(exist_ok=True)
rules=json.loads((inp/'rules.json').read_text())
path=out/'channels.xlsx'
w=load_workbook(path if path.exists() else inp/'channels.xlsx')
rows=list(csv.DictReader((inp/'records.csv').open()))
months='jan feb mar apr may jun jul aug sep oct nov dec'.split()
channels=['cellular','telephone','NaN']
s=w['Records'];s.delete_rows(2,s.max_row)
for r in rows:s.append([int(r['source_row']),r['contact'],r['month'],r['y']])
n=len(rows)+1
q=w['Summary'];q.delete_rows(2,q.max_row)
for month in months:
 for channel in channels:
  i=q.max_row+1
  q.append([month,channel,f'=COUNTIFS(Records!$B$2:$B${n},B{i},Records!$C$2:$C${n},A{i})',f'=COUNTIFS(Records!$B$2:$B${n},B{i},Records!$C$2:$C${n},A{i},Records!$D$2:$D${n},"yes")',f'=IF(C{i}=0,"",D{i}/C{i})',f'=IF(C{i}<Policy!$B$2,"small_sample","")'])
  q.cell(i,5).number_format='0.0%'
w['Policy']['B2']=rules['small_sample_threshold'];w['Policy']['B3']=','.join(rules['visible_months'])
d=w['Dashboard'];d.delete_rows(6,max(0,d.max_row-5));d._charts=[]
headers=['month','cellular_n','cellular_rate','telephone_n','telephone_rate','NaN_n','NaN_rate','sample_flags']
for c,value in enumerate(headers,1):d.cell(6,c,value)
for rownum,month in enumerate(rules['visible_months'],7):
 values=[month]
 for j,channel in enumerate(channels):
  k=months.index(month)*3+j+2
  values += [f'=Summary!C{k}',f'=Summary!E{k}']
 flagrows=[months.index(month)*3+j+2 for j in range(3)]
 values.append('='+ '&" / "&'.join(f'IF(Summary!F{k}="small_sample",Summary!B{k}&" small_sample","")' for k in flagrows))
 for c,value in enumerate(values,1):d.cell(rownum,c,value)
 for col in (3,5,7):d.cell(rownum,col).number_format='0.0%'
for kind,columns,anchor,title in [('rate',[3,5,7],'A21','Observed subscription rate'),('count',[2,4,6],'L21','Contact observations')]:
 if kind=='count' and not rules['show_counts']:continue
 chart=BarChart();chart.type='col';chart.style=10;chart.title=title;chart.y_axis.title='Share of observations' if kind=='rate' else 'Number of observations';chart.x_axis.title='Month label (no year)';chart.y_axis.scaling.min=0
 if kind=='rate':chart.y_axis.scaling.max=1;chart.y_axis.numFmt='0%'
 chart.legend.position='b';chart.width=13;chart.height=8
 for j,col in enumerate(columns):
  chart.add_data(Reference(d,min_col=col,min_row=6,max_row=6+len(rules['visible_months'])),titles_from_data=True)
  chart.series[-1].graphicalProperties=GraphicalProperties(solidFill=['4472C4','ED7D31','808080'][j])
 chart.set_categories(Reference(d,min_col=1,min_row=7,max_row=6+len(rules['visible_months'])))
 d.add_chart(chart,anchor)
for ws in w:
 ws.freeze_panes='B2'
 for cell in ws[1]:cell.font=Font(bold=True)
d.sheet_view.showGridLines=False
for rownum in range(1,6):
 for merged in list(d.merged_cells.ranges):
  if merged.min_row==rownum:d.unmerge_cells(str(merged))
 d.merge_cells(start_row=rownum,start_column=1,end_row=rownum,end_column=21)
 d.row_dimensions[rownum].height=20
 d.cell(rownum,1).font=Font(size=10,bold=rownum==1)
for c in range(1,22):d.column_dimensions[get_column_letter(c)].width=7
for c in range(1,9):
 d.cell(6,c).font=Font(bold=True,size=8)
 d.cell(6,c).alignment=Alignment(wrap_text=True,vertical='center')
d.row_dimensions[6].height=36
d.column_dimensions['H'].width=27
d.print_options.horizontalCentered=True;d.page_setup.orientation='landscape';d.page_setup.paperSize=d.PAPERSIZE_A3;d.page_setup.fitToWidth=1;d.page_setup.fitToHeight=1;d.sheet_properties.pageSetUpPr.fitToPage=True;d.print_area='A1:U39'
w.active=w.sheetnames.index('Dashboard');w.save(path)
subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(path),'--output',str(out/'recalculated.xlsx')],check=True)
shutil.move(out/'recalculated.xlsx',path)
# Render only Dashboard without flattening the editable source workbook.
with tempfile.TemporaryDirectory(prefix='010-pdf-') as tmp:
 tmp=Path(tmp);v=load_workbook(path)
 for ws in v:
  ws.sheet_state='visible' if ws.title=='Dashboard' else 'hidden'
  if ws.title!='Dashboard':ws.print_area=''
 v.save(tmp/'dashboard.xlsx')
 subprocess.run(['libreoffice','-env:UserInstallation=file://'+str(tmp/'profile'),'--headless','--convert-to','pdf','--outdir',str(out),str(tmp/'dashboard.xlsx')],check=True)
subprocess.run(['pdftoppm','-scale-to','1800','-png','-singlefile',str(out/'dashboard.pdf'),str(out/'dashboard')],check=True)
may=[r for r in rows if r['month']=='may']
(out/'handoff.md').write_text('Full UCI contact observations are retained, not unique customers. Month labels have no year; plots do not establish a continuous calendar history. NaN is an unknown channel, not an omitted group. Rates are observed y=yes fractions, not causal channel performance. Separate count and rate panels prevent denominator confusion; small_sample is an internal threshold, not a significance test. Dashboard links to all 36 editable monthly/channel groups; source inputs and policy remain editable. '+f"Current display: {', '.join(rules['visible_months'])}; warning threshold n < {rules['small_sample_threshold']}. May remains in the source/Summary with {len(may):,} contact observations and {sum(r['y']=='yes' for r in may):,} yes outcomes; this count does not imply a higher conversion rate. "+'Retained reviewer notes describe historical concerns even when the current display excludes that month. Native chart objects remain in channels.xlsx; dashboard.pdf/png are inspection copies.\n')
