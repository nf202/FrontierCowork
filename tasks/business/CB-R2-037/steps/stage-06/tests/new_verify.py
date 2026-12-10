import json
from pathlib import Path
from verify_new import verify
L=Path('/logs/verifier');result=json.loads((L/'evaluation.json').read_text());state=json.loads(Path('/trusted-state/after.json').read_text());result['checks'].extend(verify(6,state));result.update(reward=int(all(x['passed'] for x in result['checks'])),passed=sum(x['passed'] for x in result['checks']),total=len(result['checks']));(L/'evaluation.json').write_text(json.dumps(result,indent=2)+'\n');(L/'reward.txt').write_text(str(result['reward']))
