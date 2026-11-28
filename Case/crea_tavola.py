# -*- coding: utf-8 -*-
# Crea/ricrea le tavole TechDraw del contenitore dentro Contenitore.FCStd (A3, una pagina per pezzo):
#   TavolaFondo, TavolaCoperchio, TavolaPomello
# Griglia 2 x 2, proiezione europea (ISO E): frontale (lato USB-C, ore 6) in alto a sinistra, vista da
# sinistra alla sua destra, vista dall'alto sotto la frontale, isometria in basso a destra.
# Le quote sono agganciate alla geometria (quindi ai parametri) e riportano l'alias del foglio tra [ ].
# Va lanciato DOPO genera_contenitore.py (che ricrea il file da zero e cancella le tavole);
# per PDF/SVG lanciare poi esporta_tavola.py con FreeCAD con interfaccia.
# Uso: "C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" crea_tavola.py
import os, time
import FreeCAD as App
import TechDraw

CARTELLA = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(CARTELLA, "Contenitore.FCStd")
TEMPLATE = os.path.join(CARTELLA, "Template_A3_Cartiglio.svg")
SCALA = 1.0
SCALA_ISO = 0.75
V = App.Vector

doc = App.openDocument(FILE)
P = doc.Parametri

for nome in [o.Name for o in doc.Objects if o.TypeId.startswith("TechDraw::")]:
    if doc.getObject(nome) is not None:
        try:
            doc.removeObject(nome)
        except Exception:
            pass
doc.recompute()


def par(a):
    v = P.get(a)
    return float(v.Value if hasattr(v, "Value") else v)


def fmtn(x):
    return ("%g" % round(x, 2)).replace(".", ",")


# ---------------------------------------------------------------- impaginazione (mm sul foglio A3, Y in alto)
COL_SX, COL_DX = 80, 200
RIGA_SU, RIGA_GIU = 218, 110
COL_ISO, RIGA_ISO = 335, 78
X_TAB, Y_TAB = 285, 272
CARTIGLIO = {"TITOLO": "SMART ZIGBEE KNOB - CONTENITORE", "SCALA": "1:1 (iso 0,75:1)",
             "DATA": time.strftime("%d/%m/%Y"), "AUTORE": "M. Ugolini", "MATERIALE": "PETG / ASA"}
QUOTE = []


def nuova_pagina(nome, etichetta, parte, codice, foglio):
    page = doc.addObject("TechDraw::DrawPage", nome)
    page.Label = etichetta
    tpl = doc.addObject("TechDraw::DrawSVGTemplate", "Cartiglio" + nome)
    tpl.Template = TEMPLATE
    testi = dict(tpl.EditableTexts)
    testi.update({k: v for k, v in CARTIGLIO.items() if k in testi})
    for k, v in (("PARTE", parte), ("CODICE", codice), ("FOGLIO", foglio)):
        if k in testi:
            testi[k] = v
    tpl.EditableTexts = testi
    page.Template = tpl
    page.Scale = SCALA
    page.KeepUpdated = True
    return page


def attendi(view):
    for _ in range(120):
        doc.recompute()
        if view.getVisibleEdges():
            return
        time.sleep(0.25)
    raise RuntimeError("Vista non calcolata: " + view.Name)


def testo(page, nome, righe, x, y, size=3.5, interlinea=100):
    a = doc.addObject("TechDraw::DrawViewAnnotation", nome)
    page.addView(a)
    a.Text = righe
    a.TextSize = size
    a.LineSpace = interlinea
    a.X, a.Y = x, y
    return a


