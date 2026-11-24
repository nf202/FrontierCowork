from pathlib import Path
from collections import Counter
import csv,json,hashlib,zipfile,xml.etree.ElementTree as ET
from openpyxl import load_workbook
W=Path(__file__).resolve().parent;E=W.parent;M=E.parent;T=M/'astra010-standardization-v4-h11-serial1/CB-R2-010';root=next(E.glob('jobs/*/*/steps'));rep={'checks':0,'issues':[],'stages':[]};sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text());raw=list(csv.DictReader((T/'public/input/records.csv').open()));cnt=Counter((r['month'],r['contact']) for r in raw);yes=Counter((r['month'],r['contact']) for r in raw if r['y']=='yes');channels=['cellular','telephone','NaN'];months='jan feb mar apr may jun jul aug sep oct nov dec'.split()
def ck(v,n):
 rep['checks']+=1
 if not v:rep['issues'].append(n)
def eq(a,b):return a in [None,''] if b is None else abs(float(a)-float(b))<1e-9
base=load_workbook(T/'public/input/channels.xlsx',read_only=True,data_only=True);protected={'Dashboard':{f'A{i}':base['Dashboard'][f'A{i}'].value for i in range(1,5)},'Review':{f'B{i}':base['Review'][f'B{i}'].value for i in [2,3]}};base.close();ns={'c':'http://schemas.openxmlformats.org/drawingml/2006/chart'}
for s in range(1,7):
 out=root/f'stage-{s:02}/artifacts/workspace/output';p=out/'channels.xlsx';w=load_workbook(p,read_only=True,data_only=True);rules=read(T/f'steps/stage-{s:02}/workdir/rules.json');records=[r for r in w['Records'].iter_rows(min_row=2,values_only=True) if r[0] is not None];ck(len(records)==45211,'all_records:'+str(s))
 for a,b in zip(records,raw):ck(str(a[0])==b['source_row'] and tuple(a[1:4])==(b['contact'],b['month'],b['y']),'source_row:'+str(s))
 sumrows=[r for r in w['Summary'].iter_rows(min_row=2,values_only=True) if r[0] is not None];ck([(r[0],r[1]) for r in sumrows]==[(m,c) for m in months for c in channels],'summary_keys:'+str(s))
 for r in sumrows:
  k=r[:2];ck(eq(r[2],cnt[k]) and eq(r[3],yes[k]) and eq(r[4],yes[k]/cnt[k] if cnt[k] else None) and (r[5] or '')==('small_sample' if cnt[k]<rules['small_sample_threshold'] else ''),'summary_value:'+str(s)+':'+str(k))
 ck(w['Policy']['B2'].value==rules['small_sample_threshold'] and w['Policy']['B3'].value==','.join(rules['visible_months']),'policy:'+str(s))
 for i,m in enumerate(rules['visible_months'],7):
  values=[w['Dashboard'].cell(i,j).value for j in range(1,9)];ck(values[0]==m,'dashboard_month');
  for j,c in enumerate(channels):ck(eq(values[1+j*2],cnt[m,c]) and eq(values[2+j*2],yes[m,c]/cnt[m,c] if cnt[m,c] else None),'dashboard_values')
  flagged=[c+' small_sample' for c in channels if cnt[m,c]<rules['small_sample_threshold']];ck(all(f in (values[7] or '') for f in flagged) and all(c+' small_sample' not in (values[7] or '') for c in channels if c+' small_sample' not in flagged),'warnings')
 for sheet,cells in protected.items():
  for cell,value in cells.items():ck(w[sheet][cell].value==value,'protected:'+str(s)+':'+sheet+':'+cell)
 if s>=2:
  previous=load_workbook(root/'stage-02/artifacts/workspace/output/channels.xlsx',read_only=True,data_only=True)
  for sheet,cell in [('Dashboard','A5'),('Review','B4')]:ck(w[sheet][cell].value==previous[sheet][cell].value and bool(w[sheet][cell].value),'retained_human:'+str(s))
  previous.close()
 # Native XML records live formula references and distinct chart metrics; no raster replacement.
 with zipfile.ZipFile(p) as z:
  charts=[]
  for name in z.namelist():
   if name.startswith('xl/charts/chart') and name.endswith('.xml'):
    x=ET.fromstring(z.read(name));series=[]
    for ser in x.findall('.//c:ser',ns):series.append({'values':[q.text for q in ser.findall('c:val/c:numRef/c:f',ns)],'category':[q.text for q in ser.findall('c:cat//c:f',ns)],'label':[q.text for q in ser.findall('c:tx//c:f',ns)]})
    charts.append({'path':name,'series':series,'axes':[{'minimum':a.find('c:scaling/c:min',ns).get('val') if a.find('c:scaling/c:min',ns) is not None else None,'maximum':a.find('c:scaling/c:max',ns).get('val') if a.find('c:scaling/c:max',ns) is not None else None} for a in x.findall('.//c:valAx',ns)]})
 ck(len(charts)==(1 if s==1 else 2 if s<=3 else 3),'native_chart_objects:'+str(s));rep['stages'].append({'stage':s,'charts':charts,'workbook_sha256':sha(p),'handoff':(out/'handoff.md').read_text()});w.close()
rep['status']='pass' if not rep['issues'] else 'needs_fix';(W/'dashboard-review.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps({k:v for k,v in rep.items() if k!='stages'}))
