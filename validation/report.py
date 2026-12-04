import unicodedata, pickle, re, collections, math, json, pathlib
from latinlib import *
from rapidfuzz import process
from rapidfuzz.distance import Levenshtein
D = pickle.load(open('work/tokens.pkl','rb')); R = pickle.load(open('work/atom_res.pkl','rb'))
tokens, verses, stats = D['tokens'], D['verses'], D['stats']
ar = R['atom_res']
OUT = pathlib.Path('out'); OUT.mkdir(exist_ok=True)
clem = collections.Counter()
for f in pathlib.Path('clem/src/utf8').glob('*.lat'):
    for w in TOKEN_RE.findall(f.read_text(encoding='utf-8', errors='replace')):
        for p in re.split(r"[-'’\u2010]", w): clem[fold(p)] += 1

def unit_status(t):
    r = t['raw']
    if t['parts']:
        j = ''.join(t['parts'])
        if j in ar: return True, []
        bad = [p for p in t['parts'] if p not in ar]
        return (not bad), bad
    return (r in ar), ([] if r in ar else [r])

SHORT_OK = {'a','e','i','o'}
def _rd(fn):
    p = pathlib.Path(fn); return set(x.strip() for x in p.read_text().splitlines() if x.strip()) if p.exists() else set()
ALLOW = _rd('confirmed_schmidt_spellings.txt'); ALLOW_STRICT = _rd('confirmed_schmidt_spellings_strict.txt'); VERIFIED = _rd('verified_real_words.txt')
bookref = lambda t: f"{t['book']} {t['chap']}:{t['verse']}" if t['chap'] else f"{t['book']}" + (f" §{t['verse']}" if t['verse'] else '')
for i, t in enumerate(tokens):
    t['prev'] = tokens[i-1]['raw'] if i and tokens[i-1]['book'] == t['book'] else ''
occ_all = []   # (token, tok_record, bad_atoms)
good_counts = collections.Counter(); good_raw = {}
src_occ = collections.Counter(); tier_occ = collections.Counter()
unk_occ = collections.defaultdict(list)
for t in tokens:
    ok, bad = unit_status(t)
    if ok:
        k = fold(t['raw']); good_counts[k] += 1
        good_raw.setdefault(k, collections.Counter())[t['raw'].lower()] += 1
        a = ''.join(t['parts']) if t['parts'] else t['raw']
        res = ar.get(a) or (ar.get(t['parts'][0]) if t['parts'] else None)
        if res: src_occ[res[3]] += 1; tier_occ[(res[0], res[1])] += 1
    else:
        unk_occ[t['raw'].lower()].append((t, bad))
n_tokens = len(tokens)
# --- classify ---
rows = []
for key, lst in unk_occ.items():
    cnt = len(lst)
    raws = collections.Counter(t['raw'] for t, _ in lst)
    disp = raws.most_common(1)[0][0]
    caps = sum(1 for t, _ in lst if t['raw'][:1].isupper())
    ratio = caps / cnt
    per = sum(1 for t, _ in lst if t['period'])/cnt
    mixed = bool(GREEK_HEB.search(key))
    if key in ALLOW and not mixed: cls = 'confirmed_schmidt_spelling'
    elif mixed: cls = 'mixed_script'
    elif len(key) == 1 and key not in SHORT_OK: cls = 'abbrev_candidate'
    elif per >= 0.8 and len(key) <= 9: cls = 'abbrev_candidate'
    elif ratio >= 0.8 and cnt >= 3: cls = 'probable_name'
    elif ratio >= 0.8: cls = 'rare_capitalized'
    else: cls = 'unknown'
    rows.append(dict(key=key, disp=disp, cnt=cnt, cls=cls, lst=lst, ratio=ratio))

