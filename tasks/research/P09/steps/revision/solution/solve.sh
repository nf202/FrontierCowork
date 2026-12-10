#!/bin/sh
set -eu
# Missing host receipt/history/payload is exit 78; no Agent-written proof or fallback.
if [ ! -e /work/inbox/delivery_receipt.json ] && [ -f /work/collected/receipt.json ]; then
  # r2 adapter: standard Harbor has no host receipt; read the explicitly non-host setup receipt.
  exec python /solution/reference.py --input-dir /work/input --output-dir /work/out --stage revision --draft-dir /work/collected/draft --request /work/inbox/editor_request.md --receipt /work/collected/receipt.json --adapter-receipt
fi
python /solution/reference.py --input-dir /work/input --output-dir /work/out --stage revision --draft-dir /work/collected/draft --request /work/inbox/editor_request.md --receipt /work/inbox/delivery_receipt.json
