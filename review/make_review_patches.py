"""review/decisions*.txt (F lines) + items -> notes/review_patches.json (contexts taken from the CURRENT built text)"""
import sys, json, glob
sys.path.insert(0, '/workspace/schmidt-latin-bible/scripts')
import review_lib as R
C = R.Corpus()
items = {}
for f in ('review/items_123.json', 'review/items_N.json'):
    for it in json.load(open(R.BASE/f)): items[it['id']] = it
extra = json.load(open(R.BASE/'review/extra_patches.json')) if (R.BASE/'review/extra_patches.json').exists() else []
dec = {}
for f in sorted(glob.glob(str(R.BASE/'review/decisions*.txt'))):
    for l in open(f):
        p = l.rstrip('\n').split('|')
        if len(p) >= 5 and p[1] == 'F': dec[p[0]] = p
patches = []; bad = []
for id_, p in dec.items():
    it = items[id_]; before, after = p[2], p[3]
    prev = next((x[5:] for x in p[5:] if x.startswith('prev=')), '')
    occ = C.occurrences(it['dir'], it['book'], it['ch'], it['v'], before)
    pick = [o for o in occ if o['ctx_before'] == it['ctx_before']]
    if not pick and len(occ) == 1: pick = occ
    if not pick and it['nth'] < len(occ): pick = [occ[it['nth']]]
    if not pick: bad.append((id_, before)); continue
    o = pick[0]
    patches.append(dict(action='apply', n=len(patches)+1, id=id_, group={'G':'groups 1-3','N':'names'}[id_[0]], source='visual review', dir=it['dir'], book=it['book'], ch=it['ch'], v=it['v'], before=before, nth=o['nth'],
        ctx_before=o['ctx_before'], ctx_after=o['ctx_after'], after=after, prev=prev, phys=o['phys'], page=o['page'], note=p[4]))
for e in extra:
    e = dict(e); e['n'] = len(patches)+1; patches.append(e)
json.dump(patches, open(R.BASE/'notes/review_patches.json', 'w'), ensure_ascii=False, indent=1)
print(len(patches), 'patches; unresolved:', bad)