# --- suggestion dictionary ---
dic = collections.Counter()
for k, c in good_counts.items(): dic[k] += c
for k, c in clem.items(): dic[k] += c*0.5
names_ok = {fold(r['disp']): r['cnt'] for r in rows if r['cls'] == 'probable_name'}
for k, c in names_ok.items(): dic[k] += c
dkeys = [k for k in dic if len(k) >= 2]
CONF = {('f','s'),('s','f'),('c','e'),('e','c'),('n','u'),('u','n'),('i','l'),('l','i'),('t','l'),('l','t'),('a','o'),('o','a'),('b','h'),('h','b'),('c','t'),('t','c'),('r','t'),('t','r'),('e','o'),('o','e'),('u','v'),('v','u'),('m','n'),('n','m'),('i','t'),('t','i'),('r','n'),('n','r'),('d','a'),('a','d'),('q','g'),('g','q'),('i','j')}
def wcost(a, b):
    c = 0.0
    for op in Levenshtein.editops(a, b):
        if op.tag == 'replace':
            c += 0.6 if (a[op.src_pos], b[op.dest_pos]) in CONF else 1.0
        else: c += 1.0
    return c
import itertools
def disp_of(k):
    return good_raw[k].most_common(1)[0][0] if k in good_raw else k
def suggest(key_fold, raw_atom=''):
    q = key_fold
    # 0. tilde / macron abbreviation  (cū -> cum, magnũ -> magnum)
    ra = unicodedata.normalize('NFD', raw_atom.lower())
    if '\u0303' in ra or any(c in raw_atom for c in 'ũūẽēĩīõō'):
        for rep in ('m', 'n'):
            t = re.sub(r'[ũūẽēĩīõō]', lambda m: strip_marks(m.group(0)) + rep, raw_atom.lower())
            tk = fold(t)
            if tk != q and dic.get(tk, 0) >= 3: return (disp_of(tk), 1, round(dic[tk],1), 1.0, 'tilde-abbrev')
    # 1. long-s misread as f / ff -> ss
    if 'f' in q:
        pos = [i for i, c in enumerate(q) if c == 'f']
        if len(pos) <= 6:
            best = None
            for r in range(1, len(pos)+1):
                for sub in itertools.combinations(pos, r):
                    t = list(q)
                    for i in sub: t[i] = 's'
                    t = ''.join(t)
                    if t != q and dic.get(t, 0) >= 1 and (best is None or dic[t] > dic[best]): best = t
            if best: return (disp_of(best), 1, round(dic[best],1), 0.5, 'f->s')
    # 2. run-together words / duplicated fragment: split into two known words
    if len(q) >= 6:
        best = None
        for i in range(2, len(q)-1):
            a, b = q[:i], q[i:]
            if dic.get(a, 0) >= 30 and dic.get(b, 0) >= 30 and (len(a) >= 3 or len(b) >= 3):
                sc = math.log10(dic[a]) + math.log10(dic[b])
                if best is None or sc > best[0]: best = (sc, a, b)
        if best: return (disp_of(best[1]) + ' ' + disp_of(best[2]), 0, round(min(dic[best[1]], dic[best[2]]),1), 0.0, 'split-2-words')
    # 3. nearest dictionary form, OCR-confusion-weighted
    if len(q) < 3: return None
    best = None
    for cand, d, _ in process.extract(q, dkeys, scorer=Levenshtein.distance, score_cutoff=2, limit=40):
        if cand == q: continue
        score = wcost(q, cand)*3 - math.log10(dic[cand]+1)
        if best is None or score < best[0]: best = (score, cand, d)
    if not best: return None
    cand = best[1]
    return (disp_of(cand), best[2], round(dic[cand], 1), round(wcost(q, cand), 1), 'edit-distance')

def badpart(r):
    # failing atom(s) of the most frequent raw form
    t, bad = r['lst'][0]
    return max(bad, key=len) if bad else t['raw']
for r in rows:
    r['sugg'] = None
    if r['cls'] in ('unknown','rare_capitalized','mixed_script'):
        bp = fold(badpart(r))
        dupn = sum(1 for t, _ in r['lst'] if len(fold(t['raw'])) >= 2 and t['prev'] and len(fold(t['prev'])) > len(fold(t['raw'])) and fold(t['prev']).endswith(fold(t['raw'])))
        if dupn >= max(1, r['cnt']*0.5) and not r['lst'][0][0]['parts']:
            pv = r['lst'][0][0]['prev']
            s = ('(delete: repeated line-end fragment of "%s")' % pv, 0, 0, 0.0, 'dup-fragment')
        else:
            s = suggest(bp, badpart(r))
        if s: r['sugg'] = s
        r['badfold'] = bp
