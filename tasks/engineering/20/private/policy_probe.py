import csv,json,subprocess,sys
from pathlib import Path
sys.path.insert(0,'/public')
from physics import metrics
w=Path('/workspace');original=json.loads((w/'submission/design.json').read_text())
summary={}
for name,target,peak in [('a',25.5,20),('b',25.5,100),('c',25.0,40)]:
    p=w/('policy_probe_'+name);p.mkdir();sub=p/'submission';sub.mkdir()
    d=json.loads(json.dumps(original));d['demand_policy'].update(target_c=target,peak_weight=peak)
    (sub/'design.json').write_text(json.dumps(d,indent=2)+'\n')
    subprocess.run(['/usr/bin/python3','-I','-S','/public/launch.py','--worker','energy:demand_policy','--submission',str(sub),'--output',str(p/'energy')],check=True)
    rows=[{k:v if k in ('events','controller') else float(v) for k,v in r.items()} for r in csv.DictReader((p/'energy/trace.csv').open())]
    summary[name]={'policy':d['demand_policy'],'metrics':metrics(rows)}
    (w/'policy_probes.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({name:summary[name]}),flush=True)
