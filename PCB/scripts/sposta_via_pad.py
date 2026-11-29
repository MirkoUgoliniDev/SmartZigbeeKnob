"""Toglie le via dai pad SMD (via-in-pad senza tappo: lo stagno scende nel foro) e le rimette appena fuori
con un tratto di pista sul lato B (dogbone). Revisione del 2026-11-29: C2, C12, SW6, SW7 (GND), R14 (I2C_SCL),
R24 (LED_DATA). Le via nel pad termico di U1 restano dove sono (volute).
Uso (dalla cartella PCB): scripts/sposta_via_pad.py [prova]   -> con "prova" stampa il piano e non salva."""
import pcbnew, math, sys
PCB = 'SmartZigbeeKnob.kicad_pcb'
PROVA = len(sys.argv) > 1 and sys.argv[1] == 'prova'
mm, fm = pcbnew.ToMM, pcbnew.FromMM
b = pcbnew.LoadBoard(PCB)
P = lambda x, y: pcbnew.VECTOR2I(fm(x), fm(y))          # coordinate assolute della scheda (mm)
VIA_D, DRILL = 0.6, 0.3
GAP_PAD = 0.25      # rame via -> bordo del proprio pad (ponte di solder mask)
CLR = 0.25          # rame via/pista -> rame di altre reti
U4_BOX = (128.09 - 0.5, 108.225 - 0.5, 131.775 + 0.5, 112.0 + 0.5)   # mai via sotto il LIS3DH

# ref, pad, via attuale, posizione nuova fissa (None = cerca), tratti F.Cu da togliere, tratti F.Cu da aggiungere
LAVORI = [
    ('C2',  '2', (122.0, 120.0), None, [], []),
    ('C12', '2', (133.0, 109.0), None, [], []),
    ('SW6', '2', (122.5, 130.5), None, [], []),
    ('SW7', '2', (142.5, 130.5), None, [], []),
    ('R14', '2', (133.4, 107.0), (133.32, 105.90),
     [((132.8, 106.0), (133.0, 106.2)), ((133.0, 106.2), (133.0, 106.4)), ((133.0, 106.4), (133.2, 106.6)),
      ((133.2, 106.6), (133.2, 106.8)), ((133.2, 106.8), (133.4, 107.0))],
     [((132.8, 106.0), (133.32, 105.90))]),
    ('R24', '1', (137.2, 93.0), (137.18, 94.05),
     [((137.4, 93.2), (137.2, 93.0)), ((137.8, 93.2), (137.4, 93.2))],
     [((137.18, 94.05), (137.8, 93.2))]),
]

def pad_di(ref, num):
    f = b.FindFootprintByReference(ref)
    return [p for p in f.Pads() if p.GetNumber() == num and p.IsOnLayer(pcbnew.B_Cu)]

def vicino(a, c, tol=0.02):
    return abs(mm(a.x) - c[0]) < tol and abs(mm(a.y) - c[1]) < tol

def trova_via(xy, net):
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T and t.GetNetCode() == net and vicino(t.GetPosition(), xy): return t

def trova_trk(a, c, net):
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetCode() == net and t.GetLayer() == pcbnew.F_Cu:
            s, e = t.GetStart(), t.GetEnd()
            if (vicino(s, a) and vicino(e, c)) or (vicino(s, c) and vicino(e, a)): return t

def altre_forme(net, esclusi):
    """rame di altre reti (tutti gli strati) + tutte le via e i fori, tranne gli elementi esclusi."""
    out = {pcbnew.F_Cu: [], pcbnew.B_Cu: []}
    for t in b.GetTracks():
        if t in esclusi: continue
        if t.Type() == pcbnew.PCB_VIA_T:
            for l in out: out[l].append((t.GetEffectiveShape(l), t.GetNetCode() == net))
        elif t.GetNetCode() != net:
            out[t.GetLayer()].append((t.GetEffectiveShape(), False))
    for f in b.GetFootprints():
        for p in f.Pads():
            for l in out:
                if p.HasHole():
                    out[l].append((p.GetEffectiveHoleShape(), False))
                if p.IsOnLayer(l) and p.GetNetCode() != net:
                    out[l].append((p.GetEffectiveShape(l), False))
    return out

EDGE = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
for f in b.GetFootprints():
    EDGE += [g for g in f.GraphicalItems() if g.GetLayer() == pcbnew.Edge_Cuts]

