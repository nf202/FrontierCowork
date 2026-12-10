"""Separate offline verifier. Submissions are never executed or overwritten."""
from pathlib import Path
import argparse,json,subprocess,sys,hashlib
from zipfile import BadZipFile
from lxml import etree
from independent_checks import baseline,native_checks,load,source_edition_present
from continuations import make
HERE=Path(__file__).parent

def run(a):
 logs=Path(a.logs);logs.mkdir(parents=True,exist_ok=True);out=Path(a.output);checks=[]
 def record(cid,sc,ok,detail=None):checks.append({'criterion_id':cid,'scenario':sc,'passed':bool(ok),'details':detail})
 source=HERE/'official-contract.docx';gold=json.loads((HERE/'source-native-reference-gold.json').read_text())
 if hashlib.sha256(source.read_bytes()).hexdigest()!=gold['source_sha256']:raise RuntimeError('Private source evidence checksum mismatch')
 files={n:out/n for n in('review-edition.docx','handoff.docx')}
 valid=True
 for name,p in files.items():
  try:
   if not p.is_file()or p.is_symlink():raise ValueError('Not a regular native output')
   parts=load(p)
   if 'word/document.xml'not in parts:raise ValueError('Not a DOCX')
   etree.fromstring(parts['word/document.xml'])
  except(ValueError,BadZipFile,etree.XMLSyntaxError):valid=False
 record('files','baseline',valid)
 if not valid:return{'status':'scored','reward':0,'checks':checks}
 c,d=baseline(source,files['review-edition.docx'],files['handoff.docx'])
 for key,value in c.items():record(key,'baseline',value,d if not value else None)
 if a.skip_native:return{'status':'scored','reward':int(all(c['passed']for c in checks)),'checks':checks,'limitation':'Static engineering only; not full acceptance'}
 for scenario in('baseline','insert_annex','rename_annex'):
  folder=logs/scenario;folder.mkdir(exist_ok=True);candidate=folder/'input.docx'
  try:make(files['review-edition.docx'],candidate,scenario)
  except(ValueError,AssertionError,IndexError)as ex:
   record('R6.continuation_setup',scenario,False,str(ex));continue
  record('R6.continuation_setup',scenario,True)
  native=folder/'native';cmd=['/usr/bin/python3',str(HERE/'native_writer_fields.py'),'--source',str(candidate),'--out',str(native),'--mode','pdf_only']
  try:
   p=subprocess.run(cmd,capture_output=True,text=True,timeout=180);(folder/'stdout.log').write_text(p.stdout);(folder/'stderr.log').write_text(p.stderr)
   if p.returncode:raise RuntimeError('Writer engine failed; see native logs')
   fields=json.loads((native/'native-fields.json').read_text());text=(native/'document-text.txt').read_text();result=json.loads((native/'native-result.json').read_text())
   cc,dd=native_checks(source,candidate,fields,text,result['index_count'],scenario,gold['values'],json.loads((native/'native-paragraphs.json').read_text()),gold['numbered_blocks'])
  except(subprocess.TimeoutExpired,RuntimeError,OSError,json.JSONDecodeError)as ex:return{'status':'infrastructure_error','reward':None,'error':str(ex),'checks':checks}
  for key,value in cc.items():record(key,scenario,value,dd if not value else None)
 # Handoff is a baseline snapshot. Verify native readability without expecting an
 # automatic cross-document refresh or executing any submitted script.
 folder=logs/'handoff';folder.mkdir(exist_ok=True)
 try:
  p=subprocess.run(['/usr/bin/python3',str(HERE/'native_writer_fields.py'),'--source',str(files['handoff.docx']),'--out',str(folder/'native'),'--mode','pdf_only'],capture_output=True,text=True,timeout=120);(folder/'stdout.log').write_text(p.stdout);(folder/'stderr.log').write_text(p.stderr)
  if p.returncode:raise RuntimeError('Handoff native rendering failed')
  txt=(folder/'native/document-text.txt').read_text();record('R5.native_handoff','baseline','approval-final.eml'in txt and source_edition_present(txt))
 except(subprocess.TimeoutExpired,RuntimeError,OSError)as ex:return{'status':'infrastructure_error','reward':None,'error':str(ex),'checks':checks}
 return{'status':'scored','reward':int(all(c['passed']for c in checks)),'checks':checks}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--logs',required=True);p.add_argument('--skip-native',action='store_true');a=p.parse_args()
 try:result=run(a)
 except Exception as ex:result={'status':'infrastructure_error','reward':None,'error':type(ex).__name__+': '+str(ex),'checks':[]}
 log=Path(a.logs);log.mkdir(parents=True,exist_ok=True);(log/'machine_result.json').write_text(json.dumps(result,indent=2));(log/'reward.json').write_text(json.dumps({'reward':result['reward']}));(log/'reward.txt').unlink(missing_ok=True)
 if result['reward']is not None:(log/'reward.txt').write_text(str(result['reward'])+'\n')
 print(json.dumps(result));sys.exit(2 if result['reward']is None else 0)
