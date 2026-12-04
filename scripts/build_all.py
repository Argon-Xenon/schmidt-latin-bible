#!/usr/bin/env python3
"""Final assembly: ocr/work/gemini2/p*.json -> ocr/{front,OT,Apocrypha,NT}/NN-Name.md. No API calls.
Steps per page: drop mis-emitted headings (running-header copies, catchword headings), long-s repair (longs_fix),
cross-page hyphen join, split into books by heading, oe/ae pass. Corrigenda applied by the patch step in corrigenda_patches.py (APPLY_CORRIGENDA=0 to skip)."""
import os, json, glob, os, re, sys, collections
from pathlib import Path
sys.path.insert(0, "/workspace/schmidt-latin-bible/scripts")
import longs_fix as LF
import build_books as BB
BASE = Path("/workspace/schmidt-latin-bible"); G = BASE/"ocr/work/gemini2"
LOGS = collections.OrderedDict()

OT = ["Genesis","Exodus","Leviticus","Numbers","Deuteronomy","Joshua","Judges","Ruth","1-Samuel","2-Samuel","1-Kings","2-Kings","1-Chronicles","2-Chronicles","Ezra","Nehemiah","Esther","Job","Psalms","Proverbs","Ecclesiastes","Song-of-Songs","Isaiah","Jeremiah","Lamentations","Ezekiel","Daniel","Hosea","Joel","Amos","Obadiah","Jonah","Micah","Nahum","Habakkuk","Zephaniah","Haggai","Zechariah","Malachi"]
OT_RX = [r"^GENESIS",r"^EXODUS",r"^LEVITICUS",r"^NUMERI",r"^DEUTERONOMIUM",r"^JOSUAH",r"^JUDICUM",r"^RUTH",r"^ISAMUELIS",r"^IISAMUELIS",r"^IREGUM",r"^IIREGUM",r"^ICHRONICORUM",r"^IICHRONICORUM",r"^ESR",r"^NEHEMI",r"^ESTHER",r"^IJOB",r"^PSALMI",r"^PROVERBIA",r"^ECCLESIASTES",r"^CANTICUM",r"^JESAIAS",r"^JEREMI",r"^THRENORUM",r"^EZECHIELIS",r"^DANIJELIS",r"^HOSE",r"^JOEL",r"^AMOS",r"^OBADJAH",r"^JON",r"^MICH",r"^NACHUM",r"^CHABAKUK",r"^ZEPHANJAH",r"^CHAGGAI",r"^SACHARI",r"^MALACHI"]
APO = [("00","Prooemium-and-Contents",r"LIBRIAPOCRYPHI|BENEVOLOLECTORI"),("01","Tobit",r"TOBIT"),("02","Judith",r"LIBERJUDITH"),
 ("03","Additions-to-Esther",r"ADJECTIONES.*ESTHER"),("04","Wisdom-of-Solomon",r"SAPIENTIASALOMONIS"),("05","Sirach",r"SAPIENTIASIRACH"),
 ("06","Baruch",r"LIBERBARUCH"),("07","Epistle-of-Jeremiah",r"EPISTOLAJEREM"),("08","Song-of-the-Three-Children",r"TRIUMPUERORUM"),
 ("09","Susanna",r"SOSANNA"),("10","Bel-and-the-Dragon",r"BELETDRACO"),("11","1-Maccabees",r"MACCAB.*PRIMUS"),
 ("12","2-Maccabees",r"SECUNDUSMACCAB|MACCAB.*SECUNDUS"),("13","3-Maccabees",r"TERTIUSMACCAB|MACCAB.*TERTIUS"),("14","Prayer-of-Manasseh",r"ORATIOMENASCH")]
NTN = {1:"Matthew",2:"Mark",3:"Luke",4:"John",5:"Acts",6:"Romans",7:"1-Corinthians",8:"2-Corinthians",9:"Galatians",10:"Ephesians",11:"Philippians",12:"Colossians",13:"1-Thessalonians",14:"2-Thessalonians",15:"1-Timothy",16:"2-Timothy",17:"Titus",18:"Philemon",19:"Hebrews",20:"James",21:"1-Peter",22:"2-Peter",23:"1-John",24:"2-John",25:"3-John",26:"Jude",27:"Revelation"}

