"""Sostituisce TP1/TP2 con J3 (JST-SH 3 poli, UART di analisi) sulla scheda gia' sbrogliata, senza
rifare il piazzamento: cerca attorno a PLACE["J3"] la prima posizione in cui l'ingombro non tocca
altre impronte e le piazzole non cadono su rame di altre reti. Le piste UART vengono tolte e vanno
ritracciate con route_one.py (il programma stampa i comandi).
Uso (dalla cartella PCB): aggiungi_j3.py rimuovi   poi   aggiungi_j3.py"""
import pcbnew, sys, math, pathlib, importlib.util
HERE = pathlib.Path(__file__).resolve().parent.parent
ARGV = sys.argv[:]
sys.argv = ['genera_pcb.py', 'none']
spec = importlib.util.spec_from_file_location('g', HERE / 'genera_pcb.py')
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
PCB = str(HERE / 'SmartZigbeeKnob.kicad_pcb')
mm, fm = pcbnew.ToMM, pcbnew.FromMM
b = pcbnew.LoadBoard(PCB)
comps, nets = g.read_netlist()
c = comps['J3']
want = {p: n for n, nodes in nets.items() for r, p in nodes if r == 'J3'}

# 1) via TP1/TP2 e tutte le piste UART (passo separato: dopo le rimozioni i proxy SWIG non sono affidabili)
if len(ARGV) > 1 and ARGV[1] == 'rimuovi':
    vittime = [f for f in b.GetFootprints() if f.GetReference() in ('TP1', 'TP2')] +               [t for t in b.GetTracks() if t.GetNetname() in ('/UART_TX', '/UART_RX')]
    for v in vittime:
        b.Remove(v)
    b.Save(PCB); print("rimossi", len(vittime), "elementi"); sys.exit(0)

# 2) ostacoli
others = [f for f in b.GetFootprints() if f.GetReference() != 'J3']
court = []
for f in others:
    cb, cf = f.GetCourtyard(pcbnew.B_CrtYd), f.GetCourtyard(pcbnew.F_CrtYd)
    if cb.OutlineCount():
        court.append(cb.BBox())
    if cf.OutlineCount() and (f.GetReference().startswith('H') or f.HasThroughHolePads()):
        court.append(cf.BBox())     # fori e THT occupano anche il lato B
    if not cb.OutlineCount() and not cf.OutlineCount():
        court.append(f.GetBoundingBox(False, False))
# rame fisso (piazzole e via): vietato. Piste: ammesse, ma la rete va poi ritracciata (conteggiate).
copper = [(t.GetBoundingBox(), t.GetNetname()) for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
copper += [(p.GetBoundingBox(), p.GetNetname()) for p in b.GetPads() if p.IsOnLayer(pcbnew.B_Cu) or p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
piste = [(t.GetBoundingBox(), t.GetNetname()) for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t.GetLayer() == pcbnew.B_Cu]

fp = g.load_fp(c['fp']); fp.SetReference('J3'); fp.SetValue(c['value'])
b.Add(fp)                     # prima sulla scheda, poi Flip/reti: altrimenti pcbnew va in crash
fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
for p in fp.Pads():
    n = want.get(p.GetNumber(), '')
    p.SetNetCode(b.FindNet(n).GetNetCode() if n else 0)

x0, y0 = g.PLACE['J3'][:2]
def ok_at(x, y, rot):
    fp.SetPosition(pcbnew.VECTOR2I(fm(100 + x), fm(80 + y)))
    fp.SetOrientationDegrees(rot)
    cy = fp.GetCourtyard(pcbnew.B_CrtYd).BBox()
    for k in ((cy.GetLeft(), cy.GetTop()), (cy.GetRight(), cy.GetTop()), (cy.GetLeft(), cy.GetBottom()), (cy.GetRight(), cy.GetBottom())):
        if math.hypot(mm(k[0]) - 100 - 30, mm(k[1]) - 80 - 30) > 29.2:
            return False
    if any(cy.Intersects(o) for o in court):
        return False
    hit = set()
    for p in fp.Pads():
        pb = p.GetBoundingBox(); pb.Inflate(fm(0.25))
        for cb, n in copper:
            if pb.Intersects(cb) and n != p.GetNetname():
                return False
        hit |= {n for cb, n in piste if pb.Intersects(cb) and n != p.GetNetname()}
    return hit if hit else True

best = None; cands = []
pts = sorted(((x0 + i * 0.5, y0 + j * 0.5) for i in range(-16, 17) for j in range(-16, 17)), key=lambda q: math.hypot(q[0] - x0, q[1] - y0))
for x, y in pts:
    for rot in (0, 90, 180, 270):
        r = ok_at(x, y, rot)
        if r is True:
            best = (x, y, rot, set()); break
        if r:
            cands.append((len(r), math.hypot(x - x0, y - y0), x, y, rot, r))
    if best:
        break
if not best and cands:
    cands.sort(); n, d, x, y, rot, r = cands[0]; best = (x, y, rot, r)
    print("piste di altre reti sotto le piazzole, da ritracciare:", sorted(r))
if not best:
    print("nessuna posizione libera per J3: motivi nelle 6 posizioni piu' vicine")
    for x, y in pts[:6]:
        for rot in (0, 90, 180, 270):
            fp.SetPosition(pcbnew.VECTOR2I(fm(100 + x), fm(80 + y))); fp.SetOrientationDegrees(rot)
            cy = fp.GetCourtyard(pcbnew.B_CrtYd).BBox()
            hit = [f.GetReference() for f, o in zip(others, court) if cy.Intersects(o)]
            nets_hit = set()
            for p in fp.Pads():
                pb = p.GetBoundingBox(); pb.Inflate(fm(0.25))
                nets_hit |= {n for cb, n in copper if pb.Intersects(cb) and n != p.GetNetname()}
            print(f"  ({x:.1f},{y:.1f}) rot {rot}: impronte {hit} reti {sorted(nets_hit)}")
    sys.exit(1)
x, y, rot, attraversate = best; ok_at(x, y, rot)
print(f"J3 a ({x:.1f}, {y:.1f}) rot {rot}")
for p in fp.Pads():
    print(" pad", p.GetNumber(), p.GetNetname(), round(mm(p.GetPosition().x) - 100, 3), round(mm(p.GetPosition().y) - 80, 3))
for p in b.GetPads():
    if p.GetNetname() in ('/UART_TX', '/UART_RX') and p.GetParentFootprint().GetReference() == 'U1':
        print(" U1 pad", p.GetNumber(), p.GetNetname(), round(mm(p.GetPosition().x) - 100, 3), round(mm(p.GetPosition().y) - 80, 3))
# togli le piste delle reti attraversate (verranno ritracciate con route_one.py)
tolte = [t for t in b.GetTracks() if t.GetNetname() in attraversate]
for t in tolte:
    b.Remove(t)
print("piste tolte:", len(tolte), "reti:", sorted(attraversate))
b.Save(PCB); print("salvato")
