"""Semantic source preservation after native recalc; permits supported reorderings."""
from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
import posixpath,re
import openpyxl
from oracle import norm,near
TARGETS={'19-20','23-24','24-25 OT','24-25 OTDYAA'}
def drawings(path):
 # Traverse live workbook->worksheet->drawing relationships; orphan parts cannot satisfy preservation.
 result=[];S='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}';R='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
 def target(base,t):return t.lstrip('/')if t.startswith('/')else posixpath.normpath(posixpath.dirname(base)+'/'+t)
 with ZipFile(path)as z:
  parts={n:z.read(n)for n in z.namelist()};wb=E.fromstring(parts['xl/workbook.xml']);wr={x.get('Id'):target('xl/workbook.xml',x.get('Target'))for x in E.fromstring(parts['xl/_rels/workbook.xml.rels'])}
  for sh in wb.find(S+'sheets'):
   part=wr[sh.get(R+'id')];tree=E.fromstring(parts[part]);rp=posixpath.dirname(part)+'/_rels/'+posixpath.basename(part)+'.rels'
   rels={x.get('Id'):target(part,x.get('Target'))for x in E.fromstring(parts[rp])}if rp in parts else{}
   for link in tree.findall(S+'drawing'):
    dp=rels.get(link.get(R+'id'))
    if not dp or dp not in parts:continue
    ts=E.fromstring(parts[dp]).xpath('//*[local-name()="t"]/text()')
    if ts:result.append(re.sub(r'\s+','',''.join(ts)))
 return sorted(result)

def same(a,b):
 if isinstance(a,(float,int)) and not isinstance(a,bool) and isinstance(b,(float,int)) and not isinstance(b,bool):return near(a,b)
 return a==b or a in (None,'') and b in (None,'')
def source_fidelity(original_native,submission_native):
 a=openpyxl.load_workbook(original_native,data_only=True);b=openpyxl.load_workbook(submission_native,data_only=True);issues=[];count=0
 for sn in a.sheetnames:
  if sn not in b:issues.append('Missing source sheet '+sn);continue
  x,y=a[sn],b[sn]
  if y.sheet_state!=x.sheet_state:issues.append(sn+': visibility changed')
  if set(map(str,x.merged_cells))!=set(map(str,y.merged_cells)):issues.append(sn+': merged headers changed')
  if sn in TARGETS:
   last=21 if sn=='19-20' else 20
   def data(ws):
    headers=[norm(ws.cell(1,c).value) for c in range(4,last+1)]
    if len(set(headers))!=len(headers):raise ValueError('Duplicate source company '+sn)
    records={}
    for r in range(2,81):
     label=norm(ws.cell(r,1).value)
     if not label and all(ws.cell(r,c).value is None for c in range(2,last+1)):continue
     if label in records:raise ValueError('Duplicate source metric '+sn)
     records[label]={'unit':norm(ws.cell(r,2).value),'year':ws.cell(r,3).value,**{headers[c-4]:ws.cell(r,c).value for c in range(4,last+1)}}
    return records
   try:
    dx,dy=data(x),data(y)
    if set(dx)!=set(dy):issues.append(sn+': component keys changed')
    for key,row in dx.items():
     if key not in dy:continue
     if set(row)!=set(dy[key]):issues.append(sn+': company keys changed');continue
     for k,v in row.items():
      count+=1
      if not same(v,dy[key][k]):issues.append(f'{sn}/{key}/{k}: source value changed')
    for c in range(1,4):
     if not same(x.cell(1,c).value,y.cell(1,c).value):issues.append(sn+': source header changed')
    # No unapproved extra populated cells outside the supported band.
    for row in y:
     for c in row:
      if (c.row>80 or c.column>last) and c.value not in (None,''):issues.append(sn+': extra source data outside interface')
   except ValueError as e:issues.append(str(e))
  else:
   for r in range(1,max(x.max_row,y.max_row)+1):
    for c in range(1,max(x.max_column,y.max_column)+1):
     count+=1
     if not same(x.cell(r,c).value,y.cell(r,c).value):issues.append(f'{sn}!{r},{c}: source content changed')
 if drawings(original_native)!=drawings(submission_native):issues.append('Instruction drawing text differs')
 # Formula locations/counts in the genuine source are empty; for future sources
 # retain every formula-bearing cell even if a native engine rewrites syntax.
 af=openpyxl.load_workbook(original_native,data_only=False);bf=openpyxl.load_workbook(submission_native,data_only=False)
 for sn in af.sheetnames:
  if sn not in bf:continue
  for row in af[sn]:
   for c in row:
    if c.data_type=='f' and bf[sn][c.coordinate].data_type!='f':issues.append(sn+'!'+c.coordinate+': original formula removed')
 return {'pass':not issues,'semantic_fields_compared':count,'issues':issues,'method':'Native-calculated cell semantics; supported source rows/columns keyed by normalized names; full drawing text ignoring whitespace; merged ranges and source formula presence'}
