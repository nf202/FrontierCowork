#!/bin/sh
set -eu
mkdir -p /logs/verifier
python - <<'PYCODE'
import json
from pathlib import Path
out=Path('/work/out')
recognizable=any((out/f).is_file() for f in ['report.odt','report.docx','report.md']) and any((out/f).is_file() for f in ['research.ods','research.xlsx','category_results.csv'])
Path('/logs/verifier/draft_trigger_diagnostic.json').write_text(json.dumps({'recognizable_draft':recognizable,'quality_gate':False,'trusted_archive_status':'pending_controller','strict_pass':None})+'\n')
Path('/logs/verifier/reward.json').write_text(json.dumps({'technical_diagnostic':int(recognizable)})+'\n')
PYCODE
