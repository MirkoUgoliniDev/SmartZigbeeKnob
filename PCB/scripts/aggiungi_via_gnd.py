"""Via GND aggiunte dopo la revisione del layout: 9 via nel pad termico di U1 (riferimento RF del modulo),
cucitura della fascia x > 47 lasciata vuota da stitch() (che escludeva tutto il bounding box di U1)
e qualche via nelle isole del piano B.Cu. Ogni via e' controllata contro rame di altre reti, fori,
aree di rispetto e bordo. Uso (dalla cartella PCB): aggiungi_via_gnd.py"""
import pcbnew, math, sys
PCB = 'SmartZigbeeKnob.kicad_pcb'
mm, fm = pcbnew.ToMM, pcbnew.FromMM
b = pcbnew.LoadBoard(PCB)
gnd = b.GetNetsByName()['GND']
V = lambda x, y: pcbnew.VECTOR2I(fm(100 + x), fm(80 + y))
VIA_D, DRILL, CLEAR = 0.6, 0.3, 0.3

shapes = []   # rame non GND e tutte le via
for t in b.GetTracks():
    if t.GetNetCode() != gnd.GetNetCode() or t.Type() == pcbnew.PCB_VIA_T:
        shapes.append(t.GetEffectiveShape(pcbnew.F_Cu) if t.Type() == pcbnew.PCB_VIA_T else t.GetEffectiveShape())
for fp in b.GetFootprints():
    for pad in fp.Pads():
        if pad.GetNetCode() != gnd.GetNetCode() or pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
                if pad.IsOnLayer(layer) or pad.HasHole():
                    shapes.append(pad.GetEffectiveShape(layer))
        elif pad.HasHole():
            shapes.append(pad.GetEffectiveHoleShape())
keep = [z for z in b.Zones() if z.GetIsRuleArea()]
holes = [(mm(p.GetPosition().x) - 100, mm(p.GetPosition().y) - 80) for fp in b.GetFootprints() for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH]

def libera(x, y, clear=CLEAR):
    p = V(x, y); r = fm(VIA_D / 2 + clear)
    if any(s.Collide(p, r) for s in shapes): return False
    if any(z.Outline().Contains(p) for z in keep): return False
    if any(math.hypot(x - hx, y - hy) < 3.3 for hx, hy in holes): return False
    return math.hypot(x - 30, y - 30) < 28.3

def via(x, y):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(fm(VIA_D)); v.SetDrill(fm(DRILL)); v.SetNet(gnd)
    b.Add(v); shapes.append(v.GetEffectiveShape(pcbnew.F_Cu)); return v

# 1) pad termico U1: una via al centro di ogni sotto-piazzola (via-in-pad, come sui DevKit Espressif)
n = 0
for fp in b.GetFootprints():
    if fp.GetReference() == 'U1':
        for p in fp.Pads():
            if p.GetNumber() == '49':
                px, py = mm(p.GetPosition().x) - 100, mm(p.GetPosition().y) - 80
                for dx, dy in ((0, 0), (0.3, 0), (-0.3, 0), (0, 0.3), (0, -0.3), (0.3, 0.3), (-0.3, -0.3), (0.3, -0.3), (-0.3, 0.3)):
                    if libera(px + dx, py + dy, 0.2):
                        via(px + dx, py + dy); n += 1; break
                else:
                    print("  sotto-piazzola", round(px, 2), round(py, 2), "occupata da piste F.Cu")
print('via nel pad termico U1:', n)

# 2) cucitura lato antenna (fuori dal corpo del modulo 47.8-59 x 23.4-36.6) e isole B.Cu
cand = []  # cucitura gia' fatta al primo passaggio (24 via); lista svuotata per non duplicare
ok, no = [], []
for x, y in cand:
    found = None
    for dx in (0, 0.5, -0.5, 1.0, -1.0, 1.5, -1.5):
        for dy in (0, 0.5, -0.5, 1.0, -1.0):
            if libera(x + dx, y + dy):
                found = (x + dx, y + dy); break
        if found: break
    if found: via(*found); ok.append(found)
    else: no.append((x, y))
print('via di cucitura aggiunte:', len(ok), ok)
print('posizioni senza spazio:', no)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(PCB); print('salvato')
