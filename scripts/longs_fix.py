"""Deterministic repair of long-s misreads (model copied Tesseract's f for long s).
Lexicon from the corpus itself; only replaces tokens that are rare/unattested with a frequent s-variant."""
import re, itertools, collections, json, glob, os
TOK=re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿæœÆŒ]+")
def tokens(t): return TOK.findall(t)
def variants(w):
    idx=[i for i,c in enumerate(w) if c in 'fF']
    if not idx or len(idx)>6: return
    for r in range(1,len(idx)+1):
        for comb in itertools.combinations(idx,r):
            l=list(w)
            for i in comb: l[i]='s' if w[i]=='f' else 'S'
            yield ''.join(l)
CL=re.compile(r"f[tpcqmnbdgh]|\b(fed|funt|fuper|ficut|fic|fit|fi|fe)\b")
def _count(pages,skip):
    c=collections.Counter()
    for n,d in pages.items():
        if n in skip or len(CL.findall(d['text']))>1: continue   # skip leaky pages when building the lexicon
        for w in tokens(d['text']): c[w]+=1
    return c
def build_lexicon(pages):
    c=_count(pages,set())
    # second pass: drop pages that the first lexicon identifies as leaky (they polluted it with f-forms)
    leaky={n for n,d in pages.items() if fix_page_text(d['text'],c)[2]}
    lex=_count(pages,leaky); build_ngrams(lex); return lex
import math
NG={}
def ngrams(w):
    w="^^"+w.lower()+"$"
    return [w[i:i+4] for i in range(len(w)-3)]
def build_ngrams(lex):
    NG.clear()
    for w,c in lex.items():
        if 'f' in w.lower() and lex.get(w,0)<1: continue
        for g in ngrams(w): NG[g]=NG.get(g,0)+c
def score(w): return sum(math.log(NG.get(g,0)+1) for g in ngrams(w))
def bestNG(w):
    """leaky page, unattested f-form, no attested s-variant: choose the variant whose letter 4-grams are most Latin"""
    cands=[w]+list(variants(w))
    sc=[(score(x),x) for x in cands]; sc.sort(reverse=True)
    return sc[0][1] if sc[0][0]>score(w)+2.0 else w
def fix_token(w,lex,leaky):
    if 'f' not in w and 'F' not in w: return w
    cnt=lex.get(w,0)
    best=None
    for v in variants(w):
        cv=lex.get(v,0)
        if cv>=(1 if leaky else 3) and (best is None or cv>best[1]): best=(v,cv)
    if not best:
        # leaky page, f-form unattested on any clean page, no attested s-variant (rare word / proper name): every f is a long s
        if leaky and cnt==0 and len(w)>3: return bestNG(w)
        return w
    v,cv=best
    if cnt==0: return v                      # f-form unattested anywhere: sure misread
    if leaky and cnt*3<cv: return v          # ambiguous (fit/sit...): only on pages that clearly leak
    return w
SURE=lambda w,lex: ('f' in w or 'F' in w) and lex.get(w,0)==0
def fix_page_text(t,lex):
    toks=TOK.findall(t)
    sure=0
    for w in toks:
        if SURE(w,lex) and any(lex.get(v,0)>=3 for v in variants(w)): sure+=1
    leaky = sure>=3
    c=0
    def rep(m):
        nonlocal c
        w=m.group(0); r=fix_token(w,lex,leaky)
        if r!=w: c+=1
        return r
    return TOK.sub(rep,t),c,leaky
