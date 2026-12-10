"""Missing required deliverables are business zero, never an exception waiver.

This gate executes after context hashes and before the existing full graders.
Trusted collector failures remain exceptions/nonzero process exits. Existing but
malformed deliverables continue to the complete graders and technical consumer.
"""
import json, os, stat
from pathlib import Path
from trusted_preflight import validate

def regular(path):
 for p in [path,*path.parents]:
  if p.is_symlink():raise ValueError('symlink in evidence path')
 try:s=path.stat()
 except FileNotFoundError:return False
 if not stat.S_ISREG(s.st_mode):raise ValueError('nonregular evidence')
 return True

def read(path):
 if not regular(path):raise ValueError('missing trusted evidence')
 return json.loads(path.read_text())

def evaluate(stage,workspace,trusted,tests):
 validate(stage,workspace,trusted,tests)
 spec=read(tests/'stage.json')
 if type(stage) is not int or stage not in range(1,8) or spec['stage']!=stage:raise ValueError('stage identity')
 current=read(trusted/'after.json')
 previous=read(trusted/('before.json' if stage==1 else f'stage-{stage-1}.json'))
 for snap in [current,previous]:
  if type(snap) is not dict or snap.get('task_id')!='CB-R2-037' or type(snap.get('doctypes')) is not dict or type(snap.get('unexpected_submitted')) is not list:raise ValueError('trusted snapshot schema')
  if any(type(snap['doctypes'].get(k)) is not list for k in spec['contract']['doctypes']):raise ValueError('trusted required doctypes')
 collected=read(trusted/f'new-stage-{stage}.json');bridge=read(trusted/'clarification-bridge.json')
 if collected.get('stage')!=stage or not {'scope_decision','clarification'}<=set(collected):raise ValueError('trusted output collector')
 if bridge.get('schema')!='037-constructed-reply-stage1-v2' or bridge.get('submitted_stage')!=1 or type(bridge.get('valid_request')) is not bool or bridge.get('reply_after_submission') is not True or bridge.get('real_human') is not False or bridge.get('authorization_granted') is not False:raise ValueError('trusted bridge schema')
 names=['evidence.xlsx','scope_decision.json','clarification.json','handoff.md']
 if stage>=4:names+=['reference_roles.json','preparation.xlsx','trace_register.json','trace_history.json']
 missing=[name for name in names if not regular(workspace/'output'/name)]
 if not missing:return None
 checks=[{'id':'required_output:'+name,'passed':name not in missing} for name in names]
 return {'task_id':'CB-R2-037','stage':stage,'reward':0,'passed':sum(x['passed'] for x in checks),'total':len(checks),'verification_error':False,'checks':checks,'semantic_review':'Required public deliverables absent; remaining semantic checks not evaluated. No technical exception is waived.'}

def main():
 tests=Path('/tests');stage=read(tests/'stage.json')['stage']
 result=evaluate(stage,Path('/workspace'),Path('/trusted-state'),tests)
 if result is None:return 0
 logs=Path('/logs/verifier');logs.mkdir(parents=True,exist_ok=True)
 (logs/'evaluation.json').write_text(json.dumps(result,indent=2)+'\n')
 (logs/'reward.txt').write_text('0')
 return 10

if __name__=='__main__':raise SystemExit(main())
