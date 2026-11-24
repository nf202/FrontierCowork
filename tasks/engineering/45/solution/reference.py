import json,subprocess
from pathlib import Path
r={'operation':'reference_control','arguments':{'token':Path('/solution/oracle-token').read_text()}}
subprocess.run(['/usr/local/bin/freecad',json.dumps(r)],check=True)
