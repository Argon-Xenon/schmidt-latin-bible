"""zoom.py PREF ID [ID...] [--s 2.2] [--w 330] [--up 1.2] [--dn 2.2]: bigger crops of specific items, stacked in one image"""
import sys, json
sys.path.insert(0, '/workspace/schmidt-latin-bible/scripts')
import review_crops as RC
from PIL import Image
args = sys.argv[1:]; pref = args.pop(0)
opt = dict(s=2.2, w=330, up=1.2, dn=2.2); ids = []
while args:
    a = args.pop(0)
    if a.startswith('--'): opt[a[2:]] = float(args.pop(0))
    else: ids.append(a)
d = json.load(open(f'/workspace/schmidt-latin-bible/review/m/{pref}_index.json')); by = {i['id']: i for i in d['items']}
rows = []
for i in ids:
    it = by[i]; ws = RC.load_tsv(it['phys']); b = RC.locate(ws, it)
    sc, k, ks, wsc = b; w = ws[k]; same = [x for x in ws if x['b'] in ks]
    from PIL import Image as I
    im = I.open(RC.SC / f"{it['phys']:08d}.jpg").convert('RGB')
    lh = max(x['h'] for x in same); top = min(x['y'] for x in same); bot = max(x['y']+x['h'] for x in same); cx = w['x'] + w['w']/2
    box = (int(max(0, cx-opt['w'])), int(max(0, top-lh*opt['up'])), int(min(im.width, cx+opt['w'])), int(min(im.height, bot+lh*opt['dn'])))
    c = im.crop(box); dr = RC.ImageDraw.Draw(c)
    bx = (w['x']-box[0], w['y']-box[1], w['x']+w['w']-box[0], w['y']+w['h']-box[1])
    dr.line([(bx[0], bx[3]+3), (bx[2], bx[3]+3)], fill=(255,0,0), width=3)
    c = c.resize((int(c.width*opt['s']), int(c.height*opt['s'])), I.LANCZOS)
    rows.append((it, c))
W = max(c.width for _, c in rows); H = sum(c.height + 18 for _, c in rows)
M = I.new('RGB', (W, H), 'white'); dr = RC.ImageDraw.Draw(M); y = 0
for it, c in rows:
    dr.rectangle([0, y, W, y+16], fill=(215,228,250)); dr.text((2, y+1), RC.label(it), fill=(0,0,90), font=RC.FONTB); M.paste(c, (0, y+17)); y += c.height + 18
sc = min(1.0, 1020 / max(M.size))
if sc < 1: M = M.resize((int(M.width*sc), int(M.height*sc)), I.LANCZOS)
M.save('/tmp/zoom.jpg', quality=92); print(M.size)
