import sys, json
sys.path.insert(0,'/workspace/schmidt-latin-bible/scripts')
import review_lib as R
C = R.Corpus()
f = sys.argv[1]; items = json.load(open(f))
for it in items:
    occ = C.occurrences(it['dir'], it['book'], it['ch'], it['v'], it['before'])
    o = next((o for o in occ if o['nth'] == it['nth']), None)
    if o: it['snip'] = o['text'][max(0,o['s']-50):o['s']] + '[[' + it['before'] + ']]' + o['text'][o['e']:o['e']+50]
json.dump(items, open(f,'w'), ensure_ascii=False)