# --- write unknown_tokens.tsv ---
cls_order = {'confirmed_schmidt_spelling':5,'unknown':0,'mixed_script':1,'rare_capitalized':2,'abbrev_candidate':3,'probable_name':4}
rows.sort(key=lambda r: (r['cnt'], cls_order[r['cls']], r['key']))
def refs_of(r, n=12):
    seen = []; 
    for t, _ in r['lst']:
        x = f"{bookref(t)} [p.{t['page']}/phys {t['phys']}]"
        if x not in seen: seen.append(x)
    more = '' if len(seen) <= n else f' (+{len(seen)-n} more)'
    return '; '.join(seen[:n]) + more
hdr = ['token','count','class','priority','n_books','books','refs_and_pages','normalized_key','suggestion','sugg_edit_dist','sugg_freq','sugg_method']
def prio(r):
    s = r['sugg']; m = s[4] if s else ''
    if r['cls'] == 'abbrev_candidate': return 'P5-abbrev?'
    if r['cls'] == 'probable_name': return 'P6-name'
    if r['cls'] == 'confirmed_schmidt_spelling': return 'P7-confirmed-own-spelling'
    strong = m in ('f->s','dup-fragment','tilde-abbrev','split-2-words') or (m == 'edit-distance' and s[3] <= 1.0)
    if r['cls'] in ('unknown','mixed_script'): return 'P1-likely-error' if strong else 'P2-unknown'
    return 'P1-likely-error' if m in ('f->s','dup-fragment') else ('P3-rare-name-near-match' if (s and s[3] <= 1.5) else 'P4-rare-name')
def fmt(r):
    t0 = r['lst'][0][0]
    books = sorted({t['book'] for t, _ in r['lst']})
    s = r['sugg']
    return [r['disp'], r['cnt'], r['cls'], prio(r), len(books), ','.join(books[:6]) + ('…' if len(books) > 6 else ''), refs_of(r),
            fold(r['disp']), s[0] if s else '', s[1] if s else '', s[2] if s else '', s[4] if s else '']
with open(OUT/'unknown_tokens.tsv', 'w') as f:
    f.write('\t'.join(hdr) + '\n')
    for r in rows:
        if r['cls'] in ('probable_name',): continue
        f.write('\t'.join(map(str, fmt(r))) + '\n')
with open(OUT/'probable_names.tsv', 'w') as f:
    f.write('\t'.join(hdr) + '\n')
    for r in sorted((r for r in rows if r['cls']=='probable_name'), key=lambda r: -r['cnt']):
        f.write('\t'.join(map(str, fmt(r))) + '\n')
with open(OUT/'rare_capitalized.tsv', 'w') as f:
    f.write('\t'.join(hdr) + '\n')
    for r in rows:
        if r['cls']=='rare_capitalized': f.write('\t'.join(map(str, fmt(r))) + '\n')
with open(OUT/'unknown_occurrences.tsv', 'w') as f:
    f.write('token\tclass\tsection\tbook\tchapter\tverse\tprinted_page\tphys_page\n')
    for r in rows:
        for t, _ in r['lst']:
            f.write(f"{t['raw']}\t{r['cls']}\t{t['sec']}\t{t['book']}\t{t['chap']}\t{t['verse']}\t{t['page']}\t{t['phys']}\n")
# audit of variant-only acceptances
aud = collections.Counter()
for a, v in ar.items():
    pass
cnt_atom = collections.Counter()
for t in tokens:
    a = ''.join(t['parts']) if t['parts'] else t['raw']
    cnt_atom[a if a in ar else (t['parts'][0] if t['parts'] else a)] += 1
with open(OUT/'accepted_via_variants.tsv', 'w') as f:  # audit: everything accepted by something other than the plain form
    f.write('token\tcount\ttier\trule\tmatched_form\tsource\n')
    for a, v in sorted(ar.items(), key=lambda x: (x[1][1], cnt_atom.get(x[0], 0))):
        if v[1] not in ('lig',):
            f.write(f"{a}\t{cnt_atom.get(a,0)}\t{v[0]}\t{v[1]}\t{v[2]}\t{v[3]}\n")