def via_ok(x, y, net, pad_shapes, forme):
    c = P(x, y); r = fm(VIA_D / 2)
    if math.hypot(x - 130, y - 110) > 28.3: return False
    if U4_BOX[0] < x < U4_BOX[2] and U4_BOX[1] < y < U4_BOX[3]: return False
    if any(e.GetEffectiveShape().Collide(c, fm(VIA_D / 2 + 0.5)) for e in EDGE): return False
    if any(s.Collide(c, r + fm(GAP_PAD)) for s in pad_shapes): return False
    for l in forme:
        for s, stessa_rete_via in forme[l]:
            # via della stessa rete: basta il distacco tra i fori (0,5 mm tra i bordi del rame)
            if s.Collide(c, r + fm(0.2 if stessa_rete_via else CLR)): return False
    return True

def pista_ok(a, c, w, layer, forme):
    seg = pcbnew.SHAPE_SEGMENT(P(*a), P(*c), fm(w))
    return not any(s.Collide(seg, fm(CLR)) for s, rete in forme[layer] if not rete)

piano = []
for ref, num, vecchia, nuova, togli, aggiungi in LAVORI:
    pads = pad_di(ref, num); pad = min(pads, key=lambda p: (p.GetPosition() - P(*vecchia)).EuclideanNorm())
    net = pad.GetNetCode(); via = trova_via(vecchia, net)
    if via is None: raise SystemExit(f"{ref}: via in {vecchia} non trovata (gia' spostata?)")
    trk_togli = [trova_trk(a, c, net) for a, c in togli]
    if None in trk_togli: raise SystemExit(f"{ref}: tratto F.Cu da togliere non trovato")
    forme = altre_forme(net, [via] + trk_togli)
    pc = (mm(pad.GetPosition().x), mm(pad.GetPosition().y))
    pad_shapes = [p.GetEffectiveShape(pcbnew.B_Cu) for p in pads]
    w_dog = 0.3 if pad.GetNetname() == 'GND' else 0.2
    if nuova is None:   # cerca il punto libero piu' vicino al pad, con dogbone libero
        cand = []
        for i in range(-50, 51):
            for j in range(-50, 51):
                x, y = pc[0] + i * 0.05, pc[1] + j * 0.05
                d = math.hypot(x - pc[0], y - pc[1])
                if d < 0.6 or d > 2.5: continue
                cand.append((d, round(x, 2), round(y, 2)))
        cand.sort()
        nuova = next(((x, y) for d, x, y in cand
                      if via_ok(x, y, net, pad_shapes, forme) and pista_ok(pc, (x, y), w_dog, pcbnew.B_Cu, forme)), None)
        if nuova is None: raise SystemExit(f"{ref}: nessun posto libero per la via")
    else:
        if not via_ok(*nuova, net, pad_shapes, forme): raise SystemExit(f"{ref}: posizione {nuova} non libera")
        if not pista_ok(pc, nuova, w_dog, pcbnew.B_Cu, forme): raise SystemExit(f"{ref}: dogbone B.Cu in collisione")
    for a, c in aggiungi:
        if not pista_ok(a, c, 0.2, pcbnew.F_Cu, forme): raise SystemExit(f"{ref}: pista F.Cu {a}->{c} in collisione")
    piano.append((ref, num, pad, via, trk_togli, nuova, pc, w_dog, aggiungi))
    print(f"{ref}:{num} {pad.GetNetname():10s} via {vecchia} -> {nuova}  (dal centro pad {math.hypot(nuova[0]-pc[0], nuova[1]-pc[1]):.2f} mm)"
          f"  togli {len(trk_togli)} tratti F, aggiungi {len(aggiungi)} tratti F + dogbone B {w_dog}")

if PROVA: raise SystemExit("prova: nulla salvato")

for ref, num, pad, via, trk_togli, nuova, pc, w_dog, aggiungi in piano:
    net = pad.GetNet()
    via.SetPosition(P(*nuova))                     # stessa via (stesso UUID), solo spostata
    for t in trk_togli: b.Remove(t)
    for a, c in aggiungi:
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetLayer(pcbnew.F_Cu); t.SetWidth(fm(0.2)); t.SetNet(net); b.Add(t)
    if not any(t.Type() == pcbnew.PCB_TRACE_T and t.GetLayer() == pcbnew.B_Cu and t.GetNetCode() == net.GetNetCode()
               and t.GetEffectiveShape().Collide(P(*nuova), 0) and t.GetEffectiveShape().Collide(pad.GetPosition(), 0)
               for t in b.GetTracks()):
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(*pc)); t.SetEnd(P(*nuova)); t.SetLayer(pcbnew.B_Cu); t.SetWidth(fm(w_dog)); t.SetNet(net); b.Add(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(PCB); print('salvato')
