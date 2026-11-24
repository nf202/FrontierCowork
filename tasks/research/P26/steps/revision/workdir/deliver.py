"""Trusted stage delivery. Host-collected draft and setup logs must corroborate receipt."""
from pathlib import Path
import os,json,hashlib,shutil,datetime
from openpyxl import load_workbook
R=Path('/work');out=R/'out';archive=R/'collected/draft';receipt=R/'collected/receipt.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
# r2-20261119: dual mode. Harbor runs step setup as agent.user (research); root keeps the original
# trusted path. Non-root: revision.md is pre-installed by Harbor's root workdir upload (pinned below),
# collected must be the image-prepared research-owned empty directory; receipt says producer=harbor_step_setup_nonroot.
uid=os.getuid();trusted=uid==0
PINNED={'payload/revision.md':'95fa13e8b7aa85ab738bef8b272ef22b4ec8858fc6e834cb9b30373469448281','inbox/revision.md':'95fa13e8b7aa85ab738bef8b272ef22b4ec8858fc6e834cb9b30373469448281'}
if not trusted:
 for rel,h in PINNED.items():assert (R/rel).is_file() and not (R/rel).is_symlink() and sha(R/rel)==h,'Harbor workdir upload missing or altered: '+rel
 assert (R/'collected').stat().st_uid==uid,'non-root fallback needs research-owned /work/collected'
 assert receipt.exists() or not any((R/'collected').iterdir()),'collected must be empty before the first delivery'
def own_root(p):
 if trusted:os.chown(p,0,0)
for p in [R/'collected',R/'inbox',R/'input',out]:assert p.is_dir() and not p.is_symlink()
names=['employment.xlsx','research_note.md','industry_mapping.csv']
for n in names:assert (out/n).is_file() and not (out/n).is_symlink()
# Recognizable business work, not scientific gold. Even incorrect numeric draft proceeds.
w=load_workbook(out/names[0],read_only=True)
assert any(any(isinstance(c.value,(int,float)) for c in row) for s in w for row in s)
assert (out/names[1]).read_text().strip()
w.close()
if receipt.exists():
 assert not receipt.is_symlink()
 r=json.loads(receipt.read_text())
 assert r['event_id']=='P26-E1'
 for n,h in r['draft_sha256'].items():assert sha(archive/n)==h
else:
 assert not archive.exists(),'partial archive requires controller intervention'
 archive.mkdir();hashes={}
 for n in names:
  shutil.copyfile(out/n,archive/n);own_root(archive/n);os.chmod(archive/n,0o444);hashes[n]=sha(archive/n)
 payload=R/'payload/revision.md';assert payload.is_file() and not payload.is_symlink()
 r={'event_id':'P26-E1','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'producer':'trusted_setup_root' if trusted else 'harbor_step_setup_nonroot','setup_uid':uid,'custody':'root_owned_0444' if trusted else 'agent_uid_unprotected; cross-check draft_sha256 against the separate draft verifier draft_receipt.json / host per-step artifacts','trigger':'readable_business_draft_not_gold_correct','draft_sha256':hashes,'payload_sha256':sha(payload),'authority':'Must corroborate with host archive and separate draft verifier; agent-created receipt is not trusted'}
 receipt.write_text(json.dumps(r,ensure_ascii=False,indent=2));own_root(receipt);os.chmod(receipt,0o444)
dst=R/'inbox/revision.md';payload=R/'payload/revision.md'
assert sha(payload)==r['payload_sha256']
if dst.exists():assert not dst.is_symlink() and sha(dst)==sha(payload)
elif trusted:shutil.copyfile(payload,dst)
else:raise AssertionError('host workdir upload of inbox/revision.md missing')
if trusted:os.chown(dst,0,0);os.chmod(dst,0o444);os.chown(archive,0,0);os.chmod(archive,0o755)
else:os.chmod(archive,0o555)
print(json.dumps(r,ensure_ascii=False))
