#!/usr/bin/env python3
"""Locate flagged tokens on the full-resolution scans (Tesseract TSV bounding boxes) and write labelled crop montages.
usage: review_crops.py items.json outprefix [per_montage]   (items: dicts with phys, before, pre, post, id)"""
import sys, json, subprocess, re, os, unicodedata
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from rapidfuzz import fuzz
BASE = Path("/workspace/schmidt-latin-bible"); SC = BASE/"scans/orig"; TS = BASE/"ocr/work/review/tsv"; TS.mkdir(parents=True, exist_ok=True)
FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", 13)
FONTB = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 12)
def sn(w):
    w = unicodedata.normalize('NFKD', w.lower()); w = ''.join(c for c in w if not unicodedata.combining(c))
    return re.sub(r'[^a-z]', '', w.replace('œ','oe').replace('æ','ae').replace('ſ','s').replace('f','s'))
def ensure_tsv(pages):
    todo = [p for p in sorted(set(pages)) if not (TS/f"p{p}.tsv").exists()]
    if not todo: return
    cmd = "printf '%s\\n' " + " ".join(map(str, todo)) + " | xargs -P 8 -I{} sh -c 'OMP_THREAD_LIMIT=1 tesseract " + str(SC) + "/$(printf %08d {}).jpg " + str(TS) + "/q{} -l lat --tessdata-dir /workspace/fontes-lutherani/tessdata --psm 3 -c tessedit_create_tsv=1 >/dev/null 2>&1 && mv " + str(TS) + "/q{}.tsv " + str(TS) + "/p{}.tsv; rm -f " + str(TS) + "/q{}.txt'"
    subprocess.run(cmd, shell=True, check=False)
def load_tsv(p):
    ws = []
    f = TS/f"p{p}.tsv"
    if not f.exists(): return ws
    for ln in f.read_text().split("\n")[1:]:
        c = ln.split("\t")
        if len(c) < 12 or c[0] != '5' or not c[11].strip(): continue
        ws.append(dict(b=(int(c[2]), int(c[3]), int(c[4])), x=int(c[6]), y=int(c[7]), w=int(c[8]), h=int(c[9]), t=c[11]))
    return ws
def locate(ws, it):
    """line-level fuzzy match of the verse context against the Tesseract lines of the page, then the best word inside the matched lines"""
    pre = [sn(x) for x in it.get('pre', [])]; post = [sn(x) for x in it.get('post', [])]
    tok = sn(it['before']); parts = [sn(x) for x in re.split(r'[-\u2010 ]', it['before']) if sn(x)]
    snip = " ".join([x for x in pre if x] + [tok] + [x for x in post if x])
    lines = {}
    for i, w in enumerate(ws): lines.setdefault(w['b'], []).append(i)
    keys = sorted(lines, key=lambda k: (min(ws[i]['y'] for i in lines[k]) if False else k))
    ltxt = {k: " ".join(sn(ws[i]['t']) for i in lines[k] if sn(ws[i]['t'])) for k in keys}
    best = None
    for n, k in enumerate(keys):
        wins = [([k], ltxt[k])]
        if n + 1 < len(keys): wins.append(([k, keys[n+1]], ltxt[k] + " " + ltxt[keys[n+1]]))
        if n > 0: wins.append(([keys[n-1], k], ltxt[keys[n-1]] + " " + ltxt[k]))
        for ks, t in wins:
            if len(t.strip()) < 6: continue
            sc = fuzz.partial_ratio(snip, t) / 100 * 3 + (0.3 if len(ks) == 1 else 0)
            if best is None or sc > best[0]: best = (sc, ks)
    if not best: return None
    sc, ks = best
    kidx = [keys.index(k) for k in ks]; lo, hi = max(0, min(kidx) - 3), min(len(keys) - 1, max(kidx) + 3)
    cand = [i for k in keys[lo:hi + 1] for i in lines[k]]
    bw = None
    for i in cand:
        t = sn(ws[i]['t'])
        if not t: continue
        s_ = max([fuzz.ratio(tok, t)] + [fuzz.ratio(p, t) for p in parts]) / 100
        if i + 1 < len(ws) and ws[i+1]['b'] == ws[i]['b']: s_ = max(s_, fuzz.ratio(tok, t + sn(ws[i+1]['t'])) / 100 * 0.95)
        dist = min(abs(keys.index(ws[i]['b']) - x) for x in kidx)
        s2 = s_ - 0.04 * dist
        if bw is None or s2 > bw[0]: bw = (s2, i, s_)
    if not bw: return None
    wk = ws[bw[1]]['b']; n = keys.index(wk)
    nks = [wk] + ([keys[n + 1]] if n + 1 < len(keys) else [])
    return (sc + bw[2], bw[1], nks, bw[2])

