"""Aggiunge due fori non metallizzati Ø2,5 mm (H5, H6) simmetrici rispetto al LED, per fissare al PCB
il supporto stampato in 3D della guida ottica. Cerca la coppia di posizioni piu' vicina al LED che
non tocca rame (piste, via, piazzole) con 0,5 mm di margine e sta a >= 1,5 mm dal bordo.
Uso: "C:/Program Files/KiCad/10.0/bin/python.exe" scripts/aggiungi_fori_led.py  (dalla cartella PCB)"""
import pcbnew, sys, math, pathlib, importlib.util
HERE = pathlib.Path(__file__).resolve().parent.parent
sys.argv = ['genera_pcb.py', 'none']
spec = importlib.util.spec_from_file_location('g', HERE / 'genera_pcb.py')
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
PCB = str(HERE / 'SmartZigbeeKnob.kicad_pcb')
mm, fm = pcbnew.ToMM, pcbnew.FromMM
FP = "MountingHole:MountingHole_2.5mm"
R_HOLE, GAP, EDGE = 1.25, 0.5, 1.5          # mm
LED_X, LED_Y = g.PLACE['LED1'][:2]

b = pcbnew.LoadBoard(PCB)
if any(f.GetReference() in ('H5', 'H6') for f in b.GetFootprints()):
    print("H5/H6 gia' presenti"); sys.exit(0)

# ostacoli: bbox (mm scheda) di piste, via e piazzole
obst = []
for t in b.GetTracks():
    bb = t.GetBoundingBox()
    obst.append((mm(bb.GetLeft()) - 100, mm(bb.GetTop()) - 80, mm(bb.GetRight()) - 100, mm(bb.GetBottom()) - 80))
for p in b.GetPads():
    bb = p.GetBoundingBox()
    obst.append((mm(bb.GetLeft()) - 100, mm(bb.GetTop()) - 80, mm(bb.GetRight()) - 100, mm(bb.GetBottom()) - 80))

def free(x, y):
    r = R_HOLE + GAP
    if math.hypot(x - g.CX, y - g.CY) > g.D_BOARD / 2 - R_HOLE - EDGE:
        return False
    for x0, y0, x1, y1 in obst:
        # distanza cerchio-rettangolo
        dx = max(x0 - x, 0, x - x1); dy = max(y0 - y, 0, y - y1)
        if math.hypot(dx, dy) < r:
            return False
    return True

best = None
for d in [5.0 + 0.25 * i for i in range(0, 25)]:          # semidistanza 5 .. 11 mm
    for yh in sorted([LED_Y + 0.25 * j for j in range(-3, 13)], key=lambda v: abs(v - LED_Y)):
        if free(LED_X - d, yh) and free(LED_X + d, yh):
            best = (d, yh); break
    if best:
        break
if not best:
    print("nessuna coppia di posizioni libera"); sys.exit(1)
d, yh = best
print(f"fori a x = {LED_X - d:.2f} e {LED_X + d:.2f}, y = {yh:.2f} (interasse {2 * d:.1f} mm)")
for ref, x in (("H5", LED_X - d), ("H6", LED_X + d)):
    h = g.load_fp(FP)
    h.SetReference(ref); h.SetValue("guida ottica")
    b.Add(h)
    h.SetPosition(pcbnew.VECTOR2I(fm(100 + x), fm(80 + yh)))
    h.Reference().SetVisible(False)
f = pcbnew.ZONE_FILLER(b); f.Fill(b.Zones())
b.Save(PCB); print("salvato")
