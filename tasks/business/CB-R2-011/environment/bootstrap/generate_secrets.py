import os,secrets
from pathlib import Path
p=Path('/run/episode-secrets')
for name in ('db_password','admin_password'):
    q=p/name
    if not q.exists():
        with os.fdopen(os.open(q,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w') as f:
            f.write(secrets.token_urlsafe(36))
# Database image initially reads the file as root; secrets never reach main.
