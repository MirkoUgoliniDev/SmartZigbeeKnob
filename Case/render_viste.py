# -*- coding: utf-8 -*-
# Render PNG del contenitore montato (richiede FreeCAD con interfaccia, si chiude da solo).
# Uso: "C:\Program Files\FreeCAD 1.1\bin\freecad.exe" "C:\Lavori\ESP-IDF\SmartZigbeeKnob\Case\render_viste.py"
# Produce render/case_*.png: montato, esploso, aperto (PCB nel fondo), da sotto, lato USB.
import os, re, time
import FreeCAD as App
import Part
import FreeCADGui as Gui
from FreeCAD import Vector, Rotation, Placement
from PySide import QtCore

CARTELLA = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(CARTELLA, "Contenitore_con_PCB.FCStd")
OUT = os.path.join(CARTELLA, "render")
LOG = os.path.join(CARTELLA, "render_viste.log")
W, H = 1600, 1100

PEZZI = {   # nome oggetto: (colore RGB 0-1, trasparenza %)
    "Fondo_raccordato":     ((0.22, 0.23, 0.25), 0),
    "Coperchio_raccordato": ((0.88, 0.88, 0.86), 0),
    "Pomello_raccordato":   ((0.12, 0.12, 0.13), 0),
    "GuidaOttica":          ((0.95, 0.97, 1.00), 40),
}


def attendi(secondi):
    fine = time.time() + secondi
    while time.time() < fine:
        QtCore.QCoreApplication.processEvents()
        time.sleep(0.05)


def mostra(nomi):
    for o in doc.Objects:
        vo = getattr(o, "ViewObject", None)
        if vo is not None:
            vo.Visibility = o.Name in nomi


def inquadra(rot, perspective=True):
    v = Gui.ActiveDocument.ActiveView
    v.setCameraType("Perspective" if perspective else "Orthographic")
    v.setCameraOrientation(rot)
    attendi(0.5)
    v.fitAll()
    attendi(0.3)
    # fitAll lascia molto margine: stringo l'inquadratura riscrivendo la camera (formato Inventor, senza pivy)
    cam = v.getCamera()
    chiave = "heightAngle" if perspective else "height"
    cam = re.sub(r"(%s\s+)([-0-9.eE]+)" % chiave, lambda m: m.group(1) + str(float(m.group(2)) * 0.62), cam)
    v.setCamera(cam)
    attendi(0.3)


def salva(nome):
    v = Gui.ActiveDocument.ActiveView
    p = os.path.join(OUT, nome)
    v.saveImage(p, W, H, "White")
    attendi(0.5)
    righe.append("%s (%d byte)" % (nome, os.path.getsize(p) if os.path.exists(p) else -1))


# orientamenti: isometrica standard e varianti
ISO = Rotation(Vector(1, 0, 0), 55).multiply(Rotation(Vector(0, 0, 1), 0))
def vista(az, el):
    """azimut attorno a Z (gradi) ed elevazione sopra il piano XY: ruota la camera di default (guarda -Z)"""
    return Rotation(Vector(0, 0, 1), az).multiply(Rotation(Vector(1, 0, 0), 90 - el))


righe = []
os.makedirs(OUT, exist_ok=True)
try:
    doc = App.openDocument(FILE)
    doc.recompute()
    attendi(6)
    Gui.activateWorkbench("PartWorkbench")
    for nome, (col, tr) in PEZZI.items():
        o = doc.getObject(nome)
        if o is not None:
            o.ViewObject.ShapeColor = col
            o.ViewObject.Transparency = tr
            o.ViewObject.LineWidth = 1.0
            o.ViewObject.Deviation = 0.05        # tassellazione fine: niente spigoli a dente di sega
            o.ViewObject.AngularDeflection = 5.0
            o.ViewObject.DisplayMode = "Shaded" if tr == 0 else "Shaded"
    # PCB per il render: dallo STEP KiCad gia' allineato (Rif_PCB_montato), senza il pomello segnaposto,
    # scheda verde e componenti grigi (colori per faccia), oggetto temporaneo non salvato
    src = doc.getObject("Rif_PCB_montato").Shape
    sol = [x for x in src.Solids if not (x.BoundBox.ZMin > 12 and x.BoundBox.XLength > 25)]
    board = max(sol, key=lambda x: x.BoundBox.XLength * x.BoundBox.YLength if x.BoundBox.ZLength < 2 else 0)
    verdi = [x for x in sol if x.isSame(board) or (x.BoundBox.ZLength < 2 and x.BoundBox.XLength > 50)]
    grigi = [x for x in sol if x not in verdi]
    for nome, parti, col in (("PCB_scheda", verdi, (0.10, 0.40, 0.22)), ("PCB_parti", grigi, (0.80, 0.80, 0.78))):
        o = doc.addObject("Part::Feature", nome); o.Shape = Part.makeCompound(parti)
        o.ViewObject.ShapeColor = col; o.ViewObject.Deviation = 0.1
    doc.recompute()
    doc.getObject("Rif_PCB_montato").ViewObject.Visibility = False
    guscio = ["Fondo_raccordato", "Coperchio_raccordato", "Pomello_raccordato", "GuidaOttica"]
    tutti = guscio + ["PCB_scheda", "PCB_parti"]
    posiz = {n: doc.getObject(n).Placement for n in tutti if doc.getObject(n) is not None}

    # 1) montato, 3/4 dall'alto, lato LED (+Y) verso l'osservatore
    mostra(guscio); inquadra(vista(-30, 30)); salva("case_montato.png")
    # 2) da sotto: viti e feritoia USB
    mostra(guscio); inquadra(vista(150, -35)); salva("case_sotto.png")
    # 3) lato USB (-Y) frontale basso
    mostra(guscio); inquadra(vista(180, 12)); salva("case_lato_usb.png")
    # 4) aperto: fondo con PCB montato, senza coperchio, dall'alto
    mostra(["Fondo_raccordato", "PCB_scheda", "PCB_parti"]); inquadra(vista(-30, 50)); salva("case_aperto.png")
    # 5) esploso: coperchio +22, pomello +45, guida ottica +22, PCB in sede
    doc.getObject("Coperchio_raccordato").Placement = Placement(Vector(0, 0, 22), Rotation()).multiply(posiz["Coperchio_raccordato"])
    doc.getObject("GuidaOttica").Placement = Placement(Vector(0, 0, 22), Rotation()).multiply(posiz["GuidaOttica"])
    doc.getObject("Pomello_raccordato").Placement = Placement(Vector(0, 0, 48), Rotation()).multiply(posiz["Pomello_raccordato"])
    doc.recompute(); attendi(1)
    mostra(tutti); inquadra(vista(-30, 25)); salva("case_esploso.png")
    for n, p in posiz.items():
        doc.getObject(n).Placement = p
    doc.removeObject("PCB_scheda"); doc.removeObject("PCB_parti")
except Exception as e:  # noqa
    righe.append("ERRORE: %r" % (e,))
open(LOG, "w", encoding="utf-8").write("\n".join(righe) + "\n")
QtCore.QTimer.singleShot(500, lambda: Gui.getMainWindow().close())