CH=re.compile(r"^##\s+(?:\([^)]*\)\s*)?(?:CAP\.?|CAPUT|PSALMUS|PSALM\.?)\s+([IVXLC.]+)",re.I)
def norm(s): return re.sub(r"[^A-Z]","",s.upper())
def classify(title, page):
    """-> (dir, num, name, kjv_index or None) or None"""
    U=title.upper(); N=norm(title)
    if page>=1403:
        if re.search(r"EPISTOLA.*JOANNIS|JOANNIS.*(CATHOLICA|EPISTOLA)",U):
            k=3 if "TERTIA" in U else 2 if "SECUNDA" in U else 1
            n={1:23,2:24,3:25}[k]; return "NT",n,NTN[n],60+n-22
        if "JOANNEM" in U: return "NT",4,NTN[4],42
        if "MATTH" in U: return "NT",1,NTN[1],39
        if "MARCUM" in U: return "NT",2,NTN[2],40
        if "LUCAM" in U: return "NT",3,NTN[3],41
        if "ACTA" in U: return "NT",5,NTN[5],43
        if "ROMANOS" in U: return "NT",6,NTN[6],44
        if "CORINTH" in U: n=8 if re.search(r"\bII\b",U) else 7; return "NT",n,NTN[n],38+n
        if "GALAT" in U: return "NT",9,NTN[9],47
        if "EPHES" in U: return "NT",10,NTN[10],48
        if "PHILIPP" in U: return "NT",11,NTN[11],49
        if "COLOSS" in U: return "NT",12,NTN[12],50
        if "THESS" in U: n=14 if re.search(r"\bII\b",U) else 13; return "NT",n,NTN[n],38+n
        if "TIMOTH" in U: n=16 if re.search(r"\bII\b",U) else 15; return "NT",n,NTN[n],38+n
        if "TITUM" in U: return "NT",17,NTN[17],55
        if "PHILEMON" in U: return "NT",18,NTN[18],56
        if "HEBR" in U: return "NT",19,NTN[19],57
        if "JACOBI" in U: return "NT",20,NTN[20],58
        if "PETRI" in U: n=22 if "SECUNDA" in U else 21; return "NT",n,NTN[n],38+n
        if re.search(r"JUD[ÆE]",U): return "NT",26,NTN[26],64
        if "APOCALYPSIS" in U: return "NT",27,NTN[27],65
        return None
    if page>=1195:
        for num,name,rx in APO:
            if re.search(rx,N): return "Apocrypha",int(num),name,None
        return None
    for i,rx in enumerate(OT_RX):
        if re.search(rx,N): return "OT",i+1,OT[i],i
    return None

def load():
    pg={}
    for f in glob.glob(str(G/"p*.json")):
        n=int(os.path.basename(f)[1:-5])
        if n>=3: pg[n]=json.load(open(f))
    # long-s redo merge (scripts/merge_redo.py): 78 leaky pages replaced by the arbitrated redo text
    if not os.environ.get("NO_REDO_MERGE"):
        for f in glob.glob(str(BASE/"ocr/work/gemini3_merged/p*.json")):
            n=int(os.path.basename(f)[1:-5])
            if n in pg: pg[n]=json.load(open(f))
    return pg


VSTART=re.compile(r"^(?:\[[a-z]\]\s*)?[\[(]?\d+[.:,;]?\s")
SUMTAIL=re.compile(r"(?:à|a) v\.? ?\d+|v\. ult|^v\. \d+\.?$")
def drop_summary_tail(lines,n,stats):
    """chapter-summary continuation printed at the top of a page (model put it in the body): drop up to its last 'à v. N.' line"""
    idx=[i for i,l in enumerate(lines) if l.strip()]
    if not idx or lines[idx[0]].startswith(("#","<")): return lines
    top=idx[:14]
    js=[k for k,i in enumerate(top) if SUMTAIL.search(lines[i].strip())]
    if not js or js[0]!=0 or VSTART.match(lines[top[0]]): return lines
    k=top[max(js)]
    LOGS.setdefault("summary_tails_dropped",[]).append((n," ".join(l.strip() for l in lines[:k+1])))
    stats["summary_tail_pages"]+=1
    return lines[k+1:]

