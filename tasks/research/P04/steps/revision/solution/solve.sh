#!/bin/bash
set -euo pipefail
# Actual-stage inputs required; business_stage authenticates them, this guard is not a receipt.
test -r /work/collected/draft/research.xlsx || exit 78
test -r /work/collected/draft/research_note.docx || exit 78
test -r /work/inbox/revision.json || exit 78
/usr/bin/python3 /solution/reference.py --phase revision --out /work/out --draft /work/collected/draft