def crop(it, ws, best, scale=1.0):
    im = Image.open(SC/f"{it['phys']:08d}.jpg").convert("RGB")
    sc, i, ks, wsc = best; w = ws[i]
    same = [x for x in ws if x['b'] in ks]
    lh = max(x['h'] for x in same); top = min(x['y'] for x in same); bot = max(x['y'] + x['h'] for x in same)
    cx = w['x'] + w['w'] / 2
    left = max(min(x['x'] for x in same) - 25, cx - 270, 0); right = min(max(x['x'] + x['w'] for x in same) + 25, cx + 270, im.width)
    pad = int(lh * 0.4); padb = int(lh * 0.7)
    box = (int(left), max(0, int(top - pad)), int(right), min(im.height, int(bot + padb)))
    c = im.crop(box)
    d = ImageDraw.Draw(c)
    bx = (w['x'] - box[0], w['y'] - box[1], w['x'] + w['w'] - box[0], w['y'] + w['h'] - box[1])
    if wsc >= 0.55:
        d.line([(bx[0], bx[3] + 3), (bx[2], bx[3] + 3)], fill=(255, 0, 0), width=3)
        if bx[1] > 12: d.polygon([(bx[0] - 1, bx[1] - 9), (bx[0] + 9, bx[1] - 9), (bx[0] + 4, bx[1] - 2)], fill=(255, 0, 0))
    c = c.resize((int(c.width * scale), int(c.height * scale)), Image.LANCZOS)
    if c.height > 260: c = c.crop((0, 0, c.width, 260))
    return c
def label(it):
    pre = " ".join(it.get('pre', [])[-1:]); post = " ".join(it.get('post', [])[:1])
    return f"{it['id']} ph{it['phys']}  {pre} [{it['before']}] {post}"
def montage(rows, path, W=1032, HMAX=1020, CW=512):
    """two columns, packed to at most HMAX px tall (the viewer shows <=1024 px on the long edge); returns number of rows used"""
    cols = [[], []]; hs = [0, 0]; used = 0
    for it, c in rows:
        h = 17 + c.height + 5
        k = 0 if hs[0] <= hs[1] else 1
        if hs[k] + h > HMAX:
            k = 1 - k
            if hs[k] + h > HMAX: break
        cols[k].append((it, c)); hs[k] += h; used += 1
    M = Image.new("RGB", (W, max(hs)), (255, 255, 255)); d = ImageDraw.Draw(M)
    for k in (0, 1):
        y = 0; x0 = k * (CW + 8)
        for it, c in cols[k]:
            d.rectangle([x0, y, x0 + CW, y + 16], fill=(215, 228, 250)); d.text((x0 + 2, y + 1), label(it)[:78], fill=(0, 0, 90), font=FONTB)
            M.paste(c.crop((0, 0, min(c.width, CW), c.height)), (x0, y + 17)); y += 17 + c.height
            d.line([(x0, y + 2), (x0 + CW, y + 2)], fill=(120, 120, 120), width=1); y += 5
    M.save(path, quality=90)
    return used
if __name__ == "__main__":
    items = json.load(open(sys.argv[1])); pref = sys.argv[2]; per = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    ensure_tsv([it['phys'] for it in items])
    cache = {}; rows = []; nol = []
    def get(ph):
        if ph not in cache:
            ensure_tsv([ph]); cache[ph] = load_tsv(ph)
        return cache[ph]
    for it in items:
        ph0 = it['phys']; ws = get(ph0)
        b = locate(ws, it) if ws else None
        if (not b or b[0] < 3.6) and it.get('retry', True):
            for ph in (ph0 + 1, ph0 - 1):
                w2 = get(ph); b2 = locate(w2, it) if w2 else None
                if b2 and (not b or b2[0] > b[0] + 0.15): b, ws, it['phys'] = b2, w2, ph
        it['loc_score'] = round(b[0], 2) if b else None
        if not b or b[0] < 3.2: nol.append(it['id']); 
        if not b: continue
        rows.append((it, crop(it, ws, b)))
    outs = []; k = 0
    while k < len(rows):
        p = f"{pref}_{len(outs)+1:02d}.jpg"; n = montage(rows[k:], p); outs.append((p, [it['id'] for it, _ in rows[k:k+n]])); k += n
    json.dump(dict(montages=outs, low_or_none=nol, items=items), open(pref + "_index.json", "w"), ensure_ascii=False, indent=0)
    print(len(rows), "crops,", len(outs), "montages; low-score/not located:", len(nol))
