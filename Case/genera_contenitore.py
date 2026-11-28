# Contenitore a disco parametrico per Smart Zigbee Knob - FreeCAD 1.x
# Esecuzione: "C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" genera_contenitore.py
#             (oppure Macro > Esegui dalla GUI). Crea Contenitore.FCStd e gli STEP dei pezzi.
#
# Sistema di riferimento (lo stesso del PCB visto da sopra):
#   origine = centro della scheda Ø60, Z = 0 sulla faccia SUPERIORE del PCB (lato manopola)
#   +X verso l'antenna (ore 3), +Y verso il LED (ore 12), +Z verso la manopola
#   KiCad -> qui: x = x_kicad - 30, y = 30 - y_kicad
#
# Pezzi:
#   Fondo        guscio inferiore: pavimento, parete, 4 torrette per le viti M2,5 (H1-H4), sede
#                batteria 603450 (parametrica), feritoia USB-C a ore 6
#   Coperchio    guscio superiore: piastra con foro per la boccola dell'encoder, 4 bussole per le
#                viti, boss porta guida ottica con 2 perni Ø2,5 nei fori H5/H6 del PCB
#   GuidaOttica  tondino Ø3 (PMMA o stampato trasparente) dal PCB alla faccia superiore
#   Pomello      cilindro Ø30 con sede per dado e boccola, foro a D per l'albero 6 mm (piano a 4,5)
#                e foro radiale per un grano M3; bordo superiore raccordato
#
# Montaggio: viti M2,5 dal basso attraverso le torrette del fondo e i fori del PCB, avvitate nelle
# bussole del coperchio (autofilettanti o inserti a caldo M2,5). Il dado dell'encoder stringe la
# piastra del coperchio sulla boccola.
#
# Tutte le quote sono nel foglio "Parametri": modifica una cella e Ricalcola (Ctrl+R).

import os
import FreeCAD as App
import Part
from FreeCAD import Vector, Rotation, Placement

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
DOC_NAME = "Contenitore"

doc = App.newDocument(DOC_NAME)
sheet = doc.addObject("Spreadsheet::Sheet", "Parametri")

