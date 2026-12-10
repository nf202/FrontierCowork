from pathlib import Path
import json,openpyxl
from openpyxl.utils import get_column_letter
from decimal import Decimal as D

def expected(root,changed=False):
 p=Path(root)/'input';c=json.loads((p/'case.json').read_text());w=openpyxl.load_workbook(p/'sources/ons-business-demography.xlsx',data_only=True,read_only=True);out={s:{}for s in ['Summary','Inputs','Facts','Claims','Districts','Waitlist','Audit']}
 def row(s,r,v):
  for i,x in enumerate(v,1):out[s][get_column_letter(i)+str(r)]=float(x)if isinstance(x,D)else x
 facts=[]
 for r,d in enumerate(c['districts'],2):
  found=[]
  for sn,cols in [('Table 5.1a',[2,11]),('Table 5.1d',[2,5])]:
   hits=[v for v in w[sn].values if str(v[0]).strip()==d['id']]
   if len(hits)!=1:raise RuntimeError('ONS district source key not unique')
   found.extend(hits[0][i]for i in cols)
  a,b,e,f=map(D,found);row('Facts',r,[d['id'],d['name'],a,b,e,f,1-f/e,b/a])
 def adjudicate(records,key):
  out={}
  for k in {x[key]for x in records}:
   valid=[x for x in records if x[key]==k and x['approval']=='approved'];out[k]=max(valid,key=lambda x:x['version'])
  return out
 awards=adjudicate(c['award_versions'],'business');inv=adjudicate(c['invoices'],'invoice');audit=[]
 for records,key,chosen in [(c['award_versions'],'business',awards),(c['invoices'],'invoice',inv)]:
  for x in records:audit.append([x['record'],'accepted'if x==chosen[x[key]]else'draft'if x['approval']=='draft'else'superseded'])
 by_d={d['id']:{'received':D(0),'released':D(0),'outstanding':D(0)}for d in c['districts']};total=[D(0)]*7;share=D('.35'if changed else'.45');ret=D('.2'if changed else'.1')
 for r,b in enumerate(c['awards'],2):
  cap=D(awards[b['id']]['cap']);cost=sum((D(x['amount'])for x in inv.values()if x['business']==b['id']and x['paid']and x['eligible']),D(0));advance=D(str(b['advance']));received=sum((D(x['amount'])for x in c['recoveries']if x['business']==b['id']and x['status']=='received'),D(0));ent=min(cap,cost*share);held=ent*ret;pay=max(D(0),ent-held-advance);due=max(D(0),advance-ent);outstanding=max(D(0),due-received)
  row('Claims',r,[b['id'],b['district'],awards[b['id']]['record'],cap,cost,advance,received,ent,held,pay,due,outstanding,ent]);dd=by_d[b['district']];dd['received']+=received;dd['released']+=cap-max(advance,ent);dd['outstanding']+=outstanding
  for j,v in [(0,ent),(1,held),(2,pay),(3,outstanding),(6,advance)]:total[j]+=v
 waitrows={}
 for r,d in enumerate(c['districts'],2):
  dd=by_d[d['id']];available=D(d['opening_uncommitted'])+dd['received']+dd['released'];left=available
  for x in sorted([x for x in c['waitlist']if x['district']==d['id']],key=lambda x:x['rank']):
   allow=int(x['match_confirmed']and D(x['grant'])<=left);grant=D(x['grant'])*allow;left-=grant;waitrows[x['id']]=[x['id'],x['district'],x['rank'],x['grant'],int(x['match_confirmed']),allow,grant]
  total[4]+=available-left;total[5]+=left;row('Districts',r,[d['id'],d['opening_uncommitted'],dd['received'],dd['released'],dd['outstanding'],available,available-left,left])
 for r,x in enumerate(c['waitlist'],2):row('Waitlist',r,waitrows[x['id']])
 for x in c['recoveries']:audit.append([x['id'],x['status']])
 for r,x in enumerate(audit,2):row('Audit',r,x)
 names=['Grant entitlement','Retained unpaid','Payment approvals now','Outstanding recoveries','New waitlist commitments','Uncommitted ringfenced balance','Original advances already paid']
 for r,(n,v)in enumerate(zip(names,total),2):row('Summary',r,[n,v])
 out['Inputs'].update(B2=float(share),B3=float(ret));return out
