"""zoomx.py PREF ID DX0 DX1 [scale] : crop of the item's line (+next) from DX0..DX1 px relative to the highlighted word's x"""
import sys, json
sys.path.insert(0, '/workspace/schmidt-latin-bible/scripts')
import review_crops as RC
from PIL import Image
pref, i, dx0, dx1 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); s = float(sys.argv[5]) if len(sys.argv) > 5 else 2.5
up = float(sys.argv[6]) if len(sys.argv) > 6 else 0.3; dn = float(sys.argv[7]) if len(sys.argv) > 7 else 1.3
d = json.load(open(f'/workspace/schmidt-latin-bible/review/m/{pref}_index.json')); it = {x['id']: x for x in d['items']}[i]
ws = RC.load_tsv(it['phys']); sc, k, ks, wsc = RC.locate(ws, it); w = ws[k]
same = [x for x in ws if x['b'] in ks]; lh = max(x['h'] for x in same); top = min(x['y'] for x in same); bot = max(x['y']+x['h'] for x in same)
im = Image.open(RC.SC / f"{it['phys']:08d}.jpg").convert('RGB')
box = (max(0, w['x']+dx0), int(max(0, top-lh*up)), min(im.width, w['x']+dx1), int(min(im.height, bot+lh*dn)))
c = im.crop(box); c = c.resize((int(c.width*s), int(c.height*s)), Image.LANCZOS)
f = min(1.0, 1020/max(c.size)); c = c.resize((int(c.width*f), int(c.height*f)), Image.LANCZOS) if f < 1 else c
c.save('/tmp/zx.jpg', quality=92); print(c.size)
