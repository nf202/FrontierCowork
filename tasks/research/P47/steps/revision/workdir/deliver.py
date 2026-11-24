import os,csv,json,hashlib,shutil,datetime
from pathlib import Path
from docx import Document
# r2-20261119: dual mode. Harbor runs step setup as agent.user (research); root keeps the original
# trusted path. Non-root: input/update/policy.json and inbox/revision.json are pre-installed by Harbor's
# root workdir upload (pinned below); collected must be the image-prepared research-owned empty directory.
uid=os.getuid();trusted=uid==0
r=Path('/work');out=r/'out';archive=r/'collected/draft';receipt=r/'collected/receipt.json';payload=r/'payload'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
PINNED={"payload/policy.json": "50cda81ad44d81d20d4420fcf8b7ab3840ccbd7c861a85a9fabd86a25842cc35", "payload/revision.json": "6e1d42a82622fa67d3996a02133df3ed3c0884a3f1dfba56d854aa02f675d878", "input/update/policy.json": "50cda81ad44d81d20d4420fcf8b7ab3840ccbd7c861a85a9fabd86a25842cc35", "inbox/revision.json": "6e1d42a82622fa67d3996a02133df3ed3c0884a3f1dfba56d854aa02f675d878"}
if not trusted:
 for rel,hh in PINNED.items():assert (r/rel).is_file() and not (r/rel).is_symlink() and sha(r/rel)==hh,'Harbor workdir upload missing or altered: '+rel
 assert (r/'collected').stat().st_uid==uid,'non-root fallback needs research-owned /work/collected'
 assert receipt.exists() or not any((r/'collected').iterdir()),'collected must be empty before the first delivery'
if not receipt.exists():
 assert not archive.exists(),'partial archive requires controller intervention'
 assert (out/'ledger.csv').is_file() and not (out/'ledger.csv').is_symlink()
 with (out/'ledger.csv').open() as f:
  rd=csv.DictReader(f);assert 'id' in (rd.fieldnames or []) and next(rd,None),'recognizable ledger required, not gold correctness'
 doc=Document(out/'brief.docx');assert any(p.text.strip() for p in doc.paragraphs),'nonempty brief required'
 assert not any(p.is_symlink() for p in out.rglob('*')),'symlink output cannot be archived'
 shutil.copytree(out,archive)
 hashes={str(p.relative_to(archive)):sha(p) for p in archive.rglob('*') if p.is_file()}
 dmode=0o755 if trusted else 0o555
 for p in sorted(archive.rglob('*'),key=lambda x:len(x.parts),reverse=True):os.chmod(p,dmode if p.is_dir() else 0o444)
 rec={'producer':'trusted_setup_root' if trusted else 'harbor_step_setup_nonroot','setup_uid':uid,'custody':'root_owned_0444' if trusted else 'agent_uid_unprotected; cross-check draft_sha256 against host Harbor draft-step artifacts','event_id':'P47-scope-v2','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'trigger':'readable_business_draft_not_gold_correct','draft_sha256':hashes,'payload_sha256':{p.name:sha(p) for p in payload.glob('*.json')}}
 receipt.write_text(json.dumps(rec,indent=2));os.chmod(receipt,0o444)
 os.chmod(archive,dmode)
else:
 rec=json.loads(receipt.read_text())
 for n,h in rec['draft_sha256'].items():assert sha(archive/n)==h
 for n,h in rec['payload_sha256'].items():assert sha(payload/n)==h,'payload conflict'
update=r/'input/update'
if trusted:update.mkdir(exist_ok=True)
for src,dst in [(payload/'policy.json',update/'policy.json'),(payload/'revision.json',r/'inbox/revision.json')]:
 if dst.exists():assert dst.read_bytes()==src.read_bytes(),'delivery collision'
 elif trusted:shutil.copyfile(src,dst);os.chmod(dst,0o444)
 else:raise AssertionError('host workdir upload missing: '+str(dst))
if trusted:os.chmod(update,0o755)
print(json.dumps({'event':'P47-scope-v2','archive_verified':len(rec['draft_sha256']),'delivery':'present'}))
