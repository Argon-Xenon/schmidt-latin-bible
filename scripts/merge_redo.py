"""Merge the long-s redo (gemini3_longs) with the original (gemini2) for the 78 leaky pages.
Base = rule-repaired redo text; at each token difference apply the arbitration decision
(old/new/either from redo_arbitration2.json, image decisions from redo_decisions_img.json).
Writes ocr/work/gemini3_merged/p{n}.json (raw-format page JSON, text already repaired). Deterministic, no API calls."""
import sys,json,os,difflib,collections,re
sys.path.insert(0,'/workspace/schmidt-latin-bible/scripts')
import importlib.util
B='/workspace/schmidt-latin-bible/ocr/work/'
# reuse loaders/normalisers from arbitrate_redo without re-running its main body
src=open('/workspace/schmidt-latin-bible/scripts/arbitrate_redo.py').read().split('POS={}')[0]
exec(src)
arb=json.load(open(B+'redo_arbitration2.json')); img=json.load(open('/workspace/schmidt-latin-bible/scripts/redo_decisions_img.json'))
pos=json.load(open(B+'redo_arbitration_pos.json'))
dec={}
for i,(n,x,y,d,why) in enumerate(arb):
    if d=='image':
        v=img[str(i)]
        d='custom' if v.startswith('custom:') else v
        c=v[7:] if v.startswith('custom:') else None
    elif d=='either':
        d='old' if len(x.split())<=len(y.split()) else 'new'; c=None
    else: c=None
    dec[(n,i)]=(d,c)
os.makedirs(B+'gemini3_merged',exist_ok=True)
stats=collections.Counter(); changed_words=0; log=[]
byp=collections.defaultdict(list)
for k,v in pos.items():
    n,i=map(int,k.split(':')); byp[n].append((i,v))
for n in sorted(new):
    a,_,_=LF.fix_page_text(old[n]['text'],lex); b,_,_=LF.fix_page_text(new[n]['text'],lex); a=norm_names(a); b=norm_names(b)
    sa=[m.span() for m in LF.TOK.finditer(a)]; sb=[m.span() for m in LF.TOK.finditer(b)]
    edits=[]
    for i,(i1,j1,i2,j2,op) in byp.get(n,[]):
        d,c=dec[(n,i)]; stats[d]+=1
        if d=='new': continue
        rep=c if d=='custom' else (a[sa[i1][0]:sa[i2-1][1]] if i2>i1 else '')
        if j2>j1: s,e=sb[j1][0],sb[j2-1][1]
        else:
            s=e=sb[j1][0] if j1<len(sb) else len(b); rep=(rep+' ') if rep else rep
        edits.append((s,e,rep))
    for s,e,rep in sorted(edits,reverse=True): b=b[:s]+rep+b[e:]
    # Greek (and any non-Latin script): the redo degrades abbreviated/accented Greek, so keep the original Greek words
    GW=re.compile(r"[^\s,.;:()\[\]&]*[\u0370-\u03ff\u1f00-\u1fff][^\s,.;:()\[\]&]*")
    ga=[m.group(0) for m in GW.finditer(a)]; gbm=list(GW.finditer(b))
    if ga or gbm:
        sm=difflib.SequenceMatcher(None,ga,[m.group(0) for m in gbm],autojunk=False)
        for op,i1,i2,j1,j2 in reversed(sm.get_opcodes()):
            if op=='equal': continue
            rep=' '.join(ga[i1:i2])
            if j2>j1: b=b[:gbm[j1].start()]+rep+b[gbm[j2-1].end():]
            elif rep: b=b[:gbm[j1].start() if j1<len(gbm) else len(b)]+rep+' '+b[gbm[j1].start() if j1<len(gbm) else len(b):]
            stats['greek_runs_restored']+=1
    o=dict(new[n]); o['text']=b; json.dump(o,open(B+f'gemini3_merged/p{n}.json','w'),ensure_ascii=False)
print(stats)
