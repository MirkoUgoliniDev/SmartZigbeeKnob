"""Sposta le sigle (riferimenti) e i testi di serigrafia che si sovrappongono ad altra serigrafia,
a piazzole o al bordo. Ogni testo in conflitto viene provato in posizioni crescenti attorno
all'impronta e messo nella prima libera.
Uso: "C:/Program Files/KiCad/10.0/bin/python.exe" scripts/sistema_serigrafia.py  (dalla cartella PCB)"""
import pcbnew, math, pathlib
HERE = pathlib.Path(__file__).resolve().parent.parent
PCB = str(HERE / 'SmartZigbeeKnob.kicad_pcb')
mm, fm = pcbnew.ToMM, pcbnew.FromMM
SILK = {pcbnew.F_SilkS: pcbnew.F_Cu, pcbnew.B_SilkS: pcbnew.B_Cu}
GAP = fm(0.05)          # margine fra testi / contorni serigrafia
GAP_PAD = fm(0.1)       # margine testo -> piazzola (regola silk-copper)
CX, CY, RB = 30.0, 30.0, 30.0   # scheda rotonda (mm)

b = pcbnew.LoadBoard(PCB)
fps = list(b.GetFootprints())

def grow(bb, g):
    r = pcbnew.BOX2I(bb.GetOrigin(), bb.GetSize()); r.Inflate(g); return r

def pad_boxes(layer):
    cu = SILK[layer]
    return [grow(p.GetBoundingBox(), GAP_PAD) for p in b.GetPads() if p.IsOnLayer(cu) or p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]

def silk_boxes(layer, skip=None):
    out = []
    for fp in fps:
        for it in list(fp.GraphicalItems().iterator()):
            if it.GetLayer() == layer:
                out.append(grow(it.GetBoundingBox(), GAP))
        for t in (fp.Reference(), fp.Value()):
            if t is not skip and t.IsVisible() and t.GetLayer() == layer:
                out.append(grow(t.GetBoundingBox(), GAP))
    for d in b.GetDrawings():
        if d is not skip and d.GetLayer() == layer:
            out.append(grow(d.GetBoundingBox(), GAP))
    return out

def free(bb, boxes):
    if any(bb.Intersects(o) for o in boxes):
        return False
    # dentro la scheda, lontano dal bordo e dal foro del LED
    for x, y in ((bb.GetLeft(), bb.GetTop()), (bb.GetRight(), bb.GetTop()), (bb.GetLeft(), bb.GetBottom()), (bb.GetRight(), bb.GetBottom())):
        if math.hypot(mm(x) - 100 - CX, mm(y) - 80 - CY) > RB - 0.6:
            return False
    return True

def candidates(fp):
    """Posizioni assolute (mm) attorno all'impronta: sopra/sotto/sinistra/destra, poi diagonali, a distanza crescente."""
    bb = fp.GetBoundingBox(False, False)   # senza testi
    cx, cy = mm(bb.GetCenter().x), mm(bb.GetCenter().y)
    hw, hh = mm(bb.GetWidth()) / 2, mm(bb.GetHeight()) / 2
    for d in (0.6, 0.9, 1.2, 1.6, 2.0, 2.5, 3.0):
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0), (-1, -1), (1, -1), (-1, 1), (1, 1)):
            yield cx + dx * (hw + d), cy + dy * (hh + d)
    pts = [(cx + i * 0.5, cy + j * 0.5) for i in range(-10, 11) for j in range(-10, 11)]
    for x, y in sorted(pts, key=lambda q: math.hypot(q[0] - cx, q[1] - cy)):
        yield x, y

# posizione standard: centrata sopra il corpo dell'impronta (come l'impronta di libreria)
for fp in fps:
    ref = fp.Reference()
    if ref.IsVisible() and ref.GetLayer() in SILK:
        bb = fp.GetBoundingBox(False, False)
        ref.SetTextAngleDegrees(0)
        ref.SetPosition(pcbnew.VECTOR2I(bb.GetCenter().x, bb.GetTop() - fm(0.75)))

moved = []
for fp in fps:
    ref = fp.Reference()
    if not ref.IsVisible() or ref.GetLayer() not in SILK:
        continue
    layer = ref.GetLayer()
    obst = silk_boxes(layer, skip=ref) + pad_boxes(layer)
    if free(grow(ref.GetBoundingBox(), 0), obst):
        continue
    orig = ref.GetPosition()
    ok = False
    for rot in (0, 90):
        ref.SetTextAngleDegrees(rot)
        for x, y in candidates(fp):
            ref.SetPosition(pcbnew.VECTOR2I(fm(x), fm(y)))
            if free(ref.GetBoundingBox(), obst):
                ok = True; break
        if ok:
            break
    if ok:
        moved.append(f"{fp.GetReference()} -> ({x-100:.1f}, {y-80:.1f}) rot {rot}")
    else:
        ref.SetPosition(orig); ref.SetTextAngleDegrees(0)
        moved.append(f"{fp.GetReference()}: NESSUNA posizione libera")

for d in b.GetDrawings():
    if d.Type() == pcbnew.PCB_TEXT_T and d.GetText().startswith("Smart Zigbee Knob"):
        d.SetLayer(pcbnew.F_SilkS); d.SetMirrored(False); d.SetPosition(pcbnew.VECTOR2I(fm(100 + CX), fm(80 + 51.5)))

# testi liberi (titolo, 'LiPo', 'PPK2'...): provali spostati di poco verso il centro scheda
for d in list(b.GetDrawings()):
    if d.Type() != pcbnew.PCB_TEXT_T or d.GetLayer() not in SILK:
        continue
    layer = d.GetLayer()
    obst = silk_boxes(layer, skip=d) + pad_boxes(layer)
    if free(d.GetBoundingBox(), obst):
        continue
    orig = d.GetPosition(); ox, oy = mm(orig.x), mm(orig.y)
    ok = False
    for r in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0):
        for a in range(0, 360, 30):
            x, y = ox + r * math.cos(math.radians(a)), oy + r * math.sin(math.radians(a))
            d.SetPosition(pcbnew.VECTOR2I(fm(x), fm(y)))
            if free(d.GetBoundingBox(), obst):
                ok = True; break
        if ok:
            break
    if ok:
        moved.append(f"testo '{d.GetText()}' -> ({x-100:.1f}, {y-80:.1f})")
    else:
        d.SetPosition(orig); moved.append(f"testo '{d.GetText()}': NESSUNA posizione libera")

print("\n".join(moved) if moved else "nessun conflitto")
b.Save(PCB); print("salvato")