def reflow(lines,n,stats):
    """pages the model transcribed line-by-line (>=4 lines ending in a hyphen): rejoin into verse paragraphs"""
    body=[l for l in lines if l.strip() and not l.startswith(("#","<","{"))]
    if sum(1 for l in body if l.rstrip().endswith("-"))<4:
        new=[]                                # simple case: word split across two lines inside the page
        for l in lines:
            if new and new[-1].rstrip().endswith("-") and not new[-1].startswith(("# ","## ","<","{")) and l.strip() and l[:1].islower() and not VSTART.match(l):
                new[-1]=new[-1].rstrip()[:-1]+l.strip(); stats["inpage_hyphen_joins"]+=1
            else: new.append(l)
        return new
    prose=sum(1 for l in body if VSTART.match(l))<3
    new=[]; prev_kind="blank"
    for l in lines:
        if not l.strip(): new.append(l); prev_kind="blank"; continue
        if l.startswith(("#","<","{")): new.append(l); prev_kind="head"; continue
        start=False
        if prev_kind in ("blank","head"): start=True
        elif not prose:
            if VSTART.match(l): start=True
            elif re.match(r"^[A-ZÆŒ]{2}[a-zæœ]",l) and re.search(r"[.:;?!)\]]\s*$",new[-1]): start=True
        if start: new.append(l.rstrip()); prev_kind="text"; continue
        prev=new[-1].rstrip()
        if prev.endswith("-") and l[:1].islower(): new[-1]=prev[:-1]+l.strip()
        elif prev.endswith("-"): new[-1]=prev+l.strip()
        else: new[-1]=prev+" "+l.strip()
        prev_kind="text"
    stats["reflowed_pages"]+=1
    return new

def page_lines(pg):
    """per-page cleaned line lists (headings fixed, long-s repaired, oe/ae fixed)"""
    lex=LF.build_lexicon(pg)
    out={}; stats=collections.Counter(); ex=collections.Counter(); leaky=[]
    nums=sorted(pg)
    for idx,n in enumerate(nums):
        d=pg[n]
        t,c,lk=LF.fix_page_text(d["text"],lex)
        stats["longs_lexicon_fixes"]+=c
        if lk: leaky.append(n)
        for a,b in zip(LF.tokens(d["text"]),LF.tokens(t)):
            if a!=b and a.lower()!=b.lower() or a!=b: ex[(a,b)]+=1
        # f before t/p/c/q/m/n/b/d/g/h can never be real Latin: it is a long s
        def cl(m): stats["longs_cluster_fixes"]+=1; return "s"
        t=re.sub(r"(?<=[a-zæœ])f(?=[tpcqmnbdgh])|(?<=\b)f(?=[pcqmnbdgh])",cl,t)
        # oe/ae: cæc*/cæl* -> cœc*/cœl* (page images confirm oe; model bias)
        def oe(m): stats["oe_cae_to_coe"]+=1; return m.group(0).replace("æ","œ").replace("Æ","Œ")
        t=re.sub(r"(?i)c[æ][cl]",oe,t)
        lines=t.split("\n")
        # drop catchword headings (last line, next page starts with a heading) and running-header copies
        rh=norm(d.get("running_header",""))
        res=[]
        nxt=pg.get(n+1)
        for i,l in enumerate(lines):
            if l.startswith("# ") and not l.startswith("## "):
                h=norm(l[2:])
                rest=[x for x in lines[i+1:] if x.strip()]
                nextch=next((x for x in rest if x.startswith("## ")),None); m1=CH.match(nextch) if nextch else None
                chI = bool(m1 and BB.roman(m1.group(1))==1) and rest and rest[0].startswith(("## ","#","(")) or (len(rest)>0 and any(CH.match(x) and BB.roman(CH.match(x).group(1))==1 for x in rest[:3]))
                if rh and h and rh.startswith(h) and not chI: stats["dropped_heading_runninghead"]+=1; continue
                if not rest and nxt and (nxt["page_type"]=="title" or any(x.startswith("# ") for x in nxt["text"].split("\n")[:3])): stats["dropped_heading_catchword"]+=1; continue
            res.append(l)
        res=[l for l in res if not re.match(r"^##\s+\[(CAP|PSALM)",l)]
        res=drop_summary_tail(res,n,stats); res=reflow(res,n,stats)
        out[n]=res
    return out,stats,ex,leaky

