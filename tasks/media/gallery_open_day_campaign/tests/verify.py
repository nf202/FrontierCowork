from assessment import verify
from pathlib import Path
raise SystemExit(verify(Path("/tests"), Path("/workspace/outputs"), Path("/logs/verifier")))
