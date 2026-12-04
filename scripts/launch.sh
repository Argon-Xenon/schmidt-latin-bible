#!/bin/bash
# resumable: re-run this script to continue (finished pages are skipped)
cd /workspace/schmidt-latin-bible
exec ./venv/bin/python scripts/ocr_full.py 1530-1565 1403-1762 3-24 25-1402 --threads 8 >> ocr/work/gemini2/run.log 2>&1