def hyphen_join(out):
    keys=sorted(out); joined=0; unj=[]; dup=0
    for a,b in zip(keys,keys[1:]):
        if b!=a+1: continue
        la=[i for i,l in enumerate(out[a]) if l.strip()]; lb=[i for i,l in enumerate(out[b]) if l.strip()]
        if not la or not lb: continue
        last=out[a][la[-1]]; first=out[b][lb[0]]
        if last.startswith(("#","<")): continue
        ls=last.strip(); body=ls[:-1] if ls.endswith("-") else ls
        # 1) next page repeats the broken line from its start: longest token-aligned suffix of body that prefixes `first`
        if ls.endswith("-") or re.match(r"^(\d+\.|\[)",body):
            toks=body.split(" "); hit=None
            for k in range(len(toks)):
                suf=" ".join(toks[k:])
                if len(suf)>=4 and first.startswith(suf) and len(first)>len(suf)+1 and (ls.endswith("-") or k==0):
                    hit=k; break
            if hit is not None:
                out[a][la[-1]]=" ".join(toks[:hit]+[first]).strip() if hit else first
                del out[b][lb[0]]; joined+=1; dup+=1; continue
        if ls.endswith("-"):
            m=re.match(r"^([^\s]+)(\s+(.*))?$",first)
            frag=re.search(r"([^\s]+)$",body); frag=frag.group(1) if frag else ""
            if m and not first.startswith(("#","{")) and not re.match(r"^\d",first):
                tok=m.group(1)
                if frag and len(tok)>len(frag) and tok.lower().startswith(frag.lower()):
                    out[a][la[-1]]=body[:len(body)-len(frag)]+tok; dup+=1      # model completed the word on the next page
                elif body.endswith("Pro") and tok=="Regis":
                    out[a][la[-1]]=body+"-"+tok       # Schmidt's "Pro-Regis On" (as printed in Gen 41:45, 41:50, 46:20)
                elif tok[0].islower() or (frag.isupper() and re.match(r"^[A-ZÆŒ]",tok)):
                    out[a][la[-1]]=body+tok
                else: unj.append(a); continue
                rest=m.group(3) or ""
                if rest: out[b][lb[0]]=rest
                else: del out[b][lb[0]]
                joined+=1
            else: unj.append(a)
    LOGS["hyphen_join_repeat_variants"]=dup
    return joined,unj

def heading_seq_repair(out,stats):
    """Heading n-2, n, n, n+1 -> the first n is really n-1 (model misread Schmidt's IIX/XXIIX as IX/XXIX)."""
    H=[]
    for pgn in sorted(out):
        for i,l in enumerate(out[pgn]):
            m=CH.match(l)
            if m: H.append((pgn,i,l,BB.roman(m.group(1))))
    for k in range(1,len(H)-2):
        if H[k][3]==H[k+1][3] and H[k-1][3]==H[k][3]-2 and H[k+2][3]==H[k][3]+1:
            pgn,i,l,n=H[k]; w=n-1
            r=BB.to_roman(w) if hasattr(BB,"to_roman") else None
            if r is None:
                import re as _r
                tbl=[(50,"L"),(40,"XL"),(10,"X"),(9,"IX"),(5,"V"),(4,"IV"),(1,"I")]; r="";x=w
                for v,sy in tbl:
                    while x>=v: r+=sy;x-=v
            if r.endswith("VIII"): r=r[:-4]+"IIX"
            new=re.sub(r"([IVXLC]+)\.?\s*$",r+".",l)
            out[pgn][i]=new; stats["heading_seq_repairs"]+=1
            LOGS.setdefault("heading_seq_repairs",[]).append((pgn,l,new))

def corpus_longs_pass(out,stats):
    """last sweep: rare f-token whose s-variant is >=20x more frequent in the whole built corpus (long-s the page-level repair missed)"""
    c=collections.Counter()
    for n in out:
        for l in out[n]:
            if not l.startswith("<!--"):
                for w in LF.tokens(l): c[w]+=1
    rep={}
    for w,k in c.items():
        if len(w)>=4 and "f" in w.lower() and k<=3 and not w.startswith("F"):
            v=max(LF.variants(w),key=lambda x:c.get(x,0),default=None)
            if v and c.get(v,0)>=max(5,20*k): rep[w]=v
    NAMES=[(r"^Jif","Jis"),(r"^Hierof","Hieros"),(r"^Mof(?=[eiu])","Mos"),(r"^Naf(?=i)","Nas"),(r"^Gavif","Gavis"),(r"^Uff(?=[aæ])","Uss"),(r"^Ufal$","Usal"),(r"^Jofi","Josi"),(r"^Chofeh$","Choseh")]
    WORDS={"numerofas":"numerosas","Altiffimorum":"Altissimorum","sumsiffet":"sumsisset","ruforum":"rusorum","Etiamfi":"Etiamsi","dorfum":"dorsum","Miffa":"Missa","perfoffi":"perfossi","receffiffet":"recessisset","accerfens":"accersens","affumtus":"assumtus","affuetus":"assuetus","ficuti":"sicuti","Nafiræatus":"Nasiræatus","Nafiræi":"Nasiræi","Nafiræus":"Nasiræus"}
    def fixw(w):
        w=rep.get(w,w)
        if w in WORDS: return WORDS[w]
        for a,b in NAMES: w=re.sub(a,b,w)
        return w
    for n in out:
        out[n]=[LF.TOK.sub(lambda m:fixw(m.group(0)),l) if not l.startswith("<!--") else l for l in out[n]]
    stats["corpus_longs_pass_types"]=len(rep); LOGS["corpus_longs_pass"]=rep

