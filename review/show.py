import json,sys
pref,n=sys.argv[1],int(sys.argv[2])
d=json.load(open(f'/workspace/schmidt-latin-bible/review/m/{pref}_index.json'))
m=d['montages'][n-1]; ids=set(m[1]); print(m[0])
for it in d['items']:
    if it['id'] in ids: print(it['id'], it['book'], f"{it['ch']}:{it['v']}", f"sc={it.get('loc_score')}", '|', it.get('snip',''), '|', it.get('gem_note','')[:70] if it.get('gem_note') else '', it.get('auto_guess',''), it.get('neighbor',''))
