import sys,json,glob,os,collections,difflib,re
sys.path.insert(0,'/workspace/schmidt-latin-bible/scripts')
import longs_fix as LF
B='/workspace/schmidt-latin-bible/ocr/work/'
def load(d): return {int(os.path.basename(f)[1:-5]):json.load(open(f)) for f in glob.glob(B+d+'/p*.json')}
old=load('gemini2'); new=load('gemini3_longs'); lex=LF.build_lexicon(old)
rows=[]; stats=collections.Counter()
for n in sorted(new):
    a,_,_=LF.fix_page_text(old[n]['text'],lex)       # rule-repaired old
    b0=new[n]['text']
    b,_,_=LF.fix_page_text(b0,lex)
    b2=b                   # redo, same rule layer (should be ~no-op)
    stats['redo_rule_changes']+=sum(1 for x,y in zip(LF.tokens(b),LF.tokens(b2)) if x!=y) if len(LF.tokens(b))==len(LF.tokens(b2)) else 0
    ta,tb=LF.tokens(a),LF.tokens(b)
    sm=difflib.SequenceMatcher(None,ta,tb,autojunk=False)
    for op,i1,i2,j1,j2 in sm.get_opcodes():
        if op=='equal': continue
        rows.append((n,' '.join(ta[i1:i2]),' '.join(tb[j1:j2]),op))
    stats['tokens']+=len(ta)
json.dump(rows,open(B+'redo_diff.json','w'),ensure_ascii=False)
print(len(rows),stats)
