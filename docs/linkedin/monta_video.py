"""Monta il video LinkedIn (poi comprimerlo con ffmpeg di imageio-ffmpeg, da ~70 MB a ~4 MB:
  ffmpeg -i video/originale.mp4 -c:v libx264 -preset slow -crf 20 -pix_fmt yuv420p -movflags +faststart -an smart_zigbee_knob_linkedin.mp4)
Monta il video LinkedIn (1280x720, 24 fps, MP4) dai fotogrammi in video/frames_pcb e video/frames_case:
titolo -> giro del PCB -> montaggio del contenitore -> giro del contenitore -> chiusura con il link.
Uso: python monta_video.py   (Python di sistema: ha OpenCV; Pillow dal Python di KiCad non serve)
Fotogrammi: PCB da kicad-cli (vedi README del progetto), contenitore da Case/render_video.py."""
import cv2, glob, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
V = os.path.join(HERE, 'video')
W, H, FPS = 1280, 720, 24
INK, ACCENT = (34, 30, 28), (94, 122, 0)      # BGR
OUT = os.path.join(HERE, 'smart_zigbee_knob_linkedin.mp4')

try:
    from PIL import Image, ImageDraw, ImageFont
    F_BIG = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 64)
    F_MID = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 34)
    F_SML = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 26)
    PIL_OK = True
except Exception:
    PIL_OK = False


def testo(img_bgr, righe, y0, centro=True):
    """scrive righe [(testo, font, colore RGB)] con Pillow (OpenCV non ha font con antialiasing)"""
    im = Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))
    d = ImageDraw.Draw(im)
    y = y0
    for t, f, col in righe:
        w = d.textlength(t, font=f)
        d.text(((W - w) / 2 if centro else 60, y), t, font=f, fill=col)
        y += f.size + 18
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)


def scheda(righe, secondi, sfondo=INK):
    img = np.full((H, W, 3), sfondo, np.uint8)
    img = testo(img, righe, H // 2 - sum(f.size + 18 for _, f, _ in righe) // 2)
    return [img] * int(secondi * FPS)


def didascalia(img, t):
    """fascia scura in basso con una riga di testo"""
    out = img.copy()
    cv2.rectangle(out, (0, H - 64), (W, H), INK, -1)
    return testo(out, [(t, F_SML, (225, 228, 232))], H - 50)


def carica(pattern):
    fr = []
    for p in sorted(glob.glob(pattern)):
        im = cv2.imread(p)
        if im is None: continue
        if im.shape[:2] != (H, W): im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)
        fr.append(im)
    return fr


def ritaglia(fr, margine=0.07):
    """ritaglio comune a tutta la sequenza (riquadro fisso = camera ferma): unione delle aree non bianche"""
    x0, y0, x1, y1 = W, H, 0, 0
    for f in fr:
        m = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) < 247
        ys, xs = np.where(m)
        if len(xs):
            x0, y0, x1, y1 = min(x0, xs.min()), min(y0, ys.min()), max(x1, xs.max()), max(y1, ys.max())
    if x1 <= x0:
        return fr
    mg = int(margine * max(x1 - x0, y1 - y0))
    x0, y0, x1, y1 = max(0, x0 - mg), max(0, y0 - mg), min(W, x1 + mg), min(H, y1 + mg)
    cw, ch = x1 - x0, y1 - y0          # porta il riquadro a 16:9 allargandolo, mai stringendolo
    if cw / ch < W / H:
        cw2 = int(ch * W / H); x0 = max(0, x0 - (cw2 - cw) // 2); x1 = min(W, x0 + cw2)
    else:
        ch2 = int(cw * H / W); y0 = max(0, y0 - (ch2 - ch) // 2); y1 = min(H, y0 + ch2)
    return [cv2.resize(f[y0:y1, x0:x1], (W, H), interpolation=cv2.INTER_AREA) for f in fr]


def dissolvenza(a, b, n=10):
    return [cv2.addWeighted(a, 1 - k / n, b, k / n, 0) for k in range(1, n + 1)]


def tieni(fr, secondi):
    """ripete una sequenza per la durata voluta (ogni fotogramma tenuto k volte)"""
    k = max(1, round(secondi * FPS / len(fr)))
    return [f for f in fr for _ in range(k)]


seq = []
seq += scheda([("Smart Zigbee Knob", F_BIG, (255, 255, 255)),
               ("A battery-powered Zigbee rotary controller", F_MID, (205, 210, 215)),
               ("open source  ·  open hardware", F_MID, (120, 200, 170))], 2.5)

pcb = carica(os.path.join(V, 'frames_pcb', 'pcb_*.png'))
if pcb:
    pcb = [didascalia(f, "Round Ø60 mm PCB · ESP32-C6-MINI-1 · 49 parts assembled by JLCPCB on one side") for f in pcb]
    seq += dissolvenza(seq[-1], pcb[0]) + tieni(pcb, 7.0)

zoom = carica(os.path.join(V, 'frames_pcb_zoom', 'zoom_*.png'))
if zoom:
    zoom = [didascalia(f, "LiPo charger 210 mA · load sharing · reverse-polarity protection · PPK2 header") for f in zoom]
    seq += dissolvenza(seq[-1], zoom[0]) + tieni(zoom, 4.5)

top = carica(os.path.join(V, 'frames_pcb_top', 'top_*.png'))
if top:
    top = [didascalia(f, "Knob side: PEC11R encoder and the light hole of the reverse-mounted RGB LED") for f in top]
    seq += dissolvenza(seq[-1], top[0]) + tieni(top, 3.5)

asm = ritaglia(carica(os.path.join(V, 'frames_case', 'asm_*.png')))
if asm:
    asm = [didascalia(f, "Three printed parts, screws from the bottom only, parametric FreeCAD design") for f in asm]
    seq += dissolvenza(seq[-1], asm[0]) + tieni(asm, 3.0) + [asm[-1]] * FPS

turn = ritaglia(carica(os.path.join(V, 'frames_case', 'turn_*.png')))
if turn:
    turn = [didascalia(f, "Turn, press, triple-click, hold: one knob, no app, no cloud") for f in turn]
    seq += dissolvenza(seq[-1], turn[0]) + tieni(turn, 4.0) + [turn[-1]] * (FPS // 2)

fine = scheda([("github.com/MirkoUgoliniDev/SmartZigbeeKnob", F_MID, (255, 255, 255)),
               ("Firmware MIT  ·  Hardware CERN-OHL-P v2  ·  Docs CC BY 4.0", F_SML, (205, 210, 215)),
               ("KiCad 10  ·  ESP-IDF 6.1  ·  FreeCAD 1.1", F_SML, (120, 200, 170))], 3.5)
seq += dissolvenza(seq[-1], fine[0]) + fine

for codec in ('avc1', 'H264', 'mp4v'):
    vw = cv2.VideoWriter(OUT, cv2.VideoWriter_fourcc(*codec), FPS, (W, H))
    if vw.isOpened():
        break
for f in seq:
    vw.write(f)
vw.release()
print('codec', codec, 'fotogrammi', len(seq), 'durata %.1f s' % (len(seq) / FPS), '->', OUT, os.path.getsize(OUT) // 1024, 'KB')
