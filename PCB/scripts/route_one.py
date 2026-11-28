"""Router A* minimale per chiudere una singola connessione: route_one.py <net> x0 y0 layer0 x1 y1 [lato_arrivo F/B o -] [larghezza]
Coordinate in mm relative alla scheda (origine 100,80). Usa le forme pcbnew per le collisioni."""
import sys, math, heapq, pcbnew
NET, x0, y0, L0, x1, y1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4], float(sys.argv[5]), float(sys.argv[6])
b = pcbnew.LoadBoard('SmartZigbeeKnob.kicad_pcb'); fm, mm = pcbnew.FromMM, pcbnew.ToMM
net = b.GetNetsByName()[NET]; nc = net.GetNetCode()
LAY = {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu}
W, CLR, VIA_D = (float(sys.argv[8]) if len(sys.argv) > 8 else 0.2), 0.17, 0.6   # argv[8] = larghezza pista opzionale
R_TRK = W / 2 + CLR; R_VIA = VIA_D / 2 + CLR
CX, CY, RB = 30.0, 30.0, 30.0
# ostacoli per strato
obs = {pcbnew.F_Cu: [], pcbnew.B_Cu: []}
for t in b.GetTracks():
    if t.GetNetCode() == nc: continue
    if t.Type() == pcbnew.PCB_VIA_T:
        for l in obs: obs[l].append(t.GetEffectiveShape(l))
    else:
        obs[t.GetLayer()].append(t.GetEffectiveShape())
EDGE = []   # fresature interne (es. foro del LED a montaggio inverso): tenersi a 0,3 mm
for fp in b.GetFootprints():
    for gi in fp.GraphicalItems():
        if gi.GetLayer() == pcbnew.Edge_Cuts: EDGE.append(gi.GetEffectiveShape())
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNetCode() == nc: continue
        for l in obs:
            if p.IsOnLayer(l) or p.HasHole(): obs[l].append(p.GetEffectiveShape(l))
def V(x, y): return pcbnew.VECTOR2I(fm(100 + x), fm(80 + y))
def free(x, y, l, r):
    if math.hypot(x - CX, y - CY) > RB - 0.5 - r: return False
    pt = V(x, y); ri = fm(r)
    if any(e.Collide(pt, fm(r + 0.3)) for e in EDGE): return False
    return all(not s.Collide(pt, ri) for s in obs[l])
G = 0.2
def key(x, y, l): return (round(x / G), round(y / G), l)
GL = sys.argv[7] if len(sys.argv) > 7 and sys.argv[7] in ("F", "B") else None   # lato d'arrivo obbligatorio (pad SMD)
start = key(x0, y0, L0); goals = {key(x1, y1, GL)} if GL else {key(x1, y1, 'F'), key(x1, y1, 'B')}
def h(k): return math.hypot(k[0] * G - x1, k[1] * G - y1)
pq = [(h(start), 0, start, None)]; came = {}; best = {start: 0}; found = None
while pq:
    f, g, k, par = heapq.heappop(pq)
    if k in came: continue
    came[k] = par
    if k in goals: found = k; break
    kx, ky, kl = k; x, y = kx * G, ky * G
    for dx, dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
        nx, ny = x + dx * G, y + dy * G
        nk = (kx + dx, ky + dy, kl); ng = g + math.hypot(dx, dy) * G
        if nk in came or best.get(nk, 1e9) <= ng: continue
        if not free(nx, ny, LAY[kl], R_TRK): continue
        best[nk] = ng; heapq.heappush(pq, (ng + h(nk), ng, nk, k))
    ol = 'F' if kl == 'B' else 'B'; nk = (kx, ky, ol); ng = g + 3.0
    if nk not in came and best.get(nk, 1e9) > ng and free(x, y, LAY['F'], R_VIA) and free(x, y, LAY['B'], R_VIA):
        best[nk] = ng; heapq.heappush(pq, (ng + h(nk), ng, nk, k))
if not found: raise SystemExit("nessun percorso trovato")
path = []; k = found
while k: path.append(k); k = came[k]
path.reverse()
# segmenti + via
def add_trk(a, c, l):
    t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetLayer(LAY[l]); t.SetWidth(fm(W)); t.SetNet(net); b.Add(t)
def add_via(p):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(*p)); v.SetWidth(fm(VIA_D)); v.SetDrill(fm(0.3)); v.SetNet(net); b.Add(v)
pts = [(k[0] * G, k[1] * G, k[2]) for k in path]
pts[0] = (x0, y0, L0); pts[-1] = (x1, y1, pts[-1][2])
i = 0; nseg = 0; nvia = 0
while i < len(pts) - 1:
    if pts[i][2] != pts[i + 1][2]:
        add_via(pts[i][:2]); nvia += 1; i += 1; continue
    j = i + 1
    while j + 1 < len(pts) and pts[j + 1][2] == pts[i][2]:
        dx1, dy1 = pts[j][0] - pts[i][0], pts[j][1] - pts[i][1]
        dx2, dy2 = pts[j + 1][0] - pts[j][0], pts[j + 1][1] - pts[j][1]
        if abs(dx1 * dy2 - dy1 * dx2) > 1e-6: break
        j += 1
    add_trk(pts[i][:2], pts[j][:2], pts[i][2]); nseg += 1; i = j
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save('SmartZigbeeKnob.kicad_pcb')
print(f"percorso: {len(pts)} nodi, {nseg} segmenti, {nvia} via")
