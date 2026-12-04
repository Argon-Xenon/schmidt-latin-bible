import sys,json,glob,os,collections,difflib,re,unicodedata
sys.path.insert(0,'/workspace/schmidt-latin-bible/scripts')
import longs_fix as LF
B='/workspace/schmidt-latin-bible/ocr/work/'
def load(d): return {int(os.path.basename(f)[1:-5]):json.load(open(f)) for f in glob.glob(B+d+'/p*.json')}
old=load('gemini2'); new=load('gemini3_longs'); lex=LF.build_lexicon(old)
NAMES=[(r"^Jif","Jis"),(r"^Hierof","Hieros"),(r"^Mof(?=[eiu])","Mos"),(r"^Naf(?=i)","Nas"),(r"^Gavif","Gavis"),(r"^Uff(?=[aæ])","Uss"),(r"^Jofi","Josi"),(r"^Kufch","Kusch")]
def norm_names(t):
    def f(m):
        w=m.group(0)
        for a,b in NAMES: w=re.sub(a,b,w)
        return re.sub(r'(?i)c[æ]([cl])',lambda k:'cœ'+k.group(1),w)
    return LF.TOK.sub(f,t)
def sfeq(a,b): return a.replace('f','s').replace('F','S')==b.replace('f','s').replace('F','S')
def tess(n): return open(B+f'tess/p{n}.txt',errors='replace').read()
POS={}
res=[]  # (page, oldtok, newtok, decision, why)
for n in sorted(new):
    a,_,_=LF.fix_page_text(old[n]['text'],lex); b,_,_=LF.fix_page_text(new[n]['text'],lex); a=norm_names(a); b=norm_names(b)
    # tesseract tokens, long-s repaired by the same lexicon
    tt,_,_=LF.fix_page_text(tess(n),lex); tset=set(LF.tokens(tt)); traw=set(LF.tokens(tess(n)))
    ta,tb=LF.tokens(a),LF.tokens(b)
    sm=difflib.SequenceMatcher(None,ta,tb,autojunk=False)
    for op,i1,i2,j1,j2 in sm.get_opcodes():
        if op=='equal': continue
        x=' '.join(ta[i1:i2]); y=' '.join(tb[j1:j2]); POS[(n,len(res))]=(i1,j1,i2,j2,op)
        if x.replace(' ','')==y.replace(' ',''): res.append((n,x,y,'either','hyphen/space split')); continue
        if i2-i1==j2-j1==1:
            xi,yi=ta[i1],tb[j1]
            vx=xi in tset or xi in traw; vy=yi in tset or yi in traw
            cx,cy=lex.get(xi,0),lex.get(yi,0)
            if sfeq(xi,yi): vx=vy=False
            if vx!=vy: res.append((n,xi,yi,'old' if vx else 'new','tesseract agrees'))
            elif cx>=3 and cy==0: res.append((n,xi,yi,'old','lexicon'))
            elif cy>=3 and cx==0: res.append((n,xi,yi,'new','lexicon'))
            else: res.append((n,xi,yi,'image','undecided'))
        else: res.append((n,x,y,'image','multi-token'))
json.dump(res,open(B+'redo_arbitration.json','w'),ensure_ascii=False)
json.dump({f'{k[0]}:{k[1]}':v for k,v in POS.items()},open(B+'redo_arbitration_pos.json','w'))
print(collections.Counter(r[3] for r in res))

# ---- second stage: auto-resolve what rules can, leave real doubtful words for the image
def strip(w): return ''.join(c for c in unicodedata.normalize('NFD',w) if unicodedata.category(c)!='Mn').lower()
def sfeq(a,b): return a.replace('f','s').replace('F','S')==b.replace('f','s').replace('F','S')
out=[]
for n,x,y,dec,why in res:
    if dec!='image':
        out.append([n,x,y,dec,why]); continue
    if ' ' in x or ' ' in y:
        out.append([n,x,y,'image','multi-token']); continue
    if x!=y and strip(x)==strip(y):
        cx,cy=lex.get(x,0),lex.get(y,0)
        out.append([n,x,y,'old' if cx>cy else 'new','accent/case only (corpus frequency)']); continue
    if sfeq(x,y):
        sx,sy=(x,y) if 'f' not in x else (y,x)   # sx = s-variant
        sv='old' if sx==x else 'new'; fv='new' if sv=='old' else 'old'
        cs,cf=lex.get(sx,0),lex.get(sy,0)
        if cs>=8*max(cf,1) or (cs>=1 and cf==0): out.append([n,x,y,sv,'s/f: s-variant clearly the word'])
        elif cf>=8*max(cs,1) or (cf>=1 and cs==0): out.append([n,x,y,fv,'s/f: f-variant clearly the word'])
        else: out.append([n,x,y,'image','s/f ambiguous'])
        continue
    out.append([n,x,y,'image','letters differ'])
json.dump(out,open(B+'redo_arbitration2.json','w'),ensure_ascii=False)
print(collections.Counter((o[3],o[4]) for o in out))
