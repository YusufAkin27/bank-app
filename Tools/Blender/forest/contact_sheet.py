"""Debug helper: python3 contact_sheet.py out.png cell name[:suffix] ..."""
import sys, os
from PIL import Image, ImageDraw
from tex_core import TEX
out, cell, names = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
n = len(names); c = min(4, n); r = -(-n // c)
o = Image.new("RGB", (c * cell, r * cell), (90, 0, 90)); d = ImageDraw.Draw(o)
for i, a in enumerate(names):
    im = Image.open(os.path.join(TEX, a + ".png"))
    im.thumbnail((cell, cell)); p = (i % c * cell, i // c * cell)
    o.paste(im.convert("RGB"), p, im.split()[3] if im.mode == "RGBA" else None); d.text((p[0] + 4, p[1] + 4), a, fill=(255, 255, 0))
o.save(out)
