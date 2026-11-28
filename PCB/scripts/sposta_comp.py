"""Sposta un componente gia' sbrogliato: toglie solo il ramo di pista di ciascuna piazzola (fino alla prima
giunzione o a un'altra piazzola), elimina le via GND che finirebbero sotto il nuovo courtyard, controlla
courtyard e rame sotto le piazzole nella nuova posizione, poi stampa le piazzole da ricollegare con route_one.py.
Uso (dalla cartella PCB): sposta_comp.py REF x y rot    [opzione 'prova' = solo verifica, non salva]"""
import pcbnew, sys, math
PCB = 'SmartZigbeeKnob.kicad_pcb'
REF, X, Y, ROT = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
PROVA = len(sys.argv) > 5 and sys.argv[5] == 'prova'
mm, fm = pcbnew.ToMM, pcbnew.FromMM
b = pcbnew.LoadBoard(PCB)
fp = next(f for f in b.GetFootprints() if f.GetReference() == REF)
P = lambda v: (round(mm(v.x), 3), round(mm(v.y), 3))

# 1) rami di pista dalle piazzole del componente
pads_altri = {}
for f in b.GetFootprints():
    if f.GetReference() == REF: continue
    for p in f.Pads(): pads_altri.setdefault(P(p.GetPosition()), []).append(p)
tracks = [t for t in b.GetTracks()]
ends = {}
for t in tracks:
    if t.Type() == pcbnew.PCB_VIA_T:
        ends.setdefault(P(t.GetPosition()), []).append(t)
    else:
        ends.setdefault(P(t.GetStart()), []).append(t); ends.setdefault(P(t.GetEnd()), []).append(t)
da_togliere = set()
for p in fp.Pads():
    frontier = [P(p.GetPosition())]; visti = set()
    while frontier:
        node = frontier.pop()
        if node in visti: continue
        visti.add(node)
        items = [t for t in ends.get(node, []) if t.GetNetCode() == p.GetNetCode()]
        segs = [t for t in items if t.Type() != pcbnew.PCB_VIA_T]
        if node != P(p.GetPosition()) and (node in pads_altri or len(segs) > 2):
            continue  # giunzione o altra piazzola: il resto della rete resta
        for t in items:
            if id(t) in da_togliere: continue
            da_togliere.add(id(t))
            if t.Type() == pcbnew.PCB_VIA_T: continue
            for e in (P(t.GetStart()), P(t.GetEnd())):
                if e != node: frontier.append(e)
vitt = [t for t in tracks if id(t) in da_togliere]
print(REF, 'segmenti/via del ramo da togliere:', len(vitt))

# 2) nuova posizione: controllo courtyard e rame sotto le piazzole
fp.SetPosition(pcbnew.VECTOR2I(fm(100 + X), fm(80 + Y))); fp.SetOrientationDegrees(ROT)
mio = fp.GetCourtyard(pcbnew.B_CrtYd if fp.GetLayer() == pcbnew.B_Cu else pcbnew.F_CrtYd); cy = mio.BBox()
for f in b.GetFootprints():
    if f.GetReference() == REF: continue
    for L in (pcbnew.B_CrtYd, pcbnew.F_CrtYd):
        c = f.GetCourtyard(L)
        if c.OutlineCount() and c.BBox().Intersects(cy) and (L == pcbnew.B_CrtYd or f.HasThroughHolePads() or f.GetReference().startswith('H')):
            inter = pcbnew.SHAPE_POLY_SET(c); inter.BooleanIntersection(mio)   # courtyard a L (U1): serve il poligono vero
            if inter.OutlineCount():
                print('  COLLISIONE courtyard con', f.GetReference()); sys.exit(1)
for k in ((cy.GetLeft(), cy.GetTop()), (cy.GetRight(), cy.GetTop()), (cy.GetLeft(), cy.GetBottom()), (cy.GetRight(), cy.GetBottom())):
    if math.hypot(mm(k[0]) - 130, mm(k[1]) - 110) > 29.0: print('  fuori bordo'); sys.exit(1)
vie_gnd = []
for t in tracks:
    if id(t) in da_togliere: continue
    if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == 'GND' and cy.Contains(t.GetPosition()):
        vie_gnd.append(t); continue
    for p in fp.Pads():
        pb = p.GetBoundingBox(); pb.Inflate(fm(0.2))
        if t.GetNetCode() != p.GetNetCode() and t.GetBoundingBox().Intersects(pb) and (t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() == fp.GetLayer()):
            print('  RAME di', t.GetNetname(), 'sotto la piazzola', p.GetNumber()); sys.exit(1)
for f in b.GetFootprints():
    if f.GetReference() == REF: continue
    for q in f.Pads():
        for p in fp.Pads():
            pb = p.GetBoundingBox(); pb.Inflate(fm(0.2))
            if q.GetNetCode() != p.GetNetCode() and q.GetBoundingBox().Intersects(pb) and (q.HasHole() or q.IsOnLayer(fp.GetLayer())):
                print('  PIAZZOLA', f.GetReference(), q.GetNumber(), 'sotto la piazzola', p.GetNumber()); sys.exit(1)
print('  posizione libera; via GND da togliere sotto il courtyard:', len(vie_gnd))
for p in fp.Pads():
    print('  pad', p.GetNumber(), p.GetNetname(), round(mm(p.GetPosition().x) - 100, 3), round(mm(p.GetPosition().y) - 80, 3), 'lato', 'B' if fp.GetLayer() == pcbnew.B_Cu else 'F')
if PROVA: sys.exit(0)
for t in vitt + vie_gnd: b.Remove(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(PCB); print('salvato')