# (alias, valore, descrizione). Evitare alias di una lettera (collidono con unita' FreeCAD).
PARAMS = [
    # --- scheda e componenti (dal progetto KiCad / HARDWARE.md)
    ("d_pcb",         "60",    "Diametro PCB [mm]"),
    ("sp_pcb",        "1.6",   "Spessore PCB [mm]"),
    ("r_viti",        "25.5",  "Raggio dei 4 fori M2,5 (sulle diagonali) [mm]"),
    ("ant_sporg",     "5.5",   "Sporgenza antenna oltre il bordo PCB (+X) [mm]"),
    ("h_comp_sotto",  "5.6",   "Altezza massima componenti sotto il PCB (J2 JST-PH; USB-C 3,4) [mm]"),
    ("h_corpo_enc",   "6.6",   "Altezza corpo encoder sopra il PCB [mm]"),
    ("d_boccola",     "7",     "Diametro boccola filettata encoder (M7) [mm]"),
    ("d_pomello",     "30",    "Diametro pomello [mm]"),
    ("h_pomello",     "14",    "Altezza pomello [mm]"),
    ("gioco_pomello", "1",     "Gioco fra pomello e faccia superiore del coperchio [mm]"),
    ("d_albero",      "6",     "Diametro albero encoder (D) [mm]"),
    ("flat_albero",   "4.5",   "Quota sul piano dell'albero D (PEC11R: 6 mm con piano a 4,5) [mm]"),
    ("gioco_albero",  "0.15",  "Gioco radiale foro albero (stampa, leggero interferenza = 0,1) [mm]"),
    ("z_albero_top",  "21.6",  "Quota della punta dell'albero (misurata sul modello LCSC) [mm]"),
    ("z_piano_albero", "15",    "Quota da cui inizia il piano dell'albero (sotto e' tondo) [mm]"),
    ("d_sede_dado",   "13",    "Diametro sede del dado M7 e della boccola, sotto il pomello [mm]"),
    ("z_dado_top",    "11.8",  "Quota della faccia superiore del dado M7 (piastra 9,1 + dado 2,5 + gioco) [mm]"),
    ("d_grano",       "2.5",   "Foro radiale per grano M3 (2,5 = da filettare; 0 = nessun grano) [mm]"),
    ("r_pomello",     "2.5",   "Raggio raccordo del bordo superiore del pomello [mm]"),
    ("y_led",         "25.8",  "Quota Y del LED / foro luce (ore 12) [mm]"),
    ("y_perni",       "25.55", "Quota Y dei fori H5/H6 (KiCad y 4,45) [mm]"),
    ("d_guida",       "3",     "Diametro guida ottica [mm]"),
    ("int_perni",     "11",    "Interasse fori H5/H6 del supporto guida ottica [mm]"),
    ("d_perno",       "2.3",   "Diametro perni nei fori Ø2,5 (gioco di stampa) [mm]"),
    ("y_usb",         "-27.5", "Quota Y del centro della USB-C (ore 6, verso il bordo) [mm]"),
    ("usb_l",         "13",    "Larghezza feritoia USB-C [mm]: la presa sta 6 mm dentro la parete, deve passare il guscio del connettore del cavo (circa 12 x 6,5)"),
    ("usb_h",         "7.5",   "Altezza feritoia USB-C [mm]"),
    ("usb_z",         "-6.6",  "Quota inferiore della feritoia USB-C (corpo presa da -4,9 a -0,6, centro -2,75) [mm]"),
    # --- batteria
    ("batt_l",        "50",    "Lunghezza batteria 603450 (1000 mAh) [mm]"),
    ("batt_w",        "34",    "Larghezza batteria 603450 [mm]"),
    ("batt_t",        "6",     "Spessore batteria 603450 (103450 = 10 mm, ~2000 mAh) [mm]"),
    ("gioco_batt",    "1",     "Gioco sopra la batteria (cavi) [mm]"),
    ("h_nervatura",   "3",     "Altezza nervature che tengono la batteria [mm]"),
    # --- guscio
    ("sp_parete",     "2",     "Spessore parete [mm]"),
    ("sp_fondo",      "2",     "Spessore pavimento [mm]"),
    ("sp_piastra",    "2",     "Spessore piastra superiore [mm]"),
    ("gioco_int",     "0.5",   "Gioco fra PCB/antenna e parete interna [mm]"),
    ("z_divisione",   "2",     "Quota del piano di divisione fondo/coperchio (sopra il PCB) [mm]"),
    ("gioco_piastra", "0.5",   "Gioco fra corpo encoder e piastra [mm]"),
    ("d_torretta",    "5.5",   "Diametro torrette e bussole delle viti [mm] (5,5: resta 0,4 mm dal courtyard di J3 presso H1)"),
    ("d_foro_vite",   "2.7",   "Foro passante vite M2,5 nel fondo e nelle torrette [mm]"),
    ("d_foro_bussola","2.1",   "Foro nelle bussole del coperchio (autofilettante M2,5) [mm]"),
    ("d_testa_vite",  "5",     "Diametro sede testa vite nel pavimento [mm]"),
    ("prof_testa",    "1.2",   "Profondita' sede testa vite [mm]"),
    ("d_boss_guida",  "8",     "Diametro boss porta guida ottica [mm]"),
    ("gioco_foro",    "0.2",   "Gioco radiale fori guida/boccola (stampa) [mm]"),
    ("r_raccordo",    "2",     "Raggio raccordo spigoli esterni [mm]"),
    ("sp_labbro",     "1",     "Spessore del labbro di centraggio del coperchio (entra nel fondo) [mm]"),
    ("h_labbro",      "2",     "Altezza del labbro sotto il piano di divisione [mm]"),
    ("gioco_labbro",  "0.25",  "Gioco radiale labbro / parete del fondo [mm]"),
    # --- derivate (non toccare: formule)
    ("r_int",         "=d_pcb / 2 + ant_sporg + gioco_int",          "Raggio interno guscio [mm]"),
    ("r_est",         "=r_int + sp_parete",                            "Raggio esterno guscio [mm]"),
    ("h_sotto",       "=h_comp_sotto + batt_t + gioco_batt",           "Altezza torrette fondo (PCB sotto - pavimento) [mm]"),
    ("z_fondo",       "=-(sp_pcb + h_sotto + sp_fondo)",               "Quota pavimento esterno [mm]"),
    ("z_piastra",     "=h_corpo_enc + gioco_piastra",                  "Quota faccia inferiore piastra [mm]"),
    ("z_top",         "=z_piastra + sp_piastra",                       "Quota faccia superiore [mm]"),
    ("h_totale",      "=z_top - z_fondo",                              "Altezza totale guscio (senza pomello) [mm]"),
    ("x_vite",        "=r_viti / sqrt(2)",                             "Coordinata |x|=|y| delle viti [mm]"),
    ("z_pomello",     "=z_top + gioco_pomello",                          "Quota faccia inferiore del pomello [mm]"),
    ("z_pomello_top", "=z_pomello + h_pomello",                          "Quota faccia superiore del pomello [mm]"),
    ("prof_albero",   "=z_albero_top + 0.5 - z_pomello",                 "Profondita' del foro per l'albero [mm]"),
    ("h_fondo",       "=z_divisione - z_fondo",                         "Altezza del Fondo [mm]"),
    ("h_coperchio",   "=z_top - z_divisione",                           "Altezza del Coperchio [mm]"),
    ("l_guida",       "=z_top",                                         "Lunghezza guida ottica [mm]"),
]