class Vista:
    """Vista TechDraw con conversione punto 3D -> coordinate dei vertici visibili (vedi Staffe)."""

    def __init__(self, page, nome, src, direzione, xdir, x, y, scala=None):
        v = doc.addObject("TechDraw::DrawViewPart", nome)
        page.addView(v)
        v.Source = [src]
        v.Direction = direzione
        v.XDirection = xdir
        if scala is None:
            v.ScaleType = "Page"
            self.s = SCALA
        else:
            v.ScaleType = "Custom"
            v.Scale = scala
            self.s = scala
        v.X, v.Y = x, y
        attendi(v)
        self.v, self.page, self.src = v, page, src
        proj = [v.projectPoint(p.Point) for p in src.Shape.Vertexes]
        vis = [(q.Point if hasattr(q, "Point") else q) for q in v.getVisibleVertexes()]
        bb = src.Shape.BoundBox
        ang = [v.projectPoint(V(x, y, z)) for x in (bb.XMin, bb.XMax) for y in (bb.YMin, bb.YMax)
               for z in (bb.ZMin, bb.ZMax)]
        cx = (min(q.x for q in ang) + max(q.x for q in ang)) / 2
        cy = (min(q.y for q in ang) + max(q.y for q in ang)) / 2

        def conta(sx, sy, ox, oy):
            return sum(1 for p in proj if any(abs(sx * self.s * p.x + ox - w.x) < 0.05 and
                                              abs(sy * self.s * p.y + oy - w.y) < 0.05 for w in vis))
        best = -1
        for sx in (1, -1):
            for sy in (-1, 1):
                if scala is None:
                    candidati = [(-sx * self.s * cx, -sy * self.s * cy)]
                else:
                    candidati = [(w0.x - sx * self.s * p0.x, w0.y - sy * self.s * p0.y)
                                 for p0 in proj[:6] for w0 in vis]
                for ox, oy in candidati:
                    ok = conta(sx, sy, ox, oy)
                    if ok > best:
                        best, self.seg, self.off = ok, (sx, sy), (ox, oy)
        print("allineamento", nome, best, "/", len(vis))

    def p2d(self, pt):
        q = self.v.projectPoint(pt)
        return self.seg[0] * self.s * q.x + self.off[0], self.seg[1] * self.s * q.y + self.off[1]

    def vert(self, pt, tol=0.15):
        x2, y2 = self.p2d(pt)
        best, n = 1e9, None
        for i, w in enumerate(self.v.getVisibleVertexes()):
            q = w.Point if hasattr(w, "Point") else w
            d = ((q.x - x2) ** 2 + (q.y - y2) ** 2) ** 0.5
            if d < best:
                best, n = d, "Vertex%d" % i
        if best > tol:
            raise RuntimeError("vertice non visibile in %s: %s (dist %.2f)" % (self.v.Name, pt, best))
        return n

    def cerchio(self, centro, r, completo=None):
        cx, cy = self.p2d(centro)
        for i, e in enumerate(self.v.getVisibleEdges()):
            if e.Curve.__class__.__name__ != "Circle" or abs(e.Curve.Radius - r * self.s) > 0.1:
                continue
            if completo is not None and (len(e.Vertexes) <= 1) != completo:
                continue
            c = e.Curve.Center
            if abs(c.x - cx) < 0.2 and abs(c.y - cy) < 0.2:
                return "Edge%d" % i
        raise RuntimeError("cerchio R%.2f non trovato in %s" % (r, self.v.Name))

    def _dim(self, nome, tipo, refs, fmt, x, y):
        d = doc.addObject("TechDraw::DrawViewDimension", nome)
        d.Type = tipo
        d.References2D = [(self.v, r) for r in refs]
        d.FormatSpec = fmt
        self.page.addView(d)
        d.X, d.Y = x, y
        QUOTE.append(d)
        return d

    def quota(self, nome, tipo, a, b, fmt, dx=0, dy=0):
        try:
            refs = [self.vert(a), self.vert(b)]
            (xa, ya), (xb, yb) = self.p2d(a), self.p2d(b)
            return self._dim(nome, tipo, refs, fmt, (xa + xb) / 2 + dx, -(ya + yb) / 2 + dy)
        except RuntimeError as err:
            print("ATTENZIONE quota saltata:", nome, err)

    def quota_cerchio(self, nome, tipo, centro, r, fmt, dx, dy, completo=None):
        try:
            ref = self.cerchio(centro, r, completo)
            x, y = self.p2d(centro)
            return self._dim(nome, tipo, [ref], fmt, x + dx, -y + dy)
        except RuntimeError as err:
            print("ATTENZIONE quota saltata:", nome, err)


PASSO = 5.2


def blocco(page, nome, righe, x_sx, y_alto, larghezza):
    testo(page, nome, righe, x_sx + larghezza / 2, y_alto - PASSO * len(righe) / 2, 3.0, 65)


