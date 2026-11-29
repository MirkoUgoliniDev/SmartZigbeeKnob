"""CPL per JLCPCB da bom/pos_kicad.csv, con le correzioni che servono perche' JLCPCB metta i componenti
come li abbiamo disegnati. Verificato il 2026-11-29 nel visore "Component Placements" di JLCPCB: la CPL con le
rotazioni di KiCad cosi' come sono metteva U2, U3, U5 a 90 gradi e U4, LED1, Q3, J1, J2 a 180 gradi.

Tre correzioni:
1. Lato B: JLCPCB specchia i componenti sull'altro asse rispetto a KiCad -> rotazione = 180 - rotazione KiCad.
2. Impronta della libreria JLCPCB/EasyEDA ruotata rispetto a quella KiCad (OFFSET_ROT, gradi antiorari).
3. Origine dell'impronta JLCPCB diversa da quella KiCad (OFFSET_POS, mm nel riferimento dell'impronta KiCad):
   il punto della CPL e' l'origine dell'impronta JLCPCB, quindi va spostato.

Se si aggiunge un componente polarizzato con un'impronta nuova: confrontare l'impronta KiCad con quella LCSC
(easyeda2kicad) e ricontrollare il pin 1 nel visore JLCPCB prima di ordinare.
Uso (dalla cartella PCB, dopo kicad-cli pcb export pos e scripts/bom_jlcpcb.py): python scripts/cpl_jlcpcb.py"""
import csv, pcbnew

POS, BOM, CPL, PCB = 'bom/pos_kicad.csv', 'bom/SmartZigbeeKnob_BOM_JLCPCB.csv', 'bom/SmartZigbeeKnob_CPL_JLCPCB.csv', 'SmartZigbeeKnob.kicad_pcb'

# impronta KiCad -> gradi da aggiungere (libreria JLCPCB ruotata rispetto a KiCad)
OFFSET_ROT = {
    'SOT-23': 180,      # Q1, Q2, Q3  (C15127)
    'SOT-23-5': 270,    # U2 (C424093), U3 (C841192)
    'SOT-23-6': 270,    # U5 (C7519)
}
# impronta KiCad -> (dx, dy) in mm, nel riferimento dell'impronta KiCad, dell'origine dell'impronta JLCPCB
OFFSET_POS = {
    # C3020560: origine JLCPCB 1,30 mm verso i pad SMD (fori di centraggio a y=-1,33 invece di -2,605)
    'USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal': (0.0, -1.30),
}

mm = pcbnew.ToMM
board = pcbnew.LoadBoard(PCB)

def sposta(ref, d):
    """Spostamento sulla scheda (mm) di un vettore dato nel riferimento dell'impronta: lo ricava da due pad,
    cosi' vale per qualsiasi rotazione e lato senza rifare a mano i conti dello specchiamento."""
    f = board.FindFootprintByReference(ref); c = f.GetPosition()
    if f.IsFlipped(): d = (d[0], -d[1])       # sul lato B KiCad tiene i pad con la Y locale specchiata
    pts = []
    for p in f.Pads():
        l = p.GetFPRelativePosition(); g = p.GetPosition()
        pts.append(((mm(l.x), mm(l.y)), (mm(g.x - c.x), mm(g.y - c.y))))
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            (a, A), (b, B) = pts[i], pts[j]
            det = a[0] * b[1] - a[1] * b[0]
            if abs(det) < 1e-6: continue
            # matrice M (2x2) con M*a = A e M*b = B
            m00 = (A[0] * b[1] - B[0] * a[1]) / det; m01 = (B[0] * a[0] - A[0] * b[0]) / det
            m10 = (A[1] * b[1] - B[1] * a[1]) / det; m11 = (B[1] * a[0] - A[1] * b[0]) / det
            return m00 * d[0] + m01 * d[1], m10 * d[0] + m11 * d[1]
    raise SystemExit(f"{ref}: pad allineati, impossibile ricavare l'orientamento")

da_montare = set()
for r in csv.DictReader(open(BOM, encoding='utf-8-sig')):
    da_montare |= {d.strip() for d in r['Designator'].split(',')}

righe = []
for r in csv.DictReader(open(POS, encoding='utf-8-sig')):
    ref, fp = r['Ref'], r['Package']
    if ref not in da_montare: continue
    x, y, rot, sotto = float(r['PosX']), float(r['PosY']), float(r['Rot']), r['Side'] == 'bottom'
    nota = []
    if fp in OFFSET_POS:
        dx, dy = sposta(ref, OFFSET_POS[fp])
        x += dx; y -= dy                      # nella CPL la Y e' positiva verso l'alto
        nota.append(f"spostato {dx:+.2f},{-dy:+.2f}")
    nuova = (180 - rot if sotto else rot) + OFFSET_ROT.get(fp, 0)
    nuova %= 360
    if fp in OFFSET_ROT: nota.append(f"libreria {OFFSET_ROT[fp]:+d}")
    righe.append((ref, x, y, 'B' if sotto else 'T', nuova))
    if nota or (fp not in OFFSET_ROT and nuova != rot % 360 and not ref[0] in 'RC'):
        print(f"{ref:5s} {fp[:34]:34s} KiCad {rot % 360:5.0f} -> JLCPCB {nuova:5.0f}  {' '.join(nota)}")

mancanti = da_montare - {r[0] for r in righe}
if mancanti: raise SystemExit(f"designatori della BOM senza posizione: {sorted(mancanti)}")
with open(CPL, 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
    for ref, x, y, lato, rot in righe:
        w.writerow([ref, f"{x:.4f}mm", f"{y:.4f}mm", lato, f"{rot:.6f}"])
print(f"{len(righe)} righe nella CPL ({sum(1 for r in righe if r[3] == 'B')} lato B, {sum(1 for r in righe if r[3] == 'T')} lato T)")