sheet.set("A1", "Parametro"); sheet.set("B1", "Valore"); sheet.set("C1", "Descrizione")
for i, (alias, val, desc) in enumerate(PARAMS, start=2):
    sheet.set(f"A{i}", alias)
    sheet.set(f"B{i}", val)
    sheet.set(f"C{i}", desc)
    sheet.setAlias(f"B{i}", alias)
doc.recompute()
P = "Parametri."


# ------------------------------------------------------------------ primitive con espressioni
def cyl(name, d, h, x="0", y="0", z="0"):
    o = doc.addObject("Part::Cylinder", name)
    o.setExpression("Radius", f"({d}) / 2")
    o.setExpression("Height", h)
    o.setExpression(".Placement.Base.x", x)
    o.setExpression(".Placement.Base.y", y)
    o.setExpression(".Placement.Base.z", z)
    return o


def box(name, L, Wd, H, x="0", y="0", z="0"):
    o = doc.addObject("Part::Box", name)
    for prop, expr in (("Length", L), ("Width", Wd), ("Height", H),
                       (".Placement.Base.x", x), (".Placement.Base.y", y), (".Placement.Base.z", z)):
        o.setExpression(prop, expr)
    return o


def fuse(name, parts):
    o = doc.addObject("Part::MultiFuse", name)
    o.Shapes = parts
    o.Refine = True
    return o


def cut(name, base, tool):
    o = doc.addObject("Part::Cut", name)
    o.Base = base
    o.Tool = tool
    return o


def hide(*objs):
    for o in objs:
        o.Visibility = False


VITI = [("PP", "+", "+"), ("MP", "-", "+"), ("MM", "-", "-"), ("PM", "+", "-")]  # H1..H4 sulle diagonali


# ------------------------------------------------------------------ FONDO
# Guscio pieno dal pavimento al piano di divisione, scavato dall'interno
f_est = cyl("F_esterno", f"2 * {P}r_est", f"{P}z_divisione - {P}z_fondo", z=f"{P}z_fondo")
f_int = cyl("F_interno", f"2 * {P}r_int", f"{P}z_divisione - {P}z_fondo", z=f"{P}z_fondo + {P}sp_fondo")
f_guscio = cut("F_guscio", f_est, f_int)

# Torrette per le viti (dal pavimento alla faccia inferiore del PCB)
torrette = []
for suf, sx, sy in VITI:
    torrette.append(cyl(f"F_torretta_{suf}", f"{P}d_torretta", f"{P}h_sotto",
                        x=f"{sx}{P}x_vite", y=f"{sy}{P}x_vite", z=f"{P}z_fondo + {P}sp_fondo"))

