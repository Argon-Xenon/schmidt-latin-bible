import sys, json, csv
sys.path.insert(0, '/workspace/schmidt-latin-bible/scripts')
import review_lib as R
C = R.Corpus()
P = json.load(open(R.BASE/'notes/validation_patches.json'))
items = []; seen = set(); miss = []
def add(group, d, book, ch, v, token, nth_hint=None, ctxb=None, ctxa=None, extra=None):
    occ = C.occurrences(d, book, ch, v, token)
    pick = None
    if ctxb is not None:
        for o in occ:
            if o['ctx_before'] == ctxb and o['ctx_after'] == ctxa: pick = o; break
    if pick is None and nth_hint is not None and nth_hint < len(occ): pick = occ[nth_hint]
    if pick is None and occ and nth_hint is None: pick = occ[0]
    if pick is None: miss.append((group, book, ch, v, token)); return
    key = (d, book, ch, v, token, pick['nth'])
    if key in seen: return
    seen.add(key)
    pre, post = C.neighbours(pick)
    it = {k: pick[k] for k in ('dir','book','ch','v','before','nth','ctx_before','ctx_after','page','phys')}
    it.update(group=group, pre=pre, post=post); it.update(extra or {})
    items.append(it)
for p in P:
    if p['action'] == 'uncertain':
        add(1, p['dir'], p['book'], p['ch'], p['v'], p['before'], p['nth'], p['ctx_before'], p['ctx_after'], dict(gem_note=p['note'], gem_form=p.get('gemini_printed_form',''), auto_guess=p.get('auto_guess','')))
for p in P:
    if p['action'] == 'confirm' and p['kind'] == 'non-word' and not p.get('tesseract_agrees'):
        add(2, p['dir'], p['book'], p['ch'], p['v'], p['before'], p['nth'], p['ctx_before'], p['ctx_after'], dict(gem_note=p['note']))
secmap = {'front':'front','OT':'OT','Apocrypha':'Apocrypha','NT':'NT'}
# group 3: remaining flagged lowercase non-words and accepted-but-suspicious
for r in csv.reader(open(R.BASE/'validation/out/unknown_occurrences.tsv'), delimiter='\t'):
    if r[1] == 'unknown':
        add(3, r[2], r[3], int(r[4]), int(r[5]), r[0])
import re
for r in csv.DictReader(open(R.BASE/'validation/out/accepted_but_suspicious.tsv'), delimiter='\t'):
    for m in re.finditer(r'([1-3]?-?[A-Za-z]+(?:-[A-Za-z]+)?) (\d+):(\d+) \[p\.([^/]*)/phys (\d+)\]', r['refs_and_pages']):
        book = m.group(1); ch, v = int(m.group(2)), int(m.group(3))
        d = next((k[0] for k in C.books if k[1] == book), None)
        if d: add(3, d, book, ch, v, r['token'], None, None, None, dict(neighbor=r['likelier_neighbor']))
        else: miss.append((3, book, ch, v, r['token']))
json.dump(items, open(R.BASE/'review/items_123.json', 'w'), ensure_ascii=False, indent=0)
print(len(items), {g: sum(1 for i in items if i['group']==g) for g in (1,2,3)}, 'miss', miss)
