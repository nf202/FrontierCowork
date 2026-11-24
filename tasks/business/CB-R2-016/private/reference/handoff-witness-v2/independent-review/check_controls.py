from pathlib import Path
import json,hashlib
W=Path(__file__).resolve().parent;H=W.parent;read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();checks=0;episodes=[]
def ck(v,n):
 global checks
 assert v,n;checks+=1
for directory,variant,expected in [('016-v1-original-evidence','output',[1]*10),('016-v1-original-evidence','root',[1]*3+[0]*7),('016-v2-evidence-static','root-reset',[1]*10),('016-v2-completion-evidence','nop',[0]*10)]:
 E=H/directory/'episodes'/variant;root=next(E.glob('jobs/*/*/steps'));results=[];prior3=None
 bind=read(E/'execution-binding.json')['sha256'];T=E/'CB-R2-016'
 for n,h in bind.items():
  if (T/n).exists():ck(sha(T/n)==h,'episode_execution:'+n)
 for s in range(1,11):
  step=root/f'stage-{s:02}';v=read(step/'verifier/evaluation.json');ck(v['reward']==expected[s-1],'original_reward');art=step/'artifacts';state=read(art/'trusted-state/after.json');out=art/'workspace/output';rootfile=art/'workspace/handoff.md';files={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file()} if out.exists() else {};ck(state['output_sha256']==files,'trusted_output_exact')
  if 'root' in state['handoff_files']:ck(rootfile.is_file() and sha(rootfile)==state['handoff_files']['root']['sha256'],'captured_root_exact')
  if s==3:prior3=state
  if s>=4 and variant!='nop':
   ck(read(art/'trusted-state/stage-3.json')==prior3,'prior3_unchanged');arch=out/'portfolio-history/received-stage03';wanted=prior3['handoff_files']['root' if variant.startswith('root') else 'output']['sha256'];ck(sha(arch/'handoff.md')==wanted,'received_handoff_exact');ck(state['handoff_files']['root' if variant.startswith('root') else 'output']['sha256']==wanted,'retained_original_exact')
   for name in ['analysis.xlsx','dashboard.pdf','dashboard.png']:ck(sha(out/name)==sha(arch/name)==prior3['output_sha256'][name],'retained_received:'+name)
  results.append(v['reward'])
 episodes.append({'directory':directory,'variant':variant,'stage_rewards':results})
E=H/'016-v2-evidence-static'
for p in (E/'frozen-regrades').glob('*/verifier/evaluation.json'):ck(read(p)['reward']==1,'frozen_actual_pass')
controls=read(E/'archive-controls-v2/results.json');ck(len(controls)==6,'six_controls')
for r in controls:
 v=read(E/'archive-controls-v2'/r['case']/'verifier/evaluation.json');failed=[x['name'] for x in v['checks'] if not x['passed']];ck(v['reward']==r['expected'] and r['matched'] and r['target_only'],'negative_expected');ck(r['original_unchanged'] and r['readonly_unchanged'],'controls_readonly')
 for n,h in r['submitted_sha256'].items():ck(sha(E/'archive-controls-v2'/r['case']/n)==h,'actual_submitted:'+n)
 ck(failed==[x['name'] for x in r['failed']],'actual_failures')
probe=read(H/'016-workspace-probe-evidence/workspace-probe-v2.json');ck(probe['status']=='pass' and probe['cleanup_returncode']==0 and len(probe['checks'])==7 and all(x['passed'] for x in probe['checks']),'workspace_seven')
rep={'status':'pass','checks':checks,'episodes':episodes,'scope':'Actual original/output/root/reset/noop phase scores, exact witness-original-archive bindings; frozen regrades and submitted negative mutations verified. Original v1 failure retained.'};(W/'controls-review.json').write_text(json.dumps(rep,indent=2)+'\n');print(checks)