# Nervature che tengono la batteria (4 blocchetti agli angoli della sede)
nerv = []
for i, (sx, sy) in enumerate((("+", "+"), ("-", "+"), ("-", "-"), ("+", "-"))):
    nerv.append(box(f"F_nerv_{i + 1}", "6", "6", f"{P}h_nervatura",
                    x=f"{sx}({P}batt_l / 2 + 0.5) - 3", y=f"{sy}({P}batt_w / 2 + 0.5) - 3",
                    z=f"{P}z_fondo + {P}sp_fondo"))
hide(*nerv)   # TODO: le nervature vanno fuori sede se la batteria cambia; sono spente di default
f_pieno = fuse("F_pieno", [f_guscio] + torrette)

# Fori viti: passanti nelle torrette e nel pavimento, con sede per la testa
fori = []
for suf, sx, sy in VITI:
    fori.append(cyl(f"F_foro_{suf}", f"{P}d_foro_vite", f"{P}h_sotto + {P}sp_fondo + 2",
                    x=f"{sx}{P}x_vite", y=f"{sy}{P}x_vite", z=f"{P}z_fondo - 1"))
    fori.append(cyl(f"F_sede_{suf}", f"{P}d_testa_vite", f"{P}prof_testa + 1",
                    x=f"{sx}{P}x_vite", y=f"{sy}{P}x_vite", z=f"{P}z_fondo - 1"))
# Feritoia USB-C nella parete a ore 6 (sotto il PCB)
fori.append(box("F_usb", f"{P}usb_l", f"{P}sp_parete + 4", f"{P}usb_h",
                x=f"-{P}usb_l / 2", y=f"-{P}r_est - 2", z=f"{P}usb_z"))
f_fori = fuse("F_fori", fori)
fondo = cut("Fondo", f_pieno, f_fori)
hide(f_est, f_int, f_guscio, *torrette, f_pieno, *fori, f_fori)

# ------------------------------------------------------------------ COPERCHIO
c_est = cyl("C_esterno", f"2 * {P}r_est", f"{P}z_top - {P}z_divisione", z=f"{P}z_divisione")
c_int = cyl("C_interno", f"2 * {P}r_int", f"{P}z_piastra - {P}z_divisione", z=f"{P}z_divisione")
c_guscio = cut("C_guscio", c_est, c_int)
# Bussole per le viti: dalla faccia superiore del PCB alla piastra
bussole = []
for suf, sx, sy in VITI:
    bussole.append(cyl(f"C_bussola_{suf}", f"{P}d_torretta", f"{P}z_piastra + 0.1",
                       x=f"{sx}{P}x_vite", y=f"{sy}{P}x_vite", z="0"))
# Boss della guida ottica: appoggia sul PCB attorno al foro luce, con i due perni nei fori H5/H6
boss = cyl("C_boss_guida", f"{P}d_boss_guida", f"{P}z_piastra + 0.1", x="0", y=f"{P}y_led", z="0")
perni = [cyl("C_perno_1", f"{P}d_perno", f"{P}sp_pcb - 0.2", x=f"-{P}int_perni / 2", y=f"{P}y_perni", z=f"-({P}sp_pcb - 0.2)"),
         cyl("C_perno_2", f"{P}d_perno", f"{P}sp_pcb - 0.2", x=f"{P}int_perni / 2", y=f"{P}y_perni", z=f"-({P}sp_pcb - 0.2)")]
# Ponte fra i due perni e il boss (una barretta larga quanto il boss)
ponte = box("C_ponte_guida", f"{P}int_perni + {P}d_boss_guida", f"{P}d_boss_guida", "2",
            x=f"-({P}int_perni + {P}d_boss_guida) / 2", y=f"{P}y_led - {P}d_boss_guida / 2", z="0")
