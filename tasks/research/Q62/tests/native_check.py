"""Office continuation checks based on native relationships, not ZIP entry names."""
from pathlib import Path
import io,json,math,re,zipfile,posixpath
from lxml import etree as E
import openpyxl
from semantic_keys import canonical_field
N={'t':'urn:oasis:names:tc:opendocument:xmlns:table:1.0','o':'urn:oasis:names:tc:opendocument:xmlns:office:1.0',
   'd':'urn:oasis:names:tc:opendocument:xmlns:drawing:1.0','c':'urn:oasis:names:tc:opendocument:xmlns:chart:1.0',
   'x':'http://www.w3.org/1999/xlink','text':'urn:oasis:names:tc:opendocument:xmlns:text:1.0',
   'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','cc':'http://schemas.openxmlformats.org/drawingml/2006/chart',
   'a':'http://schemas.openxmlformats.org/drawingml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
def xml(z,path):return E.fromstring(z.read(path))
def texts(node):return ' '.join(node.xpath('.//text:p//text()',namespaces=N))
def normalized_formula(s):return re.sub(r'[\s$\[\]]','',s or '').replace('of:=','=')
def protected_ods(z):
 root=xml(z,'content.xml');sheet=root.xpath('//t:table[@t:name="Protected"]',namespaces=N)[0]
 cells={};row_index=0
 for row in sheet.findall('t:table-row',N):
  row_count=min(int(row.get('{'+N['t']+'}number-rows-repeated','1')),5)
  for ri in range(row_index,row_index+row_count):
   ci=0
   for c in row:
    if E.QName(c).localname not in ['table-cell','covered-table-cell']:continue
    count=min(int(c.get('{'+N['t']+'}number-columns-repeated','1')),3)
    for col in range(ci,ci+count):
     key=chr(65+col)+str(ri+1)
     if key in ['A1','A2','B2','B3','B4']:
      value=c.get('{'+N['o']+'}value');numeric=float(value) if value is not None else None
      annotations=tuple(texts(a) for a in c.findall('o:annotation',N))
      visible_text=' '.join(c.xpath('./text:p//text()',namespaces=N)) if value is None else None
      cells[key]=(numeric,normalized_formula(c.get('{'+N['t']+'}formula')),visible_text,annotations)
    ci+=count
    if ci>2:break
  row_index+=row_count
  if row_index>=4:break
 named=root.xpath('//t:named-range[@t:name="RetainedBudget"]',namespaces=N)[0]
 stamp=root.xpath('//*[@d:name="RetainedStamp"]',namespaces=N)[0]
 return {'cells':cells,'protected':sheet.get('{'+N['t']+'}protected'),'named_range':normalized_formula(named.get('{'+N['t']+'}cell-range-address')),'stamp':texts(stamp)}
def bookmark_text(root,name):
 starts=root.xpath('//w:bookmarkStart[@w:name=$name]',namespaces=N,name=name)
 if len(starts)!=1:raise ValueError('missing or duplicate bookmark')
 start=starts[0];ident=start.get('{'+N['w']+'}id');active=False;parts=[]
 for node in root.iter():
  if node is start:active=True;continue
  if active and node.tag=='{'+N['w']+'}bookmarkEnd' and node.get('{'+N['w']+'}id')==ident:break
  if active and node.tag=='{'+N['w']+'}t':parts.append(node.text or '')
 return ''.join(parts)
def protected_docx(z):
 root=xml(z,'word/document.xml');comments=xml(z,'word/comments.xml');records=[]
 for c in comments:
  cid=c.get('{'+N['w']+'}id');refs=root.xpath('//w:commentReference[@w:id=$id]',namespaces=N,id=cid)
  if not refs:raise ValueError('comment detached')
  paragraphs=refs[0].xpath('ancestor::w:p[1]',namespaces=N)
  # A point annotation may share a paragraph with explicitly editable text.
  # Protect its relationship to the retained bookmark, not that entire paragraph.
  anchors=paragraphs[0].xpath('.//w:bookmarkStart/@w:name',namespaces=N)
  retained=[name for name in anchors if name=='RetainedLimitation']
  relation=tuple((name,bookmark_text(root,name)) for name in retained)
  records.append((''.join(c.xpath('.//w:t/text()',namespaces=N)),relation))
 headers=[''.join(xml(z,p).xpath('//w:t/text()',namespaces=N)) for p in z.namelist() if re.fullmatch(r'word/header\d+\.xml',p)]
 return {'bookmark':bookmark_text(root,'RetainedLimitation'),'comments':sorted(records),'headers':sorted(headers)}
def entity_key(label,q):
 value=str(label).strip();parts=value.split('/')
 if q in ['Q57','Q60']:return (value,)
 if q=='Q62':
  from semantic_keys import canonical_quarter_2023
  return (canonical_quarter_2023(value),)
 if q=='Q63':
  if len(parts)!=3:raise ValueError('chart category must identify policy/panel/month')
  return (str(float(parts[0])),parts[1].strip(),parts[2].strip())
 if q=='Q64' and len(parts)!=2:
  match=re.fullmatch(r'(.+?)\s+(\d{4}[-–—]\d{2,4})',value)
  if match:parts=list(match.groups())
 if len(parts)!=2:raise ValueError('chart category must identify the composite entity')
 a,b=(x.strip() for x in parts)
 if q=='Q59':return (a,str(float(b)))
 return (a,b) if q=='Q58' else (canonical_field('region',a),canonical_field('year',b))
def expected_map(exp,q):
 table,fields,metric={
  'Q57':('station_summary',['station'],'event_hours'),
  'Q58':('site_month',['site','month'],'mean'),
  'Q59':('converted',['site','label'],'flow_m3s'),
  'Q60':('summary',['geo'],'delta_pp'),
  'Q62':('quarterly',['quarter'],'count'),
  'Q63':('estimates',['policy','panel','month'],'mean'),
  'Q64':('rates',['region','year'],'fee_per_kl')}[q]
 if q=='Q58' and 'scenario_summary' in exp:table,metric='scenario_summary','plotted_mean'
 result={}
 for r in exp[table]:
  key=entity_key('/'.join(str(r[f]) for f in fields),q);result[key]=r[metric]
 return result
def compare_pairs(pairs,wanted,q):
 found={};errors=[]
 for key,val in pairs:
  try:k=entity_key(key,q)
  except ValueError:errors.append('unidentified category: '+str(key));continue
  if k in found:errors.append('duplicate category: '+str(k))
  found[k]=val
 if set(found)!=set(wanted):errors.append('entity_set')
 for k,v in wanted.items():
  if k not in found:continue
  if v is None:
   if found[k] not in [None,'','#N/A']:errors.append('missing value fabricated: '+str(k))
  else:
   try:
    x=float(found[k]);tol=.01 if q in ['Q58','Q63'] else 1e-4
    if not math.isfinite(x) or abs(x-v)>tol:errors.append('wrong value: '+str(k))
   except (ValueError,TypeError):errors.append('non numeric: '+str(k))
 return errors
def observed_categories(snapshot):
 # UNO flattens multi-level category source cells column by column in the
 # raw data sequence. ComplexRowDescriptions preserves the actual chart
 # entity grouping, including legitimate policy/panel/month axis levels.
 if snapshot.get('complex_rows'):
  return ['/'.join(str(value).strip() for value in row) for row in snapshot['complex_rows']]
 return next(s['values'] for s in snapshot['sequences'] if s['role']=='categories')
def word_chart(z,expected_title=None):
 root=xml(z,'word/document.xml');rel=xml(z,'word/_rels/document.xml.rels');links={e.get('Id'):e.get('Target') for e in rel}
 charts=root.xpath('//cc:chart/@r:id',namespaces=N)
 candidates=[]
 for ident in charts:
  candidate_path=posixpath.normpath(posixpath.join('word',links[ident]));candidate=xml(z,candidate_path)
  if expected_title is None or candidate.xpath('//cc:title//a:t/text()',namespaces=N)==expected_title:candidates.append((candidate_path,candidate))
 if len(candidates)!=1:raise ValueError('expected one identifiable retained research chart')
 path,chart=candidates[0]
 series=chart.xpath('//cc:ser',namespaces=N)
 if len(series)!=1:raise ValueError('research chart is one metric series over composite entity keys')
 s=series[0]
 def values(section):
  node=s.find('cc:'+section,N)
  points=node.xpath('.//cc:pt',namespaces=N);indexed={int(p.get('idx')):p.findtext('cc:v',namespaces=N) for p in points}
  count=node.xpath('.//cc:ptCount/@val',namespaces=N)
  return [indexed.get(i) for i in range(int(count[0]) if count else len(indexed))]
 cats,vals=values('cat'),values('val')
 if len(cats)!=len(vals):raise ValueError('chart category/value length mismatch')
 external=chart.find('cc:externalData',N)
 relpath=posixpath.join(posixpath.dirname(path),'_rels',posixpath.basename(path)+'.rels')
 chartrels=xml(z,relpath);links={e.get('Id'):e.get('Target') for e in chartrels}
 embedded=posixpath.normpath(posixpath.join(posixpath.dirname(path),links[external.get('{'+N['r']+'}id')]))
 if not embedded.startswith('word/embeddings/'):raise ValueError('chart workbook not embedded')
 wb=openpyxl.load_workbook(io.BytesIO(z.read(embedded)),data_only=True)
 rows=list(wb.active.values);data=[(str(r[0]),r[1]) for r in rows[1:] if r and r[0] is not None]
 formulas=s.xpath('.//cc:f/text()',namespaces=N)
 if not all('!' in f for f in formulas) or len(formulas)<3:raise ValueError('chart formulas not bound to an editing worksheet')
 def referenced(section):
  formula=s.xpath('./cc:'+section+'//cc:f/text()',namespaces=N)[0]
  sheet,cell_range=formula.rsplit('!',1);sheet=sheet.strip("'")
  if sheet.startswith('['):sheet=sheet.split(']',1)[1]
  if sheet not in wb.sheetnames:raise ValueError('chart references a missing editing worksheet')
  cells=wb[sheet][cell_range.replace('$','')]
  if hasattr(cells,'value'):return [cells.value]
  return [c.value for row in cells for c in row]
 actual_categories,actual_values=referenced('cat'),referenced('val')
 if list(zip(actual_categories,actual_values))!=[(k,v) for k,v in data]:raise ValueError('chart formulas do not address the actual editing table')
 return list(zip(cats,vals)),data,chart
def native_artifacts(folder,initial,exp,q):
 folder=Path(folder);initial=Path(initial);result=[];wanted=expected_map(exp,q)
 def need(label,ok,detail=None):result.append((label,bool(ok),detail))
 try:
  with zipfile.ZipFile(initial/'analysis.ods') as a,zipfile.ZipFile(folder/'analysis.ods') as b:
   need('protected_calc_objects',protected_ods(a)==protected_ods(b))
   roots=[xml(z,'content.xml') for z in [a,b]];charts=[]
   for z,root in zip([a,b],roots):
    objects=root.xpath('//t:table[@t:name="Presentation"]//*[@d:name="ResearchChart"]//d:object/@x:href',namespaces=N)
    if not objects:objects=root.xpath('//t:table[@t:name="Presentation"]//d:object/@x:href',namespaces=N)
    if len(objects)!=1:raise ValueError('research Calc chart missing or replaced')
    charts.append(xml(z,objects[0].removeprefix('./').rstrip('/')+'/content.xml'))
   ca,cb=(r.find('.//c:chart',N) for r in charts)
   need('calc_chart_type_preserved',ca.get('{'+N['c']+'}class')==cb.get('{'+N['c']+'}class'))
   need('calc_chart_title_preserved',texts(ca.find('c:title',N))==texts(cb.find('c:title',N)))
   ranges=cb.xpath('.//c:series/@c:values-cell-range-address|.//c:categories/@t:cell-range-address',namespaces=N)
   need('calc_chart_has_live_summary_ranges',len(ranges)>=2 and all('Summary' in r for r in ranges),ranges)
   need('calc_chart_single_metric_series',len(cb.xpath('.//c:series',namespaces=N))==1)
  with zipfile.ZipFile(initial/'report.docx') as a,zipfile.ZipFile(folder/'report.docx') as b:
   old_protected,new_protected=protected_docx(a),protected_docx(b)
   need('protected_writer_objects',old_protected['bookmark']==new_protected['bookmark'] and set(old_protected['comments'])<=set(new_protected['comments']) and set(old_protected['headers'])<=set(new_protected['headers']))
   _,_,old=word_chart(a);pairs,embedded,new=word_chart(b,old.xpath('//cc:title//a:t/text()',namespaces=N))
   need('word_native_chart_values',not (err:=compare_pairs(pairs,wanted,q)),err)
   need('word_embedded_editing_values',not (err:=compare_pairs(embedded,wanted,q)),err)
   title=lambda r:r.xpath('//cc:title//a:t/text()',namespaces=N)
   need('word_chart_title_preserved',title(old)==title(new))
   kinds=lambda r:[E.QName(e).localname for e in r.xpath('//cc:plotArea/*',namespaces=N) if E.QName(e).localname.endswith('Chart')]
   need('word_chart_type_preserved',kinds(old)==kinds(new))
 except Exception as ex:need('native_structure',False,type(ex).__name__+': '+str(ex))
 return result