def tabella(page, nome, alias, note):
    testo(page, nome + "_Tit", ["PARAMETRI (foglio 'Parametri')"], X_TAB + 55, Y_TAB, 3.5)
    righe = ["%s = %s" % (a, fmtn(par(a))) for a in alias]
    meta = (len(righe) + 1) // 2
    blocco(page, nome + "_C1", righe[:meta], X_TAB, Y_TAB - 6, 55)
    blocco(page, nome + "_C2", righe[meta:] + [" "] * (2 * meta - len(righe)), X_TAB + 57, Y_TAB - 6, 55)
    y_note = Y_TAB - 14 - PASSO * meta
    testo(page, nome + "_TitNote", ["NOTE"], X_TAB + 55, y_note, 3.5)
    blocco(page, nome + "_Note", note, X_TAB, y_note - 6, 112)


def griglia_viste(page, pre, src, stacco=22, quarta="sinistra"):
    """Frontale = guardando dal lato USB-C (ore 6, -Y) verso il centro; +X (antenna) a destra.
    quarta = "sinistra" (vista da ore 9, in alto a destra) oppure "basso" (vista dal basso, in basso a destra)."""
    fr = Vista(page, pre + "_Frontale", src, V(0, -1, 0), V(1, 0, 0), COL_SX, RIGA_SU)
    al = Vista(page, pre + "_Alto", src, V(0, 0, 1), V(1, 0, 0), COL_SX, RIGA_GIU)
    iso = Vista(page, pre + "_Iso", src, V(-1, -1, 1), V(1, -1, 0), COL_ISO, RIGA_ISO, SCALA_ISO)
    bb = src.Shape.BoundBox
    hz, hy = bb.ZLength * SCALA / 2, bb.YLength * SCALA / 2
    testo(page, pre + "_T_Fr", ["VISTA FRONTALE (lato USB-C, ore 6)"], COL_SX, RIGA_SU - hz - stacco)
    testo(page, pre + "_T_Al", ["VISTA DALL'ALTO (+X = antenna a destra, +Y = LED in alto)"], COL_SX, RIGA_GIU - hy - 12)
    testo(page, pre + "_T_Iso", ["VISTA ISOMETRICA (scala 0,75:1)"], COL_ISO, RIGA_ISO - hy * SCALA_ISO - 10)
    if quarta == "basso":
        q = Vista(page, pre + "_Sotto", src, V(0, 0, -1), V(1, 0, 0), COL_DX, RIGA_GIU)
        testo(page, pre + "_T_So", ["VISTA DAL BASSO (interno)"], COL_DX, RIGA_GIU - hy - 12)
    else:
        q = Vista(page, pre + "_Sinistra", src, V(-1, 0, 0), V(0, -1, 0), COL_DX, RIGA_SU)
        testo(page, pre + "_T_La", ["VISTA DA SINISTRA (ore 9)"], COL_DX, RIGA_SU - hz - stacco)
    return fr, q, al, iso


NOTE_GEN = [
    "Quote in mm, tra [ ] l'alias del parametro",
    "Origine = centro PCB, Z = 0 faccia superiore PCB",
    "+X verso l'antenna (ore 3), +Y verso il LED (ore 12)",
]

RE, RI, RR = par("r_est"), par("r_int"), par("r_raccordo")
ZF, ZD, ZT, ZP = par("z_fondo"), par("z_divisione"), par("z_top"), par("z_piastra")
XV, DT, DFV, DTV, DFB = par("x_vite"), par("d_torretta"), par("d_foro_vite"), par("d_testa_vite"), par("d_foro_bussola")
SPF, SPP, HS = par("sp_fondo"), par("sp_parete"), par("h_sotto")
UL, UH, UZ = par("usb_l"), par("usb_h"), par("usb_z")
YL, YP, IP, DP, DBG, DG, GF, DB = (par("y_led"), par("y_perni"), par("int_perni"), par("d_perno"),
                                   par("d_boss_guida"), par("d_guida"), par("gioco_foro"), par("d_boccola"))

