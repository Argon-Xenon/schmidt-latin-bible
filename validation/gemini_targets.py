"""Build the target list for the targeted Gemini pass (set D) + Tesseract-agreement free fixes. No API calls."""
import pickle, re, json, collections, sys
from pathlib import Path
sys.path.insert(0, '/workspace/schmidt-latin-bible/scripts')
from latinlib import *
import validation_patches as VP
BASE = Path('/workspace/schmidt-latin-bible'); OCR = BASE/'ocr'
D = pickle.load(open('work/tokens.pkl','rb')); rows = pickle.load(open('work/rows.pkl','rb'))
tokens = D['tokens']
for i, t in enumerate(tokens):
    t['_i'] = i; t['prev'] = tokens[i-1]['raw'] if i and tokens[i-1]['book'] == t['book'] else ''
# books -> file lines
files = {}
for sec in ('front','OT','Apocrypha','NT'):
    for f in sorted((OCR/sec).glob('[0-9]*.md')):
        if f.name.startswith('README'): continue
        name = re.sub(r'^\d+-', '', f.stem)
        lines = f.read_text(encoding='utf-8').splitlines()
        files[(sec, name)] = (lines, VP.line_refs(lines), f)
# nth index of each token among same raw in same verse
cnt = collections.Counter(); nth = {}
for t in tokens:
    k = (t['sec'], t['book'], t['chap'], t['verse'], t['raw']); nth[t['_i']] = cnt[k]; cnt[k] += 1
sus = {l.split('\t')[0] for l in open('out/accepted_but_suspicious.tsv').read().splitlines()[1:]}
sus_nb = {}
for l in open('out/accepted_but_suspicious.tsv').read().splitlines()[1:]:
    p = l.split('\t'); sus_nb[p[0]] = p[3]
unk = {}
kmap = collections.defaultdict(list)
for t in tokens: kmap[(t['sec'],t['book'],t['chap'],t['verse'],t['raw'],t['phys'])].append(t['_i'])
used = collections.Counter()
for r in rows:
    if r['cls'] in ('unknown','mixed_script'):
        for t, bad in r['lst']:
            k = (t['sec'],t['book'],t['chap'],t['verse'],t['raw'],t['phys'])
            unk[kmap[k][used[k]]] = (r, bad); used[k] += 1
susocc = {t['_i'] for t in tokens if t['raw'] in sus and not t['parts'] and t['raw'].lower() == t['raw'] or (t['raw'] in sus and not t['parts'])}
targets = []
unloc = []
def tokprev(line, s):
    ms = list(TOKEN_RE.finditer(line[:s]))
    return ms[-1].group(0) if ms else None
for i in sorted(set(unk) | susocc):
    t = tokens[i]
    if t['hyph_join']:
        unloc.append((t['raw'], 'hyphen-joined across a line break; not addressable')); continue
    key = (t['sec'], t['book'])
    if key not in files: unloc.append((t['raw'], 'book file not found')); continue
    lines, refs, f = files[key]
    # all matches in verse
    ms = []
    for li, r in enumerate(refs):
        if r != (t['chap'], t['verse']): continue
        for m in VP._matches(lines[li], t['raw']): ms.append((li, m.start(), m.end()))
    if not ms: unloc.append((t['raw'], f"not found in {t['book']} {t['chap']}:{t['verse']}")); continue
    n = nth[i]; chosen = None
    cands = [n] + [x for x in range(len(ms)) if x != n]
    for c in cands:
        if c >= len(ms): continue
        li, s, e = ms[c]
        pv = tokprev(lines[li], s)
        if pv is None or not t['prev'] or fold(pv) == fold(t['prev']) or (t['prev'] and fold(t['prev']).endswith(fold(pv))):
            chosen = c; break
    if chosen is None: unloc.append((t['raw'], 'context mismatch')); continue
    li, s, e = ms[chosen]
    L = lines[li]
    # verse context window (verse text = all lines of the verse)
    vl = [x for x, r in enumerate(refs) if r == (t['chap'], t['verse'])]
    pre = ' '.join(lines[x] for x in vl if x < li) + ' ' + L[:s]; post = L[e:] + ' ' + ' '.join(lines[x] for x in vl if x > li)
    pre = re.sub(r'\s+', ' ', pre).strip(); post = re.sub(r'\s+', ' ', post).strip()
    pre = pre if len(pre) <= 230 else '…' + pre[-230:]; post = post if len(post) <= 230 else post[:230] + '…'
    cb, ca = VP.context(L, s, e)
    targets.append(dict(id=len(targets), tok_index=i, kind='non-word' if i in unk else 'accepted-but-suspicious', sec=t['sec'], dir=t['sec'], book=t['book'], ch=t['chap'], v=t['verse'],
        phys=t['phys'], page=t['page'], before=t['raw'], nth=chosen, ctx_before=cb, ctx_after=ca, ctx=f"{pre} ⟦{t['raw']}⟧ {post}",
        auto_guess=(unk[i][0]['sugg'][0] if i in unk and unk[i][0]['sugg'] else sus_nb.get(t['raw'], '')),
        guess_method=(unk[i][0]['sugg'][4] if i in unk and unk[i][0]['sugg'] else ('neighbor' if t['raw'] in sus_nb else '')),
        prev=t['prev'], nxt=(tokens[i+1]['raw'] if i+1 < len(tokens) and tokens[i+1]['book'] == t['book'] else '')))
print('targets', len(targets), 'unlocatable', len(unloc), unloc[:10])
# ---- Tesseract-agreement free fixes (strict: bigram support) ----
def tess_words(p):
    try: txt = (BASE/f'ocr/work/tess/p{p}.txt').read_text(errors='replace')
    except Exception: return []
    return re.findall(r'[a-z]+', fold(txt))
tc = {}
free = []
for tg in targets:
    if tg['kind'] != 'non-word' or not tg['auto_guess'] or tg['guess_method'] not in ('f->s','edit-distance','tilde-abbrev'): continue
    if tg['phys'] not in tc: tc[tg['phys']] = tess_words(tg['phys'])
    w = tc[tg['phys']]; g = fold(tg['auto_guess']); me = fold(tg['before'])
    if g == me or ' ' in g: continue
    prv = fold(tg['prev']) if tg['prev'] else None; nx = fold(tg['nxt']) if tg['nxt'] else None
    sup = False; same = False
    for j, x in enumerate(w):
        if x == g and ((prv and j > 0 and w[j-1] == prv) or (nx and j+1 < len(w) and w[j+1] == nx)): sup = True
        if x == me: same = True
    if sup and not same: free.append(tg)
print('tesseract bigram-supported free fixes', len(free), [(f['before'], f['auto_guess']) for f in free])
json.dump(dict(targets=targets, unlocatable=unloc, free_fix_ids=[f['id'] for f in free]), open('work/targets.json','w'), ensure_ascii=False, indent=1)
pg = collections.Counter(t['phys'] for t in targets if t['id'] not in {f['id'] for f in free})
print('pages needing Gemini', len(pg), 'tokens', sum(pg.values()))