def dedupe_headings(out,stats):
    """chapter heading (+summary) at page bottom that the model repeated at the top of the next page: keep the one before the text"""
    keys=sorted(out)
    for a,b in zip(keys,keys[1:]):
        if b!=a+1: continue
        la=out[a]; idx=[i for i,l in enumerate(la) if l.strip()]
        if len(idx)<2: continue
        tail=[i for i in idx[-2:]]
        h=la[tail[0]]; sm=la[tail[1]]
        if CH.match(h) and sm.strip()=="{summary omitted}":
            nb=[l for l in out[b] if l.strip() and not (l.startswith("# ") and not l.startswith("## "))]
            if nb and CH.match(nb[0]):
                if BB.roman(CH.match(nb[0]).group(1))!=BB.roman(CH.match(h).group(1)):
                    stats["dup_chapter_headings_value_mismatch"]+=1
                    LOGS.setdefault("heading_dups_value_mismatch",[]).append((a,h,nb[0]))
                    k=next(i for i,l in enumerate(out[b]) if l==nb[0]); out[b][k]=h     # keep the printed (bottom) heading value
                del la[tail[0]:tail[1]+1]; stats["dup_chapter_headings_removed"]+=1
            elif nb and not CH.match(nb[0]): pass

def segment(pg,out):
    books=[]; cur=None; secs=[]
    for n in sorted(out):
        lines=out[n]; i=0; started=False
        def emit(line,n=n):
            nonlocal started
            if cur is None: return
            if not started:
                cur["lines"].append(f"<!-- p. {pg[n].get('printed_page_number','')} | phys {n} | {pg[n]['quality']} -->"); cur["pages"].append(n); started=True
            cur["lines"].append(line)
        if 3<=n<=24:
            if cur is None or cur["key"]!=("front",0):
                cur={"key":("front",0),"dir":"front","num":0,"name":"Front-matter-and-Praefatio","kjv":None,"lines":[],"pages":[],"sum":[],"title":"front"}; books.append(cur)
            started=False
            for l in lines: emit(l.lstrip("# ") if l.startswith("# ") else l)
            if pg[n].get("chapter_summaries","").strip(): cur["sum"].append((n,pg[n]["chapter_summaries"]))
            continue
        if n in (1403,1404):
            if cur is None or cur["key"]!=("NT",0):
                cur={"key":("NT",0),"dir":"NT","num":0,"name":"Titulus","kjv":None,"lines":[],"pages":[],"sum":[],"title":"NT title"}; books.append(cur)
            started=False
            for l in lines: emit(l)
            continue
        if pg[n]["page_type"]=="title" and not any(l.startswith("# ") for l in lines) and cur is not None:
            secs.append((n," / ".join(x for x in lines if x.strip()))); 
            # section divider pages stay out of book files
            continue
        while i<len(lines):
            l=lines[i]
            if l.startswith("# ") and not l.startswith("## "):
                title=[l[2:].strip()]; j=i+1
                while j<len(lines) and lines[j].strip() and not lines[j].startswith(("## ","{")) and not re.match(r"^\d+[.:,;]?\s",lines[j]) and len(lines[j])<80 and len(title)<4:
                    title.append(lines[j].lstrip("# ").strip()); j+=1
                tb=" ".join(title); c=classify(tb,n)
                if c is None:
                    LOGS.setdefault("unmapped_headings",[]).append((n,tb)); i=j; started=started; continue
                d_,num,name,kjv=c; key=(d_,num)
                if cur is None or cur["key"]!=key:
                    cur={"key":key,"dir":d_,"num":num,"name":name,"kjv":kjv,"lines":[],"pages":[],"sum":[],"title":tb}; books.append(cur); started=False
                emit("# "+tb); i=j; continue
            if cur is None:
                LOGS.setdefault("orphan_lines",[]).append((n,l[:60])); i+=1; continue
            emit(l); i+=1
        if pg[n].get("chapter_summaries","").strip() and cur is not None: cur["sum"].append((n,pg[n]["chapter_summaries"]))
    return books,secs