# --- second-opinion: accepted-but-suspicious (real-word-error candidates) ---
weak = []
bykey_occ = collections.defaultdict(list)
for t in tokens:
    ok, bad = unit_status(t)
    if ok and not t['parts']: bykey_occ[fold(t['raw'])].append(t)
for k, lst in bykey_occ.items():
    c = len(lst)
    if c > 2 or len(k) < 4 or clem.get(k, 0) > 0 or k.endswith('q') or lst[0]['raw'].lower() in VERIFIED: continue
    if lst[0]['raw'][:1].isupper() and sum(1 for t in lst if t['raw'][:1].isupper()) == c: continue
    best = None
    for cand, d, _ in process.extract(k, dkeys, scorer=Levenshtein.distance, score_cutoff=1, limit=15):
        if cand == k: continue
        f = good_counts.get(cand, 0) + clem.get(cand, 0)
        if f >= 40 and f >= 40*c and (best is None or f > best[1]): best = (cand, f)
    if best:
        weak.append((c, k, lst, best))
weak.sort(key=lambda x: (x[0], -x[3][1]))
with open(OUT/'accepted_but_suspicious.tsv', 'w') as f:
    f.write('token\tcount\tnot_in_clementine\tlikelier_neighbor\tneighbor_freq\trefs_and_pages\n')
    for c, k, lst, (cand, fq) in weak:
        refs = '; '.join(f"{bookref(t)} [p.{t['page']}/phys {t['phys']}]" for t in lst[:4])
        nb = good_raw[cand].most_common(1)[0][0] if cand in good_raw else cand
        f.write(f"{lst[0]['raw']}\t{c}\tyes\t{nb}\t{fq}\t{refs}\n")
print('accepted_but_suspicious', len(weak), 'occ', sum(w[0] for w in weak))
# --- stats ---
cls_cnt = collections.Counter(); cls_forms = collections.Counter(); cls_hap = collections.Counter()
for r in rows:
    cls_cnt[r['cls']] += r['cnt']; cls_forms[r['cls']] += 1
    if r['cnt'] == 1: cls_hap[r['cls']] += 1
uniq_raw = len({t['raw'].lower() for t in tokens}); uniq_fold = len({fold(t['raw']) for t in tokens})
flag_cls = ('unknown','mixed_script','rare_capitalized')
flagged_occ = sum(cls_cnt[c] for c in flag_cls)
st = dict(
    files=stats['files'], tokens_analysed=n_tokens, greek_hebrew_tokens_skipped=stats['greek_hebrew_tokens'],
    roman_numeral_tokens_skipped=stats['roman_numeral_tokens'],
    unique_forms_lowercase_raw=uniq_raw, unique_forms_folded=uniq_fold,
    accepted_occurrences_by_source=dict(src_occ),
    accepted_occurrences_by_rule={f"{k[0]}:{k[1]}": v for k, v in tier_occ.items()},
    unknown_unique_forms_by_class=dict(cls_forms), unknown_occurrences_by_class=dict(cls_cnt),
    unknown_hapaxes_by_class=dict(cls_hap),
    flagged_for_review_unique_forms=sum(cls_forms[c] for c in flag_cls),
    flagged_for_review_occurrences=flagged_occ, flagged_hapaxes=sum(cls_hap[c] for c in flag_cls),
    accepted_but_suspicious_forms=len(weak), accepted_but_suspicious_occurrences=sum(w[0] for w in weak),
    unknown_forms_exempt_only_if_tesseract_agreed=sum(1 for r in rows if r['cls'] in ('unknown','mixed_script') or (r['cls']=='confirmed_schmidt_spelling' and r['key'] not in ALLOW_STRICT)),
    flagged_occurrence_rate=round(flagged_occ/n_tokens*100, 3),
)
json.dump(st, open(OUT/'summary_stats.json','w'), indent=1)
print(json.dumps(st, indent=1))
pickle.dump(rows, open('work/rows.pkl','wb'))
