"""Ritaglia i render del contenitore (render/case_*.png) al contenuto, con margine del 6 %, e li porta
tutti a 1200x900 su fondo bianco. Da lanciare dopo render_viste.py con il Python di KiCad (ha Pillow):
"C:/Program Files/KiCad/10.0/bin/python.exe" ritaglia_render.py"""
from PIL import Image, ImageChops
import glob, os
HERE = os.path.dirname(os.path.abspath(__file__))
for p in sorted(glob.glob(os.path.join(HERE, 'render', 'case_*.png'))):
    im = Image.open(p).convert('RGB')
    bg = Image.new('RGB', im.size, (255, 255, 255))
    bbox = ImageChops.difference(im, bg).convert('L').point(lambda v: 255 if v > 8 else 0).getbbox()
    if not bbox:
        print('vuoto', p); continue
    m = int(0.06 * max(bbox[2] - bbox[0], bbox[3] - bbox[1]))
    box = (max(0, bbox[0] - m), max(0, bbox[1] - m), min(im.width, bbox[2] + m), min(im.height, bbox[3] + m))
    out = im.crop(box)
    w, h = out.size
    tw, th = (w, int(w * 0.75)) if h < w * 0.75 else (int(h / 0.75), h)
    canvas = Image.new('RGB', (tw, th), (255, 255, 255)); canvas.paste(out, ((tw - w) // 2, (th - h) // 2))
    canvas.resize((1200, 900), Image.LANCZOS).save(p, optimize=True)
    print(os.path.basename(p), box)
