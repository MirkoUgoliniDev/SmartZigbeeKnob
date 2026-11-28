"""Aggiunge Q3 (AO3401A, protezione contro l'inversione della batteria) sulla scheda gia' sbrogliata:
toglie le piste di BATT_RAW, crea la rete BATT_PROT, riassegna J4.1 e JP1.1, piazza Q3 vicino a J2 nel
posto con meno rame da ritracciare, poi stampa le coppie di piazzole da collegare con route_one.py.
Inoltre allarga il rame sotto il caricatore U2: piazzola GND con collegamento pieno alla zona.
Uso (dalla cartella PCB): aggiungi_q3.py rimuovi   poi   aggiungi_q3.py"""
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

if len(ARGV) > 1 and ARGV[1] == 'rimuovi':
    vittime = [t for t in b.GetTracks() if t.GetNetname() == '/BATT_RAW']
    for v in vittime:
        b.Remove(v)
    b.Save(PCB); print("rimosse", len(vittime), "piste BATT_RAW"); sys.exit(0)

# rete nuova
if b.FindNet('/BATT_PROT') is None:
    ni = pcbnew.NETINFO_ITEM(b, '/BATT_PROT'); b.Add(ni)
prot = b.FindNet('/BATT_PROT').GetNetCode()
for p in b.GetPads():
    r = p.GetParentFootprint().GetReference()
    if (r, p.GetNumber()) in (('J4', '1'), ('JP1', '1')):
        p.SetNetCode(prot); print("riassegnato", r, p.GetNumber(), "-> BATT_PROT")

# U2: piazzola GND con collegamento pieno alla zona (piu' rame = meno temperatura)
for p in b.GetPads():
    if p.GetParentFootprint().GetReference() == 'U2' and p.GetNumber() == '2':
        p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL); print("U2 pad 2: collegamento pieno alla zona")

c = comps['Q3']
want = {pn: n for n, nodes in nets.items() for r, pn in nodes if r == 'Q3'}
others = [f for f in b.GetFootprints() if f.GetReference() != 'Q3']
court = []
for f in others:
    cb, cf = f.GetCourtyard(pcbnew.B_CrtYd), f.GetCourtyard(pcbnew.F_CrtYd)
    if cb.OutlineCount(): court.append(cb.BBox())
    if cf.OutlineCount() and (f.GetReference().startswith('H') or f.HasThroughHolePads()): court.append(cf.BBox())
    if not cb.OutlineCount() and not cf.OutlineCount(): court.append(f.GetBoundingBox(False, False))
copper = [(t.GetBoundingBox(), t.GetNetname()) for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
copper += [(p.GetBoundingBox(), p.GetNetname()) for p in b.GetPads() if p.IsOnLayer(pcbnew.B_Cu) or p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
piste = [(t.GetBoundingBox(), t.GetNetname()) for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t.GetLayer() == pcbnew.B_Cu]

fp = g.load_fp(c['fp']); fp.SetReference('Q3'); fp.SetValue(c['value'])
b.Add(fp)
fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
for p in fp.Pads():
    n = want.get(p.GetNumber(), '')
    p.SetNetCode(b.FindNet(n).GetNetCode() if n else 0)
for fld in fp.GetFields():
    if fld.GetName() == 'LCSC': fld.SetText('C15127')

def prova(x, y, rot):
    fp.SetPosition(pcbnew.VECTOR2I(fm(100 + x), fm(80 + y))); fp.SetOrientationDegrees(rot)
    cy = fp.GetCourtyard(pcbnew.B_CrtYd).BBox()
    for k in ((cy.GetLeft(), cy.GetTop()), (cy.GetRight(), cy.GetTop()), (cy.GetLeft(), cy.GetBottom()), (cy.GetRight(), cy.GetBottom())):
        if math.hypot(mm(k[0]) - 100 - 30, mm(k[1]) - 80 - 30) > 29.0: return None
    if any(cy.Intersects(o) for o in court): return None
    hit = set()
    for p in fp.Pads():
        pb = p.GetBoundingBox(); pb.Inflate(fm(0.25))
        for cb, n in copper:
            if pb.Intersects(cb) and n != p.GetNetname(): return None
        hit |= {n for cb, n in piste if pb.Intersects(cb) and n != p.GetNetname()}
    return hit

x0, y0 = 11.0, 26.5   # fra J2 (9.5, 28.65) e J4 (9, 24)
cands = []
for x, y in sorted(((x0 + i * 0.5, y0 + j * 0.5) for i in range(-10, 21) for j in range(-14, 15)), key=lambda q: math.hypot(q[0] - x0, q[1] - y0)):
    for rot in (0, 90, 180, 270):
        r = prova(x, y, rot)
        if r is not None:
            cands.append((len(r), math.hypot(x - x0, y - y0), x, y, rot, r))
    if cands and cands[0][0] == 0 and len(cands) > 8:
        break
if not cands:
    print("nessuna posizione per Q3"); sys.exit(1)
cands.sort(); n, d, x, y, rot, hit = cands[0]; prova(x, y, rot)
print(f"Q3 a ({x:.1f}, {y:.1f}) rot {rot}; reti da ritracciare sotto le piazzole: {sorted(hit)}")
tolte = [t for t in b.GetTracks() if t.GetNetname() in hit]
for t in tolte: b.Remove(t)
print("piste tolte:", len(tolte))
for p in fp.Pads():
    print(" Q3 pad", p.GetNumber(), p.GetNetname(), round(mm(p.GetPosition().x) - 100, 3), round(mm(p.GetPosition().y) - 80, 3))
for p in b.GetPads():
    r = p.GetParentFootprint().GetReference()
    if p.GetNetname() in ('/BATT_RAW', '/BATT_PROT') and r != 'Q3':
        print(" ", r, p.GetNumber(), p.GetNetname(), round(mm(p.GetPosition().x) - 100, 3), round(mm(p.GetPosition().y) - 80, 3))
b.Save(PCB); print("salvato")
