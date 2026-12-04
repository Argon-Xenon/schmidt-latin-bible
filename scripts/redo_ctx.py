import sys,json,glob,os
sys.path.insert(0,'/workspace/schmidt-latin-bible/scripts')
import longs_fix as LF
B='/workspace/schmidt-latin-bible/ocr/work/'
o=json.load(open(B+'redo_arbitration2.json')); pos=json.load(open(B+'redo_arbitration_pos.json'))
old={int(os.path.basename(f)[1:-5]):json.load(open(f)) for f in glob.glob(B+'gemini2/p*.json')}
new={int(os.path.basename(f)[1:-5]):json.load(open(f)) for f in glob.glob(B+'gemini3_longs/p*.json')}
lex=LF.build_lexicon(old)
for a in sys.argv[1:]:
    i=int(a); x=o[i]; n=x[0]; i1,j1,i2,j2,op=pos[f'{n}:{i}']
    ta=LF.tokens(LF.fix_page_text(old[n]['text'],lex)[0]); tb=LF.tokens(LF.fix_page_text(new[n]['text'],lex)[0])
    print(f"#{i} p{n} OLD: ...{' '.join(ta[max(0,i1-9):i1])} [[{' '.join(ta[i1:i2])}]] {' '.join(ta[i2:i2+6])}")
    print(f"        NEW: ...{' '.join(tb[max(0,j1-9):j1])} [[{' '.join(tb[j1:j2])}]] {' '.join(tb[j2:j2+6])}")
