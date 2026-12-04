# ocr/NT - diplomatic OCR (Schmidt 1708, SLUB id345528360)
Built by scripts/build_books.py from ocr/work/gemini2/p*.json (v2 prompt). Complete books so far: 01-Matthew, 02-Mark, 03-Luke, 04-John.
Acts (phys 1565-1612) is incomplete (pages 1600-1604, 1606 not yet OCR'd); Romans onward not yet OCR'd. See ocr/work/RUN_STATUS.md.
Deterministic post-fix applied when building: cæc->cœc, cæl->cœl (model bias; confirmed against page images). Corrigenda NOT applied.
04-John_tesseract-raw.txt = raw Tesseract for the pilot. Pilot Gemini version: ocr/work/pilot/.
