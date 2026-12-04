import sys, json
ix = json.load(open('review/n/N_index.json')); n = int(sys.argv[1])
ids = ix['montages'][n-1][1]; byid = {i['id']: i for i in ix['items']}
for i in ids:
    it = byid[i]; print(i, it['before'], '| near', it['near'], '| p', it['prio'], '| ph', it['phys'], '| ', ' '.join(it['pre'][-2:]), '[]', ' '.join(it['post'][:2]), '(low)' if i in ix['low_or_none'] else '')