# ================================================================ FONDO
p1 = nuova_pagina("TavolaFondo", "Tavola 1 - Fondo", "FONDO (x1)", "SZK-01", "1/3")
src = doc.Fondo_raccordato
fr, la, al, iso = griglia_viste(p1, "F", src)
# frontale: altezza totale (dalla tangenza del raccordo sul pavimento al bordo superiore), diametro
fr.quota("FQ_h", "DistanceY", V(RE - RR, 0, ZF), V(RE, 0, ZD), "%.1f [h_fondo]", 48, 0)
fr.quota("FQ_usb_l", "DistanceX", V(-UL / 2, -RE, UZ), V(UL / 2, -RE, UZ), "%.0f [usb_l]", 0, -16)
fr.quota("FQ_usb_h", "DistanceY", V(UL / 2, -RE, UZ), V(UL / 2, -RE, UZ + UH), "%.1f [usb_h]", 14, 0)
fr.quota("FQ_usb_z", "DistanceY", V(UL / 2, -RE, UZ), V(RE, 0, ZD), "%.1f [z_divisione - usb_z]", 30, 0)
# dall'alto: diametri e posizione viti
al.quota_cerchio("FQ_de", "Diameter", V(0, 0, ZD), RE, "\u2300%.0f [2*r_est]", -36, 40, True)
al.quota_cerchio("FQ_di", "Diameter", V(0, 0, ZD), RI, "\u2300%.0f [2*r_int]", 20, -46, True)
al.quota_cerchio("FQ_dt", "Diameter", V(XV, XV, ZF + SPF + HS), DT / 2, "\u2300%.0f [d_torretta]", 22, 6, True)
al.quota_cerchio("FQ_dfv", "Diameter", V(XV, -XV, ZF + SPF + HS), DFV / 2, "\u2300%.1f [d_foro_vite]", 24, -6, True)
al.quota("FQ_xv", "DistanceX", V(-XV, XV, ZF + SPF + HS), V(XV, XV, ZF + SPF + HS), "%.1f [2*x_vite]", 0, 22)
al.quota("FQ_yv", "DistanceY", V(-XV, -XV, ZF + SPF + HS), V(-XV, XV, ZF + SPF + HS), "%.1f [2*x_vite]", -26, 0)
tabella(p1, "F_Tab",
        ["r_est", "r_int", "sp_parete", "sp_fondo", "h_fondo", "h_sotto", "batt_t", "r_viti",
         "x_vite", "d_torretta", "d_foro_vite", "d_testa_vite", "usb_l", "usb_h", "usb_z", "r_raccordo"],
        NOTE_GEN + ["4 viti M2,5 dal basso (testa nel pavimento) nelle",
                    "  bussole del coperchio; fori torrette passanti ⌀%s" % fmtn(DFV),
                    "Feritoia USB-C a ore 6, sotto il PCB",
                    "Batteria sul pavimento, sotto il PCB (sede %sx%s)" % (fmtn(par("batt_l")), fmtn(par("batt_w"))),
                    "Stampa con il pavimento sul piatto, senza supporti"])

# ================================================================ COPERCHIO
p2 = nuova_pagina("TavolaCoperchio", "Tavola 2 - Coperchio", "COPERCHIO (x1) + GUIDA OTTICA", "SZK-02", "2/3")
src = doc.Coperchio_raccordato
fr, sotto, al, iso = griglia_viste(p2, "C", src, quarta="basso")
fr.quota("CQ_h", "DistanceY", V(RE, 0, ZD), V(RE - RR, 0, ZT), "%.1f [h_coperchio]", 48, 0)
al.quota_cerchio("CQ_de", "Diameter", V(0, 0, ZT), RE, "\u2300%.0f [2*r_est]", -36, 40, True)
al.quota_cerchio("CQ_boc", "Diameter", V(0, 0, ZT), DB / 2 + GF, "\u2300%.1f [d_boccola + 2*gioco_foro]", 26, -14, True)
al.quota_cerchio("CQ_guida", "Diameter", V(0, YL, ZT), DG / 2 + GF, "\u2300%.1f [d_guida + 2*gioco_foro]", 34, 12, True)
al.quota("CQ_yl", "DistanceY", V(0, 0, ZT), V(0, YL, ZT), "%.1f [y_led]", -24, 0)
# vista dal basso (interno del coperchio): bussole e perni (z = 0 e z = -sp_pcb + 0,2)
sotto.quota_cerchio("CQ_dbus", "Diameter", V(XV, XV, 0), DT / 2, "\u2300%.0f [d_torretta]", 22, 14, True)
sotto.quota_cerchio("CQ_dfb", "Diameter", V(XV, -XV, 0), DFB / 2, "\u2300%.1f [d_foro_bussola]", 24, -6, True)
sotto.quota_cerchio("CQ_perno", "Diameter", V(IP / 2, YP, -par("sp_pcb") + 0.2), DP / 2, "\u2300%.1f [d_perno]", 20, -8, True)
sotto.quota("CQ_ip", "DistanceX", V(-IP / 2, YP, -par("sp_pcb") + 0.2), V(IP / 2, YP, -par("sp_pcb") + 0.2), "%.0f [int_perni]", 0, -14)
tabella(p2, "C_Tab",
        ["r_est", "sp_piastra", "z_piastra", "h_coperchio", "d_boccola", "gioco_foro", "x_vite", "d_torretta",
         "d_foro_bussola", "y_led", "y_perni", "int_perni", "d_perno", "d_boss_guida", "d_guida", "l_guida"],
        NOTE_GEN + ["Bussole cieche ⌀%s per viti M2,5 autofilettanti" % fmtn(DFB),
                    "  (o inserti a caldo M2,5)",
                    "Boss guida ottica appoggiato sul PCB, 2 perni ⌀%s" % fmtn(DP),
                    "  nei fori H5/H6 del PCB (interasse %s)" % fmtn(IP),
                    "Guida ottica: tondino ⌀%s lungo %s (PMMA)" % (fmtn(DG), fmtn(par("l_guida"))),
                    "Dado M7 dell'encoder sopra la piastra",
                    "Stampa con la piastra sul piatto, senza supporti"])

