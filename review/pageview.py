"""pageview.py PHYS [y0 y1 [x0 x1]]   fractions of the page; saves /tmp/pv.jpg scaled to <=1020"""
import sys
from PIL import Image
a = sys.argv[1:]; p = int(a[0]); f = [float(x) for x in a[1:]] + [0, 1, 0, 1][len(a)-1:]
y0, y1, x0, x1 = (f + [0, 1, 0, 1][len(f):])[:4] if len(f) < 4 else f[:4]
im = Image.open(f'/workspace/schmidt-latin-bible/scans/orig/{p:08d}.jpg').convert('RGB')
c = im.crop((int(x0*im.width), int(y0*im.height), int(x1*im.width), int(y1*im.height)))
s = min(1020 / max(c.size), 2.5); c = c.resize((int(c.width*s), int(c.height*s)), Image.LANCZOS); c.save('/tmp/pv.jpg', quality=92); print(c.size)
