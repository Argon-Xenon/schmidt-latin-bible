#!/bin/sh
# Re-run the whole deterministic Latin validation (no Gemini, no network after setup).
cd "$(dirname "$0")"
python3 tokenize_corpus.py
./vvenv/bin/python validate.py   # Whitaker's Words (Ada, built in ww-ada/) + Clementine vocab + Collatinus
./vvenv/bin/python report.py
python3 top50.py >/dev/null && python3 top50_final.py >/dev/null
python3 cost_estimate.py >/dev/null