# --- verse checking -------------------------------------------------------
CH=re.compile(r"^##\s+(?:\([^)]*\)\s*)?(?:CAP\.?|CAPUT|PSALMUS|PSALM\.?)\s+([IVXLC.]+)",re.I)
def verse_report(lines,kjv):
    res=collections.OrderedDict(); chap=None; k=0; unterm=[]; merged=[]; page=None
    if not any(CH.match(l) for l in lines): lines=['## CAP. I.']+list(lines)
    for l in lines:
        m=re.match(r"<!-- p\. .*phys (\d+)",l)
        if m: page=int(m.group(1)); continue
        m=CH.match(l)
        if m:
            k+=1; chap=BB.roman(m.group(1)); res[(k,chap)]={"v":[],"page":page}; continue
        if l.startswith("## "): continue
        m=re.match(r"^(?:\[[a-z]\]\s*)?[\[(]?(\d+)([.:,;]?)\s",l)
        if m and chap is not None:
            res[(k,chap)]["v"].append(int(m.group(1)))
            if m.group(2)!=".": unterm.append((chap,int(m.group(1)),page,m.group(2) or "none"))
        if chap is not None:
            for mm in re.finditer(r"[.;:?!)] (\d{1,3})\. (?=[A-ZÆŒ&\[(])",l): merged.append((chap,mm.group(1),page))
    exp=BB.KJV[kjv]["chapters"] if kjv is not None else None
    an=[]; diffs={}
    prev=0
    for (kk,c),info in res.items():
        vs=info["v"]
        if c is None: an.append(("chapter-heading-unparsed",kk,info["page"])); continue
        if c!=prev+1: an.append(("chapter-sequence",f"{prev}->{c}",info["page"]))
        prev=c; seen=set(); last=0
        for v in vs:
            if v in seen: an.append(("duplicate-verse",f"{c}:{v}",info["page"]))
            elif v<last: an.append(("out-of-order",f"{c}:{v} after {last}",info["page"]))
            seen.add(v); last=max(last,v)
        mx=max(vs) if vs else 0
        miss=[x for x in range(2,mx+1) if x not in seen]
        if miss: an.append(("missing-verse-number",f"{c}: {miss}",info["page"]))
        if exp is not None and c<=len(exp): diffs[c]=mx-len(exp[c-1])
        elif exp is not None: diffs[c]=mx
    if exp is not None and prev!=len(exp): an.append(("chapter-count",f"{prev} vs standard {len(exp)}",None))
    return an,diffs,unterm,merged,len(res)

