#!/usr/bin/env python3
"""Candidate isolated-verifier supervisor. Source prepared; actual execution pending.
NEVER execute untrusted submissions on author host. A reviewed runtime supplies the
isolation record and mounts only this task's inputs/submission into the verifier.
"""
import argparse,hashlib,json,os,resource,shutil,signal,subprocess,sys,time,zipfile,xml.etree.ElementTree as E
from pathlib import Path
from check import diagnose,N,T,O

def change(path,mode):
 with zipfile.ZipFile(path) as z:files={k:z.read(k) for k in z.namelist()}
 root=E.fromstring(files['content.xml']);geo='UK' if mode=='common_weight_change' else 'Eng'
 tab=next(t for t in root.findall('.//t:table',N) if t.get(T+'name')==('Waste_Gen_UK_2010_to_2020' if geo=='UK' else 'Waste_Gen_Eng_2010_to_2024'))
 year='2010' if mode=='common_weight_change' else '2024(a)' if mode in ['native_value_stale_display','latest_missing'] else '2020'
 count=0
 for row in tab.findall('t:table-row',N):
  cells=[]
  for c in row:
   if c.tag in [T+'table-cell',T+'covered-table-cell']:cells += [c]*min(int(c.get(T+'number-columns-repeated','1')),max(0,22-len(cells)))
  if len(cells)<22:continue
  txt=lambda c:' '.join(''.join(c.itertext()).split())
  if txt(cells[0])!=year or txt(cells[3])!='Total':continue
  code=txt(cells[1]);wanted='Total' if mode=='control_total_only' else '10.1'
  if mode=='zero_industry_denominator':
   if code=='Total':continue
   cells[4].set(O+'value','0');count+=1;continue
  if code!=wanted:continue
  c=cells[4];old=float(c.get(O+'value'))
  if mode=='latest_missing':c.attrib.pop(O+'value',None)
  else:c.set(O+'value',str(old+({'containment_failure':1e9,'control_total_only':12345,'common_weight_change':1500}.get(mode,100000))))
  count+=1;break
 if count==0:raise ValueError('mutation target absent')
 files['content.xml']=E.tostring(root,encoding='utf-8',xml_declaration=True)
 with zipfile.ZipFile(path,'w') as z:
  z.writestr('mimetype',files.pop('mimetype'),compress_type=zipfile.ZIP_STORED)
  for k,v in files.items():z.writestr(k,v,compress_type=zipfile.ZIP_DEFLATED)
 return count

def limit():
 os.setsid();resource.setrlimit(resource.RLIMIT_AS,(4096*1024**2,4096*1024**2));resource.setrlimit(resource.RLIMIT_CPU,(300,300))

def main():
 ap=argparse.ArgumentParser()
 for s in ['input-dir','submission','workspace','isolation-record']:ap.add_argument('--'+s,required=True)
 a=ap.parse_args();att=Path(a.isolation_record)
 if att.is_symlink() or att.stat().st_uid!=os.geteuid() or att.stat().st_mode&0o022:raise RuntimeError('untrusted isolation record')
 r=json.loads(att.read_text())
 if not all(r.get(k) is True for k in ['separate_verifier','no_network','private_host_unmounted','agent_stopped','task_binding_verified']):raise RuntimeError('infrastructure_incomplete: reviewed isolated verifier required')
 sub=Path(a.submission).resolve();inp=Path(a.input_dir).resolve();work=Path(a.workspace).resolve()
 if work.is_relative_to(sub) or work.is_relative_to(inp):raise RuntimeError('workspace overlaps immutable input/submission')
 if any(p.is_symlink() for p in sub.rglob('*')):raise RuntimeError('submission contains symlink; collect safely then adjudicate equivalent layout')
 work.mkdir(parents=True,exist_ok=False);cases=[];start=time.monotonic()
 spec=json.loads((Path(__file__).parent/'replay_spec.json').read_text())
 for spec_case in spec['operations']:
  name=spec_case['name'];base=work/name;base.mkdir();ci=base/'input';co=base/'outputs';shutil.copytree(inp,ci);shutil.copytree(sub,co)
  change(ci/'waste.ods',name)
  # Bind the mutated input for every result, including failures/timeouts.
  hashes={str(p.relative_to(ci)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(ci.rglob('*')) if p.is_file()}
  binding={'exact_input_path':str(ci.resolve()),'exact_input_sha256':hashes}
  (base/'exact_input.json').write_text(json.dumps(binding,ensure_ascii=False,indent=2)+'\n')
  # The task contract defines this reproducible CLI; legitimate native alternatives need integration adjudication.
  argv=[sys.executable,str(co/'analysis.py'),'--input-dir',str(ci),'--output-dir',str(co),'--stage','revision']
  if time.monotonic()-start>1800:
   cases.append(dict(binding,case=name,status='infrastructure_incomplete',reason='supervisor reserve reached'));break
  try:
   with (base/'stdout.txt').open('w') as stdout,(base/'stderr.txt').open('w') as stderr:
    proc=subprocess.Popen(argv,cwd=co,stdout=stdout,stderr=stderr,preexec_fn=limit,env={'PATH':os.environ.get('PATH','/usr/bin:/bin'),'LANG':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1'})
    try:code=proc.wait(timeout=300)
    except subprocess.TimeoutExpired:
     os.killpg(proc.pid,signal.SIGKILL);proc.wait();cases.append(dict(binding,case=name,status='submission_resource_limit',seconds_limit=300));continue
   if code:
    cases.append(dict(binding,case=name,status='submission_execution_error',returncode=code));continue
   if hashes!={str(p.relative_to(ci)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(ci.rglob('*')) if p.is_file()}:
    cases.append(dict(binding,case=name,status='input_mutated_during_rebuild',strict_pass=None));continue
   d=diagnose(ci,co,'revision');(base/'diagnostic.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');cases.append(dict(binding,case=name,status='rebuilt',command=argv,output_sha256={str(p.relative_to(co)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(co.rglob('*')) if p.is_file()},technical_pass=d['technical_pass'],strict_pass=None,professional_visual='pending'))
  except OSError as ex:
   cases.append(dict(binding,case=name,status='infrastructure_incomplete',reason=str(ex)));break
 (work/'replay_summary.json').write_text(json.dumps({'actual_separate_verifier_execution':True,'cases':cases,'strict_pass':None},ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
