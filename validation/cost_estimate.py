import pickle, csv, collections, json, statistics as st, re
rows=pickle.load(open('work/rows.pkl','rb')); D=pickle.load(open('work/tokens.pkl','rb')); verses=D['verses']
IN, OUT = 0.75e-6, 3.75e-6; CR=0.005
def cost(i,o): return i*IN+o*OUT
# measured full-page run
fullpage_in, fullpage_out, pages = 3653, 1099, 1760
full_per_page = cost(fullpage_in, fullpage_out)
# flagged sets
sets = {'A_unknown_P1+P2': [], 'D_A+accepted_but_suspicious(recommended tier 1)': [], 'B_A+rare_capitalised_names(P3+P4)': [], 'C_B+accepted_but_suspicious': []}
for r in rows:
    pr = None
    for t,_ in r['lst']:
        item=(t['phys'], (t['sec'],t['book'],t['chap'],t['verse']))
        if r['cls'] in ('unknown','mixed_script'):
            sets['A_unknown_P1+P2'].append(item); sets['D_A+accepted_but_suspicious(recommended tier 1)'].append(item); sets['B_A+rare_capitalised_names(P3+P4)'].append(item); sets['C_B+accepted_but_suspicious'].append(item)
        elif r['cls']=='rare_capitalized':
            sets['B_A+rare_capitalised_names(P3+P4)'].append(item); sets['C_B+accepted_but_suspicious'].append(item)
# accepted_but_suspicious occurrences
import csv
tokens=D['tokens']
sus=set(l.split('\t')[0] for l in open('out/accepted_but_suspicious.tsv').read().splitlines()[1:])
for t in tokens:
    if t['raw'] in sus and not t['parts']:
        sets['C_B+accepted_but_suspicious'].append((t['phys'], (t['sec'],t['book'],t['chap'],t['verse']))); sets['D_A+accepted_but_suspicious(recommended tier 1)'].append((t['phys'], (t['sec'],t['book'],t['chap'],t['verse'])))
vlen = {k: len(v) for k,v in verses.items()}
CHARS_PER_TOK = 3.0
OVERHEAD = 250      # instruction prompt
IMG_FULL, IMG_CROP = 1100, 560
res = {}
for name, items in sets.items():
    occ = len(items); pg = len({p for p,_ in items}); vs = {v for _,v in items}
    avg_v = st.mean(vlen.get(v,200) for v in vs)/CHARS_PER_TOK
    # scenario 1: one call per flagged occurrence, verse text + one crop (medium-res)
    c1 = occ*cost(OVERHEAD+avg_v+IMG_CROP, 60)
    c1hi = occ*cost(OVERHEAD+avg_v+IMG_FULL, 120)
    # scenario 2: one call per page that has flags: full page image + list of flagged words with verse text, JSON verdicts out
    per_page_occ = occ/pg
    c2 = pg*cost(OVERHEAD+IMG_FULL+per_page_occ*(avg_v+15), per_page_occ*45)
    c2hi = pg*cost(OVERHEAD+IMG_FULL+1300+per_page_occ*(avg_v+15), per_page_occ*80)  # also send Tesseract draft
    # scenario 3: one call per flagged *verse* (dedupe verses) with page crop
    nv = len(vs); c3 = nv*cost(OVERHEAD+avg_v+IMG_CROP, 80)
    res[name] = dict(reocr_flagged_pages_only_credits=round(pg*full_per_page/CR), reocr_flagged_pages_only_usd=round(pg*full_per_page,2), occurrences=occ, distinct_pages=pg, distinct_verses=nv, avg_verse_tokens=round(avg_v),
        per_occurrence_crop_usd=[round(c1,2), round(c1hi,2)], per_page_batch_usd=[round(c2,2), round(c2hi,2)], per_verse_crop_usd=round(c3,2),
        credits_per_occurrence_crop=[round(c1/CR), round(c1hi/CR)], credits_per_page_batch=[round(c2/CR), round(c2hi/CR)], credits_per_verse=round(c3/CR))
res['full_text_pass_reference'] = dict(pages=pages, usd_per_page=round(full_per_page,5), credits_per_page=round(full_per_page/CR,2),
    total_usd=round(full_per_page*pages,2), total_credits=round(full_per_page*pages/CR))
json.dump(res, open('out/cost_estimate.json','w'), indent=1); print(json.dumps(res, indent=1))