# Labbro di centraggio: anello sotto il piano di divisione che entra nel fondo (tiene allineati i gusci)
# (sotto il piano: raggio ridotto del gioco per entrare nel fondo; sopra: un collare alto 1 mm che
#  entra nella parete del coperchio, altrimenti l'anello resterebbe staccato per via del gioco)
labbro_e = cyl("C_labbro_est", f"2 * ({P}r_int - {P}gioco_labbro)", f"{P}h_labbro", z=f"{P}z_divisione - {P}h_labbro")
labbro_c = cyl("C_labbro_collare", f"2 * ({P}r_int + 0.2)", "1", z=f"{P}z_divisione")
labbro_i = cyl("C_labbro_int", f"2 * ({P}r_int - {P}gioco_labbro - {P}sp_labbro)", f"{P}h_labbro + 3", z=f"{P}z_divisione - {P}h_labbro - 1")
labbro = cut("C_labbro", fuse("C_labbro_pieno", [labbro_e, labbro_c]), labbro_i)
hide(labbro_e, labbro_c, labbro_i, labbro)
c_pieno = fuse("C_pieno", [c_guscio] + bussole + [boss, ponte] + perni + [labbro])

c_fori = []
for suf, sx, sy in VITI:
    c_fori.append(cyl(f"C_foro_{suf}", f"{P}d_foro_bussola", f"{P}z_piastra - 0.8",
                      x=f"{sx}{P}x_vite", y=f"{sy}{P}x_vite", z="-1"))   # cieco: non buca la piastra
c_fori.append(cyl("C_foro_boccola", f"{P}d_boccola + 2 * {P}gioco_foro", f"{P}sp_piastra + 2", z=f"{P}z_piastra - 1"))
c_fori.append(cyl("C_foro_guida", f"{P}d_guida + 2 * {P}gioco_foro", f"{P}z_top + 2", x="0", y=f"{P}y_led", z="-1"))
c_fori_f = fuse("C_fori", c_fori)
coperchio = cut("Coperchio", c_pieno, c_fori_f)
hide(c_est, c_int, c_guscio, *bussole, boss, ponte, *perni, c_pieno, *c_fori, c_fori_f)

# ------------------------------------------------------------------ GUIDA OTTICA
guida = cyl("GuidaOttica", f"{P}d_guida", f"{P}z_top", x="0", y=f"{P}y_led", z="0")

# ------------------------------------------------------------------ POMELLO
# Cilindro pieno sopra il coperchio; da sotto: sede per dado e boccola, poi il foro a D per l'albero
# (cilindro meno un parallelepipedo sul piano), piu' un foro radiale per il grano M3 lungo +X.
k_corpo = cyl("K_corpo", f"{P}d_pomello", f"{P}h_pomello", z=f"{P}z_pomello")
k_sede = cyl("K_sede_dado", f"{P}d_sede_dado", f"{P}z_dado_top - {P}z_pomello", z=f"{P}z_pomello - 1")
k_sede.setExpression("Height", f"{P}z_dado_top - {P}z_pomello + 1")
k_foro = cyl("K_foro_albero", f"{P}d_albero + 2 * {P}gioco_albero", f"{P}prof_albero + 1", z=f"{P}z_pomello - 1")
# il piano dell'albero (PEC11R: sul lato +X, da z_piano_albero in su): si TOGLIE dal foro la parte
# oltre il piano, cosi' nel pomello resta la chiave; sotto z_piano_albero il foro e' tondo
k_piano = box("K_piano", f"{P}d_albero", f"{P}d_albero + 2", f"{P}prof_albero + 2",
              x=f"{P}flat_albero - {P}d_albero / 2 + {P}gioco_albero", y=f"-({P}d_albero + 2) / 2", z=f"{P}z_piano_albero")
k_foro_d = cut("K_foro_D", k_foro, k_piano)
k_grano = doc.addObject("Part::Cylinder", "K_grano")
k_grano.Placement = Placement(Vector(), Rotation(Vector(0, 1, 0), 90))   # asse +X
k_grano.setExpression("Radius", f"max({P}d_grano, 0.01) / 2")
k_grano.setExpression("Height", f"{P}d_pomello")
k_grano.setExpression(".Placement.Base.x", "0")
k_grano.setExpression(".Placement.Base.y", "0")
k_grano.setExpression(".Placement.Base.z", f"({P}z_piano_albero + {P}z_albero_top) / 2")   # il grano preme sul piano
k_fori = fuse("K_fori", [k_sede, k_foro_d, k_grano])
pomello = cut("Pomello", k_corpo, k_fori)
hide(k_corpo, k_sede, k_foro, k_piano, k_foro_d, k_grano, k_fori)

