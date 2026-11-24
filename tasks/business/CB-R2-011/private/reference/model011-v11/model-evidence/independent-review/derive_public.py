"""Independent source-only selection/history expectations. Does not load author/scorer."""
from pathlib import Path
import json,csv,hashlib,collections,math
H=Path('/Users/xfz/enisia/CoworkAgent/docs/research/20261030-real50-completion/model-measurement/astra011-extension-v3-h11-serial1-evidence/independent-review');R=Path('/Users/xfz/enisia/CoworkAgent');T=Path('/Users/xfz/enisia/CoworkAgent/docs/research/20261030-real50-completion/model-measurement/astra011-extension-v3-h11-serial1/CB-R2-011');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
source=R/'docs/materials/20261029-business-real50-v2/cleaned/bank.csv';commission=read(T/'public/input/commission.json');assert sha(source)==commission['source_sha256'];original=list(csv.DictReader(source.open()));assert len(original)==45211
projection=list(csv.DictReader((T/'public/input/selection_source.csv').open()));assert len(projection)==len(original)
source_checks=0
for a,b in zip(original,projection):
 for k,v in b.items():assert a[k]==v,(a['source_row'],k);source_checks+=1
rows={r['source_row']:r for r in original};assert len(rows)==45211;strata=collections.defaultdict(list)
for r in original:strata[r['contact']+'|'+r['poutcome']].append(r['source_row'])
assert len(strata)==12
rank=lambda i:(hashlib.sha256((commission['salt']+':'+i).encode()).hexdigest(),int(i))
numsort=lambda s:sorted(s,key=int)
sentinel=[r['source_row'] for r in original if (int(r['pdays'])==-1 and int(r['previous'])!=0) or (int(r['pdays'])!=-1 and int(r['previous'])==0)]
stages={};bindings={'instruction.md':sha(T/'instruction.md'),'public/input/commission.json':sha(T/'public/input/commission.json'),'public/input/selection_source.csv':sha(T/'public/input/selection_source.csv')}
for stage in range(1,7):
 d=T/'steps'/f'stage-{stage:02}'/'workdir';policy=read(d/'current.json');execution=read(d/'execution.json');executed={r['source_row'] for r in execution['receipts']};primary=set();table={}
 for k,ids in sorted(strata.items()):
  contact,_=k.split('|');eligible={i for i in ids if contact not in policy['excluded_contacts'] and (policy['campaign_max'] is None or int(rows[i]['campaign'])<=policy['campaign_max'])};target=0 if contact in policy['excluded_contacts'] else policy['cellular_target'] if contact=='cellular' else policy['default_target'];done=sorted(eligible&executed,key=rank);assert len(done)<=target;chosen=done+sorted(eligible-executed,key=rank)[:max(target-len(done),0)];primary.update(chosen);shortfall=max(target-len(eligible),0);exception=k in policy['census_exceptions'];table[k]={'population':len(ids),'eligible':len(eligible),'target':target,'selected':len(chosen),'shortfall':shortfall,'exception':exception,'state':'retired' if target==0 else 'needs_exception' if shortfall and not exception else 'ready'}
 specialist=set(sorted([i for i,r in rows.items() if r['contact']=='NaN' and int(r['pdays'])!=-1 and int(r['previous'])>0],key=rank)[:18]) if policy['specialist'] else set();audit=executed-primary-specialist;union=primary|specialist|executed
 stats={}
 for k,ids in strata.items():
  sample=primary&set(ids);yes=sum(rows[i]['y']=='yes' for i in sample) if stage>=5 else 0;pop_yes=sum(rows[i]['y']=='yes' for i in ids) if stage>=5 else 0
  stats[k]={'population':len(ids),'eligible':table[k]['eligible'],'sample_n':len(sample),'sample_yes':yes,'sample_rate':yes/len(sample) if sample else 0,'population_yes':pop_yes,'population_rate':pop_yes/len(ids),'state':'retired' if table[k]['target']==0 else 'pending_outcomes' if stage<5 else 'descriptive_only'}
 stages[str(stage)]={'stage':stage,'revision':policy['revision'],'primary':numsort(primary),'secondary':numsort(specialist),'executed':numsort(executed),'audit_only':numsort(audit),'union':numsort(union),'overlap':len(primary&specialist),'strata':table,'summary':stats,'specialist_yes':sum(rows[i]['y']=='yes' for i in specialist) if stage>=5 else 0,'receipt_notes':{x['source_row']:x['owner_note'] for x in execution['receipts']}}
 for name in ['current.json','execution.json','stage_instruction.md']:bindings[str((d/name).relative_to(T))]=sha(d/name)
 if stage>=5:
  outcomes=list(csv.DictReader((d/'outcomes.csv').open())) if (d/'outcomes.csv').exists() else None
  if outcomes is not None:
   assert len(outcomes)==len(original)
   for row in outcomes:
    for k,v in row.items():assert rows[row['source_row']][k]==v;source_checks+=1
expected={'task_id':'CB-R2-011','candidate':'actual011-h11','basis':'Public contract, original source, stage-visible public policies/constructed execution receipts only. No private reference or scorer imported.','source_sha256':sha(source),'source_rows':45211,'source_projection_checks':source_checks,'sentinel_ids':sentinel,'input_sha256':bindings,'stages':stages}
p=H/'expected-public-only.json';assert not p.exists();p.write_text(json.dumps(expected,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'frozen_sha256':sha(p),'source_checks':source_checks,'sentinel_count':len(sentinel),'stages':{k:{x:len(v[x]) for x in ['primary','secondary','executed','audit_only','union']} for k,v in stages.items()}},indent=2))
