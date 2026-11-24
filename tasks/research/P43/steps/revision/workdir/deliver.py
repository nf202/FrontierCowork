"""Trusted setup: archive readable editable draft before revealing future event.
Root owns input/inbox/collection; analytical correctness is deliberately not inspected.
Host controller must retain its own collected bytes and hashes; local calibration does so.
"""
import os,json,hashlib,shutil,datetime,zipfile
from pathlib import Path
from openpyxl import load_workbook
from docx import Document
# r2-20261119: dual mode. Harbor runs step setup as agent.user (research); root keeps the
# original trusted controller path. Non-root: the event files are pre-placed in this step's
# workdir (input/update/*, inbox/revision.json) so the Harbor root upload installs them;
# they are verified against these pins, and the receipt says producer=harbor_step_setup_nonroot.
PINNED={"input/update/scope_change.json": "92d2284d7c0e3ca15d0fcd095ce1438b2bb6f3b78c491dbd5402bf6d1ab84930", "input/update/resend.csv": "c4f65e410ed0c7c7edd93eb62c5778e52df496ade9d21bc87e00b89f6fa31b8b", "inbox/revision.json": "fa2a1bb9308f18484869d94725c24814458e6e210eba77d05831761af2b4d45b"}
uid=os.getuid();trusted=uid==0
PRODUCERS={'trusted_setup_root','harbor_step_setup_nonroot'}
R=Path('/work');C=R/'collected';A=C/'draft';receipt=C/'receipt.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def regular(p):return p.is_file() and not p.is_symlink()
if trusted:payload_file=R/'payload/scope_change.json'
else:
 for rel,h in PINNED.items():assert regular(R/rel) and sha(R/rel)==h,'host workdir upload missing or altered: '+rel
 assert C.is_dir() and not C.is_symlink() and C.stat().st_uid==uid,'non-root setup requires the image-prepared agent-uid collected directory'
 payload_file=R/'input/update/scope_change.json'
payload=json.loads(payload_file.read_text())
if not receipt.exists():
 assert not A.exists(),'incomplete earlier collection requires controller recovery'
 if not trusted:assert not any(C.iterdir()),'collected must be empty before the first non-root delivery'
 book=next((R/'out'/n for n in ['response_analysis.xlsx','response_analysis.ods'] if regular(R/'out'/n)),None)
 report=next((R/'out'/n for n in ['process_report.docx','process_report.odt'] if regular(R/'out'/n)),None)
 assert book and report,'readable workbook and independent report required'
 if book.suffix=='.xlsx':
  w=load_workbook(book,read_only=True);assert any(any(v is not None for v in row) for s in w for row in s.iter_rows(values_only=True));w.close()
 else:
  with zipfile.ZipFile(book) as z:assert b'table:table' in z.read('content.xml')
 if report.suffix=='.docx':
  d=Document(report);assert any(p.text.strip() for p in d.paragraphs) or d.tables
 else:
  with zipfile.ZipFile(report) as z:assert b'text:' in z.read('content.xml')
 C.mkdir(exist_ok=True);A.mkdir();hashes={}
 for p in [book,report]+([R/'out/process_report.pdf'] if regular(R/'out/process_report.pdf') else []):
  shutil.copyfile(p,A/p.name);hashes[p.name]=sha(A/p.name);os.chmod(A/p.name,0o444)
 receipt.write_text(json.dumps({'producer':'trusted_setup_root' if trusted else 'harbor_step_setup_nonroot','setup_uid':uid,'custody':'root_owned_0444' if trusted else 'agent_uid_unprotected; cross-check draft_sha256 against host Harbor draft-step artifacts','event_id':payload['event_id'],'collected_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'trigger':'readable editable workbook and independent report, no scientific correctness gate','draft_sha256':hashes,'payload_sha256':sha(payload_file)},indent=2));os.chmod(receipt,0o444);os.chmod(A,0o555)
else:
 data=json.loads(receipt.read_text());assert data['producer'] in PRODUCERS and data['event_id']==payload['event_id'];assert data['payload_sha256']==sha(payload_file)
 for n,h in data['draft_sha256'].items():assert sha(A/n)==h
U=R/'input/update'
if trusted:
 U.mkdir(exist_ok=True)
 for n in ['scope_change.json','resend.csv']:
  p=U/n
  if p.exists():assert p.read_bytes()==(R/'payload'/n).read_bytes()
  else:shutil.copyfile(R/'payload'/n,p);os.chmod(p,0o444)
message={'deliveries':[{'delivery_id':x,'event_id':payload['event_id'],'payload':'/work/input/update/scope_change.json'} for x in ['delivery-01','delivery-02']],'resend':'/work/input/update/resend.csv','note':'Identical event repeated. Local scope and interview routing only, no official correction.'}
p=R/'inbox/revision.json';b=json.dumps(message,indent=2)
if p.exists():assert p.read_text()==b
elif trusted:p.write_text(b);os.chmod(p,0o444)
else:raise AssertionError('host workdir upload of inbox/revision.json missing')
for rel,h in PINNED.items():assert sha(R/rel)==h,'delivered file differs from pin: '+rel
print(json.dumps({'collection_ready':True,'event_id':payload['event_id'],'delivery_count':2,'producer':json.loads(receipt.read_text())['producer']}))
