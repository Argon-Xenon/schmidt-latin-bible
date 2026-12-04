export TESSDATA_PREFIX=/workspace/fontes-lutherani/tessdata
n=$1; f=scans/orig/$(printf %08d $n).jpg
OMP_THREAD_LIMIT=1 tesseract $f ocr/work/tess/p$n -l lat --psm 3 >/dev/null 2>&1
