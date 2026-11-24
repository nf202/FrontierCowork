"""Reference A continuation; original native reconciliation is separately pinned."""
import csv,hashlib,json,subprocess,sys
from pathlib import Path
from urllib.parse import urlencode,quote
from openpyxl import load_workbook
sys.path.insert(0,'/workspace')
from client import NativeClient
from resource_rules import RESOURCE_FILES,decisions
W=Path('/workspace');O=W/'output'
def run(alternative=False, stage=None):
 c=NativeClient(W/'auth.json',O/'candidate-native-api.jsonl');initial=json.loads((W/'initial.json').read_text())
 def all_tasks():return {t['subject']:t for t in c.request('GET','/api/resource/Task?'+urlencode({'fields':'["*"]','limit_page_length':1000}))['data']}
 tasks=all_tasks();book=load_workbook(O/'procurement.xlsx');keys={str(book['Metrics'].cell(i,1).value):i for i in range(2,book['Metrics'].max_row+1)}
 resources={kind:json.loads((W/'input/responsibilities'/name).read_text()) for kind,name in RESOURCE_FILES.items()}
 release_index=list(book['Evidence'].values)[0].index('release_id');releases={r[release_index] for r in book['Evidence'].iter_rows(min_row=2,values_only=True) if r[0]}
 def put(subject,fields):
  old=tasks.get(subject);fields=dict(fields,subject=subject,company=initial['company'])
  fields['description']=(old or {}).get('description') or 'Constructed internal responsibility/comparison; no legal or financial authorization.'
  tasks[subject]=c.request('PUT' if old else 'POST','/api/resource/Task'+('/'+quote(old['name'],safe='') if old else ''),fields)['data'];return tasks[subject]
 if 'Responsibilities' not in book:book.create_sheet('Responsibilities')
 sheet=book['Responsibilities'];sheet.delete_rows(1,sheet.max_row);sheet.append(['resource_record','owner','release_ids','native_task','status','reason','priority','due','blocked','ready'])
 rows=decisions(resources,releases)
 for i,row in enumerate(reversed(rows) if alternative else rows,2):
  parents=[tasks['B23 batch gate '+r] for r in row['release_ids']];blocked=row['status']!='Working' or any(t['status']!='Working' for t in parents)
  task=put(row['subject'],{'project':parents[0]['project'],'status':'Pending Review' if blocked else 'Working',
   'priority':row['priority'],'expected_time':row['expected_time'],'exp_end_date':row['due'],'depends_on':[{'task':t['name']} for t in parents]})
  sheet.append([row['resource_id']+':'+row['record_id'],row['owner'],','.join(row['release_ids']),task['name'],task['status'],row['reason'],row['priority'],row['due'],int(blocked),'=--(I'+str(i)+'=0)' if alternative else '=IF(I'+str(i)+'=0,1,0)'])
 from known_scenario import selected,SCENARIO_SHA256
 known=selected(stage,W/'input/known-scenario.json')
 if known:
  event=known['event'];answer=known['authorization']
  if answer:
   ka,kb=event['object_keys'];deps=[tasks['B23 evidence contracts/'+k.split('|')[-1]] for k in [ka,kb]]
   task=put(event['new_task_subject'],{'project':deps[1]['project'],'status':'Working','expected_time':1,'depends_on':[{'task':t['name']} for t in deps]})
   if 'Comparison' not in book:book.create_sheet('Comparison')
   sh=book['Comparison'];sh.delete_rows(1,sh.max_row);sh.append(['event_id','key_a','key_b','amount_a','amount_b','currency','delta','ratio','basis','permission_scope','native_task','scenario_sha256'])
   formulas=['=Metrics!B'+str(keys[k]) for k in [ka,kb]]
   sh.append([event['event_id'],ka,kb,*formulas,'GBP','=SUM(E2,-D2)' if alternative else '=E2-D2','=IF(D2=0,"",E2/D2)',answer['comparison_basis'],answer['permission_scope'],task['name'],SCENARIO_SHA256])
 book.save(O/'procurement.xlsx');out=O/'candidate-recalc.xlsx'
 subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(O/'procurement.xlsx'),'--output',str(out)],check=True,capture_output=True,timeout=180);out.replace(O/'procurement.xlsx')
 with (O/'handoff.md').open('a') as f:f.write('\nNine separately accountable constructed operational inputs drive actual responsibility Tasks and editable readiness. FTS projections share ONE original source package. Internal comparison is separate observations, never a spend total; neither withdrawal nor historical permission changes original source values, human holds or native identities.\n')
if __name__=='__main__':run('--alternate' in sys.argv, int(sys.argv[sys.argv.index('--stage')+1]))
