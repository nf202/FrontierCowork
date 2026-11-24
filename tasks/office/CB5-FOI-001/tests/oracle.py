"""Independent integer oracle: original CSV, with original ODS group membership.
No reference workbook, slide caches, or solver-derived classifications are used.
"""
from pathlib import Path
import csv,re,zipfile
from fractions import Fraction
from lxml import etree as E
NS={'t':'urn:oasis:names:tc:opendocument:xmlns:table:1.0','x':'urn:oasis:names:tc:opendocument:xmlns:text:1.0','o':'urn:oasis:names:tc:opendocument:xmlns:office:1.0'}
FIELDS=[('Received','Total requests received'),('On hold or lapsed','Requests on-hold or lapsed'),('Advice and assistance','Requests where advice and assistance provided'),('Information not held','Requests where information not held'),('Resolvable','Total "resolvable" requests'),('Granted in full','Initial Outcome Granted in full'),('Partially withheld','Initial Outcome  Partially withheld'),('Fully withheld','Initial Outcome  Fully withheld'),('Response pending','Initial Outcome Response not yet provided'),('Vexatious','Fully refused - vexatious'),('Repeated','Fully refused - repeated'),('Cost limit','Fully refused - cost limit'),('IR total','Total Internal Reviews'),('IR known','Internal Reviews with outcome known'),('IR upheld full','IR number upheld in full'),('IR upheld part','IR number upheld in part'),('IR overturned','IR number overturned'),('ICO total','ICO Total Complaints'),('ICO known','ICO Complaints with known outcome'),('ICO upheld full','ICO Number upheld in full'),('ICO upheld part','ICO Number upheld in part'),('ICO overturned','ICO Number overturned')]
OUTCOMES=['Granted in full','Partially withheld','Fully withheld','Response pending']
REVIEW=['Upheld in full','Upheld in part','Overturned']
SUMMARY=['Received 2024','On hold or lapsed 2024','Advice and assistance 2024','Information not held 2024','Resolvable 2024','Procedural refusals 2024','Adjusted resolvable 2024','IR received 2024','IR known outcomes 2024','ICO complaints 2023','ICO known outcomes 2023','ICO complaints 2024','ICO known outcomes 2024']
SCOPES=['All','Departments','Other']
def ods(path):
 with zipfile.ZipFile(path)as z:root=E.fromstring(z.read('content.xml'))
 out={}
 for tab in root.findall('.//t:table',NS):
  rows=[]
  for tr in tab.findall('t:table-row',NS):
   row=[]
   for c in tr:
    if E.QName(c).localname not in ['table-cell','covered-table-cell']:continue
    raw=c.get('{'+NS['o']+'}value');v=float(raw)if raw is not None else ' '.join(c.xpath('.//x:p//text()',namespaces=NS))
    row.extend([v]*min(int(c.get('{'+NS['t']+'}number-columns-repeated','1')),128))
   rows.extend([row]*min(int(tr.get('{'+NS['t']+'}number-rows-repeated','1')),300))
  out[tab.get('{'+NS['t']+'}name')]=rows
 return out
def raw_rows(root):
 root=Path(root);t=ods(root/'foi-annual-2024.ods');groups={}
 for sn in ['7_Outcomes_table','18_ICO_complaints_outcomes']:
  group=None
  for row in t[sn]:
   a=str(row[0])if row else ''
   if a.startswith('Table ')and'Departments of State'in a:group='Departments'
   elif a.startswith('Table ')and'Other monitored bodies'in a:group='Other'
   elif group and a and not a.startswith(('Government body','Worksheet','This worksheet','Table ')):
    key=re.sub(r'\s*\[note[^\]]*\]','',a).strip();groups[key]=group
 rows=[]
 with open(root/'foi-annual-2024.csv',encoding='utf-8-sig',newline='')as f:
  for r in csv.DictReader(f):
   if r['Quarter']not in ['2023','2024']:continue
   name=r['Government body'];assert name in groups,name
   vals=[]
   for _,field in FIELDS:
    v=r[field].strip();vals.append(int(v.replace(',',''))if re.fullmatch(r'[\d,]+',v)else v)
   rows.append([int(r['Quarter']),name,groups[name],*vals])
 assert len(rows)==82
 return sorted(rows,key=lambda r:(r[0],r[1]))
def expected(root,scope='All'):
 assert scope in SCOPES;rows=raw_rows(root);sums={}
 for year in[2023,2024]:
  subset=[r for r in rows if r[0]==year and(scope=='All'or r[2]==scope)]
  sums[year]={k:sum(r[3+j]for r in subset)if all(type(r[3+j])is int for r in subset)else None for j,(k,_)in enumerate(FIELDS)}
 a,b=sums[2024],sums[2023];p=sum(a[k]for k in['Vexatious','Repeated','Cost limit']);den=a['Resolvable'];adj=den-p
 outcomes=[[k,a[k],float(Fraction(a[k],den)),a[k]-(p if k=='Fully withheld'else 0),float(Fraction(a[k]-(p if k=='Fully withheld'else 0),adj))]for k in OUTCOMES]
 reviews=[[label,a[k],float(Fraction(a[k],a['IR known'])),b[l],float(Fraction(b[l],b['ICO known']))]for label,k,l in zip(REVIEW,['IR upheld full','IR upheld part','IR overturned'],['ICO upheld full','ICO upheld part','ICO overturned'])]
 vals=[a['Received'],a['On hold or lapsed'],a['Advice and assistance'],a['Information not held'],den,p,adj,a['IR total'],a['IR known'],b['ICO total'],b['ICO known'],a['ICO total'],'Not reported']
 assert sum(r[1]for r in outcomes)==den and sum(r[3]for r in outcomes)==adj
 assert sum(r[1]for r in reviews)==a['IR known']and sum(r[3]for r in reviews)==b['ICO known']
 assert a['Received']-a['On hold or lapsed']-a['Advice and assistance']-a['Information not held']==den
 # Independent ODS aggregate cross-check, including the different request cohort.
 tables=ods(Path(root)/'foi-annual-2024.ods');r=4+SCOPES.index(scope)
 assert tables['7_Outcomes_table'][r][4]==den
 assert tables['8_Outcomes_exc_refusal'][r][4]==adj
 assert tables['14_IRs'][r][2]==a['IR known']
 assert tables['18_ICO_complaints_outcomes'][r][2]==b['ICO known']
 return {'scope':scope,'summary':[[k,v]for k,v in zip(SUMMARY,vals)],'outcomes':outcomes,'reviews':reviews,'raw_rows':rows}
