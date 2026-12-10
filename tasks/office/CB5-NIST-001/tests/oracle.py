"""Independent procedural state oracle: no spreadsheet formula imports."""
from pathlib import Path
from datetime import datetime
from email import policy
from email.parser import BytesParser
import json,re
import openpyxl

def serial(t):
 if isinstance(t,(float,int)):return float(t)
 if isinstance(t,datetime):return(t.replace(tzinfo=None)-datetime(1899,12,30)).total_seconds()/86400
 return serial(datetime.fromisoformat(t.replace('Z','+00:00')))
def load_sources(src):
 src=Path(src);node=json.loads((src/'public-contract.json').read_text())['nodes'];bylabel={x['source_text']:x['id']for x in node}
 def rows(f):
  w=openpyxl.load_workbook(src/f,data_only=True);return [list(r)for r in w.active.iter_rows(min_row=2,values_only=True)if r[0]]
 reg=rows('change-register.xlsx');ev=rows('review-evidence.xlsx')
 for r in ev:r[4]=bylabel[r[4]];r[7]=serial(r[7])
 notices=[]
 for f in sorted(src.glob('RV_*.eml')):
  m=BytesParser(policy=policy.default).parsebytes(f.read_bytes());body=m.get_body(preferencelist=('plain',)).get_content();d=dict(re.findall(r'^([^:\n]+): (.+)$',body,re.M))
  notices.append([d['Notice ID'],d['Change ID'],d['Adopted revision'],d['Notice status'],serial(d['Recorded at'])])
 return {'register':reg,'evidence':ev,'notices':notices,'cutoff':serial('2026-05-20T17:00Z')}
def evaluate(data,graph,scenario='baseline'):
 import copy
 d=copy.deepcopy(data)
 if scenario=='approval_received':next(r for r in d['evidence']if r[0]=='EV_C02_APPROVAL1')[6]='APPROVED'
 if scenario=='notice_withdrawn':next(r for r in d['notices']if r[0]=='RV_C04')[3]='DRAFT'
 edges={(r['from'],(r['condition']or'NEXT').upper()):r['to']for r in graph['edges']}
 decisions={'N01','N02','N07','N08','N10','N11'};traces=[];readiness=[]
 for cid,description,regrev in d['register']:
  ns=[n for n in d['notices']if n[1]==cid and n[3]=='APPROVED'and n[4]<=d['cutoff']];rev=max(ns,key=lambda n:n[4])[2]if ns else regrev
  eligible=[r for r in d['evidence']if r[1]==cid and r[2]==rev and r[6]=='APPROVED'and r[7]<=d['cutoff']]
  def pick(n,a):
   rr=[r for r in eligible if r[4]==n and r[3]==a]
   return max(rr,key=lambda r:(r[7],r[0]))if rr else None
  node='N01';attempt=0;seen=[];pre=False
  for step in range(1,25):
   seen.append(node);ev=pick(node,attempt);eid=ev[0]if ev else'';result=ev[5]if ev else'';nxt='';na=attempt
   if node=='N17':state='ABANDONED'if'N12'in seen else'COMPLETE';eid=result=''
   elif node=='N13'and pre and any(not pick(n,0)or pick(n,0)[5]!='DONE'for n in['N03','N05']):state='PREAPPROVAL_HOLD';eid=result=''
   elif ev is None:state='PENDING_EVIDENCE'
   elif node=='N01'and result=='NO':state='WAITING_CHANGE'
   else:
    branch=result if node in decisions else'NEXT'
    if node not in decisions and result!='DONE':raise ValueError('source action result invalid')
    nxt=edges[(node,branch)];na=attempt+(node=='N09');state='ADVANCE'if step<24 else'LIMIT_REACHED'
    if node=='N02'and result=='YES':pre=True
   if state=='LIMIT_REACHED':nxt='';na=attempt
   traces.append([cid,step,node,attempt,eid,result,nxt,na,state])
   if state!='ADVANCE':break
   node,attempt=nxt,na
  readiness.append([cid,rev,node,attempt,state,int(node=='N13'and state=='PENDING_EVIDENCE'),eid])
 states=[r[4]for r in readiness]
 summary=[['CHANGE_COUNT',len(readiness)],['READY_COUNT',sum(r[5]for r in readiness)],['COMPLETE_COUNT',states.count('COMPLETE')],['ABANDONED_COUNT',states.count('ABANDONED')],['PENDING_COUNT',states.count('PENDING_EVIDENCE')],['PREAPPROVAL_HOLD_COUNT',states.count('PREAPPROVAL_HOLD')],['WAITING_COUNT',states.count('WAITING_CHANGE')],['LIMIT_COUNT',states.count('LIMIT_REACHED')]]
 return {'Register':d['register'],'Evidence':d['evidence'],'Notices':d['notices'],'Trace':traces,'Readiness':readiness,'Summary':summary,'Graph':[[a,b,c]for(a,b),c in edges.items()]}
