import re,sys,glob
sys.path.insert(0,'/workspace/schmidt-latin-bible/scripts')
import build_books as BB
CH=re.compile(r"^##\s+(?:\([^)]*\)\s*)?(?:CAP\.?|CAPUT|PSALMUS|PSALM\.?)\s+([IVXLC.]+)",re.I)
VS=re.compile(r"^(?:\[[a-z]\]\s*)?[\[(]?(\d+)([.:,;]?)\s")
def verses(path):
    ch=0; out={}; last=None
    for l in open(path).read().split('\n'):
        if l.startswith('<!--') or not l.strip(): continue
        m=CH.match(l)
        if m: ch=BB.roman(m.group(1)); last=0; continue
        if l.startswith('#') or l.startswith('{'): continue
        m=VS.match(l)
        if m: last=int(m.group(1))
        elif last==0: last=1
        elif last is None: continue
        out.setdefault((ch,last),[]).append(l)
    return out
if __name__=='__main__':
    path=glob.glob(f'/workspace/schmidt-latin-bible/ocr/*/{sys.argv[1]}*.md')[0]; v=verses(path)
    for a in sys.argv[2:]:
        c,vv=a.split(':'); print(a,'|','\n'.join(v.get((int(c),int(vv)),['<none>']))[:int(600)]); print()