# ------------------------------------------------------------------ riferimenti (solo visivi)
pcb = cyl("Rif_PCB", f"{P}d_pcb", f"{P}sp_pcb", z=f"-{P}sp_pcb")
batt = box("Rif_batteria", f"{P}batt_l", f"{P}batt_w", f"{P}batt_t",
           x=f"-{P}batt_l / 2", y=f"-{P}batt_w / 2", z=f"{P}z_fondo + {P}sp_fondo")

doc.recompute()

# ------------------------------------------------------------------ raccordo spigoli esterni (best effort)
def raccorda(obj, nome, zq):
    """Raccorda lo spigolo circolare esterno alla quota zq (pavimento o faccia superiore).
    Part::Fillet resta parametrico (raggio = r_raccordo); se fallisce il pezzo resta senza raccordo."""
    r_est = float(sheet.get("r_est"))
    edges = [i + 1 for i, e in enumerate(obj.Shape.Edges)
             if e.Closed and abs(e.BoundBox.ZLength) < 1e-6 and abs(e.BoundBox.ZMin - zq) < 1e-6
             and abs(e.Length - 2 * 3.14159265 * r_est) < 0.5]
    if not edges:
        print(f"{nome}: spigolo esterno a z={zq} non trovato, nessun raccordo")
        return obj
    fil = doc.addObject("Part::Fillet", nome)
    fil.Base = obj
    rr = float(sheet.get("r_raccordo"))
    fil.Edges = [(i, rr, rr) for i in edges]
    obj.Visibility = False
    doc.recompute()
    if fil.Shape.isNull() or not fil.Shape.isValid():
        print(f"{nome}: raccordo fallito, pezzo senza raccordo")
        doc.removeObject(fil.Name); obj.Visibility = True
        return obj
    return fil

def raccorda_pomello(obj):
    r_p, zq = float(sheet.get("d_pomello")) / 2, float(sheet.get("z_pomello_top"))
    edges = [i + 1 for i, e in enumerate(obj.Shape.Edges)
             if e.Closed and abs(e.BoundBox.ZLength) < 1e-6 and abs(e.BoundBox.ZMin - zq) < 1e-6
             and abs(e.Length - 2 * 3.14159265 * r_p) < 0.5]
    if not edges:
        print("Pomello: bordo superiore non trovato, nessun raccordo")
        return obj
    fil = doc.addObject("Part::Fillet", "Pomello_raccordato")
    fil.Base = obj
    rr = float(sheet.get("r_pomello"))
    fil.Edges = [(i, rr, rr) for i in edges]
    obj.Visibility = False
    doc.recompute()
    if fil.Shape.isNull() or not fil.Shape.isValid():
        print("Pomello: raccordo fallito")
        doc.removeObject(fil.Name); obj.Visibility = True
        return obj
    return fil

fondo_f = raccorda(fondo, "Fondo_raccordato", float(sheet.get("z_fondo")))
pomello_f = raccorda_pomello(pomello)
coperchio_f = raccorda(coperchio, "Coperchio_raccordato", float(sheet.get("z_top")))
doc.recompute()

# ------------------------------------------------------------------ uscita
doc.saveAs(os.path.join(OUT_DIR, DOC_NAME + ".FCStd"))
for obj, nome in ((fondo_f, "Fondo"), (coperchio_f, "Coperchio"), (guida, "GuidaOttica"), (pomello_f, "Pomello")):
    obj.Shape.exportStep(os.path.join(OUT_DIR, nome + ".step"))
    obj.Shape.exportStl(os.path.join(OUT_DIR, nome + ".stl"))
    bb = obj.Shape.BoundBox
    print(f"{nome}: {bb.XLength:.1f} x {bb.YLength:.1f} x {bb.ZLength:.1f} mm, valido={obj.Shape.isValid()}")
print("altezza totale guscio:", sheet.get("h_totale"), "mm; r_est:", sheet.get("r_est"), "mm")
