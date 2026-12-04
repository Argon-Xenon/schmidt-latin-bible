#!/usr/bin/env python3
"""compact crops for the name review: 3 columns x as many rows as fit in 1020 px. usage: names_crops.py items.json outprefix"""
import sys, json
sys.path.insert(0, '/workspace/schmidt-latin-bible/scripts')
import review_crops as RC
from PIL import Image, ImageDraw
CW = 338; HM = 1020
def crop(it, ws, best):
    im = Image.open(RC.SC/f"{it['phys']:08d}.jpg").convert("RGB")
    sc, i, ks, wsc = best; w = ws[i]
    same = [x for x in ws if x['b'] == w['b']]
    lh = max(x['h'] for x in same); top = min(x['y'] for x in same); bot = max(x['y'] + x['h'] for x in same)
    cx = w['x'] + w['w'] / 2
    left = max(cx - CW/2 - 0, 0); right = min(left + CW, im.width); left = max(0, right - CW)
    box = (int(left), max(0, int(top - lh*0.35)), int(right), min(im.height, int(bot + lh*0.55)))
    c = im.crop(box); d = ImageDraw.Draw(c)
    bx = (w['x'] - box[0], w['y'] - box[1], w['x'] + w['w'] - box[0], w['y'] + w['h'] - box[1])
    if wsc >= 0.5:
        d.line([(bx[0], bx[3] + 2), (bx[2], bx[3] + 2)], fill=(255, 0, 0), width=3)
    return c
def pack(rows, path):
    cols = [[], [], []]; hs = [0, 0, 0]; used = 0
    for it, c in rows:
        h = 15 + c.height + 4
        k = min(range(3), key=lambda j: hs[j])
        if hs[k] + h > HM:
            ok = [j for j in range(3) if hs[j] + h <= HM]
            if not ok: break
            k = ok[0]
        cols[k].append((it, c)); hs[k] += h; used += 1
    M = Image.new("RGB", (3*CW + 6, max(hs)), (255, 255, 255)); d = ImageDraw.Draw(M)
    for k in range(3):
        y = 0; x0 = k*(CW+3)
        for it, c in cols[k]:
            d.rectangle([x0, y, x0+CW, y+14], fill=(215, 228, 250)); d.text((x0+2, y+1), f"{it['id']} {it['before']}"[:44], fill=(0, 0, 90), font=RC.FONTB)
            M.paste(c, (x0, y+15)); y += 15 + c.height
            d.line([(x0, y+1), (x0+CW, y+1)], fill=(120, 120, 120)); y += 4
    M.save(path, quality=88); return used
if __name__ == "__main__":
    items = json.load(open(sys.argv[1])); pref = sys.argv[2]
    RC.ensure_tsv([it['phys'] for it in items])
    cache = {}; rows = []; nol = []
    def get(ph):
        if ph not in cache: RC.ensure_tsv([ph]); cache[ph] = RC.load_tsv(ph)
        return cache[ph]
    for it in items:
        ph0 = it['phys']; ws = get(ph0); b = RC.locate(ws, it) if ws else None
        if (not b or b[0] < 3.6):
            for ph in (ph0 + 1, ph0 - 1):
                w2 = get(ph); b2 = RC.locate(w2, it) if w2 else None
                if b2 and (not b or b2[0] > b[0] + 0.15): b, ws, it['phys'] = b2, w2, ph
        it['loc_score'] = round(b[0], 2) if b else None
        if not b or b[0] < 3.0: nol.append(it['id'])
        if not b: continue
        rows.append((it, crop(it, ws, b)))
    outs = []; k = 0
    while k < len(rows):
        p = f"{pref}_{len(outs)+1:02d}.jpg"; n = pack(rows[k:], p); outs.append((p, [it['id'] for it, _ in rows[k:k+n]])); k += n
    json.dump(dict(montages=outs, low_or_none=nol, items=items), open(pref + "_index.json", "w"), ensure_ascii=False, indent=0)
    print(len(rows), "crops,", len(outs), "montages; low/not located:", len(nol))