# ================================================================ POMELLO
DPO, HPO, ZPO, ZPT = par("d_pomello"), par("h_pomello"), par("z_pomello"), par("z_pomello_top")
DAL, FLA, GAL, DSD, ZDT = par("d_albero"), par("flat_albero"), par("gioco_albero"), par("d_sede_dado"), par("z_dado_top")
DGR, ZPA, ZAT, RPO = par("d_grano"), par("z_piano_albero"), par("z_albero_top"), par("r_pomello")
p3 = nuova_pagina("TavolaPomello", "Tavola 3 - Pomello", "POMELLO (x1)", "SZK-03", "3/3")
src = doc.getObject("Pomello_raccordato") or doc.Pomello
fr, sotto, al, iso = griglia_viste(p3, "K", src, quarta="basso")
fr.quota("KQ_h", "DistanceY", V(DPO / 2, 0, ZPO), V(DPO / 2 - RPO, 0, ZPT), "%.0f [h_pomello]", 30, 0)
al.quota_cerchio("KQ_d", "Diameter", V(0, 0, ZPT), DPO / 2 - RPO, "\u2300%.0f [d_pomello - 2*r_pomello] (raccordo R" + fmtn(RPO) + ")", -26, 24, True)
sotto.quota_cerchio("KQ_sede", "Diameter", V(0, 0, ZPO), DSD / 2, "\u2300%.0f [d_sede_dado]", 22, 14, True)
sotto.quota_cerchio("KQ_alb", "Diameter", V(0, 0, ZDT), DAL / 2 + GAL, "\u2300%.1f [d_albero + 2*gioco_albero]", 26, -12, True)
sotto.quota_cerchio("KQ_de", "Diameter", V(0, 0, ZPO), DPO / 2, "\u2300%.0f [d_pomello]", -26, 24, True)
tabella(p3, "K_Tab",
        ["d_pomello", "h_pomello", "z_pomello", "gioco_pomello", "d_albero", "flat_albero", "gioco_albero",
         "z_piano_albero", "z_albero_top", "prof_albero", "d_sede_dado", "z_dado_top", "d_grano", "r_pomello"],
        NOTE_GEN + ["Foro a D per l'albero PEC11R: \u2300%s con piano a %s" % (fmtn(DAL), fmtn(FLA)),
                    "  (piano sul lato +X, da z %s in su; sotto e' tondo)" % fmtn(ZPA),
                    "Sede \u2300%s da sotto fino a z %s: copre dado M7 e boccola" % (fmtn(DSD), fmtn(ZDT)),
                    "Foro radiale \u2300%s lungo +X per grano M3 (filettare)" % fmtn(DGR),
                    "Stampa capovolto (faccia superiore sul piatto) oppure",
                    "  dritto con supporti nella sede del dado"])

doc.recompute()
doc.save()
for page in (p1, p2, p3):
    TechDraw.writeDXFPage(page, os.path.join(CARTELLA, "Contenitore_%s.dxf" % page.Name))
print("tavole create:", len(QUOTE), "quote")
