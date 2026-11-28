"""Immagine composita per LinkedIn (1600x900): contenitore montato a sinistra, PCB lato componenti e vista
esplosa a destra, fascia con titolo in basso. Usa i render di Case/render e PCB/render.
Uso: "C:/Program Files/KiCad/10.0/bin/python.exe" componi_immagine.py   (il Python di KiCad ha Pillow)"""
from PIL import Image, ImageDraw, ImageFont, ImageChops
import os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(HERE, 'smart_zigbee_knob_linkedin.png')
W, H, GAP, BAND = 1600, 900, 14, 110
BG, INK, ACCENT = (255, 255, 255), (28, 30, 34), (0, 122, 94)


def carica(path, bianco=True):
    im = Image.open(path).convert('RGB')
    if bianco:  # ritaglia il bianco attorno al soggetto
        bg = Image.new('RGB', im.size, (255, 255, 255))
        bb = ImageChops.difference(im, bg).convert('L').point(lambda v: 255 if v > 8 else 0).getbbox()
        if bb:
            m = int(0.04 * max(bb[2] - bb[0], bb[3] - bb[1]))
            im = im.crop((max(0, bb[0] - m), max(0, bb[1] - m), min(im.width, bb[2] + m), min(im.height, bb[3] + m)))
    return im


def adatta(im, w, h, sfondo=(255, 255, 255)):
    """ridimensiona per stare tutto dentro w x h, centrato su uno sfondo"""
    k = min(w / im.width, h / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    tile = Image.new('RGB', (w, h), sfondo)
    tile.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return tile


canvas = Image.new('RGB', (W, H), BG)
area_h = H - BAND
lw = int(W * 0.5) - GAP          # colonna sinistra
rw = W - lw - 3 * GAP            # colonna destra
rh = (area_h - 3 * GAP) // 2

sx = carica(os.path.join(ROOT, 'Case', 'render', 'case_montato.png'))
canvas.paste(adatta(sx, lw, area_h - 2 * GAP), (GAP, GAP))
pcb = carica(os.path.join(ROOT, 'PCB', 'render', 'pcb_3d_sotto.png'), bianco=False)
canvas.paste(adatta(pcb, rw, rh, (0, 0, 0)), (lw + 2 * GAP, GAP))
esp = carica(os.path.join(ROOT, 'Case', 'render', 'case_esploso.png'))
canvas.paste(adatta(esp, rw, rh), (lw + 2 * GAP, 2 * GAP + rh))

d = ImageDraw.Draw(canvas)
d.rectangle((0, area_h, W, H), fill=INK)
try:
    f1 = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 44)
    f2 = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 26)
except OSError:
    f1 = f2 = ImageFont.load_default()
d.text((GAP * 2, area_h + 18), 'Smart Zigbee Knob', font=f1, fill=(255, 255, 255))
d.text((GAP * 2, area_h + 70), 'Battery-powered Zigbee rotary controller  ·  ESP32-C6  ·  open source + open hardware',
       font=f2, fill=(205, 210, 215))
badge = 'MIT  ·  CERN-OHL-P v2'
tw = d.textlength(badge, font=f2)
d.rectangle((W - GAP * 2 - tw - 28, area_h + 36, W - GAP * 2, area_h + 76), fill=ACCENT)
d.text((W - GAP * 2 - tw - 14, area_h + 40), badge, font=f2, fill=(255, 255, 255))
canvas.save(OUT, optimize=True)
print('scritto', OUT, canvas.size)