def main():
    pg=load(); out,stats,ex,leaky=page_lines(pg); dedupe_headings(out,stats); joined,unj=hyphen_join(out); heading_seq_repair(out,stats); corpus_longs_pass(out,stats)
    books,secs=segment(pg,out)
    # oe/ae variant groups (report only; rule applied: majority if >=2:1)
    allt="\n".join("\n".join(v) for v in out.values())
    cnt=collections.Counter(w for w in LF.tokens(allt) if re.search("[æœÆŒ]",w))
    sw=lambda w:w.translate(str.maketrans("æœÆŒ","œæŒÆ"))
    groups={}
    for w in cnt: groups.setdefault(min(w,sw(w)),set()).add(w)
    amb=[]; mapping={}
    for g in groups.values():
        if len(g)==2:
            a,b=sorted(g,key=lambda x:-cnt[x])
            if cnt[a]>=2*cnt[b] and cnt[b]<=6: mapping[b]=a
            else: amb.append({a:cnt[a],b:cnt[b]})
    def apply_map(t):
        return LF.TOK.sub(lambda m: mapping.get(m.group(0),m.group(0)),t)
    nmap=0
    for b in books:
        txt="\n".join(b["lines"])
        new=apply_map(txt)
        nmap+=sum(1 for a,c in zip(LF.tokens(txt),LF.tokens(new)) if a!=c)
        b["lines"]=new.split("\n")
    stats["oe_ae_majority_map_fixes"]=nmap
    if os.environ.get("APPLY_CORRIGENDA","1")=="1":
        import corrigenda_patches as CP
        clog=CP.apply_corrigenda(books); CP.write_log(clog,BASE/"notes/corrigenda_applied.md")
        stats["corrigenda_applied"]=sum(1 for r in clog if r["status"].startswith("APPLIED")); stats["corrigenda_flagged"]=sum(1 for r in clog if r["status"].startswith("FLAG")); stats["corrigenda_no_change"]=sum(1 for r in clog if r["status"].startswith("NO CHANGE"))
    if os.environ.get("APPLY_VALIDATION_PATCHES","1")=="1":
        import validation_patches as VP
        vlog=VP.apply_patches(books); VP.write_log(vlog,BASE/"notes/validation_patches_applied.md",BASE/"notes/validation_patches_applied.tsv")
        for k_ in ("APPLIED","CONFIRMED","UNCERTAIN","NOT APPLIED"): stats["validation_patches_"+k_.lower().replace(" ","_")]=sum(1 for r in vlog if r["status"].startswith(k_))
    if os.environ.get("APPLY_REVIEW_PATCHES","1")=="1":
        import review_patches as RP
        rlog=RP.apply_patches(books); RP.write_log(rlog,BASE/"notes/review_patches_applied.md",BASE/"notes/review_patches_applied.tsv")
        for k_ in ("APPLIED","NOT APPLIED"): stats["review_patches_"+k_.lower().replace(" ","_")]=sum(1 for r in rlog if r["status"].startswith(k_))
    report=collections.OrderedDict(); rows=[]
    for d_ in ("front","OT","Apocrypha","NT"): (BASE/"ocr"/d_).mkdir(parents=True,exist_ok=True)
    sumdir=BASE/"ocr/work/summaries"; sumdir.mkdir(parents=True,exist_ok=True)
    for b in books:
        fn=f"{b['num']:02d}-{b['name']}.md"; path=BASE/"ocr"/b["dir"]/fn
        pages=b["pages"]
        hdr=f"<!-- Schmidt 1708 (SLUB id345528360), phys pages {pages[0]}-{pages[-1]} ({len(pages)} pages). Diplomatic OCR: Tesseract lat + gemini-3.8-flash; long-s repaired, cae/coe fixed deterministically. Corrigenda and validation patches applied (see notes/). Marginal references omitted; [a] letters kept. Chapter summaries omitted ({{summary omitted}}), see ocr/work/summaries. -->\n\n"
        path.write_text(hdr+"\n".join(b["lines"])+"\n")
        if b["sum"]: (sumdir/f"{b['dir']}-{fn}").write_text("\n\n".join(f"phys {n}: {s}" for n,s in b["sum"])+"\n")
        an,diffs,unterm,merged,nch=verse_report(b["lines"],b["kjv"]) if b["dir"] in ("OT","NT","Apocrypha") and b["num"]>0 else ([],{},[],[],0)
        report[fn]={"dir":b["dir"],"pages":[pages[0],pages[-1]],"npages":len(pages),"chapters":nch,"anomalies":an,"diffs_vs_standard":diffs,"nonperiod_verse_numbers":unterm,"possible_merged_verses":merged,"words":sum(len(l.split()) for l in b["lines"])}
    json.dump(report,open(BASE/"ocr/work/verse_report.json","w"),ensure_ascii=False,indent=1)
    json.dump({"stats":dict(stats),"hyphen_joined":joined,"hyphen_unjoined":unj,"leaky_pages":leaky,"oe_ae_majority_map":mapping,"oe_ae_ambiguous_groups":amb,"section_divider_pages":secs,"logs":LOGS},open(BASE/"ocr/work/build_log.json","w"),ensure_ascii=False,indent=1)
    (BASE/"ocr/work/section_dividers.md").write_text("\n".join(f"phys {n}: {t}" for n,t in secs)+"\n")
    return books,report,stats,joined,unj,amb,mapping
if __name__=="__main__":
    books,report,stats,joined,unj,amb,mapping=main()
    print(dict(stats),"joined",joined,"unjoined",unj)
    print("mapping",mapping); print("ambiguous",amb[:20]); print(LOGS)
    for b in books: print(b["dir"],b["num"],b["name"],b["pages"][0],b["pages"][-1],len(b["pages"]))
