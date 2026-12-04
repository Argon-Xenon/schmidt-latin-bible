#!/bin/bash
# targeted Gemini validation pass (resumable): bash -lc 'nohup scripts/launch_validation.sh &'
cd /workspace/schmidt-latin-bible
exec ./venv/bin/python scripts/validation_gemini.py --threads 8 >> ocr/work/validation_gemini/run.log 2>&1
