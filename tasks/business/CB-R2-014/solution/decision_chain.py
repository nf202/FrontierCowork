"""Native editable decisions and version history; public policies and source workbook only."""
from pathlib import Path
import json,collections

def update(w,cfg,policy,rows,out):
 dp=json.loads(Path('/workspace/input/decision_policy.json').read_text());mode=cfg['mode'];name='DecisionLedger';s=w[name] if name in w else w.create_sheet(name)
 old={str(r[0]):list(r) for r in s.iter_rows(min_row=2,values_only=True) if r[0] is not None};new={};source={}
 if mode=='contribution':
  for cid in dp['customer_ids']:
   selected=[(i+2,x) for i,x in enumerate(rows) if x[2]==cid];key='account/'+cid;formula='+' .join('Evidence!I'+str(i) for i,x in selected) or '0';new[key]=['='+formula,f'=MIN(MAX(BROW,0)*{dp["rate"]},{dp["cap"]})',''];source[key]=[str(x[0]) for _,x in selected]
 elif mode=='versions':
  group=collections.defaultdict(list)
  for i,x in enumerate(rows,2):
   key=x[1]+'/'+('known_history' if policy['scope']=='pooled' and x[2]!='NaN' else x[2]);group[key].append((i,x))
  for key,items in group.items():
   new[key]=['='+'+'.join('Evidence!D'+str(i) for i,x in items),f'=MIN(ROUNDUP(BROW/{dp["records_per_hour"]},0),{dp["cap"]})',key.split('/')[0]+'/known_history' if policy['scope']=='separate' and not key.endswith('/NaN') else ''];source[key]=[str(x[0]) for _,x in items]
 elif mode=='sentinel':
  for kind in ['contradiction','no_previous','known_elapsed']:
   formula={'contradiction':'=SUM(Evidence!H2:H'+str(len(rows)+1)+')','no_previous':'=COUNTIF(Evidence!G2:G'+str(len(rows)+1)+',"no_previous")','known_elapsed':'=COUNTIF(Evidence!G2:G'+str(len(rows)+1)+',"elapsed_days")'}[kind];new[kind]=[formula,f'=MIN(ROUNDUP(BROW/{dp["records_per_hour"]},0),{dp["cap"]})',''];source[kind]=['all evidence rows; criterion '+kind]
 elif mode=='strata':
  for r in range(2,8):
   key=str(w['Summary'].cell(r,1).value);new[key]=[f'=Summary!B{r}',f'=IF(Summary!F{r}="small_sample",{dp["small_hours"]},{dp["other_hours"]})',''];source[key]=[key]
 else:raise ValueError(mode)
 s.delete_rows(1,s.max_row);s.append(['decision_key','source_measure','proposed_resource','manual_state','committed_resource','status','parent_key','owner_note'])
 for i,key in enumerate(sorted(set(old)|set(new)),2):
  previous=old.get(key,[]);note=previous[7] if len(previous)>7 else '';entry=new.get(key)
  if entry is None:s.append([key,0,0,'historical_only',0,'retired','',note]);continue
  measure,proposal,parent=entry;lock=dp.get('locks',{}).get(key);hold=key in dp.get('holds',[]);review=mode=='versions' and policy['scope']=='separate' and parent and key not in dp.get('authorized_children',[])
  state='hold' if hold else 'needs_child_authorization' if review else 'locked' if lock is not None else 'active';manual='locked' if lock is not None else 'none';committed='=0' if hold or review else '='+str(lock) if lock is not None else f'=C{i}';s.append([key,measure,proposal.replace('ROW',str(i)),manual,committed,state,parent,note])
 # Record the current policy/source interpretation. Previous archived snapshots are immutable.
 history=out/'decision-history.json';archive=json.loads(history.read_text()) if history.exists() else {}
 version=policy['version'];facts={'version':version,'policy':dp,'source_keys':source,'active_keys':sorted(new),'retired_keys':sorted(set(old)-set(new))}
 if version in archive:assert archive[version]==facts,'Refuse to rewrite prior decision version'
 else:archive[version]=facts
 history.write_text(json.dumps(archive,indent=2)+'\n')
 return dp

def export(data,hb):
 d=hb['OperatingPlan'] if 'OperatingPlan' in hb else hb.create_sheet('OperatingPlan');d.delete_rows(1,d.max_row);d.append(['decision_key','committed_resource','status','schedulable_resource'])
 for i,row in enumerate(data['DecisionLedger'].iter_rows(min_row=2,values_only=True),2):d.append([row[0],row[4],row[5],f'=IF(OR(C{i}="active",C{i}="locked"),B{i},0)'])
 q=hb['PlanTotals'] if 'PlanTotals' in hb else hb.create_sheet('PlanTotals');q['A1']='total_schedulable_resource';q['B1']=f'=SUM(OperatingPlan!D2:D{d.max_row})';q['A2']='held_or_unapproved';q['B2']=f'=COUNTIF(OperatingPlan!C2:C{d.max_row},"hold")+COUNTIF(OperatingPlan!C2:C{d.max_row},"needs_child_authorization")';q['A3']='retired';q['B3']=f'=COUNTIF(OperatingPlan!C2:C{d.max_row},"retired")'
