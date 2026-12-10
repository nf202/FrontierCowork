#!/bin/bash
set -euo pipefail
# r2-20261119: Harbor runs step setup as agent.user (research). Root keeps the original trusted
# controller path; non-root fallback needs the image-prepared research-owned /work/collected and the
# event file pre-installed by Harbor's root workdir upload (inbox/revision.md, pinned below).
if [ "$(id -u)" = 0 ] && [ ! -e /work/collected/receipt.json ] && [ -z "$(ls -A /work/collected)" ]; then chown root:root /work/collected; chmod 755 /work/collected; fi
/usr/bin/python3 - <<'PY'
import hashlib,json,os,shutil,datetime
from pathlib import Path
from openpyxl import load_workbook
from docx import Document
r=Path('/work');archive=r/'collected/draft';receipt=r/'collected/receipt.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
uid=os.geteuid();trusted=uid==0
PINNED={'inbox/revision.md':'e94e724ddcf2a6b2e3b6ee85a378d6d50151bdc2e17b26be64af1eb8b5781d18','payload/revision.md':'e94e724ddcf2a6b2e3b6ee85a378d6d50151bdc2e17b26be64af1eb8b5781d18'}
if not trusted:
 for rel,h in PINNED.items():
  f=r/rel;assert f.is_file() and not f.is_symlink() and sha(f)==h,'Harbor workdir upload missing or altered: '+rel
 c=r/'collected';assert c.is_dir() and not c.is_symlink() and c.stat().st_uid==uid,'non-root fallback needs research-owned /work/collected'
 assert receipt.exists() or not any(c.iterdir()),'collected must be empty before the first delivery'
if not receipt.exists():
 wb=load_workbook(r/'out/indicators.xlsx',read_only=True)
 assert any(s.max_row>=2 for s in wb), 'recognizable business row required, correctness not gated'
 d=Document(r/'out/brief.docx');assert any(p.text.strip() for p in d.paragraphs) or d.tables,'readable draft note required'
 assert not archive.exists(),'incomplete collection must be recovered by controller'
 files=[p for p in (r/'out').rglob('*') if p.is_file()]
 assert all(not p.is_symlink() and p.resolve().is_relative_to((r/'out').resolve()) for p in (r/'out').rglob('*')),'symlink collection is not allowed'
 archive.mkdir(parents=True);hashes={}
 for p in files:
  rel=p.relative_to(r/'out');dst=archive/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst);os.chmod(dst,0o444);hashes[str(rel)]=sha(dst)
 receipt.write_text(json.dumps({'producer':'trusted_setup_root' if trusted else 'harbor_step_setup_nonroot','setup_uid':uid,'custody':'root_owned_0444' if trusted else 'agent_uid_unprotected; cross-check draft_sha256 against host Harbor draft-step artifacts','event_id':'P21-HC-01','collected_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'trigger':'readable_business_draft_not_gold_correct','draft_sha256':hashes},indent=2)+'\n');os.chmod(receipt,0o444)
 if not trusted:
  for d in sorted([archive,*[x for x in archive.rglob('*') if x.is_dir()]],key=lambda x:len(x.parts),reverse=True):os.chmod(d,0o555)
else:
 old=json.loads(receipt.read_text())
 for n,h in old['draft_sha256'].items():assert sha(archive/n)==h,'archive mismatch'
msg=r/'inbox/revision.md';payload=r/'payload/revision.md'
if msg.exists():assert msg.read_bytes()==payload.read_bytes(),'event collision'
elif trusted:shutil.copyfile(payload,msg);os.chmod(msg,0o444)
else:raise AssertionError('host workdir upload of inbox/revision.md missing')
PY
