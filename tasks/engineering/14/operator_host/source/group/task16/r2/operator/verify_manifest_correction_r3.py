"""Offline source/AST closure and generic regression runner; never reads candidates."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LEGACY_SHA = 'e6aca0d747285754b70ee56bb3ef0ce3b3c68cae91006073ac714b8cf5823124'
CORRECTED_SHA = '246718edfa0604305a60f20608779d0b15f51d67674805e8275178eaa75b0920'
FREEZE = ROOT/'runtime/freezes/16R2-f5ca9a43723203d40bc31c7a32c3fe85fad0f649d097ca5c325f9bd4b2fbb1f8-runtime-b15fe350a44f471d/freeze.json'
FREEZE_SHA = '53fc567a074b31d5979444ba8ed7277fd6968a6252e3693ebb455ae4e964d86e'
REPLACEMENTS = [
  [
    "\"\"\"Host-only SF5-16R2 evaluator and checkpoint issuer; never opens native CAD.\"\"\"",
    "\"\"\"Final-only artifact-hash correction; original checkpoint authority unchanged.\"\"\""
  ],
  [
    "from artifact_bounds import validate_candidate_budget\n",
    "from artifact_bounds import validate_candidate_budget\nfrom manifest_artifact_hashes_r3 import validate_artifact_hashes\n\nCORRECTION_VERSION = 'delivery-20261008-r2-manifest-r3'\nLEGACY_EVALUATOR_SHA256 = 'e6aca0d747285754b70ee56bb3ef0ce3b3c68cae91006073ac714b8cf5823124'\n"
  ],
  [
    "    if manifest.get('artifact_hashes') != artifacts:\n        raise ValueError('release manifest artifact hashes differ from actual files')\n",
    "    validate_artifact_hashes(submission, manifest.get('artifact_hashes'), artifacts, candidates)\n"
  ],
  [
    "    parser.add_argument('--phase', choices=['checkpoint', 'final'], required=True)\n",
    "    parser.add_argument('--phase', choices=['final'], required=True)\n"
  ],
  [
    "    try:\n        candidates = inventory(args.submission, candidate=True)\n",
    "    try:\n        legacy = HERE / 'evaluate.py'\n        if legacy.is_symlink() or not legacy.is_file() or sha(legacy) != LEGACY_EVALUATOR_SHA256:\n            raise ValueError('verified frozen original evaluator required for historical authority')\n        result['correction'] = {\n            'version': CORRECTION_VERSION, 'legacy_authority_evaluator_sha256': LEGACY_EVALUATOR_SHA256,\n            'corrected_evaluator_sha256': sha(Path(__file__).resolve()),\n            'helper_sha256': sha(HERE / 'manifest_artifact_hashes_r3.py'),\n            'authority_rebound_or_resigned': False, 'final_only': True,\n            'scope': 'All required artifact hashes plus truthful canonical optional ordinary-file hashes.'}\n        candidates = inventory(args.submission, candidate=True)\n"
  ]
]

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''): h.update(block)
    return h.hexdigest()

def ref(path): return {'path':str(path),'sha256':sha(path)}

def main():
    old=(HERE/'evaluate.py').read_text()
    new=(HERE/'evaluate_manifest_r3.py').read_text()
    assert sha(HERE/'evaluate.py')==LEGACY_SHA
    assert sha(HERE/'evaluate_manifest_r3.py')==CORRECTED_SHA
    transformed=old
    for before,after in REPLACEMENTS:
        assert transformed.count(before)==1
        transformed=transformed.replace(before,after)
    assert transformed==new
    normalized=new
    for before,after in reversed(REPLACEMENTS):
        assert normalized.count(after)==1
        normalized=normalized.replace(after,before)
    assert normalized==old
    assert ast.dump(ast.parse(normalized))==ast.dump(ast.parse(old))
    old_funcs={n.name:ast.dump(n) for n in ast.parse(old).body if isinstance(n,ast.FunctionDef)}
    new_funcs={n.name:ast.dump(n) for n in ast.parse(new).body if isinstance(n,ast.FunctionDef)}
    unchanged=[name for name in old_funcs if old_funcs[name]==new_funcs.get(name)]
    assert set(old_funcs)-set(unchanged)=={'main','validate_manifest'}
    assert 'checker_binding' in unchanged
    assert sha(FREEZE)==FREEZE_SHA
    freeze=json.loads(FREEZE.read_text())
    checked=[]
    for item in freeze['evaluator']+freeze['broker_code']:
        path=Path(item['path'])
        assert not path.is_symlink() and sha(path)==item['sha256'], str(path)
        checked.append(item)
    report={
      'schema':'task16-manifest-correction-source-closure/v1',
      'scope':'SOURCE_ONLY plus generic temporary fixtures; no model candidate, session, authority, Docker or native reads/actions',
      'passed':True,
      'original_evaluator':ref(HERE/'evaluate.py'),
      'corrected_evaluator':ref(HERE/'evaluate_manifest_r3.py'),
      'helper':ref(HERE/'manifest_artifact_hashes_r3.py'),
      'tests':ref(HERE/'test_manifest_artifact_hashes_r3.py'),
      'verifier':ref(Path(__file__).resolve()),
      'freeze':ref(FREEZE),
      'allowed_exact_replacements':5,
      'inverse_byte_identity':True,
      'normalized_full_AST_identity':True,
      'unchanged_function_ASTs':unchanged,
      'unchanged_frozen_dependencies':checked,
      'authority_policy':'Original evaluator hash guarded; original checker_binding unchanged; original signed payload equality/HMAC retained. Corrected evaluator/helper hashes are distinct result metadata. CLI final only, never checkpoint issue.',
      'native_threshold_or_worker_changes':False,
      'candidate_or_authority_modified':False,
      'full_candidate_grade':None
    }
    if '--with-tests' in sys.argv:
        argv=[sys.executable,'-B','-m','unittest','discover','-s',str(HERE),'-p','test_manifest_artifact_hashes_r3.py','-v']
        process=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=30)
        report['generic_tests']={'argv':argv,'cwd':str(ROOT),'exit_code':process.returncode,'stdout':process.stdout,'stderr':process.stderr}
        assert process.returncode==0,process.stderr
    print(json.dumps(report,indent=2,sort_keys=True))

if __name__=='__main__':main()

