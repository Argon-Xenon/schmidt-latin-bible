import sys, csv, json, re, collections, unicodedata
sys.path.insert(0, '/workspace/schmidt-latin-bible/validation')
from rapidfuzz import process, fuzz
from rapidfuzz.distance import Levenshtein as L
B = '/workspace/schmidt-latin-bible/validation/out/'
def rows(fn):
    return list(csv.DictReader(open(B+fn), delimiter='\t'))
rare = rows('rare_capitalized.tsv'); prob = rows('probable_names.tsv')
freq = collections.Counter()
for r in rare + prob: freq[r['token']] += int(r['count'])
# also lowercase-class/other capitalized forms are not in these lists; names accepted by the dictionary are fine
def norm(w):
    w = unicodedata.normalize('NFKD', w.lower()); w = ''.join(c for c in w if not unicodedata.combining(c))
    w = w.replace('œ','e').replace('æ','e').replace('ſ','s').replace('ũ','u')
    w = re.sub(r'[jy]', 'i', w); w = w.replace('v','u').replace('ph','f').replace('k','c').replace('th','t').replace('ch','c')
    w = re.sub(r'(.)\1+', r'\1', w); w = w.replace('h','')
    return w
def fsnorm(w): return norm(w).replace('f','s')
common = [t for t,c in freq.items() if c >= 3]
cn = {t: fsnorm(t) for t in common}
bykey = collections.defaultdict(list)
for t,k in cn.items(): bykey[k].append(t)
out = []
keys = list(bykey)
for r in rare:
    t = r['token']; c = int(r['count']); k = fsnorm(t)
    best = None
    if k in bykey:
        cands = [x for x in bykey[k] if x != t]
        if cands: best = (max(cands, key=lambda x: freq[x]), 0, 'same-normal-form')
    if best is None:
        thr = 1 if len(k) <= 5 else 2
        for m, d, _ in process.extract(k, keys, scorer=L.distance, score_cutoff=thr, limit=5):
            cands = [x for x in bykey[m] if x != t]
            if not cands: continue
            x = max(cands, key=lambda x: freq[x])
            if freq[x] >= max(3, 3*c):
                if best is None or d < best[1] or (d == best[1] and freq[x] > freq[best[0]]): best = (x, d, 'near')
    if best:
        f_s = ('f' in t.lower() and fsnorm(best[0]) == k) 
        out.append(dict(token=t, count=c, near=best[0], near_count=freq[best[0]], dist=best[1], kind=best[2], f_for_s=f_s, refs=r['refs_and_pages'], dictsugg=r['suggestion']))
json.dump(out, open('/workspace/schmidt-latin-bible/review/name_outliers.json','w'), ensure_ascii=False, indent=0)
print(len(rare), len(out), collections.Counter((o['kind'],o['dist']) for o in out))
for o in sorted(out, key=lambda o:(o['dist'], -o['near_count']))[:40]: print(o['token'], o['count'], '~', o['near'], o['near_count'], o['dist'], o['f_for_s'])

# ---- priority ranking on RAW (accent/case-stripped) distance
def strip(w):
    w = unicodedata.normalize('NFKD', w.lower()); w = ''.join(c for c in w if not unicodedata.combining(c))
    return w.replace('œ','oe').replace('æ','ae').replace('ſ','s').replace('ũ','u')
def ijnorm(w): return re.sub(r'j','i',w.replace('v','u'))
commonset = [t for t,c in freq.items() if c >= 3]
cs = {t: strip(t) for t in commonset}
by_len = collections.defaultdict(list)
for t,s in cs.items(): by_len[len(s)].append(t)
pri = []
for r in rare:
    t = r['token']; c = int(r['count']); s = strip(t)
    best = None
    for ln in range(len(s)-2, len(s)+3):
        for x in by_len.get(ln, []):
            if x == t or freq[x] < max(3, 3*c): continue
            d = L.distance(s, cs[x])
            if d == 0 or d > 2: continue
            fs = (d <= 2 and s.replace('f','s') == cs[x]) or (L.distance(s.replace('f','s'), cs[x]) < d)
            if len(s) <= 4 and d == 2: continue
            key = (0 if fs else d, -freq[x])
            if best is None or key < best[0]: best = (key, x, d, fs)
    if best:
        _, x, d, fs = best
        # variant-only: differences confined to i/j, u/v, y/i, h, k/c
        var = ijnorm(strip(x)).replace('y','i') == ijnorm(s).replace('y','i')
        pr = 1 if fs else (2 if d == 1 and not var and freq[x] >= 5*c else (3 if d == 1 and not var else (4 if d == 2 and freq[x] >= 10*c and not var else 5)))
        pri.append(dict(token=t, count=c, near=x, near_count=freq[x], dist=d, f_for_s=fs, variant_only=var, prio=pr, refs=r['refs_and_pages']))
pri.sort(key=lambda o: (o['prio'], -o['near_count']))
json.dump(pri, open('/workspace/schmidt-latin-bible/review/name_outliers_ranked.json','w'), ensure_ascii=False, indent=0)
print('ranked', len(pri), collections.Counter(o['prio'] for o in pri))
for p in (1,2,3,4,5):
    print(p, [(o['token'],o['near']) for o in pri if o['prio']==p][:14])
