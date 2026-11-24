from pathlib import Path
import argparse,re,csv,json,subprocess,sys,shutil
from lxml import html
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.chart import LineChart,Reference
from openpyxl.worksheet.page import PageMargins
p=argparse.ArgumentParser();p.add_argument('--stage',choices=['draft','revision'],required=True);p.add_argument('--input-dir',default='/work/input');p.add_argument('--output-dir',default='/work/out');a=p.parse_args();O=Path(a.output_dir);O.mkdir(parents=True,exist_ok=True)
keys=['Retail trade','Transportation and warehousing','Couriers and messengers','Warehousing and storage','Utilities'];root=html.parse(str(Path(a.input_dir)/'bls_B1_20250110.html'));data={}
for tr in root.xpath('//table[@id="ces_table1"]/tbody/tr'):
 th=tr.find('th')
 if th is None:continue
 name=' '.join(th.text_content().split())
 if name in keys:data[name]=(th.get('id'),[float(re.sub(r'[^0-9.\-]','',td.text_content())) for td in tr.findall('td')][:8])
assert len(data)==5
w=Workbook();s=w.active;s.title='Source';s.append(['Industry','NSA 2023-12','NSA 2024-10','NSA 2024-11','NSA 2024-12','SA 2023-12','SA 2024-10','SA 2024-11','SA 2024-12','BLS B-1 row'])
for k in keys:s.append([k]+data[k][1]+[data[k][0]])
s.append(['BLS 2025-01-10; thousands of payroll jobs; Nov/Dec 2024 preliminary.'])
r=w.create_sheet('Analysis');r.append(['Scenario / industry','State','2023-12','2024-10','2024-11','2024-12','Nov-Oct','Dec-Nov','Dec-Oct','Dec YoY','Dec YoY %','Window maximum'])
scenarios=[('Initial scope','SA',[2,3]),('Retail trade','SA',[2]),('Transportation and warehousing','SA',[3])]
if a.stage=='revision':scenarios=[('Initial scope','SA',[2,3]),('Initial scope','NSA',[2,3]),('Approved scope','SA',[2,4,5]),('Approved scope','NSA',[2,4,5])]+[(k,adj,[keys.index(k)+2]) for k in [keys[0],keys[2],keys[3]] for adj in ['SA','NSA']]
for name,adj,rows in scenarios:
 i=r.max_row+1;r.append([name,adj]);cols='FGHI' if adj=='SA' else 'BCDE'
 for c,sc in enumerate(cols,3):r.cell(i,c,'='+ '+'.join(f"Source!{sc}{rr}" for rr in rows))
 for c,f in {7:f'=E{i}-D{i}',8:f'=F{i}-E{i}',9:f'=F{i}-D{i}',10:f'=F{i}-C{i}',11:f'=J{i}/C{i}*100',12:f'=MAX(D{i}:F{i})'}.items():r.cell(i,c,f)
 for c in range(3,13):r.cell(i,c).number_format='0.0'
r.cell(i,11).number_format='0.00'
r.append(['Peak month(s) are read by comparing Oct/Nov/Dec to Window maximum; ties are retained in the note.'])
d=w.create_sheet('Dashboard');d.append(['P26 | Q4 2024 workforce research']);d.merge_cells('A1:L1');d.append(['Frozen BLS release 2025-01-10; national payroll jobs, not client vacancies'])
d.append(['Approved scope = Retail + Couriers + Warehousing; NSA main' if a.stage=='revision' else 'Initial scope = Retail + Transportation and warehousing; SA'])
cd=w.create_sheet('ChartData');cd.append(['Month','NSA aggregate (thousand jobs)' if a.stage=='revision' else 'SA aggregate (thousand jobs)','SA background (thousand jobs)'])
main=5 if a.stage=='revision' else 2;bg=4 if a.stage=='revision' else 2
for i,col in enumerate('DEF',2):cd.append(['2024-'+['10','11','12'][i-2],f'=Analysis!{col}{main}',f'=Analysis!{col}{bg}'])
chart=LineChart();chart.title='Approved aggregate: NSA and SA' if a.stage=='revision' else 'Initial scope: seasonally adjusted';chart.y_axis.title='Thousand payroll jobs';chart.x_axis.title='Month, 2024';chart.height=9;chart.width=24;chart.add_data(Reference(cd,min_col=2,max_col=3 if a.stage=='revision' else 2,min_row=1,max_row=4),titles_from_data=True);chart.set_categories(Reference(cd,min_col=1,min_row=2,max_row=4));d.add_chart(chart,'A5')
if a.stage=='revision':
 cd.append([]);cd.append(['Month','Retail NSA index','Couriers NSA index','Warehousing NSA index'])
 for i,col in enumerate('DEF',7):cd.append(['2024-'+['10','11','12'][i-7]]+[f'=Analysis!{col}{rr}/Analysis!D{rr}*100' for rr in [7,9,11]])
 chart=LineChart();chart.title='NSA profile by industry (October = 100)';chart.y_axis.title='Index (not hiring %)';chart.x_axis.title='Month, 2024';chart.height=9;chart.width=24;chart.add_data(Reference(cd,min_col=2,max_col=4,min_row=6,max_row=9),titles_from_data=True);chart.set_categories(Reference(cd,min_col=1,min_row=7,max_row=9));d.add_chart(chart,'A24')
for sh in w:
 sh.freeze_panes='C2';sh.sheet_view.showGridLines=False
 for cell in sh[1]:cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='193B50');cell.alignment=Alignment(wrap_text=True)
 sh.row_dimensions[1].height=32
 for col in 'BCDEFGHIJKL':sh.column_dimensions[col].width=14
 sh.column_dimensions['A'].width=34
 sh.page_setup.orientation='landscape';sh.page_setup.paperSize=sh.PAPERSIZE_A3;sh.page_setup.fitToWidth=1;sh.page_setup.fitToHeight=1;sh.sheet_properties.pageSetUpPr.fitToPage=True;sh.print_options.horizontalCentered=True;sh.page_margins=PageMargins(left=.25,right=.25,top=.3,bottom=.3,header=.1,footer=.1)
 sh.print_area=f'A1:L{sh.max_row}'
d.print_area='A1:L43' if a.stage=='revision' else 'A1:L23';d.sheet_properties.pageSetUpPr.fitToPage=True
w.active=w.index(d);w.save(O/'employment.xlsx')
with (O/'industry_mapping.csv').open('w',newline='') as f:
 writer=csv.writer(f);writer.writerow(['industry','official_row','parent','initial_included','current_included','reason'])
 for k in keys:
  parent='Transportation and warehousing' if k in keys[2:4] else 'Trade, transportation, and utilities'
  initial=k in keys[:2];current=(k in [keys[0],keys[2],keys[3]]) if a.stage=='revision' else initial
  reason='Included non-overlapping component' if current else ('Parent is replaced by selected children; do not add both' if a.stage=='revision' and k==keys[1] else 'Outside approved scope; children already included in parent' if k in keys[2:4] else 'Outside approved scope')
  writer.writerow([k,data[k][0],parent,initial,current,reason])
subprocess.run(['/usr/bin/python3',str(Path(__file__).with_name('native.py')),str(O/'employment.xlsx'),'--pdf',str(O/'workbook.pdf'),'--record',str(O/'native_reopen.json')],check=True)
# Read saved native caches, never the Python arithmetic, for the independent memo.
subprocess.run(['/usr/bin/python3',str(Path(__file__).with_name('refresh_note.py')),'--stage',a.stage,'--output-dir',str(O)],check=True)

shutil.copyfile(Path(__file__).with_name('refresh_note.py'),O/'refresh_note.py')
