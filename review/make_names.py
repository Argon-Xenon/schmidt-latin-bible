import sys, json, re
sys.path.insert(0, '/workspace/schmidt-latin-bible/scripts')
import review_lib as R
C = R.Corpus()
O = json.load(open(R.BASE/'review/name_outliers_ranked.json'))
O = [o for o in O if o['prio'] <= 4]
O.sort(key=lambda o: (o['prio'], -o['dist'] if False else 0))
items = []; miss = []; n = 0
dirs = {k[1]: k[0] for k in C.books}
for o in O:
    for m in re.finditer(r'([1-3]?-?[A-Za-z]+(?:-[A-Za-z]+)?) (\d+):(\d+) \[p\.([^/]*)/phys (\d+)\]', o['refs']):
        book, ch, v = m.group(1), int(m.group(2)), int(m.group(3))
        d = dirs.get(book)
        if not d: miss.append((o['token'], book, ch, v)); continue
        occ = C.occurrences(d, book, ch, v, o['token'])
        if not occ: miss.append((o['token'], book, ch, v, 'noocc')); continue
        for oc in occ:
            pre, post = C.neighbours(oc)
            n += 1
            it = {k: oc[k] for k in ('dir','book','ch','v','before','nth','ctx_before','ctx_after','page','phys')}
            it.update(id=f"N-{n:03d}", prio=o['prio'], near=o['near'], dist=o['dist'], count=o['count'], pre=pre, post=post)
            items.append(it)
for m in re.finditer(r'§', ''): pass
json.dump(items, open(R.BASE/'review/items_N.json', 'w'), ensure_ascii=False, indent=0)
print(len(items), 'items', {p: sum(1 for i in items if i['prio'] == p) for p in (1,2,3,4)}, 'miss', len(miss)); print(miss[:25])
